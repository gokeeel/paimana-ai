from pathlib import Path

from backend.app.db.models import Base, ModelVersion, Prediction

REPO_ROOT = Path(__file__).resolve().parents[2]
PANEL_CSV = REPO_ROOT / "model_data" / "panel.csv"
RISK_SCORES_CSV = REPO_ROOT / "model_data" / "risk_scores.csv"
MODEL_DATA_DIR = REPO_ROOT / "model_data"

MODEL_FILE_STEMS = [
    "model1_slippage_clf", "model1_slippage_reg",
    "model2_cost_clf", "model2_cost_q50", "model2_cost_q90",
]


def test_seed_predictions(test_engine, db_session):
    from backend.app.db.seed import seed_model_versions, seed_predictions, seed_projects_and_snapshots

    Base.metadata.create_all(test_engine)
    seed_projects_and_snapshots(db_session, str(PANEL_CSV))

    model_count = seed_model_versions(db_session, str(MODEL_DATA_DIR))
    assert model_count == 5
    assert db_session.query(ModelVersion).count() == 5
    names = {m.name for m in db_session.query(ModelVersion).all()}
    assert names == set(MODEL_FILE_STEMS)

    import csv
    with open(RISK_SCORES_CSV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    pred_count = seed_predictions(db_session, str(RISK_SCORES_CSV))
    assert pred_count == len(rows)
    assert db_session.query(Prediction).count() == len(rows)

    one = db_session.query(Prediction).filter_by(uid=rows[0]["uid"]).first()
    assert one is not None
    assert one.risk_tier == rows[0]["risk_tier"]
