# RailOpt AI — Phase 2 Implementation Report

**Project:** RailOpt AI  
**Phase:** Phase 2 of 8: Interactive Frontend & Railway Scheduling Workflows  
**Status:** Successfully Implemented & Verified  
**Date:** 2026-11-30  

---

## 1. Executive Summary

Phase 2 transitions the RailOpt AI frontend from a static architectural prototype into an interactive, state-driven railway decision-support interface. The core workflows implemented include:
1. Dynamic Timetable Scenario Management (CRUD, Switch, Duplicate, Reset).
2. Train Timetable CRUD, Search, Multi-Criterion Filtering, and Column Sorting.
3. CSV and JSON Timetable Import and Export with Schema Validation and Preview.
4. Section Controller Maintenance Block Scheduling with Lifecycle State Tracking (`DRAFT`, `VALIDATION_ERROR`, `FEASIBLE_CANDIDATE`, `CONFLICT_DETECTED`, `REQUIRES_REVIEW`).
5. Interval Overlap Conflict Detection supporting overnight wrapping windows (`[start, 1440)` and `[0, end)`).
6. Deterministic Candidate Window Comparison (Candidate A Requested, Candidate B Optimal Night, Candidate C Midday Post-Peak) with transparent feasibility scoring and regulation recommendations.
7. System-wide Multi-Dashboard Synchronization (`Dashboard`, `Operations`, `Passengers`, `Analytics`, `Optimization`) dynamically reflecting the active scenario and maintenance drafts.
8. Complete REST API Contracts in `docs/phase-3-api-contracts.md` preparing the backend for Phase 3.

---

## 2. Directory & Module Architecture

```
frontend/src/
├── context/
│   └── ScenarioContext.jsx              # Central state machine for scenarios, trains, drafts, & evaluations
├── services/
│   ├── trackSectionService.js           # Corridor topology & stations (NDLS-CNB)
│   ├── trainService.js                  # Filtering, sorting, searching, & train statistics
│   ├── scenarioService.js               # Scenario CRUD & localStorage persistence
│   ├── maintenanceBlockService.js       # Draft lifecycle & validation rules
│   └── schedulingPreviewService.js      # Interval overlap checks, conflict simulation, & candidate comparison
├── utils/
│   ├── timeUtils.js                     # 24h minute conversions, overnight wrap intervals, formatting
│   ├── csvParser.js                     # RFC-4180 CSV serializer & validator
│   └── jsonParser.js                    # Scenario JSON serializer & validator
├── components/
│   ├── timetable/
│   │   ├── ScenarioSelector.jsx         # Scenario dropdown, duplicate, reset, & export/import triggers
│   │   ├── TimetableTable.jsx           # Interactive table with search, filter, sort, & train actions
│   │   ├── TrainModal.jsx               # Add / Edit train dialog with validation
│   │   ├── ImportModal.jsx              # CSV/JSON file drop, validation error report, preview, & merge toggle
│   │   └── ExportModal.jsx              # CSV / JSON export dialog with instant download & clipboard copy
│   └── controller/
│       ├── MaintenanceDraftForm.jsx     # Block specification form with live duration calculation
│       ├── DraftManagementList.jsx      # Drafts drawer with lifecycle badges & quick actions
│       └── RecommendationReviewPanel.jsx # Conflict analysis, delay metrics, candidate windows, & safety disclaimer
└── pages/
    ├── Controller/index.jsx             # Section Controller workspace integrating all scheduling tools
    ├── Dashboard/index.jsx              # Operations overview synchronized with active scenario
    ├── Operations/index.jsx             # Track occupancy matrix reflecting scheduled trains and block possessions
    ├── Passengers/index.jsx             # Public schedule search with live maintenance regulation delay estimation
    ├── Analytics/index.jsx              # Hourly train density curve & corridor section utilization
    └── Optimization/index.jsx           # AI solver candidate comparison matrix
```

---

## 3. Key Algorithmic Implementations

### 3.1 Overnight Wrapping Interval Calculation
Railway timetables and maintenance blocks regularly cross midnight (e.g. 22:30 to 02:00 UTC). `timeUtils.js` decomposes intervals into one or two standard segments:
- If $start \le end$: single segment $[start, end)$
- If $start > end$: two segments $[start, 1440)$ and $[0, end)$

Overlap between interval $A$ and interval $B$ is verified across all segment pairs $(a_1, a_2)$ and $(b_1, b_2)$:
$$a_1 < b_2 \land b_1 < a_2$$

### 3.2 Feasibility Scoring & Delay Penalties
The `schedulingPreviewService` computes:
- Base feasibility score: 100
- Overlap with High-Priority Express service: $-25$ points and $+45\text{m}$ cumulative delay
- Overlap with Medium-Priority Passenger service: $-10$ points and $+30\text{m}$ delay
- Overlap with Low-Priority Freight service: $-5$ points and $+15\text{m}$ delay (Loop line regulation)
- Overlap with existing Maintenance Block on same section: $-50$ points

---

## 4. Safety Boundary Compliance

Every component displaying scheduling recommendations, conflict previews, or candidate comparisons displays the mandatory safety notice:
> **SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION**

No real railway interlocking, physical track locks, or live signaling systems are accessed. All recommendations require authorized human controller review.
