"""Analytics endpoints — CSV/pandas driven."""
from fastapi import APIRouter
import pandas as pd
from .. import main, schemas
from ..services import scoring

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview", response_model=schemas.PortfolioSummary)
def get_analytics_overview():
    """Same as portfolio/summary but for analytics page."""
    latest = scoring.latest_risk_scores()
    if latest.empty:
        return schemas.PortfolioSummary(
            report_month="", prev_month="", total_projects=0, total_projects_delta_pct=0,
            revised_cost_lakh_cr=0, revised_cost_delta_pct=0, cumulative_expenditure_lakh_cr=0,
            expenditure_delta_pct=0, projects_at_risk=0, projects_at_risk_delta_pct=0, risk_distribution={}
        )
    months = sorted(main.risk_scores_df["report_month"].unique())
    latest_month = months[-1]
    prev_month = months[-2] if len(months) >= 2 else None

    total = len(latest)
    total_prev = len(main.risk_scores_df[main.risk_scores_df["report_month"] == prev_month]) if prev_month else total
    total_delta = ((total - total_prev) / total_prev * 100) if total_prev > 0 else 0

    latest_panel = main.panel_df[main.panel_df["report_month"] == latest_month]
    combined = pd.merge(latest, latest_panel, on="uid", how="left", suffixes=("", "_panel"))

    revised_cost_total = combined["revised_cost"].sum() / 100000
    expenditure_total = combined["expenditure"].sum() / 100000
    revised_cost_delta = 0
    expenditure_delta = 0

    at_risk = len(latest[latest["risk_tier"].isin(["Amber", "Red"])])

    return schemas.PortfolioSummary(
        report_month=latest_month, prev_month=prev_month or "",
        total_projects=total, total_projects_delta_pct=total_delta,
        revised_cost_lakh_cr=revised_cost_total, revised_cost_delta_pct=revised_cost_delta,
        cumulative_expenditure_lakh_cr=expenditure_total, expenditure_delta_pct=expenditure_delta,
        projects_at_risk=at_risk, projects_at_risk_delta_pct=0,
        risk_distribution={"Red": len(latest[latest["risk_tier"] == "Red"]),
                           "Amber": len(latest[latest["risk_tier"] == "Amber"]),
                           "Green": len(latest[latest["risk_tier"] == "Green"])}
    )


@router.get("/risk-distribution", response_model=schemas.RiskDistribution)
def get_risk_distribution():
    """Returns: Risk tier distribution donut."""
    latest = scoring.latest_risk_scores()
    if latest.empty:
        return schemas.RiskDistribution(total=0, segments=[])

    total = len(latest)
    high = len(latest[latest["risk_tier"] == "Red"])
    medium = len(latest[latest["risk_tier"] == "Amber"])
    low = len(latest[latest["risk_tier"] == "Green"])

    segments = [
        schemas.RiskDistributionSegment(tier="High", count=high, pct=(high/total*100) if total > 0 else 0),
        schemas.RiskDistributionSegment(tier="Medium", count=medium, pct=(medium/total*100) if total > 0 else 0),
        schemas.RiskDistributionSegment(tier="Low", count=low, pct=(low/total*100) if total > 0 else 0),
    ]
    return schemas.RiskDistribution(total=total, segments=segments)


@router.get("/project-status", response_model=schemas.ProjectStatus)
def get_project_status():
    """Returns: On Track / Delayed / Stalled project counts."""
    latest_panel = scoring.latest_panel()
    if latest_panel.empty:
        return schemas.ProjectStatus(total=0, on_track={"count": 0, "pct": 0},
                                     delayed={"count": 0, "pct": 0}, stalled={"count": 0, "pct": 0})

    total = len(latest_panel)
    on_track = len(latest_panel[(latest_panel["is_stalled"] == 0) & (latest_panel["is_past_orig_doc"] == 0)])
    delayed = len(latest_panel[(latest_panel["is_stalled"] == 0) & (latest_panel["is_past_orig_doc"] == 1)])
    stalled = len(latest_panel[latest_panel["is_stalled"] == 1])

    return schemas.ProjectStatus(
        total=total,
        on_track={"count": on_track, "pct": (on_track/total*100) if total > 0 else 0},
        delayed={"count": delayed, "pct": (delayed/total*100) if total > 0 else 0},
        stalled={"count": stalled, "pct": (stalled/total*100) if total > 0 else 0},
    )


@router.get("/cost-progress-trend", response_model=schemas.CostProgressTrend)
def get_cost_progress_trend():
    """Returns: Cost vs expenditure over time."""
    if main.panel_df is None or main.panel_df.empty:
        return schemas.CostProgressTrend(months=[], revised_cost_lakh_cr=[], expenditure_lakh_cr=[])

    months = sorted(main.panel_df["report_month"].unique())
    revised_costs = []
    expenditures = []

    for month in months:
        month_data = main.panel_df[main.panel_df["report_month"] == month]
        revised_costs.append(month_data["revised_cost"].sum() / 100000)
        expenditures.append(month_data["expenditure"].sum() / 100000)

    return schemas.CostProgressTrend(months=months, revised_cost_lakh_cr=revised_costs,
                                     expenditure_lakh_cr=expenditures)


