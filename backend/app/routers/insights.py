"""AI Insights endpoints — what-if, similar projects, model performance."""
from fastapi import APIRouter, HTTPException
import pandas as pd
import numpy as np
from .. import main, schemas
from ..services import scoring, whatif_v2
from ..feature_labels import FEATURE_LABELS

router = APIRouter(prefix="/api/insights", tags=["insights"])


@router.post("/whatif", response_model=schemas.WhatIfResult)
def what_if_simulator(req: schemas.WhatIfRequest):
    """Returns: Risk score/delay months after adjustments."""
    latest = scoring.latest_risk_scores()
    latest_panel = scoring.latest_panel()

    risk_row = latest[latest["uid"] == req.uid]
    panel_row = latest_panel[latest_panel["uid"] == req.uid]

    if risk_row.empty or panel_row.empty:
        raise HTTPException(status_code=404, detail="Project not found")

    risk_row = risk_row.iloc[0]
    panel_row = panel_row.iloc[0]

    original_risk = float(risk_row["risk_score"])
    original_delay = int(risk_row.get("slip_months_pred", 18))

    # Simple simulator: adjust risk based on slider impacts
    adj = req.adjustments
    pace_pct = adj.get("increase_execution_pace_pct", 0) / 100
    land_pct = adj.get("improve_land_acquisition_pct", 0) / 100
    cost_pct = adj.get("reduce_cost_escalation_pct", 0) / 100

    # Reduce risk score by adjustments (linear approximation)
    risk_reduction = (pace_pct * 15 + land_pct * 20 + cost_pct * 10)
    projected_risk = max(0, original_risk - risk_reduction)

    # Reduce delay similarly
    delay_reduction = (pace_pct * 6 + land_pct * 8)
    projected_delay = max(0, original_delay - int(delay_reduction))

    return schemas.WhatIfResult(
        original_risk_score=original_risk,
        projected_risk_score=projected_risk,
        delta=projected_risk - original_risk,
        original_delay_months=original_delay,
        projected_delay_months=projected_delay,
        delay_delta=projected_delay - original_delay,
    )


@router.post("/whatif-v2", response_model=schemas.WhatIfV2Result)
def what_if_simulator_v2(req: schemas.WhatIfRequest):
    """Returns: model-based counterfactual — re-runs model1_schedule_risk_6m on adjusted
    features instead of applying a fixed point-reduction to the output score (see /whatif).
    Additive: does not replace /whatif, which the frontend still calls."""
    model = main.models.get("model1_schedule_risk_6m")
    if model is None:
        raise HTTPException(status_code=503, detail="model1_schedule_risk_6m not loaded")

    latest_panel = scoring.latest_panel()
    panel_row = latest_panel[latest_panel["uid"] == req.uid]
    if panel_row.empty:
        raise HTTPException(status_code=404, detail="Project not found")

    result = whatif_v2.run_whatif_v2(model, panel_row.iloc[0], req.adjustments)
    return schemas.WhatIfV2Result(**result)


@router.get("/prospective-risk/{uid}", response_model=schemas.ProspectiveRiskResult)
def get_prospective_risk(uid: str):
    """Returns: model1_schedule_risk_6m's own probability that this project crosses its
    schedule threshold within 6 months, with no adjustments applied (the baseline case of
    whatif-v2). This is the model built in the ML correctness sub-project — not currently
    surfaced anywhere else in the API."""
    model = main.models.get("model1_schedule_risk_6m")
    if model is None:
        raise HTTPException(status_code=503, detail="model1_schedule_risk_6m not loaded")

    latest_panel = scoring.latest_panel()
    panel_row = latest_panel[latest_panel["uid"] == uid]
    if panel_row.empty:
        raise HTTPException(status_code=404, detail="Project not found")

    row = panel_row.iloc[0]
    if int(row.get("is_past_orig_doc", 0)) == 1:
        return schemas.ProspectiveRiskResult(
            applicable=False,
            probability_6m=None,
            note="Project is already past its original completion date — the 6-month "
                 "crossing forecast does not apply to projects that have already crossed.",
        )

    result = whatif_v2.run_whatif_v2(model, row, {})
    return schemas.ProspectiveRiskResult(
        applicable=True,
        probability_6m=result["baseline_probability_6m"],
        note=None,
    )


