# RailOpt AI — Phase 5 Objective Function & Normalization

**Document Version:** 1.0.0  
**Module:** `backend/app/modules/optimization/objective_config.py` & `impact_evaluator.py`  

---

## 1. Multi-Objective Cost Formulation

The optimization engine minimizes total normalized weighted cost (`objective_direction = MINIMIZE`):

$$\text{TOTAL\_COST}(i, j) = W_1 \cdot \hat{D}_{i,j} + W_2 \cdot \hat{N}_{i,j} + W_3 \cdot \hat{M}_{i,j} + W_4 \cdot \hat{\Delta}_{i,j} + W_5 \cdot \hat{P}_{i,j} + W_6 \cdot \hat{C}_{i,j}$$

For OR-Tools CP-SAT integer arithmetic:
$$c_{i,j} = \left\lfloor \text{TOTAL\_COST}(i,j) \times 1000 + 0.5 \right\rfloor \in \mathbb{Z}_{\ge 0}$$

---

## 2. Normalization Terms, Units & Default Weights

| Term | Raw Quantity & Units | Normalization Reference | Normalized Formula $\hat{T}$ | Default Weight | Allowed Range |
| :--- | :--- | :--- | :--- | :--- | :--- |
| $\hat{D}_{i,j}$ | Cumulative train delay (minutes) | `120.0` min | $\text{delay\_min} / 120.0$ | $W_1 = 3.0$ | `0.0 .. 10.0` |
| $\hat{N}_{i,j}$ | Affected train count (trains) | `10.0` trains | $\text{affected\_trains} / 10.0$ | $W_2 = 2.0$ | `0.0 .. 10.0` |
| $\hat{M}_{i,j}$ | Existing block conflicts (blocks) | `1.0` block | $\text{conflict\_blocks} / 1.0$ | $W_3 = 4.0$ | `0.0 .. 10.0` |
| $\hat{\Delta}_{i,j}$ | Cyclic time shift $\delta(t, r_i)$ (min) | `720.0` min (12h) | $\text{deviation\_min} / 720.0$ | $W_4 = 1.0$ | `0.0 .. 10.0` |
| $\hat{P}_{i,j}$ | High-priority trains impacted | `3.0` | $\text{high\_prio\_trains} / 3.0$ | $W_5 = 1.5$ | `0.0 .. 10.0` |
| $\hat{C}_{i,j}$ | Schedule change indicator (`0` or `1`) | `1.0` | `0.0` if baseline else `1.0` | $W_6 = 0.5$ | `0.0 .. 10.0` |

---

## 3. Weight Sensitivity & Trade-Offs

- Increasing $W_1$ or $W_2$ shifts maintenance into low-traffic nocturnal slots even if far from the requested hour.
- Increasing $W_4$ or $W_6$ prioritizes staying close to the requested slot even when minor freight/commuter regulation occurs.
- Every returned candidate stores both its raw normalized terms and weighted components (`objective_breakdown_json`) so trade-offs are 100% transparent.
- **Disclaimer:** This objective cost is a deterministic scheduling trade-off index — **not** a safety probability or operational authorization.
