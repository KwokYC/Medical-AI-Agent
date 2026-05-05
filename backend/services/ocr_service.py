"""OCR service using Tesseract and pdfplumber."""

import subprocess
import tempfile
from pathlib import Path

import pdfplumber
from PIL import Image

from backend.config import TESSERACT_CMD


def extract_text_from_image(image_path: str) -> str:
    """Run Tesseract OCR on an image file."""
    try:
        result = subprocess.run(
            [TESSERACT_CMD, image_path, "stdout", "-l", "eng", "--psm", "6"],
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()
    except FileNotFoundError:
        return (
            "[Tesseract not installed. Install with: brew install tesseract / "
            "apt install tesseract-ocr / download from https://github.com/UB-Mannheim/tesseract/wiki]"
        )


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract text from PDF using pdfplumber, fallback to OCR on each page image."""
    text_parts: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

    combined = "\n--- PAGE BREAK ---\n".join(text_parts)
    if combined.strip():
        return combined

    # Fallback: OCR each page as image
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            img = page.to_image(resolution=300)
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                img.save(tmp.name)
                ocr_text = extract_text_from_image(tmp.name)
                text_parts.append(ocr_text)
                Path(tmp.name).unlink()

    return "\n--- PAGE BREAK ---\n".join(text_parts)


def process_document(file_path: str) -> str:
    """Route to the right extractor based on file extension."""
    ext = Path(file_path).suffix.lower()
    if ext == ".txt":
        return Path(file_path).read_text(encoding="utf-8")
    elif ext in (".png", ".jpg", ".jpeg", ".tiff", ".tif"):
        return extract_text_from_image(file_path)
    elif ext == ".pdf":
        return extract_text_from_pdf(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")
