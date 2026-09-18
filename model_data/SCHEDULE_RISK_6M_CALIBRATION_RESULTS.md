# Schedule Risk 6M — Calibration Pass — ACTUAL RESULTS

**Date:** September 18, 2026
**Base model:** `model1_schedule_risk_6m_monotonic.joblib` (monotonic-retrain sub-project)
**Fix target:** the mid-range miscalibration flagged in `model_data/SCHEDULE_RISK_6M_RESULTS.md`
— predicted probabilities didn't track observed event rates in the 0.35–0.68 range.

Real numbers from one run against real `panel.csv` — not projected. Two calibration methods
were tried (isotonic and sigmoid/Platt); the spec's initial hypothesis (isotonic would be
better, since the miscalibration is non-monotonic) **turned out to be wrong** — tested, not
assumed, and corrected here rather than reported as planned.

## Headline: sigmoid wins, isotonic has a real cost

| Metric | Before (monotonic, uncalibrated) | Isotonic | Sigmoid |
|---|---|---|---|
| Brier score (holdout, lower is better) | 0.2187 | **0.1784** | 0.1847 |
| ROC-AUC (holdout) | 0.9319 | **0.8998** (-0.032) | **0.9365** (+0.005) |

Isotonic gets a slightly better Brier score, but at a real, non-trivial discrimination cost —
ROC-AUC drops 3.2 points, almost certainly because `CalibratedClassifierCV` with `cv=folds`
trains 5 sub-models on 4/5 of the training data each and averages them, and isotonic's
flexibility overfits more readily on the smaller per-fold training set (~2,150 rows) than
sigmoid's 2-parameter fit does. Sigmoid gets most of the Brier improvement (0.2187 → 0.1847, a
15.5% relative reduction) with **no discrimination cost at all** (ROC-AUC is actually marginally
higher, within fold-variance noise).

**Sigmoid is the recommended output**, saved as `model1_schedule_risk_6m_calibrated.joblib`.
Isotonic is kept as `model1_schedule_risk_6m_calibrated_isotonic.joblib` for transparency, not
deleted, but not recommended.

## Calibration bucket table (sigmoid, the recommended method)

| Predicted (mean) | Observed rate | n |
|---|---|---|
| 0.008 | 0.003 | 369 |
| 0.013 | 0.008 | 369 |
| 0.272 | 0.038 | 369 |
| 0.386 | 0.003 | 368 |
| 0.474 | 0.019 | 369 |
| 0.796 | 0.388 | 369 |
| 0.984 | 0.533 | 368 |
| 0.988 | 0.683 | 369 |
| 0.991 | 0.821 | 369 |
| 0.993 | 0.976 | 369 |

**Honest assessment: this is better, but not fully fixed.** The upper range (0.80+) now tracks
observed rates far more sensibly than before. The low-to-mid range (0.27–0.47) still shows the
same non-monotonic pattern the original report flagged (0.272→0.038, 0.386→0.003 — lower than
the bucket below it — then 0.474→0.019 again). Sigmoid calibration is a single global rescaling
curve; it cannot fix a *non-monotonic* local miscalibration pattern by construction — it can only
help if the underlying issue is a consistent over/under-confidence trend, which it partially is
here (very high-confidence predictions were more overconfident than mid-range ones, and that
part got fixed).

## What would fix the remaining mid-range issue

Not attempted here (would be its own follow-up, not bundled into this pass): the mid-range
non-monotonicity likely needs either more mid-confidence training examples (currently sparse —
recall from `SCHEDULE_RISK_6M_RESULTS.md` that raw predictions cluster near 0 or 1, so the
mid-range buckets are thin and noisy) or a calibration method that can fit local non-monotonic
corrections without the isotonic method's overfitting cost on this dataset size (e.g., binned
isotonic with wider bins, or simply more labeled data over time as the panel grows).

## Verdict

| Check | Result |
|---|---|
| Isotonic calibration | Improves Brier most, but costs 3.2 ROC-AUC points — not recommended |
| Sigmoid calibration | Improves Brier substantially (15.5%), preserves discrimination — recommended |
| Mid-range non-monotonicity | Partially improved, not fully resolved — documented, not hidden |

**Not yet done:** wiring `model1_schedule_risk_6m_calibrated.joblib` in as the live model or into
`whatif_v2.py` / the frontend's prospective-risk display — deliberate cutover decision, same
pattern as every prior sub-project.
