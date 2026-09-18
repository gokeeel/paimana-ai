"""One runnable check for the point-in-time label-construction logic in
train_schedule_risk_6m.py — independent of what the real panel.csv shows.

Run: python model_data/tests/test_schedule_risk_labeling.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_schedule_risk_6m import build_labels  # noqa: E402

REQUIRED_COLS = {
    "uid": "x", "original_cost": 1.0, "log_original_cost": 0.0, "orig_duration_m": 12,
    "approval_to_start_lag_m": 0, "sanction_year": 2024, "cost_per_month_planned": 1.0,
    "ministry": "M", "sector": "S", "state": "ST", "agency": "A", "scope_km": 1.0,
    "kw_bridge": 0, "kw_tunnel": 0, "kw_bypass": 0, "kw_greenfield": 0, "kw_upgrade": 0,
    "kw_epc": 0, "kw_ham": 0, "kw_bot": 0, "kw_doubling": 0, "kw_electrification": 0,
    "kw_metro": 0, "kw_pipeline": 0, "kw_terminal": 0, "months_elapsed": 0,
    "elapsed_ratio": 0.0, "physical_progress": 0.0, "financial_progress_pct": 0.0,
    "progress_gap_pct": 0.0, "months_past_orig_doc": 0.0, "cost_revision_to_date_pct": 0.0,
    "doc_slip_to_date_m": 0.0, "d_physical_progress": 0.0, "d_expenditure": 0.0,
    "progress_velocity_3m": 0.0, "is_stalled": 0, "snapshot_index": 0,
}


def _rows(uid, months, past_due_flags):
    out = []
    for m, pd_flag in zip(months, past_due_flags):
        row = dict(REQUIRED_COLS)
        row.update(uid=uid, report_month=m, is_past_orig_doc=pd_flag)
        out.append(row)
    return out


def test_crossing_within_horizon_labels_1():
    # t=2024-01 not past due; becomes past due at 2024-04 (within 6mo window)
    rows = _rows("A", ["2024-01", "2024-02", "2024-03", "2024-04"], [0, 0, 0, 1])
    df = pd.DataFrame(rows)
    labeled = build_labels(df, horizon=6)
    row = labeled[(labeled["uid"] == "A") & (labeled["report_month"] == "2024-01")]
    assert len(row) == 1
    assert row.iloc[0]["y_schedule_risk_6m"] == 1


def test_full_coverage_no_crossing_labels_0():
    # 7 months of coverage (t + 6 fully reached), never crosses
    months = [f"2024-{m:02d}" for m in range(1, 8)]
    rows = _rows("B", months, [0] * 7)
    df = pd.DataFrame(rows)
    labeled = build_labels(df, horizon=6)
    row = labeled[(labeled["uid"] == "B") & (labeled["report_month"] == "2024-01")]
    assert len(row) == 1
    assert row.iloc[0]["y_schedule_risk_6m"] == 0


def test_censored_before_horizon_is_dropped():
    # only 2 months of future coverage — can't confirm it stays 0 through month 6
    rows = _rows("C", ["2024-01", "2024-02", "2024-03"], [0, 0, 0])
    df = pd.DataFrame(rows)
    labeled = build_labels(df, horizon=6)
    row = labeled[(labeled["uid"] == "C") & (labeled["report_month"] == "2024-01")]
    assert len(row) == 0


def test_already_past_due_row_excluded():
    rows = _rows("D", ["2024-01", "2024-02"], [1, 1])
    df = pd.DataFrame(rows)
    labeled = build_labels(df, horizon=6)
    assert len(labeled[labeled["uid"] == "D"]) == 0


if __name__ == "__main__":
    test_crossing_within_horizon_labels_1()
    test_full_coverage_no_crossing_labels_0()
    test_censored_before_horizon_is_dropped()
    test_already_past_due_row_excluded()
    print("OK: all schedule-risk labeling checks passed")
