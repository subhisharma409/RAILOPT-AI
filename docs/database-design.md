# RailOpt AI — Database Design & Schema Specification

## 1. Relational Database Overview

RailOpt AI utilizes **PostgreSQL 16** as its primary transactional database. The schema is defined using **SQLAlchemy 2.x Declarative Models** and version-controlled via **Alembic Migrations**.

All timestamps across all tables are stored as **UTC-aware** datetimes (`DateTime(timezone=True)`).

---

## 2. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    ROLES ||--o{ USERS : assigns
    USERS ||--o{ AUDIT_LOGS : records
    STATIONS ||--o{ TRACK_SECTIONS : starts
    STATIONS ||--o{ TRACK_SECTIONS : ends
    DATA_SOURCES ||..o{ AUDIT_LOGS : traces

    ROLES {
        int id PK
        varchar_50 name UK
        varchar_255 description
        timestamp_tz created_at
    }

    USERS {
        int id PK
        varchar_64 username UK
        varchar_128 email UK
        varchar_255 hashed_password
        varchar_128 full_name
        boolean is_active
        boolean is_superuser
        int role_id FK
        timestamp_tz created_at
        timestamp_tz updated_at
    }

    STATIONS {
        int id PK
        varchar_16 code UK
        varchar_128 name
        varchar_32 zone
        varchar_32 division
        float latitude
        float longitude
        int number_of_platforms
        boolean is_active
        timestamp_tz created_at
        timestamp_tz updated_at
    }

    TRACK_SECTIONS {
        int id PK
        varchar_32 section_code UK
        varchar_128 name
        int start_station_id FK
        int end_station_id FK
        float length_km
        varchar_32 line_type
        varchar_32 electrification_type
        int max_permissible_speed_kmh
        boolean is_blocked
        timestamp_tz created_at
        timestamp_tz updated_at
    }

    DATA_SOURCES {
        int id PK
        varchar_64 source_identifier UK
        varchar_32 source_type
        varchar_128 name
        text description
        varchar_32 version
        varchar_32 quality_status
        boolean is_active
        json metadata_json
        timestamp_tz last_ingested_at
        timestamp_tz created_at
        timestamp_tz updated_at
    }

    AUDIT_LOGS {
        int id PK
        int user_id FK
        varchar_64 action
        varchar_64 entity_type
        varchar_64 entity_id
        json details
        varchar_45 ip_address
        timestamp_tz created_at
    }
```

---

## 3. Data Dictionary

### 3.1 Table: `roles`
Stores Role-Based Access Control (RBAC) tiers: `ADMIN`, `SECTION_CONTROLLER`, `OPERATIONS_STAFF`, `MAINTENANCE_SUPERVISOR`, `VIEWER`.
- `id` (INTEGER, PK, Index)
- `name` (VARCHAR(50), Unique, Not Null)
- `description` (VARCHAR(255), Nullable)
- `created_at` (TIMESTAMP WITH TIME ZONE, Not Null, Default: UTC NOW)

### 3.2 Table: `users`
Authorized railway operators and dispatch supervisors.
- `id` (INTEGER, PK, Index)
- `username` (VARCHAR(64), Unique, Index, Not Null)
- `email` (VARCHAR(128), Unique, Index, Not Null)
- `hashed_password` (VARCHAR(255), Not Null): PBKDF2-HMAC-SHA256 salted hash.
- `full_name` (VARCHAR(128), Nullable)
- `is_active` (BOOLEAN, Default: TRUE)
- `is_superuser` (BOOLEAN, Default: FALSE)
- `role_id` (INTEGER, FK -> `roles.id`, Index)
- `created_at`, `updated_at` (TIMESTAMP WITH TIME ZONE)

### 3.3 Table: `stations`
Station junctions, passenger halts, and yard nodes.
- `id` (INTEGER, PK, Index)
- `code` (VARCHAR(16), Unique, Index, Not Null): E.g., `NDLS`, `CNB`, `GZB`.
- `name` (VARCHAR(128), Index, Not Null)
- `zone` (VARCHAR(32), Nullable): E.g., `NR` (Northern Railway), `NCR`.
- `division` (VARCHAR(32), Nullable): E.g., `DLI`.
- `latitude`, `longitude` (FLOAT, Nullable)
- `number_of_platforms` (INTEGER, Default: 2)
- `is_active` (BOOLEAN, Default: TRUE)

### 3.4 Table: `track_sections`
Corridor track segments between station nodes.
- `id` (INTEGER, PK, Index)
- `section_code` (VARCHAR(32), Unique, Index, Not Null): E.g., `SEC-NDLS-GZB-UP`.
- `name` (VARCHAR(128), Not Null)
- `start_station_id` (INTEGER, FK -> `stations.id`, Index)
- `end_station_id` (INTEGER, FK -> `stations.id`, Index)
- `length_km` (FLOAT, Not Null)
- `line_type` (VARCHAR(32), Default: 'MAIN'): `MAIN`, `LOOP`, `SIDING`.
- `electrification_type` (VARCHAR(32), Default: '25kV AC')
- `max_permissible_speed_kmh` (INTEGER, Default: 110)
- `is_blocked` (BOOLEAN, Index, Default: FALSE)

### 3.5 Table: `data_sources`
Tracks origin and validation status of synthetic or authorized external railway feeds.
- `id` (INTEGER, PK, Index)
- `source_identifier` (VARCHAR(64), Unique, Index, Not Null)
- `source_type` (VARCHAR(32), Index): `SYNTHETIC`, `AUTHORIZED_API`, `MANUAL_CSV`.
- `name` (VARCHAR(128), Not Null)
- `description` (TEXT, Nullable)
- `version` (VARCHAR(32), Default: '1.0')
- `quality_status` (VARCHAR(32), Default: 'VALIDATED')
- `is_active` (BOOLEAN, Default: TRUE)
- `metadata_json` (JSON, Nullable)
- `last_ingested_at` (TIMESTAMP WITH TIME ZONE, Nullable)

### 3.6 Table: `audit_logs`
Immutable compliance and review audit log.
- `id` (INTEGER, PK, Index)
- `user_id` (INTEGER, FK -> `users.id`, Index, Nullable)
- `action` (VARCHAR(64), Index, Not Null): Action verb.
- `entity_type` (VARCHAR(64), Index, Not Null)
- `entity_id` (VARCHAR(64), Nullable)
- `details` (JSON, Nullable)
- `ip_address` (VARCHAR(45), Nullable)
- `created_at` (TIMESTAMP WITH TIME ZONE, Index, Default: UTC NOW)

---

## 4. Migration History

- `001_initial_models`: Initial creation of all six foundational tables, primary keys, foreign key constraints, and performance indexes.
- Execution command: `python -m alembic upgrade head`
