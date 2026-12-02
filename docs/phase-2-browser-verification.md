# RailOpt AI — Phase 2 Browser Verification & UI Inspection Report

**Project:** RailOpt AI  
**Phase:** Phase 2 of 8: Interactive Frontend & Railway Scheduling Workflows  
**Execution Date:** 2026-11-30  
**Verification Tooling:** Google Chrome Headless DevTools (Desktop: 1280x800, Mobile: 390x844)  

---

## 1. Executive Summary

All 9 primary application routes and mobile viewport views were inspected and verified under live runtime execution (`http://127.0.0.1:5173`). 

The visual design system and dark industrial aesthetic (`#070b12` canvas, `#111a2e` cards, `#20304f` borders, and rail-amber accents) were completely preserved in accordance with Phase 2 requirements. No layout shifts, overlapping text, or console runtime errors were observed.

---

## 2. Screenshot Inventory

| Viewport | Route | Description | Screenshot File Link |
| :--- | :--- | :--- | :--- |
| **Desktop (1280x800)** | `/controller` | Section Controller Block Scheduling & Conflict Preview | [controller-desktop.png](file:///c:/Users/compu/OneDrive/Desktop/RAILOPT%20AI/docs/screenshots/controller-desktop.png) |
| **Desktop (1280x800)** | `/dashboard` | Operations Overview with Synchronized Active Scenario | [dashboard-desktop.png](file:///c:/Users/compu/OneDrive/Desktop/RAILOPT%20AI/docs/screenshots/dashboard-desktop.png) |
| **Desktop (1280x800)** | `/operations` | Live Track Occupancy & Loop Line Matrix | [operations-desktop.png](file:///c:/Users/compu/OneDrive/Desktop/RAILOPT%20AI/docs/screenshots/operations-desktop.png) |
| **Desktop (1280x800)** | `/passengers` | Schedule Search & Maintenance Regulation Advisory | [passengers-desktop.png](file:///c:/Users/compu/OneDrive/Desktop/RAILOPT%20AI/docs/screenshots/passengers-desktop.png) |
| **Desktop (1280x800)** | `/optimization` | Candidate Window Decision Matrix (Candidates A, B, C) | [optimization-desktop.png](file:///c:/Users/compu/OneDrive/Desktop/RAILOPT%20AI/docs/screenshots/optimization-desktop.png) |
| **Desktop (1280x800)** | `/analytics` | Predictive Analytics & Traffic Disruption Heatmap | [analytics-desktop.png](file:///c:/Users/compu/OneDrive/Desktop/RAILOPT%20AI/docs/screenshots/analytics-desktop.png) |
| **Desktop (1280x800)** | `/network` | Railway Topology & Schematic Representation | [network-desktop.png](file:///c:/Users/compu/OneDrive/Desktop/RAILOPT%20AI/docs/screenshots/network-desktop.png) |
| **Desktop (1280x800)** | `/maintenance` | Track Defect Inventory & Engineering Workflows | [maintenance-desktop.png](file:///c:/Users/compu/OneDrive/Desktop/RAILOPT%20AI/docs/screenshots/maintenance-desktop.png) |
| **Desktop (1280x800)** | `/settings` | System Settings & Dispatch Configuration | [settings-desktop.png](file:///c:/Users/compu/OneDrive/Desktop/RAILOPT%20AI/docs/screenshots/settings-desktop.png) |
| **Mobile (390x844)** | `/controller` | Mobile Responsive View with Collapsible Navigation | [mobile-view.png](file:///c:/Users/compu/OneDrive/Desktop/RAILOPT%20AI/docs/screenshots/mobile-view.png) |

---

## 3. Detailed Route Verification

### 3.1 `/controller` (Section Controller Workspace)
- **Scenario Selector**: Renders active timetable scenario (`Northern Corridor Peak Timetable`), loaded train count (24), and action buttons (`New`, `Duplicate`, `Import`, `Export`, `Reset`).
- **Draft Management List**: Displays drafts with block codes, times, duration, and color-coded status badges (`FEASIBLE`, `CONFLICT`, `REVIEW`, `DRAFT`).
- **Maintenance Draft Form**: Interactive form with live duration calculation, direction selection, track section dropdown, and priority tags.
- **Recommendation Review Panel**: Prominently features the mandatory safety notice: `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION`. Displays feasibility score, delay penalty, impacted train breakdown, and 3 comparative candidate windows (Candidates A, B, C) with "Apply Window" action.
- **Timetable Explorer Tab**: Allows interactive search, multi-criterion filtering (Category, Priority, Direction, Section), and sortable columns.

### 3.2 `/dashboard` (Operations Overview)
- Summary metrics dynamically read active scenario train counts (`Active Monitored Trains: 24`).
- Track corridor availability displays sector telemetry and live trains mapped to UP and DOWN main corridors.

### 3.3 `/operations` (Operations & Track Management)
- Live track occupancy matrix matches scheduled services and maintenance drafts.
- Corridor alerts dynamically summarize active scenario block possessions.

### 3.4 `/passengers` (Passenger Information Dashboard)
- Instant search filter by train number, train name, or station.
- Shows estimated delay (+15m or +25m) when a train's time window intersects a scheduled maintenance possession.
- Top banner displays public operational advisory for track renewal blocks.

### 3.5 `/optimization` (AI Optimization Decision Engine)
- Renders candidate window comparison matrix with feasibility scores, cumulative delay impact, and heuristic ranking.

---

## 4. Mobile Responsiveness & Usability Inspection
- Tested at iPhone 14 / standard mobile viewport (`390x844`).
- Off-canvas sidebar collapses cleanly behind a hamburger toggle.
- Grid layouts stack vertically without horizontal overflow or clipping.
- Tables support horizontal scrolling (`overflow-x-auto`) preserving readability on small screens.
