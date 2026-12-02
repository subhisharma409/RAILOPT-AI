# RailOpt AI — Phase 6 Operational Anomaly Detection

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Detection Pipeline (`ANOMALY_DETECTION`)
- **Model:** `Pipeline(StandardScaler(), IsolationForest(n_estimators=150, contamination=0.04, random_state=42))` trained strictly on chronological training partition (`745` rows).
- **Features:** `delay_minutes`, `prior_hour_density`, `scheduled_duration_min`, `active_maintenance_overlap`.
- **Univariate Baseline:** `ZScoreThresholdBaseline(|z| > 2.5)` computed strictly from `train_df` delay mean and standard deviation.

## 2. Held-Out Benchmark Comparison (`ML-ANOMAL-E08D9B97`)
- **IsolationForest Test Performance (`160` rows, ~3% injected anomalies):**
  - Precision: `0.5455`, Recall: `0.8571`, F1: `0.6667`, Flagged Rate: `6.88%`, Mean Decision Score: `0.1601`.
- **ZScoreThresholdBaseline Test Performance:**
  - Precision: `1.0000`, Recall: `1.0000`, F1: `1.0000`, Flagged Rate: `4.37%`.
- **Interpretation:** Because injected anomalies in the synthetic generator are extreme delay spikes (`+35..65 min`), a 1D delay Z-score achieves higher univariate precision/recall (`beats_baseline=false` logged candidly). `IsolationForest` simultaneously surfaces multi-feature outliers and computes per-feature z-score deviation drivers (`POST /api/v1/ml/anomalies/detect`: 4 diagnostic probes -> 3 outliers flagged).
