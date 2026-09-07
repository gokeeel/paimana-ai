"""Officer-facing Portfolio / Overview endpoints — CSV/pandas driven."""
from fastapi import APIRouter
import pandas as pd
from .. import main, schemas
from ..services import scoring

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


@router.get("/summary", response_model=schemas.PortfolioSummary)
def get_summary():
    """Returns: metric cards (total projects, revised cost, cumulative expenditure,
    projects at risk) + month-over-month deltas."""
    if main.risk_scores_df is None or main.risk_scores_df.empty:
        return schemas.PortfolioSummary(
            report_month="", prev_month="", total_projects=0,
            total_projects_delta_pct=0, revised_cost_lakh_cr=0,
            revised_cost_delta_pct=0, cumulative_expenditure_lakh_cr=0,
            expenditure_delta_pct=0, projects_at_risk=0,
            projects_at_risk_delta_pct=0, risk_distribution={}
        )

    months = sorted(main.risk_scores_df["report_month"].unique())
    if len(months) == 0:
        return schemas.PortfolioSummary(
            report_month="", prev_month="", total_projects=0,
            total_projects_delta_pct=0, revised_cost_lakh_cr=0,
            revised_cost_delta_pct=0, cumulative_expenditure_lakh_cr=0,
            expenditure_delta_pct=0, projects_at_risk=0,
            projects_at_risk_delta_pct=0, risk_distribution={}
        )

    latest_month = months[-1]
    prev_month = months[-2] if len(months) >= 2 else None

    latest = main.risk_scores_df[main.risk_scores_df["report_month"] == latest_month]
    prev = main.risk_scores_df[main.risk_scores_df["report_month"] == prev_month] if prev_month else None

    total_current = len(latest)
    total_prev = len(prev) if prev is not None and not prev.empty else total_current
    total_delta = ((total_current - total_prev) / total_prev * 100) if total_prev > 0 else 0

    # Get revised_cost and cumulative_expenditure from panel (must join with latest risk_scores)
    latest_panel = main.panel_df[main.panel_df["report_month"] == latest_month]
    combined = pd.merge(latest, latest_panel, on="uid", how="left", suffixes=("", "_panel"))

    revised_cost_total = combined["revised_cost"].sum() / 100000  # in lakh crore
    expenditure_total = combined["expenditure"].sum() / 100000
    revised_cost_prev = 0
    expenditure_prev = 0
    if prev is not None and not prev.empty and prev_month:
        prev_panel = main.panel_df[main.panel_df["report_month"] == prev_month]
        prev_combined = pd.merge(prev, prev_panel, on="uid", how="left", suffixes=("", "_panel"))
        revised_cost_prev = prev_combined["revised_cost"].sum() / 100000
        expenditure_prev = prev_combined["expenditure"].sum() / 100000

    revised_cost_delta = ((revised_cost_total - revised_cost_prev) / revised_cost_prev * 100) if revised_cost_prev > 0 else 0
    expenditure_delta = ((expenditure_total - expenditure_prev) / expenditure_prev * 100) if expenditure_prev > 0 else 0

    at_risk_current = len(latest[latest["risk_tier"].isin(["Amber", "Red"])])
    at_risk_prev = len(prev[prev["risk_tier"].isin(["Amber", "Red"])]) if prev is not None and not prev.empty else at_risk_current
    at_risk_delta = ((at_risk_current - at_risk_prev) / at_risk_prev * 100) if at_risk_prev > 0 else 0

    risk_dist = {
        "Red": len(latest[latest["risk_tier"] == "Red"]),
        "Amber": len(latest[latest["risk_tier"] == "Amber"]),
        "Green": len(latest[latest["risk_tier"] == "Green"]),
    }

    return schemas.PortfolioSummary(
        report_month=latest_month,
        prev_month=prev_month or "",
        total_projects=total_current,
        total_projects_delta_pct=total_delta,
        revised_cost_lakh_cr=revised_cost_total,
        revised_cost_delta_pct=revised_cost_delta,
        cumulative_expenditure_lakh_cr=expenditure_total,
        expenditure_delta_pct=expenditure_delta,
        projects_at_risk=at_risk_current,
        projects_at_risk_delta_pct=at_risk_delta,
        risk_distribution=risk_dist,
    )


