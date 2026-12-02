# RailOpt AI — Railway Maintenance Block Planning & Optimization Decision Support Platform

> **Phase 1: Foundation, System Architecture, UI Design System, and Development Environment**  
> *Production-Style Engineering Prototype*

---

## 1. Project Overview

**RailOpt AI** is an AI-powered railway maintenance block planning and optimization decision-support platform. Its mission is to assist railway operations personnel, dispatchers, and section controllers in identifying optimal track maintenance windows while minimizing disruption to passenger and freight train operations.

### Mandatory Operational Safety Boundary
> [!CAUTION]
> **Advisory Decision Support System**  
> RailOpt AI is strictly a planning and decision-support prototype. It does **not** directly control railway signals, interlocking mechanisms, train movements, or physical track infrastructure. All maintenance block recommendations require review, validation, and authorization by certified human railway controllers. The system is not connected to the live Indian Railways operational network.

---

## 2. Phase 1 Features

- **Professional Industrial UI Design System**: Dark navy, charcoal, and slate aesthetic tailored for railway control-room operations with custom typography, badges, cards, and status dots.
- **Responsive Application Shell**: Collapsible sidebar, mobile drawer, breadcrumbs, search input, and global environment/health indicators.
- **Nine Complete Workspace Views**:
  1. `/dashboard` — Operations Overview & corridor track schematic preview.
  2. `/controller` — Section Controller workspace with block recommendations and impact analysis.
  3. `/operations` — Operations console with track occupancy matrix and loop-line capacity.
  4. `/passengers` — Passenger information dashboard with search, delay estimates, and advisories.
  5. `/optimization` — AI Optimization solver interface and candidate slot evaluation matrix.
  6. `/maintenance` — Maintenance and defect management with ultrasonic inspection logs.
  7. `/network` — Railway network topology schematic with interactive station node inspection.
  8. `/analytics` — Predictive traffic density heatmaps and delay disruption charts (Recharts).
  9. `/settings` — System diagnostics, live API metadata inspection, and RDSO safety notices.
- **FastAPI Backend Gateway**: Modular architecture with structured logging, Pydantic v2 settings, and centralized error handling middleware.
- **Relational Storage & Migrations**: SQLAlchemy 2.x Declarative Models (`roles`, `users`, `stations`, `track_sections`, `data_sources`, `audit_logs`) and Alembic migration tracking.
- **Data Ingestion Boundaries**: Clean interfaces for `SyntheticDataProvider`, `RealDataProvider`, `DataValidationService`, and `RailwayDataNormalizer`.
- **Security Foundations**: PBKDF2-HMAC-SHA256 password hashing, token generation, CORS controls, and zero-secret repository hygiene.
- **Automated Test Coverage**: 35 automated tests (15 Pytest backend tests, 20 Vitest frontend tests) and verified production build.

---

## 3. Technology Stack

- **Frontend**: React 18, Vite, JavaScript, Tailwind CSS, Lucide React, Recharts, React Router 6.28.
- **Backend**: Python 3.13, FastAPI, Uvicorn, Pydantic v2, Pydantic Settings.
- **Database**: PostgreSQL 16 (production/Docker) / SQLite (isolated dev/test fallback).
- **ORM & Migrations**: SQLAlchemy 2.0, Alembic 1.20.
- **Testing**: Pytest, Vitest, React Testing Library, JSDOM.
- **Containerization**: Multi-stage Dockerfiles and Docker Compose.

---

## 4. Repository Structure

```
RAILOPT AI/
├── backend/
│   ├── app/
│   │   ├── api/v1/              # API endpoints and router
│   │   ├── core/                # Configuration, logging, security
│   │   ├── database/            # SQLAlchemy session & base
│   │   ├── middleware/          # Centralized error handler
│   │   ├── models/              # SQLAlchemy 2.x ORM models
│   │   ├── modules/             # Domain modules & ingestion boundaries
│   │   └── schemas/             # Pydantic validation schemas
│   ├── tests/                   # Pytest automated test suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # Reusable design tokens, buttons, cards, nav
│   │   ├── layouts/             # AppShell (Sidebar + TopNavbar)
│   │   ├── pages/               # 9 Dashboard workspace pages
│   │   ├── routes/              # React Router configuration
│   │   ├── services/            # Backend API communication client
│   │   ├── styles/              # Tailwind CSS and custom tokens
│   │   └── test/                # Vitest & RTL test suites
│   ├── Dockerfile
│   └── package.json
├── alembic/                     # Database migration scripts
├── docs/                        # Complete technical architecture specifications
├── docker-compose.yml           # Multi-container service topology
├── pytest.ini                   # Pytest test runner configuration
├── .env.example                 # Environment variable templates
└── README.md
```

