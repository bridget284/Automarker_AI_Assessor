import os
from dotenv import load_dotenv

from scripts.filesystem import get_files_with_extension, load_pdfs, load_text
from scripts.llm import generate_llm

# Load environment variables from the .env file
load_dotenv(dotenv_path=".env")

# Configuration object for file paths and extensions
config = {
    "backgroundFolder": "background",
    "submissionFolder": "../bridgetsmith_bridget284/week1",
    "feedbackFolder": "../bridgetsmith_bridget284/Feedback",
    "problemSpecExtension": "pdf",  # File extension for problem specification PDFs
    # "modelCodeExtension": "sh",  # File extension for model answer code files
    "submissionCodeExtension": "sh",  # File extension for submitted python code
    "testOutputFile": "log_week1_20251028.txt",  # File name for tests output
    "feedbackOutputFolder": "feedback",  # Folder (inside submission folder) to write feedback
    "feedbackOutputFile": "feedback.md"  # File name for the generated feedback
}


def generate_feedback_prompt(problem_spec, python_code, test_output, model_code):
    prompt_template = """     
You are an expert code reviewer. Given the Problem Specification below, the provided Python Code, the test Output, and the Model Answer provide constructive and detailed feedback on the code.

Your feedback should address:

- **Code Correctness**: Evaluate how well the code meets the problem specification.
- **test Analysis**: Discuss any errors and warnings indicated by the test output, and provide insights on potential causes and solutions.
- **General Improvements**: Suggest enhancements based on coding best practices, including code style and readability.
- **Optimization**: Recommend ways to make the code more efficient, such as algorithm improvements or better use of data structures.
- **Positive Feedback**: Highlight any well-implemented parts of the code.

Please structure your feedback with the following sections:

1. **Summary**: State how many scripts were successful and had errors, and provide a brief overview of the code's performance.
2. **Detailed Feedback**: Offer specific insights, referring to relevant lines or sections of code.
3. **Recommendations**: Summarize your suggestions for improvement and further learning resources if applicable.

**Problem Specification**:
{problem_spec}

**Python Code**:
{python_code}

**test Output**:
{test_output}

"""
    return prompt_template.format(
        problem_spec=problem_spec,
        python_code=python_code,
        test_output=test_output
    )


def main():
    # Initialize the LLM
    try:
        llm = generate_llm(
            model="gpt-4o-mini", # claude-3-5-sonnet-20241022, gpt-4o-mini
            max_retries=4
        )
    except Exception as e:
        print("Failed to initialize LLM:", e)
        return

    try:
        # Load the background materials
        problem_spec_paths = get_files_with_extension(config["backgroundFolder"], config["problemSpecExtension"],
                                                      recursive=True)
        pdf_contents = load_pdfs(problem_spec_paths)
        combined_problem_specs = "\n".join(pdf_contents)

        #model_code_paths = get_files_with_extension(config["backgroundFolder"], config["modelCodeExtension"],
        #                                            recursive=False)
        #model_code = load_text(model_code_paths)

        # Load the submission materials
        python_code_paths = get_files_with_extension(config["submissionFolder"], config["submissionCodeExtension"],
                                                     recursive=False)
        python_code = load_text(python_code_paths)

        test_output_path = os.path.join(config["feedbackFolder"], config["testOutputFile"])
        test_output = load_text(test_output_path)

    except Exception as e:
        print("Error loading input files:", e)
        return

    # Generate the prompt for the LLM
    feedback_prompt = generate_feedback_prompt(
        combined_problem_specs,
        python_code,
        test_output
    )

    # Use the Azure OpenAI LLM to generate feedback
    try:
        feedback = llm.invoke(feedback_prompt)
    except Exception as e:
        print("Error during LLM invocation:", e)
        return

    # Determine the output folder and file path for feedback
    output_folder = os.path.join(config["submissionFolder"], config["feedbackOutputFolder"])
    output_file_path = os.path.join(output_folder, config["feedbackOutputFile"])

    # Create the output folder if it doesn't exist
    try:
        os.makedirs(output_folder, exist_ok=True)
    except Exception as e:
        print("Error creating output directory:", e)
        return

    # Write the feedback to a file
    try:
        with open(output_file_path, "w", encoding="utf-8") as file:
            file.write(feedback.content)
        print(f"Feedback written to {output_file_path}")
    except Exception as e:
        print("Error writing feedback to file:", e)


if __name__ == "__main__":
    main()
