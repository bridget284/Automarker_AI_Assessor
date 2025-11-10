"""
Python script for automated testing, logging, and feedback on code submissions.

Usage:
    python feedback.py StudentsFile RepoPath [FileList] [--git_pull] [--git_push] [--week WEEK]

Arguments:
    StudentsFile (str): Full path to a CSV file containing student details.
        Must contain columns like: first_name, second_name, username, git_repo, etc.
    RepoPath (str): Full path to a directory where student repositories are/will be cloned.
    FileList (str, optional): Path to a CSV file containing a list of expected files to check for.
        If provided, the script will check for missing files and report them in the feedback log.
        If not provided, expected file checking will be disabled.

Optional Flags:
    --git_pull: Only pulls (updates) student repositories, no code testing.
    --git_push: Only pushes testing results to student repositories, no code testing.

Behavior:
1) If --git_pull is specified, the script resets dirty repos, then runs a git pull. If the repo doesn't exist, it clones it first.
2) If --git_push is specified, the script adds any generated feedback logs, commits, and pushes them, then cleans the repo.
3) If neither is specified, the script:
   - Pulls or clones each student repo.
   - Prompts for week selection (or uses --week argument)
   - Searches for weekly directories with flexible naming patterns
   - Finds scripts (.sh, .py, or .r) within the selected week(s)
   - If FileList is provided, checks for expected files and reports missing/found files
   - Executes each script under a specified timeout in its proper directory context
   - Captures and logs up to 500 characters of standard output and all standard error
   - Writes these logs in a "Feedback" folder in each student's repo.

Output:
    A feedback log file (named log_week{N}_YYYYMMDD.txt or log_all_weeks_YYYYMMDD.txt)
    is generated in each student's Feedback folder, summarizing the code's content and execution results.

Example:
    python feedback_new.py /path/to/students.csv /path/to/Repos --week 1
    python feedback_new.py /path/to/students.csv /path/to/Repos /path/to/FileList.txt --week 1
    python feedback_new.py /path/to/students.csv /path/to/Repos /path/to/FileList.txt --week all
    (This will test each student's code for the specified week and generate feedback logs.)

Author/Version:
    Written in Python 3.
    Version 1.0
"""

import argparse
import csv
import os
import re
import shlex
import subprocess
import time


def run_popen(command, timeout):
    """
    Runs a sub-program in subprocess.Popen using the given command
    and timeout (seconds). Returns the process, stdout, stderr, and elapsed time.
    """
    start = time.time()
    # Wrap compound commands in bash -c to ensure proper timeout handling
    full_command = f'timeout {timeout}s bash -c {shlex.quote(command)}'

    # Set environment variables to prevent GUI applications from launching
    env = os.environ.copy()
    env['DISPLAY'] = ''  # Disable X11 display
    env['R_BROWSER'] = 'false'  # Disable R browser/viewer
    env['R_PDFVIEWER'] = 'false'  # Disable R PDF viewer
    env['BROWSER'] = 'false'  # Disable general browser

    p = subprocess.Popen(full_command,
                         shell=True, stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env=env)
    try:
        stdout, stderr = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill()
        stdout, stderr = p.communicate()
    end = time.time()
    return p, stdout.decode(), stderr.decode(), (end - start)


def run_git_command(git_args, repo_path, log_file=None):
    """
    Runs a git command in the specified repo_path. Writes error messages to `log_file` (if provided).
    Returns the output string on success, or an empty string on error.
    """
    try:
        output = subprocess.check_output(["git", "-C", repo_path] + git_args, stderr=subprocess.STDOUT)
        return output.decode()
    except subprocess.CalledProcessError as e:
        if log_file is not None:
            log_file.write(f"Git command error: {git_args}\n{e.output.decode()}\n")
    except Exception as ex:
        if log_file is not None:
            log_file.write(f"Unexpected error running git command {git_args}: {str(ex)}\n")
    return ""


def validate_git_url(git_url):
    """
    Validate git URL format and provide suggestions for common issues.
    Returns (is_valid: bool, message: str)
    """
    if not git_url or not isinstance(git_url, str):
        return False, "Git URL is empty or invalid"

    git_url = git_url.strip()

    # Check for common valid git URL patterns
    valid_patterns = [
        r'^https://github\.com/[\w\-\.]+/[\w\-\.]+(?:\.git)?/?$',
        r'^git@github\.com:[\w\-\.]+/[\w\-\.]+(?:\.git)?$',
        r'^https://gitlab\.com/[\w\-\.]+/[\w\-\.]+(?:\.git)?/?$',
        r'^git@gitlab\.com:[\w\-\.]+/[\w\-\.]+(?:\.git)?$',
        r'^https://bitbucket\.org/[\w\-\.]+/[\w\-\.]+(?:\.git)?/?$',
        r'^git@bitbucket\.org:[\w\-\.]+/[\w\-\.]+(?:\.git)?$',
        r'^ssh://git@[\w\-\.]+/[\w\-\.]+/[\w\-\.]+(?:\.git)?/?$',
    ]

    # Check if URL matches any valid pattern
    for pattern in valid_patterns:
        if re.match(pattern, git_url):
            return True, "Valid git URL format"

    # Provide specific suggestions for common issues
    if git_url.startswith('http://'):
        return False, "Insecure HTTP URL - should use HTTPS"
    elif 'github.com' in git_url and not (git_url.startswith('https://') or git_url.startswith('git@')):
        return False, "Invalid GitHub URL format - should start with 'https://github.com/' or 'git@github.com:'"
    elif git_url.endswith('/'):
        return False, "URL should not end with trailing slash (for SSH URLs)"
    elif ' ' in git_url:
        return False, "URL contains spaces - check for copy/paste errors"
    else:
        return False, f"Unrecognized git URL format: {git_url}"


