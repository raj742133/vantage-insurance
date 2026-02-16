"""
OCR Service — Text extraction from documents.
Supports PDF images and image files using Tesseract OCR.
Falls back to raw text extraction for text-based PDFs.
"""

import os
import re

try:
    import pytesseract
    from PIL import Image
    HAS_TESSERACT = True
except ImportError:
    HAS_TESSERACT = False

try:
    import fitz  # PyMuPDF
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False


def extract_text(file_path: str) -> str:
    """
    Extract text from a document file.

    Supports:
      - .txt files (direct read)
      - .pdf files (PyMuPDF text extraction, then OCR fallback)
      - Image files .png/.jpg/.jpeg/.tiff (Tesseract OCR)

    Returns:
        Extracted text string.
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".txt":
        return _extract_from_txt(file_path)
    elif ext == ".pdf":
        return _extract_from_pdf(file_path)
    elif ext in (".png", ".jpg", ".jpeg", ".tiff", ".bmp"):
        return _extract_from_image(file_path)
    else:
        # Attempt to read as plain text
        return _extract_from_txt(file_path)


def _extract_from_txt(file_path: str) -> str:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def _extract_from_pdf(file_path: str) -> str:
    """Extract text from PDF using PyMuPDF, fall back to OCR if scanned."""
    if not HAS_PYMUPDF:
        return "[ERROR] PyMuPDF not installed. Cannot extract PDF text."

    text_parts = []
    doc = fitz.open(file_path)
    for page in doc:
        text = page.get_text()
        if text.strip():
            text_parts.append(text)
        elif HAS_TESSERACT:
            # Page has no text — likely scanned, use OCR
            pix = page.get_pixmap(dpi=300)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            ocr_text = pytesseract.image_to_string(img)
            text_parts.append(ocr_text)
    doc.close()

    return "\n".join(text_parts)


def _extract_from_image(file_path: str) -> str:
    """Extract text from image using Tesseract OCR."""
    if not HAS_TESSERACT:
        return "[ERROR] Tesseract/Pillow not installed. Cannot perform OCR."

    img = Image.open(file_path)
    return pytesseract.image_to_string(img)


def extract_text_from_bytes(file_bytes: bytes, content_type: str = "application/pdf") -> str:
    """
    Extract text from in-memory file bytes. No temporary files written to disk.

    Args:
        file_bytes: Raw file bytes (e.g. from DB BLOB).
        content_type: MIME type of the file.

    Returns:
        Extracted text string.
    """
    import io

    if not file_bytes:
        return ""

    ct = (content_type or "").lower()

    if ct == "application/pdf" or ct == "":
        return _extract_from_pdf_bytes(file_bytes)
    elif ct in ("image/png", "image/jpeg", "image/jpg", "image/tiff", "image/bmp"):
        return _extract_from_image_bytes(file_bytes)
    elif ct.startswith("text/"):
        return file_bytes.decode("utf-8", errors="ignore")
    else:
        # Best-effort: try PDF, then text
        try:
            return _extract_from_pdf_bytes(file_bytes)
        except Exception:
            return file_bytes.decode("utf-8", errors="ignore")


def _extract_from_pdf_bytes(file_bytes: bytes) -> str:
    """Extract text from in-memory PDF bytes using PyMuPDF + OCR fallback."""
    if not HAS_PYMUPDF:
        return "[ERROR] PyMuPDF not installed. Cannot extract PDF text."

    text_parts = []
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    for page in doc:
        text = page.get_text()
        if text.strip():
            text_parts.append(text)
        elif HAS_TESSERACT:
            pix = page.get_pixmap(dpi=300)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            ocr_text = pytesseract.image_to_string(img)
            text_parts.append(ocr_text)
    doc.close()
    return "\n".join(text_parts)


def _extract_from_image_bytes(file_bytes: bytes) -> str:
    """Extract text from in-memory image bytes using Tesseract OCR."""
    if not HAS_TESSERACT:
        return "[ERROR] Tesseract/Pillow not installed. Cannot perform OCR."

    import io
    img = Image.open(io.BytesIO(file_bytes))
    return pytesseract.image_to_string(img)


def clean_text(raw_text: str) -> str:
    """Normalize and clean extracted text."""
    text = re.sub(r"\s+", " ", raw_text)
    text = text.strip()
    return text


def extract_and_clean(file_path: str) -> str:
    """Full pipeline: extract then clean."""
    raw = extract_text(file_path)
    return clean_text(raw)
