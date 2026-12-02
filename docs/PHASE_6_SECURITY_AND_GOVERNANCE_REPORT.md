# RailOpt AI — Phase 6 Security & Governance Report

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Artifact Deserialization Integrity (`artifact_security.py`)
- Trained pipelines save inside gitignored `backend/storage/models/*.joblib`.
- `validate_safe_artifact_path(...)` enforces strict `Path.resolve().relative_to(MODEL_STORAGE_ROOT)` containment, rejecting any `..` traversal or external filesystem reference (`ArtifactSecurityError`).
- `load_verified_artifact(...)` recomputes SHA-256 and validates via constant-time `hmac.compare_digest` against PostgreSQL `ml_models.artifact_sha256` **before** calling `joblib.load`. Any byte tampering immediately aborts deserialization.

## 2. RBAC Authorization Matrix
Verified in `backend/tests/test_phase6_api_and_rbac.py`:
- **Unauthenticated:** All `/api/v1/ml/*` endpoints return `401 Unauthorized`.
- **`ADMIN`:** Training, model promotion (`EVALUATED -> ACTIVE`), archival, outcome recording, inference, and optimization comparisons (`201`/`200`).
- **`CONTROLLER`:** Denied training/promotion (`403`), allowed inference, outcome recording (`200`), and optimization comparison.
- **`OPERATOR`:** Denied training/promotion (`403`) and actual-outcome mutation (`403`), allowed inference (`200`) and comparison.
- **`AUDITOR`:** Strictly read-only (`200` on GET sufficiency, models, predictions, indicators, monitoring; `403` on POST train/predict).

## 3. Audit Trail & Secret Hygiene
- Training, promotion, archival, and actual-outcome events log immutable entries via `record_audit_log(...)` in PostgreSQL `audit_logs`.
- Secret scan (`python scripts/secret_scan.py`) confirmed **0 real credentials** committed across tracked files.
