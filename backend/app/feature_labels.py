"""Feature names → human-readable labels. Single source of truth shared by
all routers (analyst.py, projects.py, insights.py, alerts.py). Lifted from
TECHNICAL_SPEC.md and inlined here so feature_labels.human_label() can be
imported by analyst.py's sys.path hack."""

FEATURE_LABELS = {
    "original_cost": "Sanctioned project cost",
    "log_original_cost": "Sanctioned project cost (log)",
    "orig_duration_m": "Original planned duration (months)",
    "approval_to_start_lag_m": "Delay between approval and start (months)",
    "sanction_year": "Year of sanction",
    "cost_per_month_planned": "Planned spend rate (₹ Cr/month)",
    "months_elapsed": "Months elapsed since start",
    "elapsed_ratio": "Time elapsed vs. planned duration",
    "physical_progress": "Physical progress (%)",
    "financial_progress_pct": "Financial progress (spend as % of sanctioned cost)",
    "progress_gap_pct": "Gap between financial and physical progress",
    "months_past_orig_doc": "Months past original completion date",
    "is_past_orig_doc": "Past original completion date",
    "cost_revision_to_date_pct": "Cost already revised upward (%)",
    "doc_slip_to_date_m": "Months already slipped from original completion",
    "d_physical_progress": "Physical progress change (month-on-month)",
    "d_expenditure": "Expenditure change (month-on-month)",
    "progress_velocity_3m": "Progress velocity (3-month rolling average)",
    "is_stalled": "Project stalled (no progress or expenditure)",
    "snapshot_index": "Number of monthly reports seen so far",
    "ministry": "Ministry / Department",
    "sector": "Infrastructure sector",
    "state": "State",
    "agency": "Implementing agency",
    "kw_bridge": "Project scope mentions 'bridge'",
    "kw_tunnel": "Project scope mentions 'tunnel'",
    "kw_bypass": "Project scope mentions 'bypass'",
    "kw_greenfield": "Greenfield project",
    "kw_upgrade": "Upgrade / widening / rehabilitation",
    "kw_epc": "EPC contract mode",
    "kw_ham": "HAM (Hybrid Annuity) mode",
    "kw_bot": "BOT / PPP mode",
    "kw_doubling": "Railway doubling / gauge conversion",
    "kw_electrification": "Electrification project",
    "kw_metro": "Metro rail project",
    "kw_pipeline": "Pipeline project",
    "kw_terminal": "Terminal project",
    "scope_km": "Project length (km)",
}

# CUF (Constrained User Feedback) fields — information an officer would
# reasonably input/edit, vs. engineered features that are computed.
CUF_FIELDS = {
    "original_cost", "ministry", "sector", "state", "agency",
    "physical_progress", "expenditure", "approval_date", "start_date",
    "orig_doc", "revised_doc",
}

# Feature → plain-English reason/explanation (for alert key reasons).
SHAP_TO_REASON = {
    "elapsed_ratio": "Time elapsed significantly exceeds planned progress",
    "cost_revision_to_date_pct": "Cost already revised upward significantly",
    "months_past_orig_doc": "Past original completion date",
    "progress_gap_pct": "Financial spend ahead of physical progress",
    "is_stalled": "No progress in last 3 months",
    "physical_progress": "Low physical completion percentage",
    "d_physical_progress": "Physical progress slowing down",
    "is_past_orig_doc": "Project past original completion date",
    "doc_slip_to_date_m": "Significant schedule slippage already recorded",
    "agency": "Historical performance of implementing agency",
    "orig_duration_m": "Originally planned for long duration",
    "financial_progress_pct": "Financial burn rate concerning",
    "kw_tunnel": "Tunnel scope adds complexity risk",
    "kw_bridge": "Bridge scope adds complexity risk",
    "approval_to_start_lag_m": "Long delay between approval and start",
}


def human_label(feature: str) -> str:
    """Return the human-readable label for a feature name, or the feature
    name itself if not in the labels dict."""
    return FEATURE_LABELS.get(feature, feature)
