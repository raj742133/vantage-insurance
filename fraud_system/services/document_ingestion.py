"""
Document ingestion service.
Handles file upload, storage, and triggers OCR pipeline.
"""

import os
import uuid
import shutil
from datetime import datetime


UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uploads")


def ensure_upload_dir():
    os.makedirs(UPLOAD_DIR, exist_ok=True)


def save_document(file_bytes: bytes, original_filename: str, claim_id: int, doc_type: str) -> dict:
    """
    Save an uploaded document to disk and return metadata.

    Returns:
        dict with keys: file_path, original_filename, doc_type, claim_id, upload_time, file_id
    """
    ensure_upload_dir()
    file_id = str(uuid.uuid4())
    ext = os.path.splitext(original_filename)[1] or ".pdf"
    safe_name = f"{claim_id}_{doc_type}_{file_id}{ext}"
    dest_path = os.path.join(UPLOAD_DIR, safe_name)

    with open(dest_path, "wb") as f:
        f.write(file_bytes)

    return {
        "file_id": file_id,
        "file_path": dest_path,
        "original_filename": original_filename,
        "doc_type": doc_type,
        "claim_id": claim_id,
        "upload_time": datetime.utcnow().isoformat(),
        "file_size_bytes": len(file_bytes),
    }


def list_documents(claim_id: int) -> list:
    """List all uploaded documents for a given claim."""
    ensure_upload_dir()
    prefix = f"{claim_id}_"
    return [
        os.path.join(UPLOAD_DIR, f)
        for f in os.listdir(UPLOAD_DIR)
        if f.startswith(prefix)
    ]


def delete_document(file_path: str) -> bool:
    """Delete a document from disk."""
    if os.path.exists(file_path):
        os.remove(file_path)
        return True
    return False
