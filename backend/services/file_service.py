"""File upload and storage service."""

import shutil
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile

from backend.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_SIZE_MB, UPLOADS_DIR


class FileServiceError(Exception):
    pass


def validate_upload(file: UploadFile) -> None:
    """Check file extension and size before saving."""
    if not file.filename:
        raise FileServiceError("No filename provided")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise FileServiceError(
            f"File type '{ext}' not allowed. Accepted: {', '.join(ALLOWED_EXTENSIONS)}"
        )


async def save_upload(file: UploadFile) -> tuple[UUID, str]:
    """Save an uploaded file to disk. Returns (file_id, saved_path)."""
    validate_upload(file)

    file_id = uuid4()
    ext = Path(file.filename).suffix.lower()
    saved_name = f"{file_id}{ext}"
    saved_path = UPLOADS_DIR / saved_name

    # Read content
    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise FileServiceError(f"File exceeds maximum size of {MAX_UPLOAD_SIZE_MB}MB")

    with open(saved_path, "wb") as f:
        f.write(content)

    return file_id, str(saved_path)


def get_file_path(claim_id: UUID) -> Path | None:
    """Find the uploaded file associated with a claim ID."""
    for ext in (".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".tif"):
        candidate = UPLOADS_DIR / f"{claim_id}{ext}"
        if candidate.exists():
            return candidate
    return None


def delete_upload(file_path: str) -> None:
    """Remove an uploaded file."""
    path = Path(file_path)
    if path.exists():
        path.unlink()
