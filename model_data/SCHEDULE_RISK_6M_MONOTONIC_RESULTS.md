# Schedule Risk 6M — Monotonic Constraint Retrain — ACTUAL RESULTS

**Date:** September 18, 2026
**Change:** `model1_schedule_risk_6m` retrained with `monotonic_cst` on the 5 features the
What-If adjustment mapping touches (`physical_progress`, `progress_velocity_3m`,
`d_physical_progress`: non-increasing risk; `is_stalled`, `cost_revision_to_date_pct`:
non-decreasing risk). Fixes the anomaly from `model_data/WHATIF_V2_SMOKE_RESULTS.md`: in 4/5
sampled projects, "increase execution pace" raised predicted risk instead of lowering it.

Real numbers from one run against real `panel.csv` — not projected.

## Discrimination: essentially unchanged

| Metric | Unconstrained | Monotonic | Δ |
|---|---|---|---|
| CV ROC-AUC (train-vs-CV gap test) | 0.9840 | 0.9832 | -0.0008 |
| Train-CV gap | 0.0160 | 0.0168 | +0.0008 |
| Temporal holdout ROC-AUC | 0.9339 | 0.9319 | -0.0021 |
| Sanction-time-only ablation | 0.8477 | 0.8477 | 0.0000 |
| Shuffled-label permutation | 0.4894 | 0.4971 | ≈ same (both ≈ random) |

Constraining the model cost essentially nothing — a 0.002-point drop on real future data, well
within noise. This is the expected/desired outcome: the features being constrained
(`is_stalled`, progress velocity, progress delta) were already trending in the constrained
direction on average; forcing them to do so everywhere only removes a small number of
locally-inconsistent tree splits.

## Alert precision: actually improved

| Metric | Unconstrained | Monotonic |
|---|---|---|
| Alerts @ 0.5 threshold | 2,678 | 2,222 |
| True positives | 1,257 | 1,250 |
| **Precision** | 46.9% | **56.3%** |

Fewer, more precise alerts — a genuine side benefit, not just a wash. Fewer of the "locally
weird" tree splits the unconstrained model had were apparently also contributing false alerts.

## The actual fix: What-If pace scenario, same 5 projects as the original smoke check

| uid | baseline | pace +50% (before → after) | pace +100% (before → after) |
|---|---|---|---|
| 617974 | 0.730 | -0.003 → **-0.222** | +0.080 → **-0.272** |
| 400312 | 0.561 | +0.006 → **0.000** | +0.123 → **-0.016** |
| 619221 | 0.001 | 0.000 → 0.000 | 0.000 → 0.000 |
| 618038 | 0.547 | +0.037 → **-0.041** | +0.009 → **-0.041** |
| 618010 | 1.000 | -0.000 → -0.000 | +0.000 → -0.000 |

**Every pace-increase delta is now ≤ 0 across all 5 projects, at both intensities.** The
counterintuitive result the What-If rework sub-project flagged and refused to hide is gone —
not by hiding it this time, but by actually fixing the model. (`cost_down_50` still shows
`delta = 0.0000` for these particular projects — same reason as before: their baseline
`cost_revision_to_date_pct` is 0, so there's nothing to reduce. Verified, not a regression.)

## Verdict

| Check | Result |
|---|---|
| Discrimination preserved | ✅ (Δ ROC-AUC < 0.003 everywhere) |
| Alert precision | ✅ improved (46.9% → 56.3%) |
| Pace-increase anomaly | ✅ fixed (0/5 projects show a risk increase, was 4/5) |
| Label permutation still ≈ random | ✅ |

**Not yet done:** this is not wired in as the live `model1_schedule_risk_6m.joblib` that
`backend/app/main.py` loads, or as what `whatif_v2.py` calls — that's a deliberate cutover
decision, same pattern as every prior sub-project. Given these results show no real trade-off,
the cutover looks straightforward, but making it is a separate explicit step, not bundled here.
