"""Alerts endpoints — CSV/pandas driven."""
from fastapi import APIRouter, Query
import pandas as pd
from .. import main, schemas
from ..services import scoring

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("", response_model=schemas.AlertList)
def list_alerts(
    page: int = Query(1, ge=1),
    page_size: int = Query(8, ge=1, le=50),
):
    """Returns: Paginated alert table."""
    latest = scoring.latest_risk_scores().copy()
    if latest.empty:
        empty_summary = schemas.AlertSummary(
            rapidly_deteriorating=0, newly_at_risk=0, stalled_overdue=0,
            high_cost_escalation=0, rapidly_deteriorating_delta=0,
            newly_at_risk_delta=0, stalled_overdue_delta=0, high_cost_escalation_delta=0
        )
        return schemas.AlertList(total=0, page=page, page_size=page_size, summary=empty_summary, alerts=[])

    prior = scoring.prior_month_risk_scores()
    latest_panel = scoring.latest_panel()

    alerts_list = []

    # Normalise pre-computed alert_type strings from risk_scores.csv to our display labels
    ALERT_TYPE_NORMALISE = {
        "Rapidly Deteriorating": "Rapidly Deteriorating",
        "Newly At Risk":         "Newly at Risk",
        "Newly at Risk":         "Newly at Risk",
        "Stalled and Overdue":   "Stalled / Overdue",
        "Stalled / Overdue":     "Stalled / Overdue",
        "High Cost Escalation Risk": "High Cost Escalation Risk",
    }

    for _, row in latest.iterrows():
        panel_row = latest_panel[latest_panel["uid"] == row["uid"]]
        is_stalled = int(panel_row.iloc[0]["is_stalled"]) if not panel_row.empty else 0
        is_past    = int(panel_row.iloc[0]["is_past_orig_doc"]) if not panel_row.empty else 0

        # 1. Use pre-computed alert_type from risk_scores pipeline if available
        raw_alert = row.get("alert_type", None)
        if raw_alert and not (isinstance(raw_alert, float) and pd.isna(raw_alert)):
            alert_t = ALERT_TYPE_NORMALISE.get(str(raw_alert).strip(), str(raw_alert).strip())
        else:
            # 2. Fallback: derive from signals
            if (row.get("risk_score_delta", 0) or 0) > 15:
                alert_t = "Rapidly Deteriorating"
            elif (row.get("cost_prob", 0) or 0) > 0.75:
                alert_t = "High Cost Escalation Risk"
            elif is_stalled and is_past:
                alert_t = "Stalled / Overdue"
            else:
                alert_t = ""

        if alert_t:
            alerts_list.append({
                "uid": row["uid"],
                "project_name": row["project_name"],
                "ministry": row["ministry"],
                "state": row["state"],
                "alert_type": alert_t,
                "risk_score": row["risk_score"],
                "risk_score_delta_1m": row.get("risk_score_delta", 0) or 0,
                "report_month": row["report_month"],
                "cost_prob": row.get("cost_prob", 0) or 0,
            })

    alerts_df = pd.DataFrame(alerts_list)
    if alerts_df.empty:
        empty_summary = schemas.AlertSummary(
            rapidly_deteriorating=0, newly_at_risk=0, stalled_overdue=0,
            high_cost_escalation=0, rapidly_deteriorating_delta=0,
            newly_at_risk_delta=0, stalled_overdue_delta=0, high_cost_escalation_delta=0
        )
        return schemas.AlertList(total=0, page=page, page_size=page_size, summary=empty_summary, alerts=[])

    alerts_df = alerts_df.sort_values("report_month", ascending=False)
    total = len(alerts_df)

    summary = schemas.AlertSummary(
        rapidly_deteriorating=len(alerts_df[alerts_df["alert_type"] == "Rapidly Deteriorating"]),
        newly_at_risk=len(alerts_df[alerts_df["alert_type"] == "Newly at Risk"]),
        stalled_overdue=len(alerts_df[alerts_df["alert_type"] == "Stalled / Overdue"]),
        high_cost_escalation=len(alerts_df[alerts_df["alert_type"] == "High Cost Escalation Risk"]),
        rapidly_deteriorating_delta=0, newly_at_risk_delta=0, stalled_overdue_delta=0,
        high_cost_escalation_delta=0,
    )

    start = (page - 1) * page_size
    end = start + page_size
    page_data = alerts_df.iloc[start:end]

    alerts = [
        schemas.AlertItem(
            uid=row["uid"],
            project_name=row["project_name"],
            project_id=row["uid"],
            ministry=row["ministry"],
            state=row["state"],
            alert_type=row["alert_type"],
            risk_score=float(row["risk_score"]),
            risk_score_delta_1m=float(row["risk_score_delta_1m"]),
            key_reason=scoring.get_key_reason(row["uid"], latest_panel),
            alert_date=row["report_month"],
            recommended_action=scoring.get_recommended_action(
                row["risk_score"], row["alert_type"], row["cost_prob"]
            ),
        )
        for _, row in page_data.iterrows()
    ]

    return schemas.AlertList(total=total, page=page, page_size=page_size, summary=summary, alerts=alerts)


