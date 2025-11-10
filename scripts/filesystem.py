import glob
import os

from langchain_community.document_loaders import PyPDFLoader


def get_files_with_extension(folder_path, extension, recursive=False):
    """
    Return a list of file paths in folder_path matching the given extension.
    """
    if not os.path.isdir(folder_path):
        raise FileNotFoundError(f"Folder not found: {folder_path}")

    if not extension.startswith('.'):
        extension = f'.{extension}'
    search_pattern = os.path.join(folder_path, '**', f'*{extension}') if recursive else os.path.join(folder_path,
                                                                                                     f'*{extension}')
    files = glob.glob(search_pattern, recursive=recursive)
    if not files:
        raise FileNotFoundError(f"No files with extension '{extension}' found in {folder_path}")
    return files


def load_mds(md_paths):
    """
    Load markdown files and return a list of their text contents.
    """
    md_texts = []
    for path in md_paths:
        try:
            with open(path, "r", encoding="utf-8") as file:
                md_texts.append(file.read())
        except Exception as e:
            print(f"Error reading markdown file '{path}': {e}")
    if not md_texts:
        raise ValueError("No markdown content loaded.")
    return md_texts


def load_pdfs(pdf_paths):
    """
    Load PDF files and return a list of their text contents.
    """
    pdf_texts = []
    for path in pdf_paths:
        try:
            loader = PyPDFLoader(path)
            document = loader.load()
            # TODO look at
            pdf_texts.append(document[0].page_content)
        except Exception as e:
            print(f"Error loading PDF '{path}': {e}")
    if not pdf_texts:
        raise ValueError("No PDF content loaded.")
    return pdf_texts


def load_text(file_paths):
    """
    Read text from one or more files and return as a single concatenated string.
    """
    if isinstance(file_paths, str):
        file_paths = [file_paths]

    texts = []
    for file_path in file_paths:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                texts.append(file.read())
        except Exception as e:
            print(f"Error reading file '{file_path}': {e}")
    if not texts:
        raise ValueError("No text loaded from files.")
    return "\n".join(texts)