@router.get("/changes", response_model=schemas.PortfolioChanges)
def get_changes():
    """Returns: What Changed This Month — derived from panel data month-over-month.

    Because risk_scores.csv contains only the latest scored month, we compute
    all signals from panel.csv which covers 20+ months.
    """
    EMPTY = schemas.PortfolioChanges(
        moved_to_high_risk=0, newly_at_risk=0, stalled_overdue=0,
        improved=0, new_cost_escalation=0,
    )

    if main.panel_df is None or main.panel_df.empty:
        return EMPTY

    months = sorted(main.panel_df["report_month"].unique())

    # Stalled + overdue can be computed from a single month
    latest_month = months[-1]
    latest_panel = main.panel_df[main.panel_df["report_month"] == latest_month]
    stalled_overdue = int(len(
        latest_panel[(latest_panel["is_stalled"] == 1) & (latest_panel["is_past_orig_doc"] == 1)]
    ))

    # All other signals need a previous month
    if len(months) < 2:
        return schemas.PortfolioChanges(
            moved_to_high_risk=0, newly_at_risk=0,
            stalled_overdue=stalled_overdue, improved=0, new_cost_escalation=0,
        )

    prev_month = months[-2]
    prev_panel = main.panel_df[main.panel_df["report_month"] == prev_month]

    cols = ["uid", "is_stalled", "is_past_orig_doc",
            "cost_revision_to_date_pct", "physical_progress"]
    merged = pd.merge(
        latest_panel[cols], prev_panel[cols],
        on="uid", how="inner", suffixes=("_curr", "_prev")
    )

    if merged.empty:
        return schemas.PortfolioChanges(
            moved_to_high_risk=0, newly_at_risk=0,
            stalled_overdue=stalled_overdue, improved=0, new_cost_escalation=0,
        )

    # "Newly stalled" — was not stalled last month, is stalled now
    newly_stalled = int(len(
        merged[(merged["is_stalled_prev"] == 0) & (merged["is_stalled_curr"] == 1)]
    ))

    # "Newly past deadline" — crossed original completion date this month
    newly_overdue = int(len(
        merged[(merged["is_past_orig_doc_prev"] == 0) & (merged["is_past_orig_doc_curr"] == 1)]
    ))

    # "New cost escalation" — crossed the 20% cost revision threshold
    new_cost_esc = int(len(
        merged[
            (merged["cost_revision_to_date_pct_prev"] <= 20) &
            (merged["cost_revision_to_date_pct_curr"] > 20)
        ]
    ))

    # "Improved" — physical progress advanced > 5 percentage points
    improved = int(len(
        merged[(merged["physical_progress_curr"] - merged["physical_progress_prev"]) > 5]
    ))

    return schemas.PortfolioChanges(
        moved_to_high_risk=newly_stalled,
        newly_at_risk=newly_overdue,
        stalled_overdue=stalled_overdue,
        improved=improved,
        new_cost_escalation=new_cost_esc,
    )


@router.get("/top-riskiest", response_model=schemas.RiskyProjectList)
def get_top_riskiest(
    limit: int = 5,
    ministry: str = None,
    sector: str = None,
    state: str = None,
    risk_tier: str = None,
):
    """Returns: Top N projects by risk_score, filterable."""
    df = scoring.latest_risk_scores().copy()
    if df.empty:
        return schemas.RiskyProjectList(projects=[])

    df = scoring.apply_common_filters(df, ministry=ministry, sector=sector,
                                      state=state, risk_tier=risk_tier)
    df = df.nlargest(limit, "risk_score")

    projects = [
        schemas.RiskyProject(
            uid=row["uid"],
            project_name=row["project_name"],
            ministry=row["ministry"],
            state=row["state"],
            risk_score=float(row["risk_score"]),
            risk_score_delta_1m=float(row["risk_score_delta"] or 0),
            risk_tier=row["risk_tier"],
        )
        for _, row in df.iterrows()
    ]
    return schemas.RiskyProjectList(projects=projects)


