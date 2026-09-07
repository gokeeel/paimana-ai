"""Shared scoring/classification logic used by multiple routers."""
import pandas as pd
from typing import Optional

# State centroids (lat, lng) for India map
STATE_CENTROIDS = {
    "Andhra Pradesh": (15.91, 78.87),
    "Arunachal Pradesh": (28.22, 94.27),
    "Assam": (26.20, 92.94),
    "Bihar": (25.00, 85.00),
    "Chhattisgarh": (21.27, 81.63),
    "Chandigarh": (30.76, 76.78),
    "Dadra and Nagar Haveli and Daman and Diu": (20.19, 73.02),
    "Delhi": (28.70, 77.10),
    "Goa": (15.30, 73.83),
    "Gujarat": (22.26, 71.19),
    "Haryana": (29.06, 77.05),
    "Himachal Pradesh": (31.79, 77.10),
    "Jharkhand": (23.61, 85.27),
    "Jammu and Kashmir": (33.73, 76.57),
    "Karnataka": (15.32, 75.71),
    "Kerala": (10.85, 76.27),
    "Madhya Pradesh": (22.88, 77.70),
    "Maharashtra": (19.75, 75.71),
    "Manipur": (24.66, 93.91),
    "Meghalaya": (25.47, 91.88),
    "Mizoram": (23.81, 93.29),
    "Nagaland": (26.16, 94.56),
    "Odisha": (20.95, 85.09),
    "Punjab": (31.15, 75.34),
    "Puducherry": (12.97, 79.79),
    "Rajasthan": (27.59, 77.24),
    "Sikkim": (28.15, 88.49),
    "Tamil Nadu": (11.13, 79.26),
    "Telangana": (39.08, 77.98),
    "Tripura": (23.51, 91.56),
    "Uttarakhand": (30.07, 79.03),
    "Uttar Pradesh": (26.85, 80.91),
    "West Bengal": (24.87, 88.37),
}


def latest_panel() -> pd.DataFrame:
    """Return the latest month's rows from panel_df. Caller must have
    panel_df in app state."""
    from .. import main
    if main.panel_df is None or main.panel_df.empty:
        return pd.DataFrame()
    return main.panel_df[
        main.panel_df["report_month"] == main.panel_df["report_month"].max()
    ]


def latest_risk_scores() -> pd.DataFrame:
    """Return the latest month's rows from risk_scores_df."""
    from .. import main
    if main.risk_scores_df is None or main.risk_scores_df.empty:
        return pd.DataFrame()
    latest_month = main.risk_scores_df["report_month"].max()
    return main.risk_scores_df[main.risk_scores_df["report_month"] == latest_month]


def prior_month_risk_scores() -> Optional[pd.DataFrame]:
    """Return the prior month's risk scores, or None if only one month exists."""
    from .. import main
    if main.risk_scores_df is None or main.risk_scores_df.empty:
        return None
    months = sorted(main.risk_scores_df["report_month"].unique())
    if len(months) < 2:
        return None
    return main.risk_scores_df[main.risk_scores_df["report_month"] == months[-2]]


def classify_status(is_stalled: int, is_past_orig_doc: int) -> str:
    """Classify project status from indicator flags."""
    if is_stalled == 1:
        return "Stalled"
    if is_past_orig_doc == 1:
        return "Delayed"
    return "On Track"



def apply_common_filters(
    df: pd.DataFrame,
    ministry: Optional[str] = None,
    sector: Optional[str] = None,
    state: Optional[str] = None,
    risk_tier: Optional[str] = None,
    cost_min: Optional[float] = None,
    cost_max: Optional[float] = None,
) -> pd.DataFrame:
    """Apply standard filters to a DataFrame."""
    result = df.copy()
    if ministry:
        result = result[result["ministry"] == ministry]
    if sector:
        result = result[result["sector"] == sector]
    if state:
        result = result[result["state"] == state]
    if risk_tier:
        result = result[result["risk_tier"] == risk_tier]
    if cost_min is not None:
        result = result[result["original_cost"] >= cost_min]
    if cost_max is not None:
        result = result[result["original_cost"] <= cost_max]
    return result



def get_key_reason(uid: str, latest_panel: pd.DataFrame) -> str:
    """Top SHAP driver for this project, rendered as a plain sentence via
    templates.driver_to_sentence. Falls back through drivers 1-5 until one
    has a template; if none do, returns a generic fallback (never a raw
    feature name)."""
    from .. import main
    from ..templates import driver_to_sentence

    if main.shap_top50 is None or main.shap_top50.empty:
        return "Project flagged by risk model."

    shap_row = main.shap_top50[main.shap_top50["uid"] == uid]
    if shap_row.empty:
        return "Project flagged by risk model."
    shap_row = shap_row.iloc[0]

    panel_row = latest_panel[latest_panel["uid"] == uid]
    if panel_row.empty:
        return "Project flagged by risk model."
    panel_row = panel_row.iloc[0]

    for i in range(1, 6):
        feature = shap_row.get(f"driver_{i}_feature")
        if pd.isna(feature) if feature is not None else True:
            continue
        if feature not in panel_row.index:
            continue
        sentence = driver_to_sentence(feature, panel_row[feature])
        if sentence:
            return sentence

    return "Project flagged by risk model."


def get_recommended_action(risk_score: float, alert_type: str, cost_prob: float) -> str:
    """Determine recommended action based on risk metrics."""
    if risk_score >= 90:
        return "Escalate"
    if risk_score >= 85 and alert_type == "Rapidly Deteriorating":
        return "Prioritise"
    if alert_type == "Stalled / Overdue":
        return "Investigate"
    if cost_prob > 0.8:
        return "Analyse"
    return "Review"
