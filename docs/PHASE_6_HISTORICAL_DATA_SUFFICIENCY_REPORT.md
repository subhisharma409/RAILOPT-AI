# RailOpt AI — Phase 6 Historical Data Sufficiency Report

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Live PostgreSQL 18 Audit Results

Executed via `assess_data_sufficiency(db)` against live PostgreSQL 18 (`127.0.0.1:5433/railopt_db`) and verified by `GET /api/v1/ml/data-sufficiency`:

| Database Table / Domain Entity | Live Record Count | Sufficiency Assessment |
| --- | --- | --- |
| Scheduled Trains (`trains`) | **34** | Scheduled `HH:MM` departure/arrival only; zero actual timestamps or observed `delay_minutes`. |
| Maintenance Block Drafts (`maintenance_blocks`) | **2** | Planning drafts only; zero asset defect, failure, USFD, or sensor telemetry records. |
| Scheduling Evaluations (`scheduling_evaluations`) | **39** | Deterministic overlap previews; no post-possession observed traffic delay ground truth. |
| Ingested Datasets (`datasets`) | **1** | Phase 4 validated synthetic import; zero multi-day historical event logs. |

## 2. Task-by-Task Readiness Classification

| Prediction Task | Historical Status | Historical Count | Missing Labels / Telemetry Gap | Execution Mode |
| --- | --- | --- | --- | --- |
| `TRAIN_DELAY` | `INSUFFICIENT_DATA` | 0 | Zero historical actual arrival/departure timestamps or delay labels. | `SYNTHETIC_EXPERIMENT` |
| `TRAFFIC_DENSITY` | `INSUFFICIENT_DATA` | 0 | Static single-day schedules only; zero multi-day timestamped movement logs. | `SYNTHETIC_EXPERIMENT` |
| `MAINTENANCE_IMPACT` | `INSUFFICIENT_DATA` | 0 | Simulation heuristics only; zero real historical post-possession delay logs. | `SYNTHETIC_EXPERIMENT` |
| `DISRUPTION_RISK` | `INSUFFICIENT_DATA` | 0 | Zero historical operational delay incident labels. | `SYNTHETIC_EXPERIMENT` |
| `ANOMALY_DETECTION` | `INSUFFICIENT_DATA` | 0 | No historical multi-day telemetry stream; evaluated on synthetic operational stream + outliers. | `SYNTHETIC_EXPERIMENT` |
| `PREDICTIVE_MAINTENANCE` | `PARTIAL_DESCRIPTIVE_ONLY` | 2 blocks | Zero failure logs, USFD rail flaw defects, or wayside IoT vibration sensors. Failure prediction NOT supported. | `HEURISTIC_INDICATOR` |

## 3. Policy Conclusion

RailOpt AI strictly refuses to present synthetic-experiment models as real-world historical Indian Railways telemetry, marking every experiment artifact and prediction with `SYNTHETIC-DATA-BASED EXPERIMENT` and predictive maintenance with `HEURISTIC INDICATOR`.
