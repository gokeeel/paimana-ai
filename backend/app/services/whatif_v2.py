"""Model-based What-If counterfactual re-inference.

Re-runs model1_schedule_risk_6m.joblib (built in the ML correctness sub-project) on a
feature-level counterfactual, instead of the legacy /api/insights/whatif heuristic's fixed
point-reduction on the output score. See
docs/superpowers/specs/2026-09-18-whatif-model-rework-design.md for the frozen adjustment ->
feature mapping and why "improve_land_acquisition_pct" is explicitly unmodeled.
"""
import pandas as pd

# Same point-in-time feature contract as model_data/train_schedule_risk_6m.py — the model was
# fit on exactly this feature set/order; changing it here without retraining breaks inference.
FEATURES_SANCTION_TIME = [
    "original_cost", "log_original_cost", "orig_duration_m", "approval_to_start_lag_m",
    "sanction_year", "cost_per_month_planned", "ministry", "sector", "state", "agency",
    "scope_km", "kw_bridge", "kw_tunnel", "kw_bypass", "kw_greenfield", "kw_upgrade",
    "kw_epc", "kw_ham", "kw_bot", "kw_doubling", "kw_electrification", "kw_metro",
    "kw_pipeline", "kw_terminal",
]
FEATURES_PROGRESS = [
    "months_elapsed", "elapsed_ratio", "physical_progress", "financial_progress_pct",
    "progress_gap_pct", "months_past_orig_doc", "is_past_orig_doc",
    "cost_revision_to_date_pct", "doc_slip_to_date_m", "d_physical_progress",
    "d_expenditure", "progress_velocity_3m", "is_stalled", "snapshot_index",
]
FEATURES_ALL = FEATURES_SANCTION_TIME + FEATURES_PROGRESS
CATEGORICAL = ["ministry", "sector", "state", "agency"]

UNMODELED_SLIDERS = ["improve_land_acquisition_pct"]  # no land/ROW features exist yet


def _row_to_features(panel_row: pd.Series) -> pd.DataFrame:
    data = {f: [panel_row.get(f)] for f in FEATURES_ALL}
    X = pd.DataFrame(data)
    for col in CATEGORICAL:
        X[col] = X[col].astype(str).astype("category")
    return X


def apply_adjustments(panel_row: pd.Series, adjustments: dict) -> tuple[pd.Series, list[str]]:
    """Returns (adjusted_row, unmodeled_slider_names). Does not mutate the input row."""
    adjusted = panel_row.copy()
    unmodeled = [name for name in UNMODELED_SLIDERS if adjustments.get(name, 0)]

    pace_pct = (adjustments.get("increase_execution_pace_pct", 0) or 0) / 100
    if pace_pct:
        physical_progress = float(adjusted.get("physical_progress") or 0)
        adjusted["physical_progress"] = min(100.0, physical_progress + pace_pct * 20)
        adjusted["progress_velocity_3m"] = float(adjusted.get("progress_velocity_3m") or 0) + pace_pct * 2.0
        adjusted["d_physical_progress"] = float(adjusted.get("d_physical_progress") or 0) + pace_pct * 2.0
        gap = float(adjusted.get("progress_gap_pct") or 0)
        adjusted["progress_gap_pct"] = gap * (1 - 0.5 * pace_pct)
        if pace_pct > 0.3:
            adjusted["is_stalled"] = 0

    cost_pct = (adjustments.get("reduce_cost_escalation_pct", 0) or 0) / 100
    if cost_pct:
        revision = float(adjusted.get("cost_revision_to_date_pct") or 0)
        adjusted["cost_revision_to_date_pct"] = revision * (1 - cost_pct)

    return adjusted, unmodeled


def run_whatif_v2(model, panel_row: pd.Series, adjustments: dict) -> dict:
    baseline_X = _row_to_features(panel_row)
    adjusted_row, unmodeled = apply_adjustments(panel_row, adjustments)
    adjusted_X = _row_to_features(adjusted_row)

    baseline_proba = float(model.predict_proba(baseline_X)[0, 1])
    projected_proba = float(model.predict_proba(adjusted_X)[0, 1])

    result = {
        "baseline_probability_6m": baseline_proba,
        "projected_probability_6m": projected_proba,
        "delta": projected_proba - baseline_proba,
        "unmodeled_adjustments": unmodeled,
    }
    if unmodeled:
        result["note"] = (
            f"{', '.join(unmodeled)} not modeled — no land/ROW feature data exists yet "
            "(blocked on PAIMANA-CRIP integration); these sliders had no effect on this result."
        )
    return result
