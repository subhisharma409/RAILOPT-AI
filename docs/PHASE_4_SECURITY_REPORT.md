# RailOpt AI — Phase 4 Security & RBAC Verification Report

**Document Version:** 1.0.0  
**Date:** 2026-12-02  
**Status:** PASS  

---

## 1. Authentication & Role-Based Access Control (RBAC) Matrix

Phase 4 introduces explicit, strict server-side RBAC enforcement via `require_roles(*allowed_roles)` (`backend/app/services/auth_service.py`), using HS256 JWT Bearer verification (`get_strict_current_user`).

| Endpoint Group | Unauthenticated | `AUDITOR` | `OPERATOR` | `CONTROLLER` | `ADMIN` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET /api/v1/data-sources` & `GET /api/v1/datasets/**` | `401` | `200` | `200` | `200` | `200` |
| `POST /api/v1/datasets/upload`, `POST /validate` | `401` | `403` | `201 / 200` | `201 / 200` | `201 / 200` |
| `POST /api/v1/datasets/{id}/approve`, `/reject`, `/import` | `401` | `403` | `403` | `200` | `200` |
| `POST /PUT /DELETE /api/v1/data-sources` | `401` | `403` | `403` | `403` | `201 / 200 / 204` |

Every critical action (`DATA_SOURCE_CREATED`, `DATA_SOURCE_UPDATED`, `DATA_SOURCE_DELETED`, `DATASET_UPLOADED`, `DATASET_VALIDATED`, `DATASET_APPROVED`, `DATASET_REJECTED`, `DATASET_IMPORTED`) writes a persistent `AuditLog` record in PostgreSQL.

---

## 2. Untrusted Upload & File Security Controls

Implemented in `backend/app/services/ingestion_storage_service.py`:
1. **Path Traversal Protection**: Explicitly rejects `../`, `..\\`, leading `..`, null bytes, and verifies `Path.resolve()` containment inside gitignored `backend/storage/datasets/`.
2. **UUID Disk Isolation**: Uploaded bytes are never written under user-provided filenames; files are stored under `<uuid>.<ext>` via atomic temp-file replacement (`os.replace`).
3. **Extension & MIME Enforcement**: Only `.csv` and `.json` extensions with compatible MIME types are accepted; executable/script uploads (e.g., `.py`, `.exe`, `.sh`) are rejected with HTTP `400`.
4. **Size, Encoding & Record Caps**: Maximum `5 MB` payload, strict `UTF-8` decoding, non-empty verification, and `5,000`-record parsing cap (`parsing_service.py`).
5. **No Code Execution**: CSV (`csv.reader`) and JSON (`json.loads`) parsers treat all payloads strictly as passive data.

---

## 3. Automated Security & Secret Scan Verification

- **Secret Scan (`python scripts/secret_scan.py`)**: `SUCCESS: 0 real credentials detected in tracked files.`
- **Backend RBAC & Malicious File Tests (`backend/tests/test_phase4_security_rbac.py`)**:
  - `test_unauthenticated_access_rejected`: **PASSED**
  - `test_rbac_role_permission_matrix`: **PASSED**
  - `test_malicious_filenames_invalid_types_and_oversized_uploads`: **PASSED**