@router.get("/sector-distribution", response_model=schemas.SectorDistribution)
def get_sector_distribution():
    """Returns: Project count by sector."""
    latest = scoring.latest_risk_scores()
    if latest.empty:
        return schemas.SectorDistribution(sectors=[])

    sector_counts = latest.groupby("sector").size().reset_index(name="count")
    sector_counts = sector_counts.sort_values("count", ascending=False)

    # Collapse sectors with <50 projects into "Others"
    major = sector_counts[sector_counts["count"] >= 50]
    others_count = sector_counts[sector_counts["count"] < 50]["count"].sum()
    if others_count > 0:
        major = pd.concat([major, pd.DataFrame({"sector": ["Others"], "count": [others_count]})],
                          ignore_index=True)

    sectors = [
        schemas.SectorCount(sector=row["sector"], count=int(row["count"]))
        for _, row in major.iterrows()
    ]
    return schemas.SectorDistribution(sectors=sectors)


@router.get("/risk-trend", response_model=schemas.RiskTrend)
def get_risk_trend():
    """Returns: Time series of cost overrun risk % and time overrun risk %."""
    if main.panel_df is None or main.panel_df.empty:
        return schemas.RiskTrend(months=[], cost_overrun_risk_pct=[], time_overrun_risk_pct=[])

    months_list = sorted(main.panel_df["report_month"].unique())
    cost_risk_pcts = []
    time_risk_pcts = []

    for month in months_list:
        month_data = main.panel_df[main.panel_df["report_month"] == month]
        total = len(month_data)
        if total == 0:
            cost_risk_pcts.append(0)
            time_risk_pcts.append(0)
            continue

        # Cost overrun: cost_revision_to_date_pct > 20
        cost_risk = len(month_data[month_data["cost_revision_to_date_pct"] > 20]) / total * 100
        # Time overrun: is_past_orig_doc == 1
        time_risk = len(month_data[month_data["is_past_orig_doc"] == 1]) / total * 100

        cost_risk_pcts.append(cost_risk)
        time_risk_pcts.append(time_risk)

    return schemas.RiskTrend(
        months=months_list,
        cost_overrun_risk_pct=cost_risk_pcts,
        time_overrun_risk_pct=time_risk_pcts,
    )


