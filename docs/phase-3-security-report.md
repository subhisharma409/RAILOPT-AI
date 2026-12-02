# RailOpt AI — Phase 3 Security, Authentication & Secrets Audit Report

**Document Version:** 1.0.0  
**Audit Date:** 2026-11-30  
**Phase Target:** Phase 3 of 8  
**Status:** PASS  

---

## 1. Secrets and Credential Scanning

Automated scan executed via `scripts/secret_scan.py`:
- Scanned: All tracked files, environment files, source files, and test files.
- Patterns checked: API keys, AWS keys, private keys, database passwords, hardcoded JWT secrets, and bearer tokens.
- **Scan Result:**
  ```text
  SUCCESS: 0 real credentials detected in tracked files.
  ```

### Git Exclusion Verification:
- Root `.env`: Present locally, explicitly excluded via `.gitignore`.
- Backend `backend/.env`: Present locally, explicitly excluded via `.gitignore`.
- Database storage `.pgdata/`: Present locally, explicitly excluded via `.gitignore`.
- Template files: `.env.example` provides safe documentation placeholders only.

---

## 2. Authentication & Cryptography Architecture

### 2.1 Password Hashing
- Algorithm: `PBKDF2-HMAC-SHA256` with 100,000 iterations and a cryptographically secure 16-byte random salt per user.
- Implementation: Standard Python library `hashlib.pbkdf2_hmac` in `backend/app/core/security.py`.
- Verified: Passwords are never stored in plaintext. `verify_password()` utilizes constant-time comparison `secrets.compare_digest()` to prevent timing attacks.

### 2.2 JWT Token Generation & Verification
- Algorithm: Standard `HS256` (HMAC with SHA-256).
- Zero-Dependency Implementation: Implemented directly with standard library `hmac`, `hashlib`, `json`, and `base64` in `backend/app/services/auth_service.py`.
- Claims:
  - `sub`: Username identifier.
  - `user_id`: Integer primary key.
  - `role`: Granted RBAC role (`CONTROLLER`, `OPERATOR`, `AUDITOR`, `ADMIN`).
  - `iat`: Issuance timestamp.
  - `exp`: Expiration timestamp (default 480 minutes / 8 hours).
- Signature Verification: Enforces constant-time comparison `hmac.compare_digest()`. Expired or tampered tokens are rejected with HTTP 401.

---

## 3. Role-Based Access Control (RBAC)

The relational schema implements distinct operational roles:
1. **CONTROLLER**: Authorized for maintenance block evaluation, candidate selection, and corridor scheduling simulations.
2. **OPERATOR**: Corridor dispatcher with read and draft inspection permissions.
3. **AUDITOR**: Read-only access for compliance and historical audit logs.
4. **ADMIN**: User account administration and corridor infrastructure provisioning.

FastAPI dependency `get_current_user` enforces bearer token verification across protected API endpoints with safe development fallbacks.

---

## 4. Safety Boundary Enforcement

As a safety-critical decision-support tool:
- **No Direct Physical Actuation**: The software contains no interfaces to railway interlockings, track circuit sensors, or signal lamps.
- **Mandatory Watermark**: Every evaluation response, candidate window schema, and UI screen carries the mandatory notice:
  `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION`.
