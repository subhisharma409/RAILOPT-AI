# RailOpt AI — REST API Contracts & Specifications

## 1. Specification Overview

- **Base URL**: `http://localhost:8000`
- **Prefix**: `/api/v1`
- **Protocol**: HTTP/1.1 (JSON UTF-8)
- **Interactive Documentation**: `http://localhost:8000/docs` (Swagger UI) / `/redoc`

---

## 2. API Endpoints

### 2.1 GET `/api/v1/health`
Basic liveness probe checking that the FastAPI process is active and accepting requests.

**Response `200 OK`**:
```json
{
  "status": "healthy",
  "timestamp": "2026-11-30T12:00:00.000000+00:00",
  "version": "0.1.0"
}
```

---

### 2.2 GET `/api/v1/health/ready`
Readiness probe verifying downstream database connectivity and round-trip query latency.

**Response `200 OK` (Database Operational)**:
```json
{
  "status": "ready",
  "ready": true,
  "timestamp": "2026-11-30T12:00:00.000000+00:00",
  "database": {
    "connected": true,
    "latency_ms": 1.45,
    "dialect": "postgresql",
    "error": null
  }
}
```

**Response `503 Service Unavailable` (Database Offline)**:
```json
{
  "status": "unready",
  "ready": false,
  "timestamp": "2026-11-30T12:00:00.000000+00:00",
  "database": {
    "connected": false,
    "latency_ms": 10.2,
    "dialect": "postgresql",
    "error": "could not connect to server: Connection refused"
  }
}
```

---

### 2.3 GET `/api/v1/system/info`
Returns safe application metadata, deployment profile, and mandatory safety notices.

**Response `200 OK`**:
```json
{
  "project_name": "RailOpt AI",
  "version": "0.1.0",
  "environment": "development",
  "api_prefix": "/api/v1",
  "docs_url": "/docs",
  "safety_disclaimer": "RailOpt AI is a planning and decision-support prototype. It does not directly control railway signals, interlocking, or physical infrastructure. All maintenance block recommendations require authorized human review and approval.",
  "supported_data_sources": [
    "SYNTHETIC",
    "AUTHORIZED_API",
    "MANUAL_CSV"
  ]
}
```

---

### 2.4 GET `/`
Root service greeting and entrypoint descriptor.

**Response `200 OK`**:
```json
{
  "name": "RailOpt AI",
  "version": "0.1.0",
  "status": "operational",
  "api_v1": "/api/v1",
  "docs": "/docs",
  "notice": "RailOpt AI is a planning and decision-support prototype. It does not directly control railway signals, interlocking, or physical infrastructure. All maintenance block recommendations require authorized human review and approval."
}
```

---

## 3. Standardized Error Response Format

All error responses from the application follow a normalized JSON structure:

```json
{
  "error": {
    "code": "HTTP_404",
    "message": "Not Found",
    "path": "/api/v1/unknown"
  }
}
```

For validation failures (`422 Unprocessable Entity`):
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Input validation failed",
    "path": "/api/v1/resource",
    "details": [
      {
        "loc": ["body", "station_code"],
        "msg": "field required",
        "type": "value_error.missing"
      }
    ]
  }
}
```
