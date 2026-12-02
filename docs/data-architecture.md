# RailOpt AI — Data Ingestion & Integration Architecture

## 1. Data Ingestion Architecture & Boundaries

RailOpt AI is designed to support both **synthetic railway scenario data** (for simulation and development) and **authorized real railway datasets** (such as official timetable feeds and track inspection logs).

```
                      +-----------------------------+
                      |   Data Ingestion Sources    |
                      +--------------+--------------+
                                     |
           +-------------------------+-------------------------+
           |                                                   |
           v                                                   v
+-------------------------+                         +-------------------------+
|  SyntheticDataProvider  |                         |    RealDataProvider     |
| (Simulated Timetables,  |                         |  (Authorized External   |
|  Corridors, Defects)    |                         |   Feeds, CSV, APIs)     |
+------------+------------+                         +------------+------------+
             |                                                   |
             +-------------------------+-------------------------+
                                       |
                                       v
                     +-----------------------------------+
                     |       DataValidationService       |
                     |  - Schema conformance             |
                     |  - Operational constraint checks  |
                     |  - Provenance metadata logging    |
                     +-----------------+-----------------+
                                       |
                                       v
                     +-----------------------------------+
                     |      RailwayDataNormalizer        |
                     |  - Map stations & track sections  |
                     |  - Convert timestamps to UTC      |
                     |  - Emit NormalizedRailwayPayload  |
                     +-----------------+-----------------+
                                       |
                                       v
                     +-----------------------------------+
                     |   Relational Database Storage     |
                     |   (PostgreSQL: stations, tracks)  |
                     +-----------------------------------+
```

---

## 2. Core Abstract Interfaces

Implemented under `backend/app/modules/data_ingestion/interfaces.py`:

### 2.1 `BaseDataProvider`
```python
class BaseDataProvider(ABC):
    @abstractmethod
    def fetch_records(self, **kwargs) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def get_metadata(self) -> DatasetMetadata: ...
```

### 2.2 `SyntheticDataProvider`
Generates deterministic synthetic corridor representations, timetables, and defect logs for testing optimization algorithms without requiring active railway field connections.

### 2.3 `RealDataProvider`
Adapter interface reserved for authorized external railway integrations (e.g. Centre for Railway Information Systems or zonal timetables).

### 2.4 `DataValidationService`
Verifies data type adherence, timestamp sanity, station code existence, and track speed limits before persisting to the database.

### 2.5 `RailwayDataNormalizer`
Converts heterogeneous data formats into canonical internal representations (`NormalizedRailwayPayload`).

---

## 3. Metadata Provenance Tracking

Every dataset ingested requires tracking via `DatasetMetadata`:
- **`source_type`**: `SYNTHETIC`, `AUTHORIZED_API`, `MANUAL_CSV`, `TIMETABLE_FEED`
- **`source_identifier`**: Unique alphanumeric feed identifier.
- **`collection_timestamp`**: UTC timestamp when the data was retrieved.
- **`dataset_version`**: Semantic version of the dataset.
- **`data_quality_status`**: `RAW`, `VALIDATING`, `VALIDATED`, `FAILED`
- **`validation_status`**: Boolean flag indicating whether the dataset passed validation rules.

---

## 4. Ethical & Safety Boundary on Railway Integrations

> [!IMPORTANT]
> **Strict Integration Boundary Policy**  
> 1. RailOpt AI does not scrape unauthorized railway portals.  
> 2. RailOpt AI does not claim direct connection to the live Indian Railways operational signalling or interlocking network.  
> 3. Synthetic data is clearly labeled `SYNTHETIC FEED` or `DEMO DATA` across all user interfaces.
