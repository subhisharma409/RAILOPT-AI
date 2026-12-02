# RailOpt AI — Phase 6 Synthetic Data Generation

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Generator Architecture (`backend/app/modules/ml/synthetic_data_service.py`)

Because historical operational actuals are unavailable, Phase 6 constructs three deterministic, seed-controlled generators (`seed=42` default) modeled on the 5-section NDLS–CNB corridor (`SEC-NDLS-GZB-UP`, `SEC-NDLS-GZB-DN`, `SEC-GZB-CNB-UP`, `SEC-GZB-CNB-DN`, `SEC-GZB-YARD-LOOP`) and 18 canonical train templates.

1. **`generate_train_movement_dataset(days=60, seed=42)` (`1,065` chronological rows across Sept–Oct 2026):**
   - Simulates non-linear queuing congestion (`3.8 * prior_density**1.2`), category/peak sensitivity, nocturnal/off-peak maintenance overlaps, section factors, Gaussian stochastic noise (`sigma=5.5`), and ~3% injected extreme operational disruptions (`+35..65 min`).
   - Targets: `delay_minutes` (`max(-4.0, ...)`), `disruption_risk` (`LOW <15m`, `MEDIUM 15–39.9m`, `HIGH >=40m`), and `is_injected_anomaly`.
2. **`generate_traffic_density_series(days=60, bucket_minutes=60, seed=42)` (`7,200` hourly section buckets):**
   - Double diurnal Gaussian peaks around 08:00 and 18:00, nocturnal dip, weekend attenuation (`0.85`), Poisson arrivals + rare 2% demand spikes, and strictly causal lags (`lag_1`, `lag_2`, `lag_prev_day`, `rolling_mean_4`).
3. **`generate_maintenance_impact_dataset(n_events=360, seed=42)` (`360` sequential block events):**
   - Generates candidate possession durations (`90..300 min`), scheduled train counts, high-priority ratios, concurrent block overlaps, and stochastic knock-on queuing cumulative delay (`observed_cumulative_delay_minutes`).

All rows carry explicit provenance `data_source_type = "SYNTHETIC_EXPERIMENT"` and generator metadata `SYNTHETIC_DATA_PROVENANCE`.
