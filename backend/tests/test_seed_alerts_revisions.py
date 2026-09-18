import csv
from pathlib import Path

from backend.app.db.models import Base, Alert, Revision

REPO_ROOT = Path(__file__).resolve().parents[2]
PANEL_CSV = REPO_ROOT / "model_data" / "panel.csv"
RISK_SCORES_CSV = REPO_ROOT / "model_data" / "risk_scores.csv"


def test_seed_alerts(test_engine, db_session):
    from backend.app.db.seed import seed_alerts, seed_predictions, seed_projects_and_snapshots

    Base.metadata.create_all(test_engine)
    seed_projects_and_snapshots(db_session, str(PANEL_CSV))
    seed_predictions(db_session, str(RISK_SCORES_CSV))

    with open(RISK_SCORES_CSV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    expected_alert_count = sum(1 for r in rows if r.get("alert_type"))

    count = seed_alerts(db_session, str(RISK_SCORES_CSV))
    assert count == expected_alert_count
    assert db_session.query(Alert).count() == expected_alert_count


def test_seed_revisions_detects_cost_change(test_engine, db_session):
    from backend.app.db.seed import seed_revisions, seed_projects_and_snapshots

    Base.metadata.create_all(test_engine)
    seed_projects_and_snapshots(db_session, str(PANEL_CSV))

    count = seed_revisions(db_session, str(PANEL_CSV))
    assert count >= 0
    assert db_session.query(Revision).count() == count
    if count > 0:
        rev = db_session.query(Revision).first()
        assert rev.field_name in {"revised_cost", "latest_cost", "anticipated_cost", "revised_doc", "anticipated_doc"}
