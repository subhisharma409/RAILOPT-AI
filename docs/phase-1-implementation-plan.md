# RailOpt AI — Phase 1 Master Implementation Plan

## 1. Project Context & Objectives

RailOpt AI is an AI-powered railway maintenance block planning and optimization decision-support platform designed to assist railway operations personnel and section controllers in scheduling maintenance blocks while minimizing train timetable disruptions.

**Phase 1 Goal**: Build a reliable, verified, and maintainable prototype foundation encompassing the full repository structure, frontend React application, custom design system, backend FastAPI server, PostgreSQL database foundation, Alembic migrations, Docker environment configuration, security foundations, and automated tests.

---

## 2. Architectural Blueprint

- **Architecture Style**: Modular Monolith.
- **Frontend Stack**: React 18, Vite, Tailwind CSS, Lucide React, Recharts, React Router 6.
- **Backend Stack**: Python 3.13, FastAPI, Pydantic Settings, SQLAlchemy 2.x, Alembic, Pytest.
- **Database Engine**: PostgreSQL 16 (with SQLite test/local dev fallback).
- **Infrastructure**: Multi-stage Dockerfiles and Docker Compose.
- **API Prefix**: `/api/v1`.

---

## 3. Implementation Phases & Milestones

1. **Step 1: Environment & Repository Structure**:
   - Inspect local development environment (Python 3.13, Node 24, npm 11).
   - Configure directory hierarchies for `frontend/`, `backend/`, and `docs/`.
   - Setup `.gitignore` and `.env.example`.

2. **Step 2: Backend Architecture & Core APIs**:
   - Implement `backend/app/core/config.py` using Pydantic Settings.
   - Implement structured logging and centralized exception handling middleware.
   - Implement `/api/v1/health`, `/api/v1/health/ready`, and `/api/v1/system/info`.

3. **Step 3: Database & Migrations Foundation**:
   - Implement SQLAlchemy 2.x Declarative Base and Session factory.
   - Create foundational models: `Role`, `User`, `Station`, `TrackSection`, `DataSource`, `AuditLog`.
   - Configure Alembic and author migration `001_initial_models`.
   - Execute migration and verify tables.

4. **Step 4: Frontend Application Foundation**:
   - Configure Vite, Tailwind CSS, PostCSS, and dependencies (`recharts`, `lucide-react`, `react-router-dom`).
   - Implement custom design tokens for dark navy industrial railway control room aesthetic.

5. **Step 5: Design System & Dashboards**:
   - Build reusable components: `Badge`, `Button`, `Card`, `PageHeader`, `StatusDot`, `FutureNotice`.
   - Implement application shell: `Sidebar` (collapsible/responsive), `TopNavbar`, `Breadcrumb`.
   - Implement all 9 dashboard layouts:
     1. `/dashboard` — Overview
     2. `/controller` — Section Controller
     3. `/operations` — Operations Console
     4. `/passengers` — Passenger Information
     5. `/optimization` — AI Optimization Solver
     6. `/maintenance` — Maintenance & Defects
     7. `/network` — Railway Network Topology
     8. `/analytics` — Predictive Heatmaps & Charts
     9. `/settings` — System Settings

6. **Step 6: Docker Infrastructure & Security**:
   - Author multi-stage `backend/Dockerfile` and `frontend/Dockerfile`.
   - Create `docker-compose.yml` with healthchecks and PostgreSQL persistence.
   - Implement security utilities: PBKDF2 hashing and secure token generation.

7. **Step 7: Automated Testing & Verification**:
   - Implement Pytest test suite (15 unit and integration tests).
   - Implement Vitest test suite (20 frontend component and route tests).
   - Execute production build (`npm run build`).

8. **Step 8: Technical Documentation & Reporting**:
   - Compile comprehensive architecture, database, API, and verification documentation.