@router.get("/ministry-distribution", response_model=schemas.MinistryDistribution)
def get_ministry_distribution():
    """Returns: Top ministries by project count."""
    latest = scoring.latest_risk_scores()
    if latest.empty:
        return schemas.MinistryDistribution(ministries=[])

    ministry_counts = latest.groupby("ministry").size().reset_index(name="count")
    ministry_counts = ministry_counts.nlargest(5, "count")

    ministries = [
        schemas.MinistryCount(ministry=row["ministry"], count=int(row["count"]))
        for _, row in ministry_counts.iterrows()
    ]
    return schemas.MinistryDistribution(ministries=ministries)


@router.get("/sector-risk", response_model=schemas.SectorRiskBreakdown)
def get_sector_risk():
    """Returns: Sector × risk tier breakdown, sorted by Red count desc."""
    latest = scoring.latest_risk_scores()
    if latest.empty:
        return schemas.SectorRiskBreakdown(rows=[])

    grp = latest.groupby(["sector", "risk_tier"]).size().unstack(fill_value=0).reset_index()
    rows = []
    for _, r in grp.iterrows():
        green = int(r.get("Green", 0))
        amber = int(r.get("Amber", 0))
        red   = int(r.get("Red", 0))
        total = green + amber + red
        rows.append(schemas.SectorRiskRow(
            sector=r["sector"], green=green, amber=amber, red=red,
            total=total, red_pct=round(red / total * 100, 1) if total else 0,
        ))
    rows.sort(key=lambda x: -x.red)
    return schemas.SectorRiskBreakdown(rows=rows)


@router.get("/progress-risk", response_model=schemas.ProgressRiskBreakdown)
def get_progress_risk():
    """Returns: Physical progress bucket × risk tier breakdown."""
    latest = scoring.latest_risk_scores()
    if latest.empty:
        return schemas.ProgressRiskBreakdown(rows=[])

    BINS   = [0, 20, 40, 60, 80, 100]
    LABELS = ["0–20%", "20–40%", "40–60%", "60–80%", "80–100%"]

    df = latest.copy()
    df["bucket"] = pd.cut(df["physical_progress"], bins=BINS, labels=LABELS, right=True)
    grp = df.groupby(["bucket", "risk_tier"], observed=True).size().unstack(fill_value=0).reset_index()

    rows = []
    for label in LABELS:
        r = grp[grp["bucket"] == label]
        if r.empty:
            rows.append(schemas.ProgressRiskRow(bucket=label, green=0, amber=0, red=0, total=0))
            continue
        r = r.iloc[0]
        green = int(r.get("Green", 0))
        amber = int(r.get("Amber", 0))
        red   = int(r.get("Red", 0))
        rows.append(schemas.ProgressRiskRow(bucket=label, green=green, amber=amber, red=red, total=green+amber+red))
    return schemas.ProgressRiskBreakdown(rows=rows)


@router.get("/slip-distribution", response_model=schemas.SlipDistribution)
def get_slip_distribution():
    """Returns: Slip probability distribution across 4 buckets."""
    latest = scoring.latest_risk_scores()
    if latest.empty:
        return schemas.SlipDistribution(buckets=[])

    BINS   = [0, 0.25, 0.50, 0.75, 1.01]
    LABELS = ["Low (0–25%)", "Moderate (25–50%)", "High (50–75%)", "Critical (75–100%)"]

    df = latest.copy()
    df["bucket"] = pd.cut(df["slip_prob"], bins=BINS, labels=LABELS, right=True)
    counts = df["bucket"].value_counts().reindex(LABELS, fill_value=0)

    return schemas.SlipDistribution(buckets=[
        schemas.SlipBucket(label=lbl, count=int(counts[lbl])) for lbl in LABELS
    ])


@router.get("/cost-overrun-risk", response_model=schemas.CostOverrunBreakdown)
def get_cost_overrun_risk():
    """Returns: Cost revision % bucket × risk tier breakdown."""
    latest = scoring.latest_risk_scores()
    latest_panel = scoring.latest_panel()
    if latest.empty or latest_panel.empty:
        return schemas.CostOverrunBreakdown(rows=[])

    merged = pd.merge(latest[["uid", "risk_tier"]], latest_panel[["uid", "cost_revision_to_date_pct"]], on="uid", how="left")
    merged["cost_revision_to_date_pct"] = pd.to_numeric(merged["cost_revision_to_date_pct"], errors="coerce").fillna(0)

    BINS   = [-float("inf"), 0, 10, 25, 50, float("inf")]
    LABELS = ["No overrun", "< 10%", "10–25%", "25–50%", "> 50%"]

    merged["bucket"] = pd.cut(merged["cost_revision_to_date_pct"], bins=BINS, labels=LABELS, right=True)
    grp = merged.groupby(["bucket", "risk_tier"], observed=True).size().unstack(fill_value=0).reset_index()

    rows = []
    for label in LABELS:
        r = grp[grp["bucket"] == label]
        if r.empty:
            rows.append(schemas.CostOverrunRow(bucket=label, green=0, amber=0, red=0, total=0))
            continue
        r = r.iloc[0]
        green = int(r.get("Green", 0))
        amber = int(r.get("Amber", 0))
        red   = int(r.get("Red", 0))
        rows.append(schemas.CostOverrunRow(bucket=label, green=green, amber=amber, red=red, total=green+amber+red))
    return schemas.CostOverrunBreakdown(rows=rows)
