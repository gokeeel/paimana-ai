from sqlalchemy import inspect

from backend.app.db.models import Base

EXPECTED_TABLES = {
    "projects", "project_snapshots", "progress_snapshots", "predictions",
    "model_versions", "ingestion_runs", "alerts", "revisions",
    "data_quality_checks", "milestones", "land_row", "clearances",
    "tenders", "pmg_issues", "evidence_documents", "interventions",
}


def test_all_16_tables_registered():
    table_names = set(Base.metadata.tables.keys())
    assert table_names == EXPECTED_TABLES


def test_create_all_succeeds(test_engine):
    Base.metadata.create_all(test_engine)
    inspector = inspect(test_engine)
    actual = set(inspector.get_table_names())
    assert EXPECTED_TABLES.issubset(actual)


def test_project_snapshot_unique_constraint(test_engine, db_session):
    from backend.app.db.models import Project, ProjectSnapshot

    Base.metadata.create_all(test_engine)
    db_session.add(Project(uid="1", project_name="Test", agency="A", ministry="M", sector="S", state="ST"))
    db_session.commit()
    db_session.add(ProjectSnapshot(uid="1", report_month="2026-01", raw_row={}))
    db_session.commit()
    db_session.add(ProjectSnapshot(uid="1", report_month="2026-01", raw_row={}))
    import pytest
    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError):
        db_session.commit()
