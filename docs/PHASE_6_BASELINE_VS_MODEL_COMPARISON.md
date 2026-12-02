# RailOpt AI — Phase 6 Baseline vs Candidate Model Comparison

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

All models were trained via `POST /api/v1/ml/train-all-experiments` (`seed=42`) against live PostgreSQL 18 + FastAPI, selected strictly on chronological validation split, and evaluated once on held-out chronological test splits.

| Task | Baseline Model | Baseline Held-Out Test | Selected Winner (`val`-chosen) | Winner Held-Out Test | Improvement vs Baseline | Classification |
| --- | --- | --- | --- | --- | --- | --- |
| `TRAIN_DELAY` | `DummyRegressor(mean)` | MAE `9.6816m`, RMSE `14.4688m`, WAPE `52.46%` | `RidgeRegression` | MAE `6.5793m`, RMSE `12.0213m`, R² `0.3002`, MASE `0.7412` | **-32.04% MAE** (`beats_baseline=true`) | `SYNTHETIC-DATA-BASED EXPERIMENT` |
| `TRAFFIC_DENSITY` | `SeasonalNaive(lag_prev_day)` | MAE `1.8787`, RMSE `2.4143`, WAPE `64.72%` | `RandomForestRegressor` | MAE `1.3691`, RMSE `1.7510`, R² `0.1988`, MASE `0.7444` | **-27.13% MAE** (`beats_baseline=true`) | `SYNTHETIC-DATA-BASED EXPERIMENT` |
| `MAINTENANCE_IMPACT` | `Phase3DeterministicHeuristic` | MAE `50.8759m`, RMSE `67.0994m`, R² `0.7102` | `RidgeRegression` | MAE `16.0324m`, RMSE `21.5535m`, R² `0.9701`, MASE `0.1786` | **-68.49% MAE** (`beats_baseline=true`) | `SYNTHETIC-DATA-BASED EXPERIMENT` |
| `DISRUPTION_RISK` | `DummyClassifier(most_frequent)` | Acc `0.4938`, F1-W `0.3264` | `RandomForestClassifier(balanced)` | Acc `0.6438`, F1-W `0.6492`, Macro-F1 `0.4862`, ROC-AUC `0.7520` | **+0.3228 F1-W** (`beats_baseline=true`) | `SYNTHETIC-DATA-BASED EXPERIMENT` |
| `ANOMALY_DETECTION` | `ZScoreBaseline(|z|>2.5)` | Prec `1.0000`, Rec `1.0000`, F1 `1.0000` | `IsolationForest` | Prec `0.5455`, Rec `0.8571`, F1 `0.6667` | `-0.3333 F1` (multivariate vs univariate) | `SYNTHETIC-DATA-BASED EXPERIMENT` |

> **Honest Experimental Observation:** For univariate synthetic delay outliers (`ANOMALY_DETECTION`), the Z-score baseline outperforms multivariate `IsolationForest` on pure univariate delay spikes (F1 `1.0` vs `0.6667`), whereas `IsolationForest` remains valuable for flagging multivariate density+maintenance combinations (both metrics are transparently persisted).
