#!/usr/bin/env python3
import argparse
import subprocess
import sys
import os

def main():
    parser = argparse.ArgumentParser(
        description="Run a specified bash script."
    )
    parser.add_argument(
        '--script',
        required=True,
        help="Path to the bash script to be run."
    )
    args = parser.parse_args()

    bash_script = args.script

    # Check that the bash script exists
    if not os.path.exists(bash_script):
        sys.exit(f"Bash script not found at: {bash_script}")

    # Build and run the command. Assuming the bash script does not require additional parameters.
    cmd = [bash_script]
    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True
        )
        print("Execution output:")
        print(result.stdout)
    except subprocess.CalledProcessError as error:
        print("An error occurred while running the bash script:")
        print(error.stderr)
        sys.exit(error.returncode)

if __name__ == '__main__':
    main()
