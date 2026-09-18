# ML Correctness — Phase 0 (Prospective Schedule Target) — Design Spec

**Scope:** Second of five sequenced sub-projects implementing PAIMANA-AI Updated Integration PRD v3.0
(order: bug fixes (done) → DB layer (done) → **ML correctness / Phase 0 (this spec)** → What-If
model-based rework → frontend integration UX shells). Maps to PRD §16 "Phase 0 - Correctness":
*"Prospective schedule/cost target design; leakage audit; point-in-time feature contract"* →
*"Credible early-warning baseline."*

## Problem

`DIAGNOSTICS_ACTUAL_RESULTS.md` (real, already-run diagnostics, not projected) confirms the
concern PRD_CONTEXT_MAPPING.md flagged: the shipped time-risk model's target,
`y_slippage_flag = is_past_orig_doc`, is the project's **current-month** overdue state. Features
like `months_past_orig_doc` and `is_past_orig_doc` at the same reporting month are arithmetically
the same fact restated, not independent signal — hence ROC-AUC = 1.0000 across every fold, sector,
and time period. The model isn't overfitting (gap ≈ 0); it's answering "is this project overdue
right now," which is a lookup, not a forecast. It cannot honestly be presented as prospective
early warning.

PRD §8.1 requires targets to be forward-looking: *"At month t, will the project cross the defined
schedule threshold within t+N months?"* — computed from actual future outcomes, with the threshold
"frozen in the PRD implementation phase" (i.e., decided now, by this spec).

## Scope

**In scope:** one corrected target — **6-month prospective schedule-crossing** (PRD's "primary
early-warning target," §8.1) — for projects not yet past their original completion date. Full
retrain of `model1_slippage_clf` on this target, using only point-in-time-available features, with
the PRD §8.4 validation battery run and reported honestly (including any leakage found, not a
best-case narrative).

**Out of scope (explicit deferral, follow-on sub-projects):**
- Cost-overrun target rework (PRD flags it as "also retrospective," but §16 treats schedule as the
  Phase 0 primary target; cost gets its own pass).
- 3-month and 9-month horizons (PRD marks 6-month as primary; 3/9-month are secondary variants of
  the same mechanism, added later without new design work).
- Milestone-level risk, land/ROW, clearances, tender features (PRD §8.2 groups these under Phase 2
  PAIMANA-CRIP integration — no source data exists in this repo yet, same constraint the DB layer
  spec hit for the 7 schema-only tables).
- Wiring new predictions into any API router or the frontend — this sub-project produces validated
  model artifacts and a labeled dataset alongside the existing ones, additive, same pattern as the
  DB layer (`model_data/*_v2_prospective.*`, not overwriting `risk_scores.csv` or the joblib files
  `main.py` currently loads). Swapping the live API onto the new model is a separate, deliberate
  cutover decision once these numbers are reviewed.

## Target definition (frozen for this sub-project)

For each `(uid, report_month=t)` row where `is_past_orig_doc == 0` at `t` (project not yet
overdue — nothing to forecast for rows already overdue):

- Look at that project's *future* rows (`report_month` in `(t, t+6 months]`).
- `y_schedule_risk_6m = 1` if any future row in that window has `is_past_orig_doc == 1`.
- `y_schedule_risk_6m = 0` if the project has monitoring coverage through the full 6-month window
  and none of it shows `is_past_orig_doc == 1`.
- Row dropped (label undetermined / censored) if monitoring data ends before the 6-month window is
  covered — we cannot claim "it didn't cross" without seeing that far.

This is computed from real future snapshots (not date arithmetic replayed on `orig_doc`), so it is
robust to `orig_doc` itself being revised later, and it matches PRD §8.1's "computed using only
future outcomes after prediction time."

## Point-in-time feature contract

Every feature is a value already present on the row at month `t` (panel.csv is a per-month
snapshot series — each row is what was known as of that reporting month). No feature is computed
from a later row. Feature set = `FEATURES_ALL` from `critical_diagnostics.py`
(sanction-time + progress-state, 38 columns), unchanged from the existing diagnostic suite's
definition — reused rather than reinvented.

`months_past_orig_doc` / `is_past_orig_doc` remain in the feature set: under the *old* same-month
target these were definitional leakage; under the *new* future-crossing target they are legitimate
"time-to-deadline" signal, no different from a countdown feature in any forecasting problem.
Because a large fraction of this portfolio's deadlines sit within any given 6-month window, this
single feature could still dominate — Test 2 (ablation) below exists specifically to catch that
and will be reported honestly either way, not assumed away.

## Validation battery (PRD §8.4)

1. **Point-in-time leakage audit** — structural, by construction (see target definition above);
   additionally assert no row's feature values differ from what that row's own `report_month`
   would show (i.e., we never join a future row's data onto an earlier row's features).
2. **Train-vs-CV gap** — 5-fold GroupKFold on `uid`, train ≤ 2024-12, report train and val per
   fold (not just the mean).
3. **Leakage ablation** — All features vs. "no deadline proximity" (drop `months_past_orig_doc`,
   `is_past_orig_doc`) vs. sanction-time-only.
4. **Temporal holdout** — train ≤ 2024-12, test ≥ 2025-01 (same split the existing pipeline uses,
   for comparability).
5. **Lead-time evaluation** — for true positives, months between alert month and actual crossing.
6. **Calibration** — predicted probability vs. observed frequency, by decile bucket.
7. **Label permutation sanity check** — shuffled-label ROC-AUC should collapse to ~0.5.

## Output artifacts (additive)

- `model_data/train_schedule_risk_6m.py` — the labeling + training + validation script (a real,
  runnable pipeline; the repo currently has none — only ad hoc diagnostic scripts).
- `model_data/model1_schedule_risk_6m.joblib` — the trained classifier.
- `model_data/schedule_risk_6m_results.json` — full validation battery output (real numbers).
- `model_data/SCHEDULE_RISK_6M_RESULTS.md` — honest human-readable report, same structure as
  `DIAGNOSTICS_ACTUAL_RESULTS.md` but for the corrected target, reporting whatever the tests show.
- `model_data/tests/test_schedule_risk_labeling.py` — one runnable check (ponytail requirement):
  synthetic-panel unit test asserting the label-construction logic (crossing → 1, no crossing with
  full coverage → 0, censored → dropped) is correct, independent of what the real data shows.

No existing router, schema, joblib file, or CSV is modified.
