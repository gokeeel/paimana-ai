import csv
from pathlib import Path

from backend.app.db.models import Base, Alert, Revision

REPO_ROOT = Path(__file__).resolve().parents[2]
PANEL_CSV = REPO_ROOT / "model_data" / "panel.csv"
RISK_SCORES_CSV = REPO_ROOT / "model_data" / "risk_scores.csv"


ALERT_TYPE_NORMALISE = {
    "Rapidly Deteriorating": "Rapidly Deteriorating",
    "Newly At Risk":         "Newly at Risk",
    "Newly at Risk":         "Newly at Risk",
    "Stalled and Overdue":   "Stalled / Overdue",
    "Stalled / Overdue":     "Stalled / Overdue",
    "High Cost Escalation Risk": "High Cost Escalation Risk",
}


def _expected_alert_type(row, panel_by_uid):
    # Independent re-derivation of backend/app/routers/alerts.py's normalize +
    # fallback logic, used as ground truth against seed_alerts' own copy.
    raw = (row.get("alert_type") or "").strip()
    if raw:
        return ALERT_TYPE_NORMALISE.get(raw, raw)
    delta = float(row["risk_score_delta"]) if row.get("risk_score_delta") else 0
    cost_prob = float(row["cost_prob"]) if row.get("cost_prob") else 0
    panel_row = panel_by_uid.get(row["uid"])
    is_stalled = int(float(panel_row["is_stalled"])) if panel_row and panel_row.get("is_stalled") else 0
    is_past = int(float(panel_row["is_past_orig_doc"])) if panel_row and panel_row.get("is_past_orig_doc") else 0
    if delta > 15:
        return "Rapidly Deteriorating"
    if cost_prob > 0.75:
        return "High Cost Escalation Risk"
    if is_stalled and is_past:
        return "Stalled / Overdue"
    return ""


def test_seed_alerts(test_engine, db_session):
    from backend.app.db.seed import seed_alerts, seed_predictions, seed_projects_and_snapshots

    Base.metadata.create_all(test_engine)
    seed_projects_and_snapshots(db_session, str(PANEL_CSV))
    seed_predictions(db_session, str(RISK_SCORES_CSV))

    with open(RISK_SCORES_CSV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(PANEL_CSV, encoding="utf-8") as f:
        panel_rows = list(csv.DictReader(f))
    latest_month = max(r["report_month"] for r in panel_rows)
    panel_by_uid = {r["uid"]: r for r in panel_rows if r["report_month"] == latest_month}

    expected_alert_count = sum(1 for r in rows if _expected_alert_type(r, panel_by_uid))

    count = seed_alerts(db_session, str(RISK_SCORES_CSV), str(PANEL_CSV))
    assert count == expected_alert_count
    assert db_session.query(Alert).count() == expected_alert_count


def test_seed_revisions_detects_cost_change(test_engine, db_session):
    from backend.app.db.seed import seed_revisions, seed_projects_and_snapshots

    Base.metadata.create_all(test_engine)
    seed_projects_and_snapshots(db_session, str(PANEL_CSV))

    count = seed_revisions(db_session, str(PANEL_CSV))
    assert count > 0, "Expected revisions to be detected in real data"
    assert db_session.query(Revision).count() == count

    # Positive case: Verify a known field change is correctly detected
    # uid 180100210, revised_doc changed from 12/2024 to 2/2025 between 2024-09 and 2024-10
    rev = db_session.query(Revision).filter(
        Revision.uid == "180100210",
        Revision.field_name == "revised_doc",
        Revision.effective_report_month == "2024-10",
    ).first()
    assert rev is not None, "Expected to find revision for uid 180100210, revised_doc change"
    assert rev.old_value == "12/2024", f"Expected old_value '12/2024', got '{rev.old_value}'"
    assert rev.new_value == "2/2025", f"Expected new_value '2/2025', got '{rev.new_value}'"

    # Negative case: Verify unchanged fields do NOT produce spurious revision rows
    # uid 108841, revised_cost stayed 3742.0 between 2026-06 and 2026-07 (should not create a revision)
    rev = db_session.query(Revision).filter(
        Revision.uid == "108841",
        Revision.field_name == "revised_cost",
        Revision.effective_report_month == "2026-07",
    ).first()
    assert rev is None, "Expected NO revision for uid 108841 revised_cost (unchanged field)"
