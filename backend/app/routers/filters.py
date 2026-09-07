"""Filters endpoint — dropdown options."""
from fastapi import APIRouter
from .. import main, schemas
from ..services import scoring

router = APIRouter(prefix="/api/filters", tags=["filters"])


@router.get("", response_model=schemas.FilterOptions)
def get_filters():
    """Returns: All available filter options for dropdowns."""
    latest = scoring.latest_risk_scores()
    latest_panel = scoring.latest_panel()

    if latest.empty:
        return schemas.FilterOptions(
            ministries=[], sectors=[], states=[], risk_tiers=[], alert_types=[],
            report_months=[], cost_range={"min": 0, "max": 0}
        )

    ministries = sorted(latest["ministry"].dropna().unique().tolist())
    sectors = sorted(latest["sector"].dropna().unique().tolist())
    states = sorted(latest["state"].dropna().unique().tolist())
    risk_tiers = sorted(latest["risk_tier"].dropna().unique().tolist())
    alert_types = ["Rapidly Deteriorating", "Newly at Risk", "Stalled / Overdue", "High Cost Escalation Risk"]
    report_months = sorted(main.risk_scores_df["report_month"].unique().tolist()) if main.risk_scores_df is not None else []

    if latest_panel is not None and not latest_panel.empty:
        cost_min = latest_panel["original_cost"].min()
        cost_max = latest_panel["original_cost"].max()
    else:
        cost_min = 0
        cost_max = 0

    return schemas.FilterOptions(
        ministries=ministries,
        sectors=sectors,
        states=states,
        risk_tiers=risk_tiers,
        alert_types=alert_types,
        report_months=report_months,
        cost_range={"min": float(cost_min), "max": float(cost_max)},
    )
