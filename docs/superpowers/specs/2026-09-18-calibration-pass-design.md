# Probability Calibration Pass — Design Spec

**Scope:** Item 3 of 4 in the "buildable without new external data" list from
`docs/superpowers/specs/2026-09-18-prd-v3-implementation-status.md` §4. Fixes the finding from
`model_data/SCHEDULE_RISK_6M_RESULTS.md`: predicted probabilities are poorly calibrated in the
mid-range (0.35–0.68 predicted showed *lower* observed event rates than a lower-predicted
bucket) — discrimination (ROC-AUC) was fine, but the raw numbers can't be read as literal
percentages.

## Fix

Wrap the monotonic-constrained model (`model1_schedule_risk_6m_monotonic.joblib` — the better
base to calibrate going forward, from the monotonic-retrain sub-project) in
`sklearn.calibration.CalibratedClassifierCV(..., cv=GroupKFold(5))`. `GroupKFold` on `uid` —
same project-leakage discipline as every other fold in this codebase.

**Method choice — tested, not assumed:** both `isotonic` and `sigmoid` were run and compared on
the holdout (see results doc). The initial hypothesis here was that isotonic would win, since
the observed miscalibration is non-monotonic and a sigmoid rescaling can't fix that by
construction. That hypothesis was wrong: isotonic did improve Brier score most, but cost 3.2
ROC-AUC points (its extra flexibility overfits the smaller per-fold training set
`CalibratedClassifierCV` uses), while sigmoid improved Brier substantially with no discrimination
cost. **Sigmoid is the recommended output.**

## Validation

- **Brier score** (mean squared error of probability vs. outcome — the standard scalar
  calibration+discrimination metric) on the temporal holdout, before vs. after.
- **Calibration bucket table** (same format as the original report) on the holdout, before vs.
  after — did the mid-range inversion actually go away?
- **ROC-AUC on holdout**, before vs. after — confirm calibration wrapping doesn't change
  discrimination (it shouldn't; isotonic calibration is a monotonic transform of the score and
  ROC-AUC is invariant to monotonic transforms of a single model's own output, but verify rather
  than assume, since `CalibratedClassifierCV` with `cv=GroupKFold` retrains sub-models per fold
  and averages, which is not a pure monotonic transform of the original model).

## Output

- `model_data/calibrate_schedule_risk_6m.py`
- `model_data/model1_schedule_risk_6m_calibrated.joblib`
- `model_data/schedule_risk_6m_calibration_results.json`
- `model_data/SCHEDULE_RISK_6M_CALIBRATION_RESULTS.md` — before/after, real numbers

Additive — not wired in as the live model or into `whatif_v2.py`. Same cutover-is-separate
pattern as every prior sub-project.
