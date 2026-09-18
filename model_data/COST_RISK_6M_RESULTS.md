# Cost Risk (6-Month Prospective) — ACTUAL RESULTS

**Date:** September 18, 2026
**Target:** `y_cost_risk_6m` — at month t (cumulative cost revision not yet over 20%), does it
cross 20% within the next 6 reporting months? Computed from real future snapshot rows
(`model_data/train_cost_risk_6m.py`), mirroring the schedule model's methodology.
**Replaces (for this evaluation only):** the retrospective
`y_cost_overrun_flag = (cost_revision_to_date_pct > 20)` same-month target — never actually run
in `DIAGNOSTICS_ACTUAL_RESULTS.md` (only the schedule target was), but structurally the same
definitional leakage: the threshold column is also a model feature.

These are real numbers from one run against the actual `panel.csv` — not projected output.

---

## Dataset

- 9,086 labeled rows (2,060 unique projects) from 33,195 raw rows. Base rate: **6.0%** cross the
  20% cost-revision threshold within 6 months — a much rarer event than schedule crossing
  (36.2%).
- Train (≤ 2024-12): 4,189 rows / 1,425 projects. Test (≥ 2025-01): 4,897 rows / 1,364 projects.

## Test 1: Train-vs-CV Gap — 🚩 concerning, unlike the schedule model

| Fold | Train ROC-AUC | Val ROC-AUC | Gap |
|---|---|---|---|
| 1 | 1.0000 | 0.9409 | 0.0591 |
| 2 | 1.0000 | 0.8932 | 0.1068 |
| 3 | 1.0000 | 0.9390 | 0.0610 |
| 4 | 1.0000 | 0.9022 | 0.0978 |
| 5 | 1.0000 | 0.8427 | 0.1573 |

**Mean gap: 0.0964** — over PRD's 0.08 "healthy" threshold, and fold-to-fold val ROC-AUC swings
from 0.843 to 0.941 (std 0.036, over 10x the schedule model's 0.003). This alone is a real
overfitting signal the schedule model didn't show.

## Test 2: Leakage Ablation — ✅ no leakage found

| Feature set | # features | CV ROC-AUC |
|---|---|---|
| All features | 37 | 0.9036 |
| No cost proxies (drop `financial_progress_pct`, `d_expenditure`) | 35 | 0.9100 |
| Sanction-time only | 24 | 0.8540 |

Removing the closest cost-domain proxy features *slightly improved* CV score (noise-level, not
a real effect) — no evidence the model is leaning on a near-duplicate of the label the way the
old same-month target did. Good: the fix removed the structural leakage. The 0.050 drop for
sanction-only is smaller than the schedule model's 0.136, meaning progress features matter less
here relatively — consistent with cost escalation being harder to read from execution behavior
alone.

## Test 3: Temporal Holdout — 🚩 the real finding

- **Test ROC-AUC: 0.6596** on genuinely future data — down sharply from CV's 0.904.
- Base rates comparable (train 6.2%, test 5.7%) — not a class-balance-drift explanation.

**This is the headline result, and it's not a good one.** A ~0.24-point drop between CV and
true out-of-time holdout is a real generalization failure, not sampling noise. Combined with
Test 1's unstable fold-to-fold CV, the picture is: this model overfits to patterns specific to
the training window (mid-2024) that don't hold up going into 2025+. Unlike the schedule model,
this is **not close to ready**.

## Test 4: Alert Precision (@ 0.5 threshold)

- 3,575 of 4,897 test rows alerted; only 256 were true positives.
- **Precision: 7.2%**, barely above the 5.7% base rate. At this threshold the model is close to
  useless for prioritizing which projects to actually check — it alerts on the large majority of
  the test set almost indiscriminately.

## Test 5: Calibration — 🚩 badly overconfident

Most predicted probabilities cluster at 0.98–0.99+ while observed event rates in those same
buckets sit at 6–11%. The model is not just imprecise, it is **systematically overconfident** —
worse than the schedule model's mid-range miscalibration, this is a large, consistent gap across
almost the entire predicted-probability range.

## Test 6: Label Permutation — ✅ pass

Shuffled CV ROC-AUC: 0.4847 ≈ random, as expected. No pipeline bug.

---

## Verdict

| Test | Result | Status |
|---|---|---|
| Train-val gap | 0.096, unstable fold variance | 🚩 real overfitting concern |
| Leakage ablation | No drop from cost proxies | ✅ structural leakage fixed |
| Temporal holdout | 0.660 (vs. 0.904 CV) | 🚩 poor true generalization |
| Alert precision @ 0.5 | 7.2% (barely above 5.7% base rate) | 🚩 not usable for prioritization yet |
| Calibration | Systematically overconfident | 🚩 don't surface probabilities to users |
| Label permutation | 0.485 ≈ random | ✅ no pipeline bug |

**Unlike the schedule model, this is not a "ready, with caveats" result — it's a "the leakage
fix worked, and it revealed the real problem is hard" result.** The old retrospective target's
scores were never actually measured (per `DIAGNOSTICS_ACTUAL_RESULTS.md`, only schedule was
run), so there's no before/after comparison to make here — but the structural leakage is
identical to what was confirmed for schedule, and removing it exposes a genuinely difficult
forecasting problem: only 6% base rate, likely needs more/better features (project-specific cost
drivers this panel doesn't capture — contractor history, material price indices, sector-specific
cost volatility) or more training data before this is presentation-ready.

**Recommendation:** do not wire this into What-If or any officer-facing surface yet. Cost
escalation forecasting needs feature work, not just a target fix — a different conclusion than
the schedule model got, and worth stating plainly rather than forcing a parallel "success"
narrative.
