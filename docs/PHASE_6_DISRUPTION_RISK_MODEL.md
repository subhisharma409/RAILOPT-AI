# RailOpt AI — Phase 6 Disruption Risk Classification Model

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Classification Design (`DISRUPTION_RISK`)
- **Classes:** `LOW` (`delay < 15m`), `MEDIUM` (`15m <= delay < 40m`), `HIGH` (`delay >= 40m`).
- **Imbalance Handling:** All candidate classifiers use `class_weight="balanced"` to prevent majority-class collapse on rare high-disruption events.
- **Data Split:** `745` train / `160` val / `160` test chronological records (`leakage_checks_passed=true`).

## 2. Evaluation Results (`ML-DISRUP-6AE47056`)
- **Validation Selection (`val` F1-Weighted):** `RandomForestClassifier(balanced)` (`0.6455`, Accuracy `0.6250`) tied `HistGradientBoostingClassifier` (`0.6455`) and outperformed `LogisticRegression(balanced)` (`0.6213`).
- **Held-Out Test Metrics vs Majority Baseline (`DummyClassifier`):**
  - `Accuracy`: **`0.6438`** vs `0.4938` baseline
  - `F1-Weighted`: **`0.6492`** vs `0.3264` baseline (`+0.3228` gain)
  - `F1-Macro`: **`0.4862`**
  - `Precision Weighted`: **`0.6550`**, `Recall Weighted`: **`0.6438`**
  - `ROC-AUC (OvR Weighted)`: **`0.7520`**
  - `Multiclass Brier Score`: **`0.5181`**
- **Held-Out Confusion Matrix (`[LOW, MEDIUM, HIGH]`):**
  - Actual `LOW`: `[57, 14, 8]`
  - Actual `MEDIUM`: `[20, 45, 5]`
  - Actual `HIGH`: `[2, 8, 1]`
- **Honest Boundary:** Rare `HIGH` class recall remains difficult under synthetic overlapping noise (`1/11` exact `HIGH`, `8/11` classified `MEDIUM`); probabilities and margins are explicitly surfaced so controllers see class uncertainty rather than blind labels.
