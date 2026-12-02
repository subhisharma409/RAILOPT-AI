# RailOpt AI — System Architecture (Phase 1)

## 1. Executive Architecture Overview

RailOpt AI is designed as a **Modular Monolith** decision-support system. It provides railway operations personnel and section controllers with maintenance block recommendations that balance track maintenance needs against passenger and freight timetable disruptions.

```
+-------------------------------------------------------------------------------+
|                           RailOpt AI Presentation Layer                       |
|   React 18 + JavaScript + Vite + Tailwind CSS + Lucide Icons + Recharts       |
|                                                                               |
|   +--------------------+  +--------------------+  +-----------------------+   |
|   | Section Controller |  | Operations Console |  | Passenger Transit     |   |
|   | /controller        |  | /operations        |  | /passengers           |   |
|   +--------------------+  +--------------------+  +-----------------------+   |
|   +--------------------+  +--------------------+  +-----------------------+   |
|   | AI Optimization    |  | Maintenance Mgmt   |  | Network Topology      |   |
|   | /optimization      |  | /maintenance       |  | /network              |   |
|   +--------------------+  +--------------------+  +-----------------------+   |
+---------------------------------------+---------------------------------------+
                                        | REST API (/api/v1)
+---------------------------------------v---------------------------------------+
|                        FastAPI Application Core (Python 3.13)                 |
|                                                                               |
|  +--------------------+  +---------------------+  +------------------------+  |
|  | API Router v1      |  | Central Exception   |  | Structured Logging &   |  |
|  | /health, /system   |  | Middleware Handler  |  | Pydantic Settings      |  |
|  +--------------------+  +---------------------+  +------------------------+  |
|                                                                               |
|  +-------------------------------------------------------------------------+  |
|  | Modular Domain Boundaries:                                              |  |
|  | - Data Ingestion (Synthetic & Authorized Real Data Adapters)            |  |
|  | - Railway Domain (Stations, Track Sections, Corridors)                  |  |
|  | - Maintenance Domain (Defects, Possession Windows, Equipment)          |  |
|  | - Optimization Domain (MIP Solver Interfaces, Feasibility Models)       |  |
|  +-------------------------------------------------------------------------+  |
+---------------------------------------+---------------------------------------+
                                        | SQLAlchemy 2.x ORM / Alembic
+---------------------------------------v---------------------------------------+
|                    Relational Storage Layer (PostgreSQL 16)                   |
|  Tables: roles, users, stations, track_sections, data_sources, audit_logs     |
+-------------------------------------------------------------------------------+
```

---

## 2. Mandatory Safety Boundary

> [!CAUTION]
> **Statutory Safety Isolation Boundary**  
> RailOpt AI is strictly an **advisory decision-support platform**.  
> It does **NOT** and will **NEVER** issue physical interlocking lock commands, throw track switches, or directly control signal aspects.  
> Every maintenance block recommendation requires human authorization, review, and dispatch by certified railway personnel.

---

## 3. Component Breakdown

### 3.1 Presentation Layer (Frontend)
- **Framework**: React 18 with Vite build tool.
- **Routing**: React Router 6.28. Single-Page Application (SPA) routing across 9 core routes.
- **Styling**: Tailwind CSS with custom industrial dark navy design tokens (`#070b12` background, `#111a2e` surface, `#20304f` borders).
- **Telemetry Visuals**: Recharts integration for delay distribution and section utilization charts.
- **Iconography**: Lucide React icons.

### 3.2 Backend Gateway Layer
- **Framework**: FastAPI (ASGI) on Python 3.13.
- **Configuration**: Pydantic Settings reading environment variables from `.env`.
- **Validation**: Strict Pydantic models for request bodies and response schemas.
- **Exception Handling**: Centralized Starlette HTTP and request validation error normalization.

### 3.3 Relational Persistence Layer
- **Engine**: PostgreSQL 16 (production/Docker) with SQLite portability for local isolated testing.
- **ORM**: SQLAlchemy 2.x Declarative Mapping with strict typing and UTC-aware timestamps.
- **Schema Migrations**: Alembic revision tracking (`001_initial_models`).

---

## 4. Scalability & Extensibility Points

1. **Optimization Solver**: Defined under `backend/app/modules/optimization/`. Phase 2 will plug Google OR-Tools or custom MIP formulations into these clean interfaces.
2. **Data Ingestion Adapters**: Standardized under `backend/app/modules/data_ingestion/interfaces.py` with `SyntheticDataProvider` and `RealDataProvider` contracts.
3. **Event Communication**: Ready for WebSocket / SSE attachment in Phase 5 without refactoring core routes.
