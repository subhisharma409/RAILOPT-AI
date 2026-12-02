"""Artifact Security & Integrity Utilities for Phase 6 ML Models.

Enforces path containment inside backend/storage/models/, prevents directory traversal,
and verifies SHA-256 integrity prior to joblib deserialization.
"""

import hashlib
import hmac
from pathlib import Path
from typing import Any, Dict, Tuple
import joblib

MODEL_STORAGE_ROOT = Path(__file__).resolve().parents[3] / "storage" / "models"


class ArtifactSecurityError(RuntimeError):
    """Raised when a model artifact path escapes containment or fails SHA-256 verification."""


def compute_file_sha256(file_path: Path) -> str:
    """Computes SHA-256 hex digest of an artifact file."""
    digest = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_safe_artifact_path(artifact_path: str) -> Path:
    """Validates that artifact_path resolves strictly inside MODEL_STORAGE_ROOT."""
    if not artifact_path or ".." in artifact_path.replace("\\", "/").split("/"):
        raise ArtifactSecurityError("Invalid or traversing artifact path rejected.")

    root_resolved = MODEL_STORAGE_ROOT.resolve()
    candidate = Path(artifact_path)
    if not candidate.is_absolute():
        # Allow relative paths either relative to project root or MODEL_STORAGE_ROOT
        if artifact_path.replace("\\", "/").startswith("backend/storage/models/"):
            candidate = Path(__file__).resolve().parents[4] / artifact_path
        else:
            candidate = root_resolved / artifact_path

    candidate_resolved = candidate.resolve()
    try:
        candidate_resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise ArtifactSecurityError(
            f"Artifact path '{artifact_path}' escapes approved model storage root."
        ) from exc

    if not candidate_resolved.is_file():
        raise ArtifactSecurityError(f"Artifact file not found at verified location: {candidate_resolved.name}")
    return candidate_resolved


def save_secure_artifact(bundle: Dict[str, Any], filename: str) -> Tuple[str, str]:
    """Persists a trained model bundle inside MODEL_STORAGE_ROOT and returns (relative_path, sha256)."""
    safe_name = Path(filename).name
    if safe_name != filename or not safe_name.endswith(".joblib"):
        raise ArtifactSecurityError("Artifact filename must be a simple *.joblib filename without subdirectories.")

    root_resolved = MODEL_STORAGE_ROOT.resolve()
    root_resolved.mkdir(parents=True, exist_ok=True)
    dest_path = (root_resolved / safe_name).resolve()
    joblib.dump(bundle, dest_path, compress=3)
    sha256 = compute_file_sha256(dest_path)
    rel_path = f"backend/storage/models/{safe_name}"
    return rel_path, sha256


def load_verified_artifact(artifact_path: str, expected_sha256: str) -> Dict[str, Any]:
    """Verifies path containment and SHA-256 digest before deserializing an artifact."""
    if not expected_sha256 or len(expected_sha256) != 64:
        raise ArtifactSecurityError("Missing or malformed expected SHA-256 digest.")

    safe_path = validate_safe_artifact_path(artifact_path)
    actual_sha256 = compute_file_sha256(safe_path)
    if not hmac.compare_digest(actual_sha256, expected_sha256):
        raise ArtifactSecurityError(
            f"Artifact SHA-256 mismatch for '{safe_path.name}'; deserialization aborted."
        )

    bundle = joblib.load(safe_path)
    if not isinstance(bundle, dict) or "pipeline" not in bundle:
        raise ArtifactSecurityError("Corrupted model artifact payload structure.")
    return bundle
