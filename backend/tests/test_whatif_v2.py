"""Unit tests for the model-based What-If counterfactual logic (no FastAPI/model load needed
for the adjustment-mapping tests; the real-data smoke check lives in
model_data/whatif_v2_smoke_check.py since it needs the trained model + panel.csv)."""
import pandas as pd

from backend.app.services import whatif_v2

BASE_ROW = pd.Series({
    "original_cost": 100.0, "log_original_cost": 4.6, "orig_duration_m": 24,
    "approval_to_start_lag_m": 2, "sanction_year": 2023, "cost_per_month_planned": 4.0,
    "ministry": "M", "sector": "S", "state": "ST", "agency": "A", "scope_km": 10.0,
    "kw_bridge": 0, "kw_tunnel": 0, "kw_bypass": 0, "kw_greenfield": 0, "kw_upgrade": 0,
    "kw_epc": 0, "kw_ham": 0, "kw_bot": 0, "kw_doubling": 0, "kw_electrification": 0,
    "kw_metro": 0, "kw_pipeline": 0, "kw_terminal": 0, "months_elapsed": 12,
    "elapsed_ratio": 0.5, "physical_progress": 40.0, "financial_progress_pct": 45.0,
    "progress_gap_pct": 5.0, "months_past_orig_doc": -6.0, "is_past_orig_doc": 0,
    "cost_revision_to_date_pct": 20.0, "doc_slip_to_date_m": 0.0,
    "d_physical_progress": 1.0, "d_expenditure": 1.0, "progress_velocity_3m": 1.5,
    "is_stalled": 1, "snapshot_index": 6,
})


def test_zero_adjustment_is_a_no_op():
    adjusted, unmodeled = whatif_v2.apply_adjustments(BASE_ROW, {})
    assert adjusted.equals(BASE_ROW)
    assert unmodeled == []


def test_pace_increase_boosts_progress_and_unstalls():
    adjusted, _ = whatif_v2.apply_adjustments(BASE_ROW, {"increase_execution_pace_pct": 50})
    assert adjusted["physical_progress"] > BASE_ROW["physical_progress"]
    assert adjusted["progress_gap_pct"] < BASE_ROW["progress_gap_pct"]
    assert adjusted["is_stalled"] == 0


def test_pace_increase_never_exceeds_100_progress():
    hot_row = BASE_ROW.copy()
    hot_row["physical_progress"] = 95.0
    adjusted, _ = whatif_v2.apply_adjustments(hot_row, {"increase_execution_pace_pct": 100})
    assert adjusted["physical_progress"] <= 100.0


def test_cost_reduction_lowers_cost_revision():
    adjusted, _ = whatif_v2.apply_adjustments(BASE_ROW, {"reduce_cost_escalation_pct": 50})
    assert adjusted["cost_revision_to_date_pct"] < BASE_ROW["cost_revision_to_date_pct"]


def test_land_slider_is_always_unmodeled():
    _, unmodeled = whatif_v2.apply_adjustments(BASE_ROW, {"improve_land_acquisition_pct": 80})
    assert unmodeled == ["improve_land_acquisition_pct"]


def test_land_slider_absent_when_not_requested():
    _, unmodeled = whatif_v2.apply_adjustments(BASE_ROW, {"increase_execution_pace_pct": 20})
    assert unmodeled == []
