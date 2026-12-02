# RailOpt AI — UI Design System & Component Library

## 1. Visual Direction & Identity

Product Name: **RAILOPT AI**  
Design Theme: **Industrial Railway Control Room**

The interface provides an information-dense, modern aesthetic designed for railway controllers and dispatchers.

### 1.1 Color Palette
- **Base Background**: `#070b12` (Deep Obsidian Charcoal)
- **Secondary Base**: `#0b111e` (Dark Slate Navy)
- **Surfaces & Cards**: `#111a2e` / `#16223b`
- **Borders & Dividers**: `#20304f` (Steel Blue Border)
- **Primary Highlights**: Amber (`#f59e0b`) & Orange (`#ea580c`)
- **Operational Status Indicators**:
  - Emerald (`#10b981`): Operational / Clear / Validated
  - Amber (`#f59e0b`): Planned Possession / Action Required / Standby
  - Rose (`#ef4444`): Critical Defect / Blocked Section / Delay Penalty
  - Sky Blue (`#0284c7`): Passenger Information / Informational Status

### 1.2 Typography
- **Primary UI Text**: `Inter`, system-ui, sans-serif
- **Telemetry & Codes**: `JetBrains Mono`, `Fira Code`, monospace for all timestamps, train numbers, block codes, and latencies.

---

## 2. Shared Application Shell

- **Collapsible Sidebar**:
  - Brand header with animated railway insignia and system name.
  - 9 primary workspace routes with icon indicators and left-aligned amber active bar.
  - Desktop collapse/expand toggle button.
  - Mobile responsive drawer with overlay backdrop.
  - Persistent safety boundary notice at base of navigation.
- **Top Navigation Bar**:
  - Contextual breadcrumb navigation (`Home > Workspace`).
  - Search filter input with quick clear action.
  - Real-time backend API status badge (polls health & database readiness).
  - Environment identifier (`LOCAL PROTOTYPE`).
  - Controller profile avatar and sector indicator.

---

## 3. Component Catalog

| Component | File Path | Purpose |
| :--- | :--- | :--- |
| `Badge` | `src/components/common/Badge.jsx` | Monospace status pills (`emerald`, `amber`, `rose`, `sky`, `slate`). |
| `Button` | `src/components/common/Button.jsx` | Action triggers (`primary`, `secondary`, `outline`, `ghost`, `danger`). |
| `Card` | `src/components/common/Card.jsx` | Surface container with header, icon, action slot, and styled borders. |
| `PageHeader` | `src/components/common/PageHeader.jsx` | Standardized page title, description, and status badges. |
| `StatusDot` | `src/components/common/StatusDot.jsx` | Pulsing or static colored telemetry indicator. |
| `FutureNotice`| `src/components/common/FutureNotice.jsx`| Clearly indicates planned future-phase capabilities. |
| `Sidebar` | `src/components/navigation/Sidebar.jsx` | Application navigation and branding. |
| `TopNavbar` | `src/components/navigation/TopNavbar.jsx` | Global search, environment state, and backend connectivity indicator. |

---

## 4. Workspaces & Implemented Routes

1. **`/dashboard` — Overview Dashboard**: Metric summary cards, Northern Corridor UP/DOWN/LOOP track schematic preview, solver status, and recent activity log.
2. **`/controller` — Section Controller Workspace**: Block recommendation cards, feasibility rating, train traffic impact analysis, and prototype approval action area.
3. **`/operations` — Operations & Track Console**: Track occupancy matrix, speed caps, caution speed orders, and loop line stabling capacity.
4. **`/passengers` — Passenger Information Dashboard**: Train search filter, train status cards, departure estimates, platform numbers, and traveler advisories.
5. **`/optimization` — AI Optimization & Solver**: Candidate time-slot comparison matrix, MIP penalty analysis, and delay distribution charts.
6. **`/maintenance` — Maintenance & Defect Management**: Ultrasonic defect inventory, required window estimation, crew assignments, and tamping machinery dispatch.
7. **`/network` — Railway Network Topology**: Interactive vector schematic canvas (NDLS-GZB-ALJN-TDL-CNB), station platform inspection, and layer toggles.
8. **`/analytics` — Predictive Analytics & Disruption Heatmaps**: Weekly traffic opportunity heatmap, Recharts delay curve comparisons, and track utilization bars.
9. **`/settings` — System Settings & Diagnostics**: Appearance theme controls, live backend metadata inspection, and RDSO compliance policy notice.