def check_push_access(git_url):
    """
    Check if we have push access to a repository by analyzing the URL and testing access.
    Returns (has_access: bool, access_info: str)
    """
    try:
        # Test push access with a dry run
        print(f"           → Testing push access...")

        # For HTTPS URLs, we can't easily test push without credentials
        if git_url.startswith('https://'):
            return True, "HTTPS URL (push access depends on stored credentials)"

        # For SSH URLs, test the connection
        if git_url.startswith('git@') or 'ssh://' in git_url:
            # Extract hostname from SSH URL
            if git_url.startswith('git@'):
                hostname = git_url.split('@')[1].split(':')[0]
            else:
                # ssh://git@hostname/path format
                hostname = git_url.split('@')[1].split('/')[0]

            # Test SSH connection
            ssh_test_cmd = ["ssh", "-T", f"git@{hostname}", "-o", "ConnectTimeout=10", "-o", "StrictHostKeyChecking=no"]
            try:
                result = subprocess.run(ssh_test_cmd, capture_output=True, text=True, timeout=15)
                if "successfully authenticated" in result.stderr.lower() or result.returncode == 1:
                    return True, "SSH key authentication successful"
                else:
                    return False, f"SSH authentication failed: {result.stderr.strip()}"
            except subprocess.TimeoutExpired:
                return False, "SSH connection timeout"
            except Exception:
                return False, "SSH test failed (command not available or other error)"

        return True, "Unknown URL format, assuming access available"

    except Exception as ex:
        return False, f"Push access test failed: {str(ex)}"


def clone_repository_with_diagnostics(git_url, repo_path, student_name):
    """
    Attempts to clone a repository with detailed error diagnostics.
    Returns (success: bool, error_message: str)
    """
    try:
        # First validate URL format
        is_valid_url, url_message = validate_git_url(git_url)
        if not is_valid_url:
            return False, f"Invalid git URL: {url_message}"

        # Check if the URL is accessible
        print("         → Testing repository accessibility...")

        # Try git ls-remote to check if repo exists and is accessible
        ls_remote_cmd = ["git", "ls-remote", git_url]
        try:
            subprocess.check_output(ls_remote_cmd, stderr=subprocess.STDOUT, timeout=30)
            print(f"         ✓ Repository is accessible")

            # Check push access
            has_push, push_info = check_push_access(git_url)
            if has_push:
                print(f"         ✓ {push_info}")
            else:
                print(f"         ⚠ {push_info}")

        except subprocess.CalledProcessError as e:
            error_output = e.output.decode() if e.output else ""
            if "not found" in error_output.lower() or "does not exist" in error_output.lower():
                return False, f"Repository does not exist: {git_url}"
            elif "permission denied" in error_output.lower() or "forbidden" in error_output.lower():
                return False, f"Access denied (check permissions/authentication): {git_url}"
            elif "authentication failed" in error_output.lower():
                return False, f"Authentication failed: {git_url}"
            elif "connection" in error_output.lower() or "network" in error_output.lower():
                return False, f"Network/connection issue: {git_url}"
            else:
                return False, f"Repository access failed: {error_output.strip()}"
        except subprocess.TimeoutExpired:
            return False, f"Timeout while checking repository accessibility: {git_url}"

        # If ls-remote succeeded, proceed with cloning
        print(f"         → Cloning repository...")
        clone_cmd = ["git", "clone", git_url, repo_path]
        result = subprocess.check_output(clone_cmd, stderr=subprocess.STDOUT, timeout=120)
        return True, "Clone successful"

    except subprocess.CalledProcessError as e:
        error_output = e.output.decode() if e.output else ""

        # Parse specific clone errors
        if "already exists" in error_output.lower():
            return False, f"Directory already exists: {repo_path}"
        elif "not found" in error_output.lower():
            return False, f"Repository not found: {git_url}"
        elif "permission denied" in error_output.lower():
            return False, f"Permission denied (SSH key/credentials issue): {git_url}"
        elif "authentication failed" in error_output.lower():
            return False, f"Authentication failed (check credentials): {git_url}"
        elif "fatal: could not read" in error_output.lower():
            return False, f"Could not read from remote repository (check URL/access): {git_url}"
        elif "connection refused" in error_output.lower():
            return False, f"Connection refused (server/network issue): {git_url}"
        elif "timeout" in error_output.lower():
            return False, f"Connection timeout: {git_url}"
        elif "no space left" in error_output.lower():
            return False, f"Insufficient disk space for cloning"
        else:
            return False, f"Clone failed: {error_output.strip()}"

    except subprocess.TimeoutExpired:
        return False, f"Clone operation timed out (>2 minutes): {git_url}"
    except Exception as ex:
        return False, f"Unexpected error during clone: {str(ex)}"


