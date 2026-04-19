from pathlib import Path

import docx2txt
import fitz


def extract_text_from_pdf(path: str) -> str:
    """Extract text content from a PDF file."""
    doc = fitz.open(path)
    try:
        return "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()


def extract_text_from_docx(path: str) -> str:
    """Extract text content from a DOCX file."""
    return docx2txt.process(path)


def extract_text(path: str) -> str:
    """Extract text from a supported resume file type."""
    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        return extract_text_from_pdf(path)
    if ext == ".docx":
        return extract_text_from_docx(path)
    raise ValueError(f"Unsupported file type: {ext}")
