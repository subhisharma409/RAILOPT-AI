# RailOpt AI — Phase 6 Feature Engineering & Leakage Prevention

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Chronological Split & Strict Boundary Separation (`feature_engineering.py`)

- `chronological_train_val_test_split(df, time_col, train_frac=0.70, val_frac=0.15)` orders rows strictly ascending by timestamp without shuffling and enforces `train_max < val_min` and `val_max < test_min` (filtering boundary timestamp ties).
- `verify_no_temporal_leakage(...)` raises `DataLeakageError` if:
  - the target column appears inside `feature_cols`,
  - any validation timestamp precedes or equals the maximum training timestamp (or test vs validation), or
  - any `(timestamp, entity_key)` tuple duplicates across train and test splits.

## 2. Non-Leaky Feature Transforms

- **Cyclical Time Encoding:** `add_cyclical_time_features(df)` transforms 24-hour dispatch/bucket hour into `sin_hour` and `cos_hour` deterministically without dataset statistics.
- **Strictly Prior Lags:** `prior_hour_density` counts movements only in `[sched_dt - 120m, sched_dt)`; density lags use strictly earlier hourly/day indices (`lag_1`, `lag_2`, `lag_prev_day`, `rolling_mean_4`).
- **Pipeline-Encapsulated Fitting:** `ColumnTransformer(OneHotEncoder(handle_unknown="ignore"), StandardScaler())` sits inside each `sklearn.pipeline.Pipeline` and is fitted strictly on `train_df`.

## 3. Inference-Time Defensive Checks

`compute_train_single_feature_row(...)` and `_check_ood_warnings(...)` handle invalid or missing time fields safely via explicit defaults and surface human-readable out-of-distribution warnings whenever numeric inputs exit training `[min, max]` or unseen categorical levels arrive.