@router.get("/distribution", response_model=schemas.AlertDistribution)
def get_alert_distribution():
    """Returns: Donut chart data — uses pre-computed alert_type from risk_scores."""
    latest = scoring.latest_risk_scores()
    if latest.empty:
        return schemas.AlertDistribution(total=0, segments=[])

    latest_panel = scoring.latest_panel()

    ALERT_TYPE_NORMALISE = {
        "Rapidly Deteriorating":     "Rapidly Deteriorating",
        "Newly At Risk":             "Newly at Risk",
        "Newly at Risk":             "Newly at Risk",
        "Stalled and Overdue":       "Stalled / Overdue",
        "Stalled / Overdue":         "Stalled / Overdue",
        "High Cost Escalation Risk": "High Cost Escalation Risk",
    }

    alert_types = []
    for _, row in latest.iterrows():
        raw = row.get("alert_type", None)
        if raw and not (isinstance(raw, float) and pd.isna(raw)):
            alert_t = ALERT_TYPE_NORMALISE.get(str(raw).strip(), str(raw).strip())
        else:
            # fallback signals
            if (row.get("risk_score_delta", 0) or 0) > 15:
                alert_t = "Rapidly Deteriorating"
            elif (row.get("cost_prob", 0) or 0) > 0.75:
                alert_t = "High Cost Escalation Risk"
            else:
                # check stalled/overdue via panel
                panel_row = latest_panel[latest_panel["uid"] == row["uid"]]
                is_stalled = int(panel_row.iloc[0]["is_stalled"]) if not panel_row.empty else 0
                is_past    = int(panel_row.iloc[0]["is_past_orig_doc"]) if not panel_row.empty else 0
                alert_t = "Stalled / Overdue" if is_stalled and is_past else ""
        if alert_t:
            alert_types.append(alert_t)

    counts = pd.Series(alert_types).value_counts().to_dict()
    total = sum(counts.values())

    segments = [
        schemas.AlertDistributionSegment(
            type=k, count=v, pct=(v/total*100) if total > 0 else 0
        )
        for k, v in sorted(counts.items(), key=lambda x: x[1], reverse=True)
    ]

    return schemas.AlertDistribution(total=total, segments=segments)


