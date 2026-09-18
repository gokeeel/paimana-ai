from pathlib import Path

from backend.app.db.models import Base, Project, ProjectSnapshot, ProgressSnapshot

REPO_ROOT = Path(__file__).resolve().parents[2]
PANEL_CSV = REPO_ROOT / "model_data" / "panel.csv"


def test_seed_projects_and_snapshots(test_engine, db_session):
    from backend.app.db.seed import seed_projects_and_snapshots

    Base.metadata.create_all(test_engine)
    counts = seed_projects_and_snapshots(db_session, str(PANEL_CSV))

    import csv
    with open(PANEL_CSV, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    unique_uids = {r["uid"] for r in rows}

    assert counts["projects"] == len(unique_uids)
    assert counts["project_snapshots"] == len(rows)
    assert counts["progress_snapshots"] == len(rows)
    assert db_session.query(Project).count() == len(unique_uids)
    assert db_session.query(ProjectSnapshot).count() == len(rows)
    assert db_session.query(ProgressSnapshot).count() == len(rows)

    one = db_session.query(ProjectSnapshot).first()
    assert one.raw_row is not None
    assert "kw_bridge" in one.raw_row
