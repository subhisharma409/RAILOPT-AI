# RailOpt AI — Phase 4 REST API Contracts

**Document Version:** 1.0.0  
**Base Prefix:** `/api/v1`  
**Authentication:** Bearer HS256 JWT (`Authorization: Bearer <token>`) required on all Phase 4 endpoints.  

---

## 1. Data Sources Endpoints (`/api/v1/data-sources`)

| Method | Path | Allowed Roles | Description | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/data-sources` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Lists registered data sources with optional `source_type`, `category`, `active_only` filters | `200 OK` (`List[DataSourceResponse]`) |
| `POST` | `/api/v1/data-sources` | ADMIN | Registers a new synthetic, CSV, JSON, or external data source | `201 Created` / `409 Conflict` |
| `GET` | `/api/v1/data-sources/{source_id}` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Retrieves source details by numeric ID or `source_identifier` | `200 OK` / `404 Not Found` |
| `PUT` | `/api/v1/data-sources/{source_id}` | ADMIN | Updates source metadata | `200 OK` / `404 Not Found` |
| `DELETE` | `/api/v1/data-sources/{source_id}` | ADMIN | Deletes source if no `IMPORTED` datasets depend on it | `204 No Content` / `409 Conflict` |

---

## 2. Dataset Ingestion & Quality Endpoints (`/api/v1/datasets`)

| Method | Path | Allowed Roles | Description | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/datasets` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Lists ingested datasets (`status`, `dataset_category`, `data_source_id`, `limit`, `offset`) | `200 OK` (`List[DatasetSummaryResponse]`) |
| `POST` | `/api/v1/datasets/upload` | ADMIN, CONTROLLER, OPERATOR | Multipart upload (`file`, `name`, `description`, `dataset_category`, `version`, `data_source_identifier`, `target_scenario_id`) | `201 Created` / `400 Bad Request` / `409 Conflict` |
| `GET` | `/api/v1/datasets/{dataset_id}` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Retrieves dataset metadata and quality summary | `200 OK` / `404 Not Found` |
| `GET` | `/api/v1/datasets/{dataset_id}/status` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Retrieves current lifecycle & validation status | `200 OK` |
| `GET` | `/api/v1/datasets/{dataset_id}/preview` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Returns detected columns, canonical field mappings, raw + normalized preview rows, and `can_approve` flag | `200 OK` (`DatasetPreviewResponse`) |
| `POST` | `/api/v1/datasets/{dataset_id}/validate` | ADMIN, CONTROLLER, OPERATOR | Re-runs normalization, domain validation, and quality scoring | `200 OK` / `409 Conflict` |
| `GET` | `/api/v1/datasets/{dataset_id}/validation` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Returns granular validation issues (`ERROR`/`WARNING`/`INFO`) + quality metrics | `200 OK` (`DatasetValidationReportResponse`) |
| `GET` | `/api/v1/datasets/{dataset_id}/quality` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Returns 5-dimension heuristic quality metrics | `200 OK` (`DataQualityMetricsResponse`) |
| `GET` | `/api/v1/datasets/{dataset_id}/history` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Returns provenance & job audit history (`UPLOAD`, `VALIDATE`, `APPROVE`, `REJECT`, `IMPORT`, `ROLLBACK`) | `200 OK` (`List[DatasetHistoryEntryResponse]`) |
| `POST` | `/api/v1/datasets/{dataset_id}/approve` | CONTROLLER, ADMIN | Approves dataset (blocked with `422 Unprocessable Entity` if errors exist) | `200 OK` / `422 Unprocessable Entity` |
| `POST` | `/api/v1/datasets/{dataset_id}/reject` | CONTROLLER, ADMIN | Rejects dataset with mandatory audit reason | `200 OK` / `409 Conflict` |
| `POST` | `/api/v1/datasets/{dataset_id}/import` | CONTROLLER, ADMIN | Atomically imports approved dataset into existing railway entities (`CREATE_NEW_SCENARIO`, `IMPORT_INTO_SCENARIO`, `MERGE_COMPATIBLE`, `REJECT_CONFLICTS`) | `200 OK` / `409 Conflict` |

---

## 3. Standard Safety Notice

All dataset detail, validation, and import responses include:
```json
"disclaimer": "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"
```