def find_weekly_subdirectory(repo_path, week_number):
    """
    Find weekly subdirectory with flexible naming conventions.
    Supports variations like: Week1, week1, Week_1, week_1, Week 1, etc.
    Returns the actual directory name if found, None otherwise.
    """
    if not os.path.exists(repo_path):
        return None

    # Generate possible week directory names
    week_patterns = [
        f"week{week_number}",
        f"Week{week_number}",
        f"week_{week_number}",
        f"Week_{week_number}",
        f"week {week_number}",
        f"Week {week_number}",
        f"WEEK{week_number}",
        f"WEEK_{week_number}",
        f"WEEK {week_number}"
    ]

    # Get all directories in repo
    try:
        dir_contents = os.listdir(repo_path)
        directories = [d for d in dir_contents if os.path.isdir(os.path.join(repo_path, d))]

        # Check for exact matches first
        for pattern in week_patterns:
            if pattern in directories:
                return pattern

        # If no exact match, try case-insensitive search with regex
        week_regex = re.compile(rf"week[\s_]*{week_number}", re.IGNORECASE)
        for directory in directories:
            if week_regex.match(directory):
                return directory

        return None
    except Exception:
        return None


def get_week_selection():
    """
    Prompt user to select which week to process.
    Returns the week number as an integer.
    """
    while True:
        try:
            week_input = input(
                "\nWhich week would you like to process? (e.g., '1' for week 1, or 'all' for all weeks): ").strip()

            if week_input.lower() == 'all':
                return 'all'

            # Extract number from input
            week_match = re.search(r'\d+', week_input)
            if week_match:
                week_number = int(week_match.group())
                if 1 <= week_number <= 12:  # Reasonable range for academic weeks
                    return week_number
                else:
                    print("Please enter a week number between 1 and 12.")
            else:
                print("Please enter a valid week number (e.g., '1', '2') or 'all'.")
        except (ValueError, KeyboardInterrupt):
            print("\nOperation cancelled.")
            exit(0)


def get_feedback_files_status(feedback_path, current_feedback_file):
    """
    Analyze feedback files in the feedback directory to determine which files
    were pre-existing and which were created by current/previous runs.
    Returns (pre_existing_files, current_run_files_to_remove)
    """
    if not os.path.exists(feedback_path):
        return [], []

    feedback_files = [f for f in os.listdir(feedback_path)
                      if f.startswith('log') and f.endswith('.txt')]

    # Get git status to see which files are tracked/untracked
    try:
        # Get list of tracked files in the feedback directory
        result = subprocess.run(['git', '-C', os.path.dirname(feedback_path), 'ls-files',
                                 os.path.basename(feedback_path) + '/'],
                                capture_output=True, text=True, check=False)
        tracked_files = [os.path.basename(f) for f in result.stdout.strip().split('\n') if f.strip()]

        # Get list of files that existed before our changes (committed files)
        result = subprocess.run(['git', '-C', os.path.dirname(feedback_path), 'diff', '--name-only',
                                 '--diff-filter=A', 'HEAD', '--', os.path.basename(feedback_path) + '/'],
                                capture_output=True, text=True, check=False)
        newly_added_files = [os.path.basename(f) for f in result.stdout.strip().split('\n') if f.strip()]

        pre_existing_files = []
        current_run_files_to_remove = []

        for f in feedback_files:
            if f == current_feedback_file:
                continue  # Keep the current feedback file
            elif f in tracked_files and f not in newly_added_files:
                pre_existing_files.append(f)  # File was already committed
            else:
                current_run_files_to_remove.append(f)  # File from current/recent runs

        return pre_existing_files, current_run_files_to_remove

    except Exception:
        # If git operations fail, be conservative and don't remove anything
        return feedback_files, []


