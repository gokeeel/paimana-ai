# What-If V2 (Model-Based Counterfactual) — Smoke Check ACTUAL RESULTS

**Date:** September 18, 2026
**Model:** `model1_schedule_risk_6m.joblib` (ML correctness sub-project)
**Sample:** 5 real projects, currently stalled and not yet past their original completion date
(the population this tool targets — a project already overdue or already on track has less use
for a "what if we improved execution" scenario).

These are real numbers from one run of `model_data/whatif_v2_smoke_check.py` against real
`panel.csv` rows — not projected/expected output.

---

## 🚩 Headline finding: pace increase is not always risk-reducing

| uid | baseline P(6mo risk) | pace +50% | pace +100% |
|---|---|---|---|
| 617974 | 0.7210 | 0.7180 (−0.0031) | **0.8006 (+0.0796)** |
| 400312 | 0.5038 | **0.5096 (+0.0058)** | **0.6272 (+0.1234)** |
| 619221 | 0.0003 | 0.0003 (+0.0000) | 0.0004 (+0.0001) |
| 618038 | 0.6480 | **0.6852 (+0.0372)** | **0.6566 (+0.0086)** |
| 618010 | 0.9997 | 0.9997 (−0.0000) | 0.9998 (+0.0001) |

In **4 of 5** sampled projects, the "increase execution pace" adjustment **raises** predicted
risk rather than lowering it, and the effect is not even monotonic within a project (617974 goes
*down* at +50% pace but *up* at +100% pace). This is a real, honest result, not a bug in the
adjustment-mapping arithmetic (verified directly — `physical_progress`, `progress_velocity_3m`,
`progress_gap_pct`, `is_stalled` all move in the intended direction; see
`backend/tests/test_whatif_v2.py`).

**Root cause:** `HistGradientBoostingClassifier` was trained (ML correctness sub-project) with
no monotonic constraints. Nothing in that training run forced the model to treat "more physical
progress" as monotonically risk-reducing — it just fit whatever pattern the training data showed
tree splits on, and in a portfolio where fast recent progress sometimes correlates with rushed,
under-resourced execution (or where the model is extrapolating outside its training density for
this specific feature combination), the learned function can point the "wrong" way locally.

**This is a real limitation to fix, not to hide.** Shipping this counterfactual to officers today
without a fix risks an actively misleading "raise your pace and the model says you're riskier"
result. **Recommended before any officer-facing use:** retrain with
`HistGradientBoostingClassifier(monotonic_cst=...)`, constraining `physical_progress`,
`progress_velocity_3m`, and `is_stalled` to non-increasing risk direction. That's a retraining
change, out of scope for this sub-project (which scoped itself to "replace the heuristic with
model re-inference," not "add monotonicity constraints to the model") — logged here as the clear
next step, not silently deferred.

## Cost-escalation adjustment: correctly a no-op for this sample

All 5 sampled projects have `cost_revision_to_date_pct = 0.0` at baseline (no cost revision has
happened yet), so `reduce_cost_escalation_pct` legitimately produces `delta = 0.0000` for all of
them — reducing 0 by any percentage is still 0. Verified directly against the source panel rows,
not a bug. A project that *has* had a cost revision would show a non-zero effect (untested here
by chance of the random sample — the unit tests cover the arithmetic in isolation instead).

## Land-acquisition adjustment: correctly unmodeled

All 5 scenarios requesting `improve_land_acquisition_pct` returned `delta = 0.0000` with
`unmodeled_adjustments: ["improve_land_acquisition_pct"]` and the disclosure note — exactly the
documented, honest behavior (no land/ROW feature exists to nudge).

---

## Verdict

| Check | Result |
|---|---|
| Zero-adjustment round-trips to baseline | ✅ (all 5 `no_change` rows show `delta = 0.0000`) |
| Cost slider moves a real feature | ✅ (arithmetic verified in unit tests; no-op here is a correct floor case) |
| Land slider transparently unmodeled | ✅ |
| Pace slider moves in the intended feature direction | ✅ (unit-tested) |
| Pace slider's effect on the model's *prediction* is monotonically risk-reducing | 🚩 **NO — real finding, not yet fixed** |

**This sub-project delivers what it scoped: a genuine model re-inference replacing the linear
heuristic, land-adjustment honesty, and test coverage for the adjustment mapping.** It also
surfaces, rather than hides, that the underlying model needs a monotonicity constraint before
this can be trusted as officer-facing intervention guidance — which is exactly the kind of thing
a heuristic (which just always shows a mandatory reduction) could never have revealed, but a real
model re-inference does. That is itself the value of doing this rework: the old heuristic *always
looked reasonable* because it was hardcoded to; this one shows what the model actually believes,
warts included.
