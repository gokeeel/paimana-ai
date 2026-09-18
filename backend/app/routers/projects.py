"""Projects list and detail endpoints — CSV/pandas driven."""
import os

from fastapi import APIRouter, Query
import pandas as pd
from .. import main, schemas
from ..services import scoring, db_projects
from ..feature_labels import SHAP_TO_REASON, FEATURE_LABELS

router = APIRouter(prefix="/api/projects", tags=["projects"])

# Proof-of-concept flag for the DB layer cutover (list endpoint only) — see
# docs/superpowers/specs/2026-09-18-db-cutover-poc-design.md. Off by default: every other
# endpoint, and this one unless explicitly flagged, reads pandas/CSV exactly as before.
PROJECTS_LIST_FROM_DB = os.environ.get("PROJECTS_LIST_FROM_DB", "").lower() in ("1", "true", "yes")


@router.get("", response_model=schemas.ProjectList)
def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    sort_by: str = Query("risk_score", pattern="^(risk_score|original_cost|physical_progress|project_name)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    ministry: str = None,
    sector: str = None,
    state: str = None,
    risk_tier: str = None,
    cost_min: float = None,
    cost_max: float = None,
    search: str = None,
):
    """Returns: Paginated, filterable, sortable project list."""
    if PROJECTS_LIST_FROM_DB:
        result = db_projects.list_projects_from_db(
            page=page, page_size=page_size, sort_by=sort_by, sort_order=sort_order,
            ministry=ministry, sector=sector, state=state, risk_tier=risk_tier,
            cost_min=cost_min, cost_max=cost_max, search=search,
        )
        projects = [schemas.ProjectItem(**row) for row in result["rows"]]
        return schemas.ProjectList(total=result["total"], page=page, page_size=page_size, projects=projects)

    latest = scoring.latest_risk_scores().copy()
    if latest.empty:
        return schemas.ProjectList(total=0, page=page, page_size=page_size, projects=[])

    # revised_cost lives only in panel_df, not risk_scores_df — merge it in
    latest_panel = scoring.latest_panel()
    latest = pd.merge(latest, latest_panel[["uid", "revised_cost"]], on="uid", how="left")

    # Apply standard filters
    latest = scoring.apply_common_filters(
        latest, ministry=ministry, sector=sector, state=state, risk_tier=risk_tier,
        cost_min=cost_min, cost_max=cost_max
    )

    # Search filter
    if search:
        search_lower = search.lower()
        latest = latest[
            latest["project_name"].str.lower().str.contains(search_lower, na=False) |
            latest["uid"].astype(str).str.contains(search, na=False)
        ]

    # Sort
    ascending = sort_order == "asc"
    latest = latest.sort_values(by=sort_by, ascending=ascending)

    total = len(latest)
    start = (page - 1) * page_size
    end = start + page_size
    page_data = latest.iloc[start:end]

    projects = [
        schemas.ProjectItem(
            uid=row["uid"],
            project_name=row["project_name"],
            ministry=row["ministry"],
            sector=row["sector"],
            state=row["state"],
            original_cost=float(row["original_cost"] or 0),
            revised_cost=float(row["revised_cost"] or 0),
            physical_progress=float(row["physical_progress"] or 0),
            risk_score=float(row["risk_score"]),
            risk_tier=row["risk_tier"],
            last_updated=row["report_month"],
        )
        for _, row in page_data.iterrows()
    ]

    return schemas.ProjectList(total=total, page=page, page_size=page_size, projects=projects)


