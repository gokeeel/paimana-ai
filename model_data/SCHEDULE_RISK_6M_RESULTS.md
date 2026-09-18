# Schedule Risk (6-Month Prospective) — ACTUAL RESULTS

**Date:** September 18, 2026
**Target:** `y_schedule_risk_6m` — at month t (project not yet past its original completion
date), does it become past due within the next 6 reporting months? Computed from real future
snapshot rows (`model_data/train_schedule_risk_6m.py`), not date arithmetic on `orig_doc`.
**Replaces (for this evaluation only — not yet wired into the live API):** the retrospective
`y_slippage_flag = is_past_orig_doc` same-month target, which scored a meaningless 1.0000
ROC-AUC everywhere (`DIAGNOSTICS_ACTUAL_RESULTS.md`) because target and feature were the same
fact restated.

These are real numbers from one run of `train_schedule_risk_6m.py` against the actual
`panel.csv` — not projected/expected output.

---

## Dataset

- 33,195 raw panel rows → **6,372 labeled rows** (1,435 unique projects) after excluding
  already-overdue rows and censored rows (monitoring ends before the 6-month horizon is
  reached).
- Base rate: **36.2%** of not-yet-overdue project-months cross their deadline within 6 months.
- Train (≤ 2024-12): 2,684 rows / 881 projects. Test (≥ 2025-01): 3,688 rows / 976 projects.

The label pool is much smaller than the raw 33,195 rows because most rows are either already
past due (excluded — nothing to forecast) or too close to the end of the monitoring window to
confirm a 6-month non-crossing outcome (censored — dropped, not guessed).

---

## Test 1: Train-vs-CV Gap

| Fold | Train ROC-AUC | Val ROC-AUC | Gap |
|---|---|---|---|
| 1 | 1.0000 | 0.9793 | 0.0207 |
| 2 | 1.0000 | 0.9870 | 0.0130 |
| 3 | 1.0000 | 0.9852 | 0.0148 |
| 4 | 1.0000 | 0.9814 | 0.0186 |
| 5 | 1.0000 | 0.9872 | 0.0128 |

**Mean train ROC-AUC: 1.0000 | Mean val ROC-AUC: 0.9840 ± 0.0031 | Mean gap: 0.0160**

The train-val gap (0.016) is well inside PRD's healthy threshold (< 0.08). **But train ROC-AUC
hitting exactly 1.0000 on every fold is itself a caveat worth stating plainly**: with default
`HistGradientBoostingClassifier` settings and ~2,150 training rows per fold, the model has
enough capacity to fit training data perfectly. The small, stable val gap and the temporal
holdout result below (0.934, on data the model never saw during training) are the stronger
evidence that it's not purely memorizing — but a future iteration should add `max_leaf_nodes`/
`l2_regularization` tuning or early stopping rather than relying on gap alone.

## Test 2: Leakage Ablation

| Feature set | # features | CV ROC-AUC |
|---|---|---|
| All features | 38 | 0.9840 |
| No deadline proximity (drop `months_past_orig_doc`, `is_past_orig_doc`) | 36 | 0.9840 |
| Sanction-time only | 24 | 0.8477 |

**Drop from removing deadline-proximity features: 0.0000. Drop from sanction-time-only: 0.1364.**

This is the key finding that distinguishes this target from the old one: removing the two
"how close to the deadline" features made **zero difference** — the model isn't just reading a
countdown timer. The ~14-point drop from sanction-time-only features shows the signal is
concentrated in **progress/execution features** (`is_stalled`, `progress_gap_pct`,
`progress_velocity_3m`, `d_physical_progress`, `cost_revision_to_date_pct`,
`doc_slip_to_date_m`) — i.e., a project's *current execution behavior* predicts whether it will
cross its deadline soon, which is exactly the early-warning signal PAIMANA-AI is supposed to
surface, not a restated calendar fact.

## Test 3: Temporal Holdout (train ≤ 2024-12, test ≥ 2025-01)

- **Test ROC-AUC: 0.9339** on genuinely future, unseen data.
- Train base rate 38.3%, test base rate 34.7% (comparable, no major class-balance drift).

This is the single most important number in this report: down from a meaningless 1.0000 under
the old target, but still a strong, plausible 0.93 on real future data — the kind of result that
survives a skeptical jury question, not one that requires "the perfect score is actually a
feature" spin.

## Test 4: Alert Precision (@ 0.5 threshold, coarse lead-time proxy)

- 2,678 of 3,688 test rows alerted (threshold 0.5); 1,257 of those were true positives.
- **Precision at threshold: 46.9%.**
- Exact crossing-month lead time isn't tracked by this label (it only knows "within 6 months,"
  not which month) — a follow-on iteration that also records the crossing month would let this
  become a real lead-time-in-months metric, matching the format the old (retrospective) report
  used.

## Test 5: Calibration

| Predicted (mean) | Observed rate | n |
|---|---|---|
| 0.00005 | 0.000 | 370 |
| 0.00017 | 0.011 | 368 |
| 0.350 | 0.054 | 369 |
| 0.569 | 0.016 | 368 |
| 0.676 | 0.035 | 369 |
| 0.928 | 0.363 | 369 |
| 0.9997 | 0.527 | 368 |
| 0.9999 | 0.607 | 369 |
| 0.9999 | 0.873 | 369 |
| 0.9999 | 0.984 | 369 |

**Not well calibrated** — worth stating plainly rather than glossing over. Mid-range predicted
probabilities (0.35–0.68) show *lower* observed event rates than one of the low buckets, and
most predictions cluster near 0 or 1 rather than spreading smoothly. The model discriminates
well (ROC-AUC) but its raw probability outputs should not be read as calibrated risk
percentages yet — a Platt/isotonic calibration pass (`sklearn.calibration.CalibratedClassifierCV`)
is recommended before any UI surfaces these numbers as "X% likely to slip."

## Test 6: Label Permutation Sanity Check

- Real labels CV ROC-AUC: 0.9840. **Shuffled labels CV ROC-AUC: 0.4894.**

Shuffled performance collapses to chance, as expected. No pipeline bug reusing the label as a
feature.

---

## Verdict

| Test | Result | Status |
|---|---|---|
| Train-val gap | 0.016 (train itself hits 1.0 — capacity caveat) | ✅ within threshold, ⚠️ noted |
| Leakage ablation (deadline proximity) | 0.000 drop | ✅ not driven by the trivial feature |
| Leakage ablation (sanction-only) | 0.136 drop | ✅ meaningful, expected signal loss |
| Temporal holdout | 0.934 (vs. 1.000 under the old target) | ✅ credible, not suspicious |
| Alert precision @ 0.5 | 46.9% | ⚠️ moderate — threshold tuning needed before ops use |
| Calibration | Poor in mid-range | 🚩 needs a calibration pass before showing % to users |
| Label permutation | 0.489 ≈ random | ✅ no pipeline bug |

**This is a materially more honest and more defensible model than the one currently shipped.**
The old target's 1.0000 ROC-AUC was not a result to present to a jury — it was a symptom of
asking the model to detect a fact already present in its own inputs. This target asks a genuine
forecasting question, gets a strong-but-not-suspicious answer (0.93 on real future data), and
the leakage ablation shows the signal comes from execution behavior, not calendar arithmetic.

**Not yet done, explicitly deferred (see design spec, "Out of scope"):** wiring this into the
live API/frontend, probability calibration, cost-target rework, 3/9-month horizon variants,
per-sector consistency breakdown, and exact-month lead-time tracking.
