from pathlib import Path

from backend.app.db.models import (
    Base, Alert, Clearance, EvidenceDocument, Intervention, LandRow,
    Milestone, ModelVersion, PmgIssue, Prediction, Project,
    ProjectSnapshot, ProgressSnapshot, Revision, Tender,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PANEL_CSV = REPO_ROOT / "model_data" / "panel.csv"
RISK_SCORES_CSV = REPO_ROOT / "model_data" / "risk_scores.csv"
MODEL_DATA_DIR = REPO_ROOT / "model_data"

SCHEMA_ONLY_MODELS = [Milestone, LandRow, Clearance, Tender, PmgIssue, EvidenceDocument, Intervention]


def test_main_seeds_all_data_backed_tables_and_leaves_others_empty(test_engine, db_session):
    from backend.app.db.seed import main

    Base.metadata.create_all(test_engine)
    summary = main(
        panel_csv_path=str(PANEL_CSV),
        risk_scores_csv_path=str(RISK_SCORES_CSV),
        model_data_dir=str(MODEL_DATA_DIR),
        session=db_session,
    )

    assert summary["projects"] > 0
    assert summary["project_snapshots"] > 0
    assert summary["progress_snapshots"] > 0
    assert summary["predictions"] > 0
    assert summary["model_versions"] == 5
    assert summary["ingestion_runs"] == 2
    assert summary["data_quality_checks"] == 4
    assert db_session.query(Project).count() == summary["projects"]
    assert db_session.query(ProjectSnapshot).count() == summary["project_snapshots"]
    assert db_session.query(ProgressSnapshot).count() == summary["progress_snapshots"]
    assert db_session.query(Prediction).count() == summary["predictions"]
    assert db_session.query(ModelVersion).count() == 5

    for model in SCHEMA_ONLY_MODELS:
        assert db_session.query(model).count() == 0


def test_main_is_idempotent(test_engine, db_session):
    from backend.app.db.seed import main

    Base.metadata.create_all(test_engine)
    first = main(
        panel_csv_path=str(PANEL_CSV),
        risk_scores_csv_path=str(RISK_SCORES_CSV),
        model_data_dir=str(MODEL_DATA_DIR),
        session=db_session,
    )
    second = main(
        panel_csv_path=str(PANEL_CSV),
        risk_scores_csv_path=str(RISK_SCORES_CSV),
        model_data_dir=str(MODEL_DATA_DIR),
        session=db_session,
    )
    assert first == second
    assert db_session.query(Project).count() == first["projects"]
