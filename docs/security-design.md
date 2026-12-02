# RailOpt AI — Security Design & Governance Architecture

## 1. Security Overview

RailOpt AI enforces standard security practices for industrial control room software prototypes, ensuring clean separation between configuration and secrets, parameterized database operations, and strict authorization boundaries.

---

## 2. Configuration & Secrets Management

- **Zero-Secret Repository**: Real production credentials, API tokens, and private keys must never be committed to source control.
- **Template Configuration**: Provided via `.env.example`.
- **Environment Isolation**: The application loads settings through `Pydantic Settings` with precedence given to host environment variables.
- **Git Hygiene**: Strict `.gitignore` prevents `.env`, `*.db`, `node_modules`, `pgdata/`, and build artifacts from entering version control.

---

## 3. Cryptography & Password Storage

Implemented in `backend/app/core/security.py`:
- **Hashing Algorithm**: PBKDF2 with HMAC-SHA256, 100,000 iterations, and a unique 16-byte cryptographically secure random salt per password (`os.urandom(16)`).
- **Constant-Time Verification**: Password verification uses `hmac.compare_digest()` to prevent timing attacks.
- **Token Generation**: Secure random tokens generated via `secrets.token_hex(32)`.

---

## 4. Role-Based Access Control (RBAC) Specification

Phase 1 lays down the relational foundation in the `roles` and `users` tables. The planned authorization matrix for Phase 4 authentication rollout is defined as:

| Role Name | Scope & Permissions | Permitted Actions |
| :--- | :--- | :--- |
| `ADMIN` | System administrator | Configure corridors, manage users, audit system logs. |
| `SECTION_CONTROLLER`| Sector dispatch authority | Review block recommendations, evaluate train impact, approve/reject blocks. |
| `OPERATIONS_STAFF` | Station/yard staff | View track occupancies, report loop line statuses, monitor speeds. |
| `MAINTENANCE_SUPERVISOR`| Engineering crews | Submit defect logs, requisition possession windows, assign machinery. |
| `VIEWER` | Read-only auditor | View public passenger timetables and read-only analytics. |

---

## 5. Input Validation & Injection Prevention

- **SQL Injection Prevention**: All queries pass through SQLAlchemy 2.x ORM or parameterized text expressions (`text("SELECT 1")`). No dynamic string concatenation is allowed in query composition.
- **Payload Validation**: All API inputs are strictly parsed and sanitized by Pydantic models with explicit field types and constraints.
- **Centralized Sanitized Errors**: Exception handlers intercept unhandled server errors and return a generic error structure without exposing internal tracebacks or database passwords.

---

## 6. Cross-Origin Resource Sharing (CORS)

Configured through `CORSMiddleware` in `backend/app/main.py`:
- Allowed origins are restricted by environment configuration (`ALLOWED_ORIGINS`).
- Default development origins: `http://localhost:5173`, `http://127.0.0.1:5173`.
- In production, wildcard origins (`*`) are disallowed when credentials are enabled.
