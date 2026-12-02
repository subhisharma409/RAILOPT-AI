# RailOpt AI — Phase 5 Constraints Specification

**Document Version:** 1.0.0  
**Date:** 2026-12-02  

---

## 1. Hard Constraints (Never Violated in Feasible Solutions)

| Constraint ID | Category | Rule Description | Diagnostic Behavior on Violation |
| :--- | :--- | :--- | :--- |
| `HC-DUR` | Maintenance Duration | Duration $d_i$ must satisfy $1 \le d_i \le 1440$ minutes | Request rejected (`INVALID_INPUT`) or candidate marked infeasible |
| `HC-HORIZON` | Planning Horizon | Window $[t_{\text{start}}, t_{\text{start}}+d_i)$ must fall completely within $[H_{\text{start}}, H_{\text{end}}]$ (supporting midnight crossing) | Candidate rejected with exact horizon boundary explanation |
| `HC-SEC` | Track Topology | `track_section_id` must exist in registered `TrackSectionService` catalog | Candidate rejected (`HC-SEC`) |
| `HC-SEC-LOCK` | Section Availability | Track section must not have `is_blocked == True` in network topology | Candidate rejected (`HC-SEC-LOCK`) |
| `HC-EX-BLK` | Existing Maintenance | Window must not overlap any existing `MaintenanceBlock` on the same `track_section_id` (excluding task's own code) | Candidate rejected naming conflicting `block_code`(s) |
| `HC-TRAIN-HARD` | Train Restriction | Optional (`avoid_high_priority_trains=True`): rejects any candidate overlapping a `High` priority train | Candidate rejected naming affected High Priority train count |
| `HC-TRAIN-CAP` | Train Restriction | Optional (`max_allowed_affected_trains`): rejects candidates exceeding configured train count cap | Candidate rejected |
| `HC-ASSIGN` | Assignment | Mandatory tasks must select exactly one feasible window ($\sum x_{i,j} = 1$) | Returns `INFEASIBLE` with domain diagnostics |
| `HC-MULTI-TASK` | Multi-Task Exclusivity | Distinct tasks on the same `track_section_id` cannot receive overlapping time windows ($x_{i_1,j_1} + x_{i_2,j_2} \le 1$) | Jointly infeasible pairs disallowed inside CP-SAT |
| `HC-DATA` | Data Integrity | Rejects requests referencing `VALIDATION_FAILED`, `REJECTED`, or `FAILED` Phase 4 datasets | API returns HTTP `400 Bad Request` |

---

## 2. Soft Constraints & Penalties

Unless configured as hard restrictions (`HC-TRAIN-HARD` / `HC-TRAIN-CAP`), train timetable intersections are modeled as soft penalties so controllers can trade off slight loop-line freight regulation against large maintenance schedule shifts:

- **SC-DELAY**: Weighted cumulative heuristic delay across overlapping trains (`High=45m`, `Medium=30m`, `Low=15m`).
- **SC-AFFECTED**: Weighted count of impacted train movements.
- **SC-DEVIATION**: Weighted cyclic distance $\delta(t, r_i)$ from the controller's requested start time.
- **SC-PRIORITY**: Weighted count of High-Priority trains impacted (or penalty for leaving a High-Priority task unscheduled when `allow_unscheduled=True`).
- **SC-CHANGE**: Binary penalty for moving away from the baseline requested window.