@router.get("/{uid}", response_model=schemas.ProjectDetail)
def get_project_detail(uid: str):
    """Returns: Full project detail for drawer panel."""
    latest = scoring.latest_risk_scores()
    latest_panel = scoring.latest_panel()

    risk_row = latest[latest["uid"] == uid]
    if risk_row.empty:
        return None

    risk_row = risk_row.iloc[0]
    panel_row = latest_panel[latest_panel["uid"] == uid]
    if panel_row.empty:
        return None

    panel_row = panel_row.iloc[0]

    # Get SHAP drivers
    key_drivers = []
    if not main.shap_top50.empty:
        shap_row = main.shap_top50[main.shap_top50["uid"] == uid]
        if not shap_row.empty:
            shap_row = shap_row.iloc[0]
            for i in range(1, 6):
                feat_col = f"driver_{i}_feature"
                shap_col = f"driver_{i}_shap"
                if feat_col in shap_row.index and pd.notna(shap_row[feat_col]):
                    feature_name = shap_row[feat_col]
                    shap_value = float(shap_row[shap_col]) if pd.notna(shap_row[shap_col]) else 0.0
                    label = FEATURE_LABELS.get(feature_name, feature_name)
                    key_drivers.append(schemas.RiskDriver(
                        feature=feature_name,
                        label=label,
                        shap_value=shap_value,
                    ))

    status = scoring.classify_status(
        int(panel_row.get("is_stalled", 0) or 0),
        int(panel_row.get("is_past_orig_doc", 0) or 0),
    )

    return schemas.ProjectDetail(
        uid=uid,
        project_name=risk_row["project_name"],
        ministry=risk_row["ministry"],
        sector=risk_row["sector"],
        state=risk_row["state"],
        agency=panel_row.get("agency", ""),
        original_cost=float(risk_row.get("original_cost", 0) or 0),
        revised_cost=float(panel_row.get("revised_cost", 0) or 0),
        latest_cost=float(risk_row.get("latest_cost", 0) or 0),
        expenditure=float(panel_row.get("expenditure", 0) or 0),
        physical_progress=float(risk_row.get("physical_progress", 0) or 0),
        financial_progress_pct=float(panel_row.get("financial_progress_pct", 0) or 0),
        approval_date=panel_row.get("approval_date", ""),
        start_date=panel_row.get("start_date", ""),
        orig_doc=panel_row.get("orig_doc", ""),
        revised_doc=panel_row.get("revised_doc", ""),
        risk_score=float(risk_row["risk_score"]),
        risk_score_delta_1m=float(risk_row.get("risk_score_delta", 0) or 0),
        risk_tier=risk_row["risk_tier"],
        slip_prob=float(risk_row.get("slip_prob", 0) or 0),
        cost_prob=float(risk_row.get("cost_prob", 0) or 0),
        slip_months_pred=int(risk_row.get("slip_months_pred", 0) or 0),
        cost_q50_pred=float(risk_row.get("cost_q50_pred", 0) or 0),
        cost_q90_pred=float(risk_row.get("cost_q90_pred", 0) or 0),
        months_elapsed=int(panel_row.get("months_elapsed", 0) or 0),
        orig_duration_m=int(panel_row.get("orig_duration_m", 0) or 0),
        elapsed_ratio=float(panel_row.get("elapsed_ratio", 0) or 0),
        is_past_orig_doc=int(panel_row.get("is_past_orig_doc", 0) or 0),
        months_past_orig_doc=int(panel_row.get("months_past_orig_doc", 0) or 0),
        cost_revision_to_date_pct=float(panel_row.get("cost_revision_to_date_pct", 0) or 0),
        doc_slip_to_date_m=float(panel_row.get("doc_slip_to_date_m", 0) or 0),
        is_stalled=int(panel_row.get("is_stalled", 0) or 0),
        progress_gap_pct=float(panel_row.get("progress_gap_pct", 0) or 0),
        key_risk_drivers=key_drivers,
        status=status,
    )


@router.get("/{uid}/history", response_model=schemas.ProjectHistory)
def get_project_history(uid: str):
    """Returns: Time series of this project across available months."""
    if main.panel_df is None or main.panel_df.empty:
        return schemas.ProjectHistory(uid=uid, months=[], physical_progress=[],
                                      financial_progress_pct=[], risk_score=[],
                                      expenditure=[], latest_cost=[])

    panel_history = main.panel_df[main.panel_df["uid"] == uid].copy()
    if panel_history.empty:
        return schemas.ProjectHistory(uid=uid, months=[], physical_progress=[],
                                      financial_progress_pct=[], risk_score=[],
                                      expenditure=[], latest_cost=[])

    panel_history = panel_history.sort_values("report_month")

    # Get risk scores for this project
    risk_history = main.risk_scores_df[main.risk_scores_df["uid"] == uid] if main.risk_scores_df is not None else pd.DataFrame()

    # Merge to get all data
    history = pd.merge(panel_history[["uid", "report_month", "physical_progress",
                                       "financial_progress_pct", "expenditure", "latest_cost"]],
                       risk_history[["uid", "report_month", "risk_score"]],
                       on=["uid", "report_month"], how="left")

    # Forward-fill from a real prior score (reasonable once multiple months exist), but
    # never zero-fill: a month with no computed risk score is "unknown", not "zero risk".
    history["risk_score"] = history["risk_score"].fillna(method="ffill")

    return schemas.ProjectHistory(
        uid=uid,
        months=history["report_month"].tolist(),
        physical_progress=history["physical_progress"].fillna(0).tolist(),
        financial_progress_pct=history["financial_progress_pct"].fillna(0).tolist(),
        risk_score=[None if pd.isna(v) else float(v) for v in history["risk_score"]],
        expenditure=history["expenditure"].fillna(0).tolist(),
        latest_cost=history["latest_cost"].fillna(0).tolist(),
    )