@router.get("/lifecycle-risk", response_model=schemas.LifecycleRisk)
def get_lifecycle_risk():
    """Returns: Project count by lifecycle stage (time elapsed %) × risk tier.

    Stages are defined by months_elapsed / orig_duration_m × 100:
      Early      0 – 25%
      Quarter   25 – 50%
      Midway    50 – 75%
      Late      75 – 100%
      Overrun   > 100%   (already past original schedule)

    This shows officers where in the project lifecycle risk concentrates.
    """
    latest = scoring.latest_risk_scores()
    latest_panel = scoring.latest_panel()
    if latest.empty or latest_panel.empty:
        return schemas.LifecycleRisk(stages=[])

    merged = pd.merge(
        latest[["uid", "risk_tier"]],
        latest_panel[["uid", "months_elapsed", "orig_duration_m"]],
        on="uid", how="left",
    )

    # Compute elapsed % safely
    merged["orig_duration_m"] = pd.to_numeric(merged["orig_duration_m"], errors="coerce").fillna(0)
    merged["months_elapsed"]  = pd.to_numeric(merged["months_elapsed"],  errors="coerce").fillna(0)
    merged["elapsed_pct"] = (
        merged["months_elapsed"] / merged["orig_duration_m"].replace(0, float("nan")) * 100
    ).clip(0, 500).fillna(0)

    BINS   = [0, 25, 50, 75, 100, 500]
    LABELS = ["Early (0–25%)", "Quarter (25–50%)", "Midway (50–75%)", "Late (75–100%)", "Overrun (>100%)"]

    merged["stage"] = pd.cut(merged["elapsed_pct"], bins=BINS, labels=LABELS, right=True)

    result = (
        merged.groupby(["stage", "risk_tier"], observed=True)
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )

    stages = []
    for label in LABELS:
        row = result[result["stage"] == label]
        if row.empty:
            stages.append(schemas.LifecycleStage(stage=label, green=0, amber=0, red=0, total=0))
            continue
        r = row.iloc[0]
        green = int(r.get("Green", 0))
        amber = int(r.get("Amber", 0))
        red   = int(r.get("Red", 0))
        stages.append(schemas.LifecycleStage(
            stage=label, green=green, amber=amber, red=red,
            total=green + amber + red,
        ))

    return schemas.LifecycleRisk(stages=stages)


@router.get("/trend", response_model=schemas.AlertTrend)
def get_alert_trend():
    """Returns: 6-month alert trend — computed entirely from panel_df.

    risk_scores_df only has one month, so we derive all four signals from
    panel.csv which has 21 months of history.

    Signal definitions (panel-based):
      rapidly_deteriorating  — projects newly stalled this month (was 0, now 1)
      newly_at_risk          — projects newly past original deadline
      stalled_overdue        — currently both stalled AND past deadline
      high_cost_escalation   — cost_revision_to_date_pct > 40%
    """
    if main.panel_df is None or main.panel_df.empty:
        return schemas.AlertTrend(months=[], rapidly_deteriorating=[], newly_at_risk=[],
                                  stalled_overdue=[], high_cost_escalation=[])

    all_months = sorted(main.panel_df["report_month"].unique())
    months = all_months[-6:]
    rd, nar, so, hce = [], [], [], []

    for month in months:
        mp = main.panel_df[main.panel_df["report_month"] == month]

        # Stalled + overdue (single-month signal)
        so.append(int(len(mp[(mp["is_stalled"] == 1) & (mp["is_past_orig_doc"] == 1)])))

        # High cost escalation: crossed 40% cost revision threshold
        hce.append(int(len(mp[mp["cost_revision_to_date_pct"] > 40])))

        # Month-over-month signals
        midx = all_months.index(month)
        if midx == 0:
            rd.append(0)
            nar.append(0)
        else:
            prev_month = all_months[midx - 1]
            pp = main.panel_df[main.panel_df["report_month"] == prev_month]

            cols = ["uid", "is_stalled", "is_past_orig_doc"]
            merged = pd.merge(mp[cols], pp[cols], on="uid", how="inner",
                              suffixes=("_curr", "_prev"))

            # Rapidly deteriorating: newly stalled (was 0 → now 1)
            rd.append(int(len(merged[
                (merged["is_stalled_prev"] == 0) & (merged["is_stalled_curr"] == 1)
            ])))

            # Newly at risk: crossed original deadline this month
            nar.append(int(len(merged[
                (merged["is_past_orig_doc_prev"] == 0) & (merged["is_past_orig_doc_curr"] == 1)
            ])))

    return schemas.AlertTrend(months=months, rapidly_deteriorating=rd, newly_at_risk=nar,
                              stalled_overdue=so, high_cost_escalation=hce)
