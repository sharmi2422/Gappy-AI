import os
from pypdf import PdfReader

def extract_text_from_bytes(file_bytes, filename):
    """
    Extracts text from file bytes based on the filename extension.
    Supported extensions: .txt, .pdf
    """
    _, ext = os.path.splitext(filename.lower())
    if ext == '.txt':
        try:
            return file_bytes.decode('utf-8')
        except UnicodeDecodeError:
            return file_bytes.decode('latin-1')
    elif ext == '.pdf':
        import io
        pdf_file = io.BytesIO(file_bytes)
        reader = PdfReader(pdf_file)
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return "\n".join(text_parts)
    else:
        raise ValueError(f"Unsupported file format: {ext}")

def extract_text_from_file(file_path):
    """
    Extracts text from a local file path.
    """
    _, ext = os.path.splitext(file_path.lower())
    if ext == '.txt':
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            with open(file_path, 'r', encoding='latin-1') as f:
                return f.read()
    elif ext == '.pdf':
        reader = PdfReader(file_path)
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return "\n".join(text_parts)
    else:
        raise ValueError(f"Unsupported file format: {ext}")