---

## 5. Prerequisites

- **Python**: 3.11+ (Python 3.13 recommended)
- **Node.js**: v20+ (v24 recommended)
- **Docker & Docker Compose** (optional for local container execution)
- **PostgreSQL 16** (or use built-in SQLite development default)

---

## 6. Installation & Environment Setup

### 6.1 Clone & Configure Environment
```bash
git clone <repository-url>
cd "RAILOPT AI"

# Copy environment template
cp .env.example backend/.env
cp frontend/.env.example frontend/.env
```

### 6.2 Install Backend Dependencies
```bash
python -m pip install -r backend/requirements.txt
```

### 6.3 Install Frontend Dependencies
```bash
npm --prefix frontend install
```

### 6.4 Run Database Migrations
```bash
python -m alembic upgrade head
```

---

## 7. Running the Application Locally

### 7.1 Start Backend Server
```bash
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
- API Base: `http://localhost:8000/api/v1`
- Interactive API Docs (Swagger UI): `http://localhost:8000/docs`
- Alternative Docs (ReDoc): `http://localhost:8000/redoc`

### 7.2 Start Frontend Development Server
In a separate terminal window:
```bash
npm --prefix frontend run dev
```
- Application UI: `http://localhost:5173`

---

## 8. Running with Docker Compose

When Docker is installed and running on your system:
```bash
# Build and start PostgreSQL, FastAPI backend, and React frontend
docker-compose up --build

# Run in background daemon mode
docker-compose up -d

# Stop all services and retain volume data
docker-compose down
```

---

## 9. Automated Testing Commands

### Run Backend Tests (Pytest)
```bash
python -m pytest backend/tests -v
```
*Expected: 15 passed in ~1.1s.*

### Run Frontend Tests (Vitest)
```bash
npm --prefix frontend test
```
*Expected: 20 passed across 3 test suites.*

### Run Frontend Production Build
```bash
npm --prefix frontend run build
```
*Expected: Vite production bundle generated in `frontend/dist/` with exit code 0.*

---

## 10. Technical Documentation Index

Detailed architectural documentation is available in the `docs/` directory:
- [System Architecture](docs/architecture.md)
- [Database Schema & ERD](docs/database-design.md)
- [REST API Contracts](docs/api-contracts.md)
- [UI Design System & Component Library](docs/ui-design-system.md)
- [Data Ingestion Architecture](docs/data-architecture.md)
- [Security & Governance Design](docs/security-design.md)
- [Phase 1 Implementation Plan](docs/phase-1-implementation-plan.md)
- [Phase 1 Final Verification Report](docs/phase-1-verification-report.md)

---

## 11. Known Limitations & Future Phases

### Phase 1 Limitations
- **Solver Engine**: AI solver algorithms (MIP/Heuristic) are defined as interface boundaries in Phase 1; live mathematical solving is scheduled for Phase 2.
- **Physical Integration**: As an advisory system, all dispatch actions and approvals are strictly non-operational prototypes.
- **Host Docker Daemon**: The development host machine currently does not have the Docker daemon installed; Dockerfiles and compose files are authored and validated for deployment on Docker-enabled hosts.

### Future Phase Roadmap
- **Phase 2**: Synthetic railway scenario generation & timetable constraint engine.
- **Phase 3**: Mixed-Integer Programming (MIP) mathematical block solver.
- **Phase 4**: Section Controller authorization workflows & digital sign-off.
- **Phase 5**: Real-time event communication (WebSockets / SSE).
- **Phase 6**: Advanced passenger information system & regulation alerts.
- **Phase 7**: End-to-end integration & corridor stress testing.
- **Phase 8**: Cloud production deployment & monitoring.
