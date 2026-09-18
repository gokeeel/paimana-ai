# What-If Model-Based Rework — Design Spec

**Scope:** Third of five sequenced sub-projects implementing PAIMANA-AI Updated Integration PRD
v3.0 (order: bug fixes (done) → DB layer (done) → ML correctness / Phase 0 (done) →
**What-If model-based rework (this spec)** → frontend integration UX shells). PRD_CONTEXT_MAPPING.md
§5 flagged the current What-If simulator as "NOT model-based ... a UI demo with hardcoded
adjustment factors," and PRD §16 Phase 3 calls for "Model-based what-if" as part of intervention
intelligence.

## Problem

`POST /api/insights/whatif` (`backend/app/routers/insights.py`) does not call any trained model.
It takes three slider percentages and applies fixed linear point-reductions directly to the
*output* risk score (`-15 pts` for pace, `-20` for land, `-10` for cost), independent of the
project's actual features. Every project with the same slider input gets the same-shaped
reduction regardless of what's actually driving its risk. It cannot explain *why* an
intervention would help, and it cannot be validated — there's no model behind it to check.

## Scope

**In scope:** a new endpoint that re-runs the real `model1_schedule_risk_6m.joblib` (built in the
ML correctness sub-project) on a **feature-level counterfactual** — the sliders nudge actual
project features (execution pace → `physical_progress`/`progress_velocity_3m`/`is_stalled`, cost
escalation → `cost_revision_to_date_pct`), and the response is the model's own predicted-probability
delta between baseline and adjusted features, not an output-level heuristic.

**In scope, explicitly:** honest handling of the "land acquisition" slider. The current
`model1_schedule_risk_6m` feature set (frozen in the ML correctness spec) has no land/ROW
features — that data doesn't exist anywhere in this repo yet (`land_row` is one of the DB layer's
7 schema-only tables, blocked on PAIMANA-CRIP integration). Rather than faking an effect through
an unrelated feature, this slider is accepted but reported back as **not modeled**, with an
explicit `unmodeled_adjustments` field in the response. Silently mapping it to something else
would be a worse simplification than admitting the gap.

**Out of scope (explicit deferral):**
- Modifying or removing the existing `/api/insights/whatif` heuristic endpoint — the frontend
  currently calls it; swapping it is a deliberate, separate cutover once this new endpoint's
  numbers are reviewed. This sub-project adds `/api/insights/whatif-v2` alongside it, same
  additive pattern as the DB layer and ML correctness sub-projects.
- Cost-overrun counterfactuals — only `model2_cost_*` exists for cost, and it wasn't rebuilt with
  a prospective, leakage-audited target in the ML correctness sub-project (that sub-project scoped
  itself to the schedule target only). Reworking cost what-if needs that target work first.
  `reduce_cost_escalation_pct` still nudges a real cost feature that's an *input* to the schedule
  model (so it legitimately affects schedule-risk probability), but there is no cost-risk
  probability output in this sub-project.
- Historical similarity / evidence retrieval / intervention prioritization queue (PRD Phase 3's
  other pieces) — separate, larger pieces of work.
- Persisting scenarios to the DB layer's `interventions` table — that table exists (schema-only)
  but wiring live API writes into Postgres is an operational/persistence decision belonging with
  the DB layer's own "full replace" follow-on, not this sub-project.

## Adjustment → feature mapping (frozen for this sub-project)

Explicit, bounded, and documented here rather than left implicit in code — this is still a
modeling simplification (not a causal structural model), same honesty bar as the ML correctness
report.

| Slider | Feature(s) nudged | Rule |
|---|---|---|
| `increase_execution_pace_pct` (0-100, `pct = value/100`) | `physical_progress` | `min(100, physical_progress + pct * 20)` — bounded +20-point ceiling at 100% pace increase |
| | `progress_velocity_3m` | `+ pct * 2.0` |
| | `d_physical_progress` | `+ pct * 2.0` |
| | `progress_gap_pct` | `* (1 - 0.5 * pct)` — faster execution narrows the financial/physical gap |
| | `is_stalled` | forced to `0` if `pct > 0.3` |
| `reduce_cost_escalation_pct` (0-100) | `cost_revision_to_date_pct` | `* (1 - pct)` |
| `improve_land_acquisition_pct` | *(none — no land features exist yet)* | reported in `unmodeled_adjustments`, no feature changed |

## Output

Response reports the model's own probability, not a points-based score, to avoid implying more
precision than a binary classifier's `predict_proba` actually gives:

- `baseline_probability_6m`, `projected_probability_6m` (0-1, model's own output)
- `delta` (projected - baseline)
- `unmodeled_adjustments: list[str]` — sliders that had no effect because no backing feature exists
- `note`: fixed disclosure string when `unmodeled_adjustments` is non-empty

## Validation

- `backend/tests/test_whatif_v2.py` — synthetic-panel-row unit tests: pace increase must not
  *increase* predicted risk (monotonicity sanity check), land slider must always appear in
  `unmodeled_adjustments`, zero adjustment must return `baseline == projected`.
- Real-data smoke check against 5 actual current-risk projects, results reported honestly in
  `model_data/WHATIF_V2_SMOKE_RESULTS.md` (same "actual results, not projected" discipline as the
  ML correctness report) — whatever direction and magnitude the real model actually produces.

## Files

- `backend/app/services/whatif_v2.py` — feature loading, adjustment mapping, model re-inference
- `backend/app/routers/insights.py` — new `POST /api/insights/whatif-v2` route (additive)
- `backend/app/schemas.py` — new `WhatIfV2Result` schema (additive)
- `backend/app/main.py` — one new line in the startup model-loading loop (additive)
- `backend/tests/test_whatif_v2.py` — unit tests
- `model_data/whatif_v2_smoke_check.py` — real-data smoke check script
- `model_data/WHATIF_V2_SMOKE_RESULTS.md` — honest results report