@router.get("/similar-projects/{uid}", response_model=schemas.SimilarProjectList)
def get_similar_projects(uid: str, limit: int = 5):
    """Returns: Similar projects for benchmarking."""
    latest = scoring.latest_risk_scores()
    target = latest[latest["uid"] == uid]

    if target.empty:
        return schemas.SimilarProjectList(projects=[])

    target = target.iloc[0]
    target_sector = target["sector"]

    # Find same-sector projects
    same_sector = latest[latest["sector"] == target_sector].copy()
    same_sector = same_sector[same_sector["uid"] != uid]
    same_sector = same_sector.nlargest(limit, "risk_score")

    projects = [
        schemas.SimilarProject(
            uid=row["uid"],
            project_name=row["project_name"],
            ministry=row["ministry"],
            state=row["state"],
            risk_score=float(row["risk_score"]),
            risk_tier=row["risk_tier"],
        )
        for _, row in same_sector.iterrows()
    ]

    return schemas.SimilarProjectList(projects=projects)


@router.get("/top-risk-factors", response_model=schemas.RiskFactorList)
def get_top_risk_factors():
    """Returns: Global risk factor importance."""
    if main.shap_global is None or main.shap_global.empty:
        return schemas.RiskFactorList(factors=[])

    shap = main.shap_global.copy()
    shap["mean_importance"] = (shap["mean_abs_shap_time"] + shap["mean_abs_shap_cost"]) / 2
    shap = shap.nlargest(5, "mean_importance")

    factors = [
        schemas.RiskFactor(
            factor=FEATURE_LABELS.get(row["feature"], row["feature"]),
            share_pct=float(row["mean_importance"] * 10),  # scale for display
        )
        for _, row in shap.iterrows()
    ]

    return schemas.RiskFactorList(factors=factors)


# Features computed/derived from raw CUF fields (ratios, deltas, elapsed-time math, date-derived
# flags, keyword flags parsed from project name) as opposed to a raw field reported directly on
# the CUF form. Used to report what share of the model's signal is "free" (from raw fields alone)
# vs. requires the engineered feature pipeline.
ENGINEERED_FEATURES = {
    "elapsed_ratio", "progress_gap_pct", "cost_revision_to_date_pct", "doc_slip_to_date_m",
    "months_past_orig_doc", "months_elapsed", "log_original_cost", "cost_per_month_planned",
    "progress_velocity_3m", "d_physical_progress", "d_expenditure", "snapshot_index",
    "approval_to_start_lag_m", "sanction_year", "is_stalled", "is_past_orig_doc",
    "financial_progress_pct",
    "kw_bridge", "kw_tunnel", "kw_bypass", "kw_greenfield", "kw_upgrade", "kw_epc", "kw_ham",
    "kw_bot", "kw_doubling", "kw_electrification", "kw_metro", "kw_pipeline", "kw_terminal",
}


@router.get("/shap-global", response_model=schemas.GlobalSHAP)
def get_shap_global():
    """Returns: Global SHAP importance for both models."""
    if main.shap_global is None or main.shap_global.empty:
        return schemas.GlobalSHAP(time_model=[], cost_model=[], cuf_signal_pct=0)

    shap = main.shap_global.copy()

    def top_features(sort_col):
        top = shap.nlargest(6, sort_col)
        return [
            schemas.GlobalSHAPFeature(
                feature=row["feature"],
                label=FEATURE_LABELS.get(row["feature"], row["feature"]),
                mean_abs_shap=float(row[sort_col]),
                source="engineered" if row["feature"] in ENGINEERED_FEATURES else "cuf",
            )
            for _, row in top.iterrows()
        ]

    # Share of total SHAP importance (time model) coming from raw CUF fields, not engineered ones.
    total_importance = shap["mean_abs_shap_time"].sum()
    cuf_importance = shap[~shap["feature"].isin(ENGINEERED_FEATURES)]["mean_abs_shap_time"].sum()
    cuf_signal_pct = round(float(cuf_importance / total_importance * 100), 1) if total_importance > 0 else 0

    return schemas.GlobalSHAP(
        time_model=top_features("mean_abs_shap_time"),
        cost_model=top_features("mean_abs_shap_cost"),
        cuf_signal_pct=cuf_signal_pct,
    )