@router.get("/map-data", response_model=schemas.MapData)
def get_map_data():
    """Returns: State-wise project count for India choropleth.

    Strategy:
    - Single-state rows → mapped directly (with name normalisation).
    - Multi-States rows → split-credit: each constituent state gets 1/N of
      the project (fractional credits accumulated, then rounded at output).
    - PAN India / Offshore → returned as special_categories, not on the map.
    """
    latest = scoring.latest_risk_scores()
    if latest.empty:
        return schemas.MapData(states=[], unmapped_count=0,
                               multi_state_count=0, special_categories=[])

    # Name normalisation: data value → GeoJSON st_nm
    STATE_NAME_MAP = {
        "Jammu and Kashmir":                    "Jammu & Kashmir",
        "Ladakh":                               "Jammu & Kashmir",
        "Arunachal Pradesh":                    "Arunanchal Pradesh",
        "Delhi":                                "NCT of Delhi",
        "Andaman & Nicobar":                    "Andaman & Nicobar Island",
        "Dadra & Nagar Haveli and Daman & Diu": "Dadara & Nagar Havelli",
    }

    SPECIAL = {"PAN India", "Offshore"}

    # Fractional credits per geo-name (float, rounded at the end)
    credit: dict[str, float] = {}
    special_counts: dict[str, int] = {}
    multi_state_count = 0

    def normalise(name: str) -> str:
        return STATE_NAME_MAP.get(name.strip(), name.strip())

    for _, row in latest.iterrows():
        state = str(row.get("state", "") or "").strip()

        # Special categories — PAN India / Offshore
        if state in SPECIAL:
            special_counts[state] = special_counts.get(state, 0) + 1
            continue

        # Multi-state: "Multi-States (State A, State B, ...)"
        if state.startswith("Multi-States"):
            multi_state_count += 1
            # Extract the part inside the outer parentheses
            start = state.find("(")
            end = state.rfind(")")
            if start != -1 and end != -1:
                inner = state[start + 1:end]
                parts = [p.strip() for p in inner.split(",") if p.strip()]
                if parts:
                    share = 1.0 / len(parts)
                    for part in parts:
                        geo = normalise(part)
                        credit[geo] = credit.get(geo, 0.0) + share
            continue

        # Single state
        geo = normalise(state)
        credit[geo] = credit.get(geo, 0.0) + 1.0

    states = []
    for geo_name, frac in credit.items():
        lat, lng = scoring.STATE_CENTROIDS.get(geo_name, (0, 0))
        states.append(schemas.StateMapPoint(
            state=geo_name,
            count=round(frac),   # round fractional credits to nearest int
            lat=lat,
            lng=lng,
        ))

    special_categories = [
        schemas.SpecialCategory(label=k, count=v)
        for k, v in sorted(special_counts.items(), key=lambda x: -x[1])
    ]

    total_special = sum(special_counts.values())

    # ── Ministry distribution ──────────────────────────────────────────────
    # Short display names for the tight side panel
    MINISTRY_SHORT = {
        "Ministry of Road Transport & Highways":          "Roads & Highways",
        "Ministry of Railways":                           "Railways",
        "Ministry of Coal":                               "Coal",
        "Ministry of Petroleum & Natural Gas":            "Petroleum & Gas",
        "Ministry of Power":                              "Power",
        "Ministry of Housing & Urban Affairs":            "Housing & Urban",
        "Department of Water Resources, River Development & GR": "Water Resources",
        "Ministry of Health & Family Welfare":            "Health",
        "Department of Telecommunications":               "Telecom",
        "Department of Higher Education":                 "Education",
        "Ministry of Steel":                              "Steel",
        "Ministry of Civil Aviation":                     "Civil Aviation",
        "Ministry of Ports, Shipping and Waterways":      "Ports & Shipping",
        "Ministry of Labour and Employment":              "Labour",
        "Ministry of Mines":                              "Mines",
        "Department of Sports":                           "Sports",
    }

    min_counts = latest.groupby("ministry").size().reset_index(name="count") \
                       .sort_values("count", ascending=False)

    ministries = [
        schemas.MapMinistry(
            ministry=row["ministry"],
            short_name=MINISTRY_SHORT.get(row["ministry"], row["ministry"]),
            count=int(row["count"]),
        )
        for _, row in min_counts.iterrows()
    ]

    return schemas.MapData(
        states=states,
        unmapped_count=total_special,
        multi_state_count=multi_state_count,
        special_categories=special_categories,
        ministries=ministries,
    )


@router.get("/ai-insight", response_model=schemas.AIInsight)
def get_ai_insight():
    """Returns: AI-generated insight text."""
    latest = scoring.latest_risk_scores()
    latest_panel = scoring.latest_panel()

    if latest.empty or latest_panel.empty:
        return schemas.AIInsight(
            text="No data available.",
            highlight_terms=[],
            link_action="",
        )

    # High probability of time overrun: slip_prob > 0.8
    high_slip = latest[latest["slip_prob"] > 0.8]
    num_high_slip = len(high_slip)

    if num_high_slip == 0:
        return schemas.AIInsight(
            text="All projects currently show low risk of time overrun.",
            highlight_terms=[],
            link_action="",
        )

    # Top 2 sectors among those projects
    top_sectors = high_slip["sector"].value_counts().head(2)
    sector_str = " and ".join(top_sectors.index.tolist())

    # Potential savings: sum of cost_q90_pred (lakh crore)
    cost_merged = pd.merge(high_slip[["uid", "cost_q90_pred"]],
                          latest_panel[["uid", "original_cost"]],
                          on="uid", how="left")
    potential_savings = cost_merged["cost_q90_pred"].sum()

    text = (
        f"{num_high_slip} projects show a high probability of time overrun in the next 6 months, "
        f"primarily in the {sector_str} sectors. Early intervention could potentially save "
        f"₹ {potential_savings:,.0f} crore in cost escalation."
    )

    return schemas.AIInsight(
        text=text,
        highlight_terms=[str(num_high_slip), "time overrun", sector_str, f"₹ {potential_savings:,.0f} crore"],
        link_action="view_high_risk_projects",
    )