def cleanup_feedback_files(feedback_path, current_feedback_file):
    """
    Clean up feedback files, keeping only the current one and any pre-existing files.
    Remove files from previous runs of this script.
    """
    pre_existing, to_remove = get_feedback_files_status(feedback_path, current_feedback_file)

    removed_files = []
    for file_to_remove in to_remove:
        file_path = os.path.join(feedback_path, file_to_remove)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                removed_files.append(file_to_remove)
            except Exception as e:
                print(f"         Warning: Could not remove {file_to_remove}: {e}")

    return removed_files, pre_existing


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("StudentsFile", help="Input file containing student details (full path)")
    parser.add_argument("RepoPath", help="Location for git repositories (full path)")
    parser.add_argument("FileList", nargs='?', default=None,
                        help="Optional: Location of (text) file (full path) containing list of expected files to check for")
    parser.add_argument("--git_pull", action="store_true", dest="git_pull", default=False,
                        help="Whether to only git pull students' repositories (no code testing)")
    parser.add_argument("--git_push", action="store_true", dest="git_push", default=False,
                        help="Whether to only git push testing results to students' repositories")
    parser.add_argument("--week", type=str,
                        help="Specify week to process (e.g., '1' or 'all'). If not provided, will prompt user.")
    args = parser.parse_args()

    # Get week selection
    if args.week:
        if args.week.lower() == 'all':
            selected_week = 'all'
        else:
            try:
                selected_week = int(re.search(r'\d+', args.week).group())
                if not (1 <= selected_week <= 12):
                    print("Week number must be between 1 and 12.")
                    return
            except (ValueError, AttributeError):
                print("Invalid week format. Use a number (e.g., '1') or 'all'.")
                return
    else:
        # Only prompt for week selection if not in git-only modes
        if not args.git_pull and not args.git_push:
            selected_week = get_week_selection()
        else:
            selected_week = None  # Week selection not needed for git-only operations

    with open(args.StudentsFile, 'r', encoding='utf-8') as f:
        csv_reader = csv.reader(f)
        students = [tuple(row) for row in csv_reader]

    # Handle optional FileList
    exp_files = []
    file_list_status = "not provided"
    selected = str(selected_week)
    if args.FileList:
        if os.path.exists(args.FileList):
            with open(args.FileList, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    week = row['Week'].strip().lower()
                    filename = row['Filename'].strip()
                    
                    if selected == 'all' or selected == week:
                        exp_files.append(filename)

            #with open(args.FileList, 'r', encoding='utf-8') as f:
            #    csv_reader = csv.reader(f)
            #    exp_files = [tuple(row) for row in csv_reader]
            #    # Flatten tuples to get list of expected filenames
            #    exp_files = [item for row in exp_files for item in row if item.strip()]

            if exp_files:
                file_list_status = f"provided ({len(exp_files)} files listed)"
            else:
                file_list_status = "provided but empty"
        else:
            file_list_status = f"provided but file not found: {args.FileList}"

    file_checking_enabled = bool(exp_files)

    headers = students[0]
    students.remove(headers)

    script_path = os.path.dirname(os.path.realpath(__file__))
    timeout = 10
    char_limit = 500

    # Initialize progress tracking
    total_students = len(students)
    missing_repos = []
    processed_count = 0

    print(f"\n{'=' * 60}")
    print("STARTING FEEDBACK GENERATION")
    print(f"{'=' * 60}")
    print(f"Total students to process: {total_students}")

    if args.git_pull:
        print("Mode: Git pull only")
    elif args.git_push:
        print("Mode: Git push only")
    else:
        print("Mode: Full testing and feedback generation")
        if selected_week == 'all':
            print("Week: Processing all weeks found in repositories")
        else:
            print(f"Week: Processing week {selected_week}")
        print(f"Expected file checking: {file_list_status}")

    print(f"Repository path: {args.RepoPath}")
    print(f"{'=' * 60}\n")

    for i, student in enumerate(students, 1):
        name_id = (student[headers.index('first_name')]
                   + student[headers.index('second_name')]
                   + '_'
                   + student[headers.index('username')]).replace(" ", "").replace("'", "")
        repo_path = f"{args.RepoPath}/{name_id}"
        feedback_path = f"{repo_path}/Feedback"

        # Progress indicator
        student_name = f"{student[headers.index('first_name')]} {student[headers.index('second_name')]}"
        print(f"[{i:3d}/{total_students}] Processing: {student_name} ({name_id})")
        processed_count += 1

        # 1) Git push only
        if args.git_push:
            if os.path.exists(repo_path):
                print(f"         → Pushing feedback to repository...")

                # Check if Feedback directory exists and has files
                if not os.path.exists(feedback_path):
                    print("         ✗ No Feedback directory found - run feedback generation first")
                    missing_repos.append((student_name, name_id, "No Feedback directory found"))
                    continue

                # Check if there are any feedback files to push
                feedback_files = [f for f in os.listdir(feedback_path)
                                  if f.startswith('log') and f.endswith('.txt')]

                if not feedback_files:
                    print("         ✗ No feedback files found in Feedback directory")
                    missing_repos.append((student_name, name_id, "No feedback files found"))
                    continue

                # Clean up feedback files from previous runs, keeping only the most recent
                if len(feedback_files) > 1:
                    # Sort by modification time, newest first
                    try:
                        feedback_files.sort(key=lambda f, fp=feedback_path: os.path.getmtime(os.path.join(fp, f)),
                                            reverse=True)
                    except OSError:
                        # Fallback to alphabetical sort if file access fails
                        feedback_files.sort(reverse=True)
                    most_recent_feedback = feedback_files[0]

                    # Clean up old feedback files from current/previous runs
                    removed_files, pre_existing = cleanup_feedback_files(feedback_path, most_recent_feedback)

                    if removed_files:
                        print(f"         → Cleaned up {len(removed_files)} old feedback files from previous runs")
                    if pre_existing:
                        print(f"         → Preserved {len(pre_existing)} pre-existing feedback files")

                # First pull the latest changes to avoid conflicts
                print("         → Pulling latest changes before push...")
                pull_result = run_git_command(["pull", "--rebase"], repo_path, log_file=None)

                # Add only the Feedback directory contents
                run_git_command(["add", os.path.basename(feedback_path) + "/*"], repo_path, log_file=None)

                # Check if there's anything to commit
                status_result = run_git_command(["status", "--porcelain"], repo_path, log_file=None)
                if status_result.strip():  # If there are changes to commit
                    run_git_command(["commit", "-m", "Pushed testing results"], repo_path, log_file=None)
                    push_result = run_git_command(["push", "origin", "HEAD"], repo_path, log_file=None)
                    if push_result is not None:  # Check if push succeeded
                        print("         ✓ Push completed")
                    else:
                        print("         ✗ Push failed - see logs for details")
                else:
                    print("         → No new feedback to push")

                # Clean up after push
                run_git_command(["reset", "--hard"], repo_path, log_file=None)
                run_git_command(["clean", "-fdx"], repo_path, log_file=None)
            else:
                print("         → Repository not found, cloning...")
                git_url = student[headers.index('git_repo')]
                success, error_msg = clone_repository_with_diagnostics(git_url, repo_path, student_name)
                if success:
                    print("         ✓ Clone completed")
                    print("         → Repository cloned, but no feedback to push yet - run feedback generation first")
                else:
                    print(f"         ✗ {error_msg}")
                    missing_repos.append((student_name, name_id, error_msg))
            continue

        # 2) Git pull only
        if args.git_pull:
            if os.path.exists(repo_path):
                print("         → Pulling latest changes...")
                reset_result = run_git_command(["reset", "--hard"], repo_path, log_file=None)
                pull_result = run_git_command(["pull"], repo_path, log_file=None)
                if pull_result or reset_result:  # At least one succeeded
                    print("         ✓ Pull completed")
                else:
                    print("         ✗ Pull failed")
                    missing_repos.append((student_name, name_id, "Git pull failed"))
            else:
                print("         → Repository not found, cloning...")
                git_url = student[headers.index('git_repo')]
                success, error_msg = clone_repository_with_diagnostics(git_url, repo_path, student_name)
                if success:
                    print("         ✓ Clone completed")
                else:
                    print(f"         ✗ {error_msg}")
                    missing_repos.append((student_name, name_id, error_msg))
            continue

        # If repo does not exist, clone it first
        if not os.path.exists(repo_path):
            print("         → Repository not found, cloning...")
            print("Current working directory:", os.getcwd())
            print("Repo path:", repo_path)
            print("Exists?", os.path.exists(repo_path))
            git_url = student[headers.index('git_repo')]
            success, error_msg = clone_repository_with_diagnostics(git_url, repo_path, student_name)
            if success:
                print("         ✓ Clone completed")
            else:
                print(f"         ✗ {error_msg}")
                missing_repos.append((student_name, name_id, error_msg))
                continue
        else:
            print("         → Pulling latest changes...")
            pull_result = run_git_command(["pull"], repo_path, log_file=None)
            print("repo_path exists:", repo_path)
            if pull_result:
                print("         ✓ Repository updated")
            else:
                print("         ✗ Pull failed")
                missing_repos.append((student_name, name_id, "Git pull failed"))

        # Gather repo stats
        _, output, err, _ = run_popen(f"git -C {repo_path} count-objects -vH", timeout)
        keys = [row.split(': ')[0] for row in output.splitlines()]
        values = [row.split(': ')[1] for row in output.splitlines() if ': ' in row]
        repo_stats = dict(zip(keys, values))

        if not os.path.exists(feedback_path):
            os.makedirs(feedback_path)

        # Create feedback filename with week information
        if selected_week == 'all':
            week_suffix = '_all_weeks'
        else:
            week_suffix = f'_week{selected_week}'
        feedback_file = 'log' + week_suffix + '_' + time.strftime("%Y%m%d") + '.txt'

        with open(f"{feedback_path}/{feedback_file}", 'w+', encoding='utf-8') as feedback_log:
            # Add navigation guidance at the start
            feedback_log.write('=' * 70 + '\n')
            feedback_log.write('AUTOMATED FEEDBACK LOG\n')
            feedback_log.write('=' * 70 + '\n\n')
            feedback_log.write('HOW TO READ THIS FEEDBACK:\n')
            feedback_log.write('-' * 26 + '\n')
            feedback_log.write('1. This log contains detailed feedback on your code execution\n')
            feedback_log.write('2. Each script is tested and results are shown with output and errors\n')
            feedback_log.write('3. IMPORTANT: Read all the way to the END for a summary and debugging guidance\n')
            feedback_log.write('4. The summary at the end will help you understand and fix any issues\n')
            feedback_log.write('5. Scripts are run in a headless environment (no GUI applications)\n\n')
            feedback_log.write('=' * 70 + '\n\n')

            feedback_log.write('Starting testing for '
                               + student[headers.index('first_name')] + ' '
                               + student[headers.index('second_name')] + '\n\n')

            if selected_week == 'all':
                feedback_log.write('Processing all weeks found in repository\n\n')
            else:
                feedback_log.write(f'Processing week {selected_week}\n\n')

            feedback_log.write('Your current Git repo size is about '
                               + repo_stats.get('size-pack', 'unknown') + ' on disk\n\n')

            # List directories and files in the repo
            dir_content = os.listdir(repo_path)
            temp_dirs = [d for d in dir_content if os.path.isdir(os.path.join(repo_path, d))]
            temp_files = [f for f in dir_content if os.path.isfile(os.path.join(repo_path, f))]
            feedback_log.write('Found directories: ' + ', '.join(temp_dirs) + '\n')
            feedback_log.write('Found files: ' + ', '.join(temp_files) + '\n\n')

            # Weekly directory and code checking logic
            if selected_week == 'all':
                # Process all weeks found
                week_dirs = []
                for d in temp_dirs:
                    if re.search(r'week\s*\d+', d, re.IGNORECASE):
                        week_dirs.append(d)

                if not week_dirs:
                    # Fall back to looking for a general Code directory
                    code_dir = [d for d in temp_dirs if 'code' in d.lower()]
                    if not code_dir:
                        feedback_log.write('No weekly directories or code directory found, aborting...\n')
                        print("         ✗ No weekly directories or code directory found")
                        missing_repos.append((student_name, name_id, "No weekly directories or code directory found"))
                        continue
                    week_dirs = code_dir

                feedback_log.write(f'Processing all weeks: {", ".join(week_dirs)}\n\n')
                print(f"         → Found {len(week_dirs)} weekly directories: {', '.join(week_dirs)}")

            else:
                # Process specific week
                week_dir = find_weekly_subdirectory(repo_path, selected_week)
                if not week_dir:
                    # Fall back to looking for a general Code directory
                    code_dir = [d for d in temp_dirs if 'code' in d.lower()]
                    if not code_dir:
                        feedback_log.write(
                            f'Week {selected_week} directory not found and no code directory found, aborting...\n')
                        print(f"         ✗ Week {selected_week} directory not found and no code directory found")
                        missing_repos.append((student_name, name_id, f"Week {selected_week} directory not found"))
                        continue
                    week_dirs = code_dir
                    feedback_log.write(
                        f'Week {selected_week} not found, using general code directory: {code_dir[0]}\n\n')
                    print(f"         → Week {selected_week} not found, using code directory: {code_dir[0]}")
                else:
                    week_dirs = [week_dir]
                    feedback_log.write(f'Processing week {selected_week}: {week_dir}\n\n')
                    print(f"         → Found week {selected_week} directory: {week_dir}")

            # Collect scripts from all target directories
            script_paths = []
            print("weeks_dirs:", week_dirs)
            for target_dir in week_dirs:
                target_path = os.path.join(repo_path, target_dir)
                # Look for Code subdirectory within week directory, or use week directory directly
                code_subdir = None
                if os.path.isdir(target_path):
                    print("target_path exists:", target_path)
                    subdir_contents = os.listdir(target_path)
                    code_subdirs = [d for d in subdir_contents if
                                    'code' in d.lower() and os.path.isdir(os.path.join(target_path, d))]
                    if code_subdirs:
                        print("Found code subdirectory:", code_subdirs[0])
                        code_subdir = os.path.join(target_path, code_subdirs[0])
                    else:
                        code_subdir = target_path

                if code_subdir and os.path.isdir(code_subdir):
                    print("Searching for scripts in:", code_subdir)
                    for root, _, files in os.walk(code_subdir):
                        for file in files:
                            # Skip hidden files (starting with .)
                            if file.startswith('.'):
                                continue

                            # Use proper extension extraction to avoid false matches
                            _, ext = os.path.splitext(file)
                            if ext.lower() in ['.sh', '.py', '.r']:
                                script_paths.append(os.path.join(root, file))

            feedback_log.write(f"Found {len(script_paths)} code files to test.\n\n")
            print(f"         → Found {len(script_paths)} code files to test")

            # Check for expected files if FileList was provided
            if file_checking_enabled:
                feedback_log.write('=' * 70 + '\n')
                feedback_log.write('CHECKING FOR EXPECTED FILES\n\n')

                # Get all filenames from the directories we're checking
                all_files_found = []
                for target_dir in week_dirs:
                    target_path = os.path.join(repo_path, target_dir)
                    if os.path.isdir(target_path):
                        # Check both the directory itself and any Code subdirectory
                        paths_to_check = [target_path]
                        subdir_contents = os.listdir(target_path)
                        code_subdirs = [d for d in subdir_contents if
                                        'code' in d.lower() and os.path.isdir(os.path.join(target_path, d))]
                        if code_subdirs:
                            paths_to_check.append(os.path.join(target_path, code_subdirs[0]))

                        for check_path in paths_to_check:
                            if os.path.isdir(check_path):
                                for root, _, files in os.walk(check_path):
                                    all_files_found.extend(files)

                # Remove duplicates and hidden files
                all_files_found = list(set([f for f in all_files_found if not f.startswith('.')]))

                # Check which expected files are missing
                missing_files = [exp_file for exp_file in exp_files if exp_file not in all_files_found]
                found_expected_files = [exp_file for exp_file in exp_files if exp_file in all_files_found]

                feedback_log.write(f'Expected files list contains {len(exp_files)} files.\n\n')

                if found_expected_files:
                    feedback_log.write(f'Found {len(found_expected_files)} expected files:\n')
                    for file in sorted(found_expected_files):
                        feedback_log.write(f'  ✓ {file}\n')
                    feedback_log.write('\n')

                if missing_files:
                    feedback_log.write(f'Missing {len(missing_files)} expected files:\n')
                    for file in sorted(missing_files):
                        feedback_log.write(f'  ✗ {file}\n')
                    feedback_log.write('\n')
                    print(f"         ⚠ {len(missing_files)} expected files are missing")
                else:
                    feedback_log.write('All expected files are present - excellent!\n\n')
                    print("         ✓ All expected files are present")

                # List any unexpected files found
                unexpected_files = [f for f in all_files_found if f not in exp_files and not f.startswith('.')]
                if unexpected_files:
                    feedback_log.write(f'Found {len(unexpected_files)} additional files not in expected list:\n')
                    for file in sorted(unexpected_files):
                        feedback_log.write(f'  + {file}\n')
                    feedback_log.write('\n')

                feedback_log.write('=' * 70 + '\n\n')
            else:
                if args.FileList:
                    if not os.path.exists(args.FileList):
                        feedback_log.write(
                            f'Note: Expected file checking not performed (FileList file not found: {args.FileList}).\n')
                        feedback_log.write('Expected file checking will only be performed during final assessment.\n\n')
                        print("         → Expected file checking not performed (FileList not found)")
                    else:
                        feedback_log.write(
                            'Note: Expected file checking not performed (FileList provided but empty).\n')
                        feedback_log.write('Expected file checking will only be performed during final assessment.\n\n')
                        print("         → Expected file checking not performed (FileList empty)")
                else:
                    feedback_log.write('Note: Expected file checking not performed (no FileList provided).\n')
                    feedback_log.write('Expected file checking will only be performed during final assessment.\n\n')
                    print("         → Expected file checking not performed")

            if len(script_paths) == 0:
                print("         ✗ No executable scripts found (.sh, .py, .r)")
                missing_repos.append((student_name, name_id, "No executable scripts found"))

            for j, script in enumerate(script_paths, 1):
                script_name = os.path.basename(script)
                print(f"         → [{j}/{len(script_paths)}] Testing script: {script_name}")

                feedback_log.write('=' * 70 + '\n')
                feedback_log.write('Script: ' + script_name + '\n\n')
                with open(script, 'r', encoding='utf-8') as script_content:
                    contents = script_content.read()
                feedback_log.write('Contents:\n\n')
                feedback_log.write('**********\n')
                feedback_log.write(contents)
                feedback_log.write('\n**********\n\n')

                # Decide interpreter and run script in its directory
                script_dir = os.path.dirname(script)
                script_basename = os.path.basename(script)

                # Use proper extension detection for interpreter selection
                _, ext = os.path.splitext(script.lower())

                if ext == '.sh':
                    command = f'cd "{script_dir}" && bash {script_basename}'
                elif ext == '.py':
                    command = f'cd "{script_dir}" && python3 {script_basename}'
                elif ext == '.r':
                    # Run R script with flags to prevent GUI interactions
                    command = f'cd "{script_dir}" && /usr/lib/R/bin/Rscript --vanilla --slave {script_basename}'
                else:
                    # This should never happen with our improved filtering, but just in case
                    feedback_log.write(f'Error: Unsupported script type: {script_basename}\n')
                    print(f"           ✗ Unsupported script type: {script_basename}")
                    continue

                _, out, err, _ = run_popen(command, timeout)
                feedback_log.write('Output (first 500 chars):\n\n**********\n')
                feedback_log.write(out[:char_limit])
                feedback_log.write('\n**********\n')
                if err:
                    feedback_log.write('Errors:\n**********\n')
                    feedback_log.write(err)
                    feedback_log.write('\n**********\n')
                    print("           ✗ Script had errors")
                else:
                    feedback_log.write('No errors.\n')
                    print("           ✓ Script executed successfully")

            # Add summary of errors and warnings at the end of the feedback log
            feedback_log.write('\n' + '=' * 70 + '\n')
            feedback_log.write('FEEDBACK SUMMARY\n')
            feedback_log.write('=' * 70 + '\n\n')

            # Count different types of issues by analyzing what was written to the log
            log_content = ""
            try:
                # We need to read back the log content to analyze it
                feedback_log.flush()  # Ensure all content is written
                with open(f"{feedback_path}/{feedback_file}", 'r', encoding='utf-8') as temp_log:
                    log_content = temp_log.read()
            except (OSError, IOError):
                log_content = ""

            # Count issues
            error_sections = log_content.count('Errors:\n**********\n')
            missing_files_count = log_content.count('✗ ') - error_sections  # Subtract script errors
            warnings_count = log_content.count('⚠') + log_content.count('Note:')
            scripts_with_errors = error_sections
            # Count only script headers, not occurrences in script contents
            total_scripts = log_content.count('=' * 70 + '\nScript: ')
            scripts_successful = total_scripts - scripts_with_errors

            # Write summary
            feedback_log.write(f'Scripts tested: {total_scripts}\n')
            feedback_log.write(f'Scripts successful: {scripts_successful}\n')
            feedback_log.write(f'Scripts with errors: {scripts_with_errors}\n')
            if file_checking_enabled:
                feedback_log.write(f'Missing expected files: {missing_files_count}\n')
            feedback_log.write(f'Warnings/Notes: {warnings_count}\n\n')

            # Add educational message
            if scripts_with_errors > 0 or missing_files_count > 0 or warnings_count > 0:
                feedback_log.write('IMPORTANT DEBUGGING GUIDANCE:\n')
                feedback_log.write('-' * 30 + '\n\n')
                feedback_log.write(
                    'Please review all warnings and errors, and your directory structure based on the above log.\n\n')
                feedback_log.write(
                    'Ask yourself: Why did I not get these warnings or errors on my machine when I tested my code?\n')
                feedback_log.write('Common reasons for environment differences:\n\n')
                feedback_log.write('• File paths: Your local machine may have different directory structures\n')
                feedback_log.write('• Dependencies: Missing packages or different versions\n')
                feedback_log.write('• File permissions: Scripts may not be executable on the testing server\n')
                feedback_log.write('• Case sensitivity: Linux systems are case-sensitive (your laptop may not be)\n')
                feedback_log.write('• Working directory: Scripts may assume they run from a specific location\n')
                feedback_log.write('• Input files: Required data files may be missing or in wrong locations\n\n')
                feedback_log.write('Debugging steps:\n')
                feedback_log.write('1. Test your code in a clean environment (fresh directory)\n')
                feedback_log.write('2. Check all file paths are relative and correct\n')
                feedback_log.write('3. Verify all required files are present and properly named\n')
                feedback_log.write('4. Test on a case-sensitive system if possible\n')
                feedback_log.write('5. Run your scripts from different directories to check robustness\n\n')
                feedback_log.write(
                    'Fix these issues and test again. Good debugging skills are essential for scientific computing!\n\n')
            else:
                feedback_log.write('Excellent work! All scripts executed successfully with no errors or warnings.\n')
                feedback_log.write('Your code appears to be robust and well-tested.\n\n')

            print("         ✓ Feedback generated successfully")
            # Possible LLM-generated feedback logic could be appended here

    # Print final summary
    print(f"\n{'=' * 60}")
    print("PROCESSING COMPLETE")
    print(f"{'=' * 60}")
    print(f"Total students processed: {processed_count}/{total_students}")
    print(f"Successful: {processed_count - len(missing_repos)}")
    print(f"Issues encountered: {len(missing_repos)}")

    if missing_repos:
        print(f"\n{'=' * 60}")
        print("REPOSITORIES WITH ISSUES:")
        print(f"{'=' * 60}")
        for student_name, name_id, issue in missing_repos:
            print(f"• {student_name} ({name_id}): {issue}")

    if len(missing_repos) == 0:
        print("\n✓ All repositories processed successfully!")
    else:
        print(f"\n⚠ {len(missing_repos)} repositories had issues. See details above.")

    print(f"{'=' * 60}\n")


if __name__ == "__main__":
    main()