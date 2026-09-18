# Model Trust & Validation UI — Design Spec

**Scope:** Priority 2 per explicit user direction — "make the innovations visible in the
frontend." The Model Performance page (`ai-insights/ModelPerformance.jsx`) only ever showed the
*old* `model_comparison.csv`/`temporal_eval.txt` pipeline output — none of this session's real
work (leakage audit, monotonic retrain, calibration pass) was visible anywhere a jury could see.

## Design

**Backend:** `GET /api/analyst/model-trust` — reads the four real diagnostic JSON files written
by the ML correctness / monotonic-retrain / calibration-pass sub-projects
(`schedule_risk_6m_results.json`, `schedule_risk_6m_monotonic_results.json`,
`schedule_risk_6m_calibration_results.json`, `cost_risk_6m_results.json`) and assembles a single
summary response. Nothing is hand-copied — every number is extracted live from those files, so
retraining updates this endpoint automatically. Added to the existing `analyst.py` router (the
"only routes allowed to surface ML-internal detail," per that file's own docstring) rather than
a new router, since this is exactly that kind of data.

**Frontend:** a new `ModelTrustSection` component, rendered at the *top* of
`ModelPerformance.jsx` (before the pre-existing metric cards) — the leakage-audit story is the
strongest jury material this project has, so it leads rather than getting buried under the older
content. Three pieces, all real numbers via `analystAPI.getModelTrust()`:

1. **The leakage story** — old target (1.000 ROC-AUC, meaningless) → new target (0.934, real
   future data), with the actual ablation/permutation numbers backing up why the new one is
   trustworthy.
2. **Monotonic guarantee** — the 5 constrained features, the precision improvement (46.9% →
   56.3%), and the anomaly it fixed (4/5 sampled projects → 0/5).
3. **Calibrated probabilities** — sigmoid vs. isotonic (why sigmoid won), Brier score
   improvement, confirmation that discrimination was preserved.
4. **Cost-risk model** — explicitly badged "Research," with the real holdout/CV gap and
   precision numbers, so it's clear this one isn't presentation-ready as a working model —
   consistent with every prior sub-project's honesty discipline, not softened for the demo.

The pre-existing content (old model comparison table, SHAP feature importance, temporal eval
report) is untouched — it's still real data from the original 5 joblib models, just a different
and older set of results than the schedule/cost prospective work.

## Verification

Live browser (Claude-in-Chrome): navigated to AI Insights → Model Performance with a real
backend running, confirmed the new section renders with the exact numbers the backend endpoint
returns, no console errors, rest of the page (old table, SHAP chart) still renders correctly
below it. `npm run build`: 2006 modules, 0 errors.
