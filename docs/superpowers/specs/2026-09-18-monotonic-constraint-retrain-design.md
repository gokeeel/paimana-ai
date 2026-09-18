# Monotonic Constraint Retrain — Design Spec

**Scope:** Item 2 of 4 in the "buildable without new external data" list from
`docs/superpowers/specs/2026-09-18-prd-v3-implementation-status.md` §4. Fixes the finding from
`model_data/WHATIF_V2_SMOKE_RESULTS.md`: in 4/5 sampled projects, the What-If "increase
execution pace" adjustment *raised* predicted schedule risk instead of lowering it, because
`model1_schedule_risk_6m` was trained with no monotonic constraint — nothing forced "more
progress" to mean "less risk."

## Fix

Retrain `model1_schedule_risk_6m` with `HistGradientBoostingClassifier(monotonic_cst=...)`,
constraining exactly the features the What-If adjustment mapping touches
(`backend/app/services/whatif_v2.py`) — a targeted fix for the confirmed problem, not a blanket
constraint on all 38 features (most of which have no tested directional hypothesis and no
observed anomaly to fix).

| Feature | Constraint | Direction w.r.t. P(crosses schedule in 6mo) |
|---|---|---|
| `physical_progress` | -1 (non-increasing) | more progress → risk cannot go up |
| `progress_velocity_3m` | -1 | faster recent progress → risk cannot go up |
| `d_physical_progress` | -1 | month-on-month progress gain → risk cannot go up |
| `is_stalled` | +1 (non-decreasing) | stalled (0→1) → risk cannot go down |
| `cost_revision_to_date_pct` | +1 | more cost revision → risk cannot go down |

All other 33 features: unconstrained (0), unchanged from the original training run — no claim is
being made about their direction, and constraining them without evidence would be inventing
relationships the leakage-audit discipline established in the ML correctness sub-project
specifically avoids.

Everything else — target definition, label construction, feature set, train/test split,
validation battery — is unchanged from `model_data/train_schedule_risk_6m.py`. This is a
one-parameter change (`monotonic_cst`), not a redesign.

## Validation

1. Full PRD §8.4 battery re-run (same as the original schedule sub-project) — confirm
   constraining doesn't tank discrimination (ROC-AUC) or destabilize CV.
2. Re-run `model_data/whatif_v2_smoke_check.py` against the same 5 projects from the original
   smoke check — confirm the pace-increase anomaly is actually gone, not just theoretically
   fixed.

## Output

- `model_data/train_schedule_risk_6m_monotonic.py` (copy of the original with `monotonic_cst`
  added — kept as a separate file rather than editing the original in place, so the original
  unconstrained run stays reproducible for comparison)
- `model_data/model1_schedule_risk_6m_monotonic.joblib`
- `model_data/schedule_risk_6m_monotonic_results.json`
- `model_data/SCHEDULE_RISK_6M_MONOTONIC_RESULTS.md` — before/after comparison, real numbers

**Not in scope:** swapping this in as the live `model1_schedule_risk_6m.joblib` that
`backend/app/main.py` loads — that's a cutover decision made after reviewing whether the
constrained model's discrimination held up, same review-before-cutover pattern as every prior
sub-project.
