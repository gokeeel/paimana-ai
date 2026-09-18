"""DB-backed GET /api/projects (list) proof-of-concept — filters, sort, pagination, search
against a seeded SQLite DB, independent of whether the PROJECTS_LIST_FROM_DB flag is on."""
from pathlib import Path

from backend.app.db.models import Base
from backend.app.db.seed import main as seed_main
from backend.app.services.db_projects import list_projects_from_db

REPO_ROOT = Path(__file__).resolve().parents[2]
PANEL_CSV = REPO_ROOT / "model_data" / "panel.csv"
RISK_SCORES_CSV = REPO_ROOT / "model_data" / "risk_scores.csv"
MODEL_DATA_DIR = REPO_ROOT / "model_data"


def _seed(test_engine, db_session):
    Base.metadata.create_all(test_engine)
    seed_main(
        panel_csv_path=str(PANEL_CSV), risk_scores_csv_path=str(RISK_SCORES_CSV),
        model_data_dir=str(MODEL_DATA_DIR), session=db_session,
    )


def test_pagination_and_total(test_engine, db_session):
    _seed(test_engine, db_session)
    page1 = list_projects_from_db(page=1, page_size=5, sort_by="risk_score", sort_order="desc", session=db_session)
    assert page1["total"] > 5
    assert len(page1["rows"]) == 5
    page2 = list_projects_from_db(page=2, page_size=5, sort_by="risk_score", sort_order="desc", session=db_session)
    assert {r["uid"] for r in page1["rows"]}.isdisjoint({r["uid"] for r in page2["rows"]})


def test_sort_by_risk_score_desc_is_actually_sorted(test_engine, db_session):
    _seed(test_engine, db_session)
    result = list_projects_from_db(page=1, page_size=20, sort_by="risk_score", sort_order="desc", session=db_session)
    scores = [r["risk_score"] for r in result["rows"]]
    assert scores == sorted(scores, reverse=True)


def test_sort_by_project_name_asc(test_engine, db_session):
    _seed(test_engine, db_session)
    result = list_projects_from_db(page=1, page_size=20, sort_by="project_name", sort_order="asc", session=db_session)
    names = [r["project_name"] for r in result["rows"]]
    assert names == sorted(names)


def test_risk_tier_filter_returns_only_that_tier(test_engine, db_session):
    _seed(test_engine, db_session)
    result = list_projects_from_db(page=1, page_size=50, sort_by="risk_score", sort_order="desc", risk_tier="Red", session=db_session)
    assert len(result["rows"]) > 0
    assert all(r["risk_tier"] == "Red" for r in result["rows"])


def test_cost_range_filter(test_engine, db_session):
    _seed(test_engine, db_session)
    result = list_projects_from_db(page=1, page_size=50, sort_by="risk_score", sort_order="desc", cost_min=1000, cost_max=5000, session=db_session)
    assert all(1000 <= r["original_cost"] <= 5000 for r in result["rows"])


def test_search_matches_project_name_case_insensitive(test_engine, db_session):
    _seed(test_engine, db_session)
    all_rows = list_projects_from_db(page=1, page_size=50, sort_by="risk_score", sort_order="desc", session=db_session)
    target_name = all_rows["rows"][0]["project_name"]
    fragment = target_name.split()[0] if target_name else None
    if not fragment:
        return  # nothing to search for, skip rather than assert on empty data
    result = list_projects_from_db(page=1, page_size=50, sort_by="risk_score", sort_order="desc", search=fragment.upper(), session=db_session)
    assert any(fragment.lower() in r["project_name"].lower() for r in result["rows"])


def test_no_results_returns_empty_not_error(test_engine, db_session):
    _seed(test_engine, db_session)
    result = list_projects_from_db(page=1, page_size=10, sort_by="risk_score", sort_order="desc", ministry="__no_such_ministry__", session=db_session)
    assert result == {"total": 0, "rows": []} or (result["total"] == 0 and result["rows"] == [])
