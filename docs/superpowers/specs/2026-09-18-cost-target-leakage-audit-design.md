# Cost Target Leakage Audit — Design Spec

**Scope:** Item 1 of 4 in the "buildable without new external data" list from
`docs/superpowers/specs/2026-09-18-prd-v3-implementation-status.md` §4. Same treatment the
schedule target got in the ML correctness sub-project
(`docs/superpowers/specs/2026-09-18-ml-correctness-phase0-design.md`), applied to cost.

## Problem

`y_cost_overrun_flag = (cost_revision_to_date_pct > 20)` (`model_data/overfitting_diagnostics.py`
`create_targets()`). `cost_revision_to_date_pct` is also a model feature — same-month definitional
leakage, structurally identical to the schedule model's `is_past_orig_doc` problem. Untested here
(the diagnostic scripts define this target but the actually-run results in
`DIAGNOSTICS_ACTUAL_RESULTS.md` only cover the schedule target — cost was never run), but the
same structural flaw applies by construction, not by assumption.

## Target definition (frozen for this sub-project, mirrors the schedule spec exactly)

For each `(uid, report_month=t)` row where `cost_revision_to_date_pct <= 20` at `t`:
- `y_cost_risk_6m = 1` if any future row (`report_month` in `(t, t+6]`) has
  `cost_revision_to_date_pct > 20`.
- `y_cost_risk_6m = 0` if full 6-month coverage exists and none crosses.
- Row dropped if monitoring ends before the horizon is covered (censored).

Reuses `model_data/train_schedule_risk_6m.py`'s labeling approach verbatim, generalized to take
the threshold column and value as parameters instead of hardcoding `is_past_orig_doc`.

## Feature contract

Same `FEATURES_ALL` as the schedule model, **minus `cost_revision_to_date_pct` itself** (the
column the label is built from cannot also be a feature without reintroducing exactly the
leakage being fixed) — the direct schedule-model analogue would be dropping
`is_past_orig_doc`/`months_past_orig_doc`, but those stayed there because the *target* was about
crossing a *different* threshold (schedule, not deadline-proximity itself). Here the label and a
literal feature are the same underlying quantity at different time offsets, so it comes out.
`doc_slip_to_date_m` stays (schedule-domain, not cost-domain — kept for cross-domain signal,
ablation will show if that's justified).

## Validation

Identical battery to the schedule sub-project (train-vs-CV gap, leakage ablation, temporal
holdout, alert precision, calibration, label permutation) — reusing the same tested methodology,
not reinventing it.

## Output

- `model_data/train_cost_risk_6m.py`
- `model_data/model2_cost_risk_6m.joblib`
- `model_data/cost_risk_6m_results.json`
- `model_data/COST_RISK_6M_RESULTS.md` — honest report, real numbers
- `model_data/tests/test_cost_risk_labeling.py`

Additive only — `model2_cost_*` and the live API untouched. Not wired into What-If (that needs
its own decision once these numbers are reviewed, same pattern as the schedule model was).
