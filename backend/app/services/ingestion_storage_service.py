"""Secure file validation and isolated storage service for uploaded railway datasets."""

import hashlib
import os
import re
import uuid
from pathlib import Path
from typing import Optional, Tuple

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB synchronous ingestion cap
ALLOWED_EXTENSIONS = {".csv", ".json"}
ALLOWED_MIME_TYPES = {
    "text/csv",
    "application/csv",
    "application/vnd.ms-excel",
    "application/json",
    "text/json",
    "text/plain",
    "application/octet-stream",
    "",
}

STORAGE_ROOT = Path(__file__).resolve().parents[2] / "storage" / "datasets"


class FileValidationError(ValueError):
    """Raised when an uploaded file fails security, encoding, or size checks."""


def ensure_storage_root() -> Path:
    STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
    return STORAGE_ROOT


def sanitize_filename(raw_filename: Optional[str]) -> str:
    """Strips directory components, null bytes, and unsafe characters from user-supplied filenames."""
    if not raw_filename or not isinstance(raw_filename, str):
        raise FileValidationError("Missing uploaded filename.")

    cleaned = raw_filename.replace("\x00", "").strip()
    # Reject explicit path traversal sequences before taking basename
    if ".." in cleaned or "/" in cleaned or "\\" in cleaned:
        cleaned = os.path.basename(cleaned.replace("\\", "/"))
        if not cleaned or ".." in cleaned:
            raise FileValidationError("Invalid filename containing path traversal sequence.")

    # Replace remaining non-safe chars
    safe = re.sub(r"[^A-Za-z0-9._\-]", "_", cleaned)
    if not safe or safe.startswith("."):
        raise FileValidationError("Invalid or empty filename.")
    return safe[:255]


def detect_and_validate_file(
    raw_filename: Optional[str],
    content_bytes: bytes,
    content_type: Optional[str] = None,
    max_bytes: int = MAX_UPLOAD_BYTES,
) -> Tuple[str, str, str, str]:
    """Validates extension, MIME type, size limits, non-empty payload, and UTF-8 encoding.

    Returns: (safe_original_filename, file_format, decoded_text, content_sha256)
    """
    if raw_filename and ("../" in raw_filename or "..\\" in raw_filename):
        raise FileValidationError("Path traversal sequence detected in filename.")

    safe_name = sanitize_filename(raw_filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise FileValidationError(
            f"Unsupported file extension '{ext or 'none'}'. Allowed extensions: {', '.join(sorted(ALLOWED_EXTENSIONS))}."
        )

    mime = (content_type or "").split(";")[0].strip().lower()
    if mime and mime not in ALLOWED_MIME_TYPES:
        raise FileValidationError(f"Unsupported MIME type '{mime}'.")

    if not content_bytes or len(content_bytes) == 0:
        raise FileValidationError("Uploaded file is empty (0 bytes).")

    if len(content_bytes) > max_bytes:
        raise FileValidationError(
            f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB ({len(content_bytes)} bytes received)."
        )

    try:
        decoded_text = content_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            decoded_text = content_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise FileValidationError(f"Unsupported file encoding; valid UTF-8 is required ({exc}).") from exc

    if not decoded_text.strip():
        raise FileValidationError("Uploaded file contains only whitespace.")

    file_format = "CSV" if ext == ".csv" else "JSON"
    sha256 = hashlib.sha256(content_bytes).hexdigest()
    return safe_name, file_format, decoded_text, sha256


def save_uploaded_file_safely(content_bytes: bytes, file_format: str) -> str:
    """Stores untrusted bytes using a generated UUID filename inside STORAGE_ROOT."""
    root = ensure_storage_root().resolve()
    ext = ".csv" if file_format.upper() == "CSV" else ".json"
    safe_disk_name = f"{uuid.uuid4().hex}{ext}"
    tmp_path = (root / f".tmp_{safe_disk_name}").resolve()
    final_path = (root / safe_disk_name).resolve()

    if root not in final_path.parents or root not in tmp_path.parents:
        raise FileValidationError("Resolved storage path escapes configured dataset root.")

    try:
        with open(tmp_path, "wb") as f:
            f.write(content_bytes)
        os.replace(tmp_path, final_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    return safe_disk_name


def read_stored_file_text(storage_filename: str) -> str:
    """Reads stored dataset file safely while verifying path containment."""
    root = ensure_storage_root().resolve()
    target = (root / os.path.basename(storage_filename)).resolve()
    if root not in target.parents or not target.exists():
        raise FileNotFoundError(f"Stored dataset artifact '{storage_filename}' not found.")
    return target.read_text(encoding="utf-8-sig")
