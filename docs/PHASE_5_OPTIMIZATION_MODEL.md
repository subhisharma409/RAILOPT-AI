# RailOpt AI — Phase 5 Mathematical Optimization Model

**Document Version:** 1.0.0  
**Date:** 2026-12-02  

---

## 1. Sets & Parameters

- $I = \{1, \dots, n\}$: Set of maintenance tasks in the optimization request ($1 \le n \le 10$ default limit).
- $W_i = \{1, \dots, m_i\}$: Bounded set of feasible candidate maintenance windows generated for task $i$ within planning horizon $[H_{\text{start}}, H_{\text{end}}]$ at granularity $\Delta \in \{15, 30, 60, 120\}$ minutes ($m_i \le 24$ default).
- $d_i \in [15, 720]$: Required maintenance duration for task $i$ (in integer minutes).
- $s_i$: Target `track_section_id` for task $i$.
- $c_{i,j} \in \mathbb{Z}_{\ge 0}$: Scaled integer objective cost (`CP_SAT_COST_SCALE = 1000`) of assigning task $i$ to candidate window $j \in W_i$.
- $P^{\text{unsched}}_i \in \mathbb{Z}_{> 0}$: Priority-weighted penalty if task $i$ remains unscheduled (only active when `allow_unscheduled=True`).

---

## 2. Time Units & Overnight Wrapping

All timetable movements and maintenance windows use **integer minutes from midnight** ($t \in [0, 1439]$).  
When a maintenance block or horizon crosses midnight (e.g., `22:30` to `01:30`), intervals are decomposed into half-open segments:
$$[t_{\text{start}}, 1440) \cup [0, t_{\text{end}})$$
Overlap between any two intervals $A$ and $B$ is evaluated over all segment pairs $([a_1, a_2), [b_1, b_2))$ via $\max(a_1, b_1) < \min(a_2, b_2)$.  
Time deviation from the requested start time $r_i$ uses cyclic 24-hour distance:
$$\delta(t, r_i) = \min\left(|t - r_i|,\; 1440 - |t - r_i|\right)$$

---

## 3. Decision Variables

- **Binary Window Assignment Variable**:
  $$x_{i,j} \in \{0, 1\} \quad \forall i \in I,\; \forall j \in F_i \subseteq W_i$$
  where $F_i$ is the subset of candidate windows for task $i$ that satisfy all single-task hard constraints, and $x_{i,j} = 1$ iff task $i$ is assigned candidate window $j$.
- **Optional Unscheduled Indicator Variable** (only when `allow_unscheduled=True`):
  $$u_i \in \{0, 1\} \quad \forall i \in I$$
  where $u_i = 1$ iff task $i$ is left unscheduled.

---

## 4. Model Constraints

1. **Task Assignment Constraint**:
   - Mandatory tasks (`allow_unscheduled=False`):
     $$\sum_{j \in F_i} x_{i,j} = 1 \quad \forall i \in I$$
   - Optional tasks (`allow_unscheduled=True`):
     $$\sum_{j \in F_i} x_{i,j} + u_i = 1 \quad \forall i \in I$$
2. **Same-Section Mutual Exclusivity Constraint**:
   For every distinct pair of tasks $i_1 < i_2$ sharing the same `track_section_id` ($s_{i_1} = s_{i_2}$) and any candidate pair $j_1 \in F_{i_1}, j_2 \in F_{i_2}$ whose intervals overlap:
   $$x_{i_1, j_1} + x_{i_2, j_2} \le 1$$

---

## 5. Objective Function

$$\min \sum_{i \in I} \sum_{j \in F_i} c_{i,j} \cdot x_{i,j} + \sum_{i \in I} P^{\text{unsched}}_i \cdot u_i$$

---

## 6. Documented Modeling Assumptions

1. Tasks on *different* `track_section_id` codes are treated as independent unless shared resource models are introduced in future phases (no fictional shared crew or traction-power dependencies are fabricated).
2. Train delay impact (`45m` High, `30m` Medium, `15m` Low priority) is an explicit **heuristic planning estimate**, consistent with Phase 3 `SchedulingService` — not a calibrated micro-simulation of railway signaling headway.
