"""Pydantic response schemas — all officer-facing endpoint shapes."""
from typing import Optional, List
from pydantic import BaseModel


# Portfolio / Overview
class PortfolioSummary(BaseModel):
    report_month: str
    prev_month: str
    total_projects: int
    total_projects_delta_pct: float
    revised_cost_lakh_cr: float
    revised_cost_delta_pct: float
    cumulative_expenditure_lakh_cr: float
    expenditure_delta_pct: float
    projects_at_risk: int
    projects_at_risk_delta_pct: float
    risk_distribution: dict  # {"red": count, "amber": count, "green": count}


class PortfolioChanges(BaseModel):
    moved_to_high_risk: int       # panel: newly stalled (was not stalled, now is)
    newly_at_risk: int             # panel: newly past original deadline
    stalled_overdue: int           # panel: currently stalled AND past deadline
    improved: int                  # panel: physical progress improved > 5pp vs prev month
    new_cost_escalation: int       # panel: crossed >20% cost revision threshold


class RiskyProject(BaseModel):
    uid: str
    project_name: str
    ministry: str
    state: str
    risk_score: float
    risk_score_delta_1m: float
    risk_tier: str


class RiskyProjectList(BaseModel):
    projects: List[RiskyProject]


class SectorCount(BaseModel):
    sector: str
    count: int


class SectorDistribution(BaseModel):
    sectors: List[SectorCount]


class RiskTrend(BaseModel):
    months: List[str]
    cost_overrun_risk_pct: List[float]
    time_overrun_risk_pct: List[float]


class StateMapPoint(BaseModel):
    state: str
    count: int        # integer for single-state; fractional multi-state credit rounded
    lat: float
    lng: float

class SpecialCategory(BaseModel):
    label: str        # "PAN India", "Offshore"
    count: int

class MapMinistry(BaseModel):
    ministry: str
    short_name: str
    count: int

class MapData(BaseModel):
    states: List[StateMapPoint]
    unmapped_count: int = 0
    multi_state_count: int = 0
    special_categories: List[SpecialCategory] = []
    ministries: List[MapMinistry] = []


class AIInsight(BaseModel):
    text: str
    highlight_terms: List[str]
    link_action: str


# Projects
class ProjectItem(BaseModel):
    uid: str
    project_name: str
    ministry: str
    sector: str
    state: str
    original_cost: float
    revised_cost: float
    physical_progress: float
    risk_score: float
    risk_tier: str
    last_updated: str


class ProjectList(BaseModel):
    total: int
    page: int
    page_size: int
    projects: List[ProjectItem]


class RiskDriver(BaseModel):
    feature: str
    label: str
    shap_value: float


class ProjectDetail(BaseModel):
    uid: str
    project_name: str
    ministry: str
    sector: str
    state: str
    agency: str
    original_cost: float
    revised_cost: float
    latest_cost: float
    expenditure: float
    physical_progress: float
    financial_progress_pct: float
    approval_date: str
    start_date: str
    orig_doc: str
    revised_doc: str
    risk_score: float
    risk_score_delta_1m: float
    risk_tier: str
    slip_prob: float
    cost_prob: float
    slip_months_pred: int
    cost_q50_pred: float
    cost_q90_pred: float
    months_elapsed: int
    orig_duration_m: int
    elapsed_ratio: float
    is_past_orig_doc: int
    months_past_orig_doc: int
    cost_revision_to_date_pct: float
    doc_slip_to_date_m: float
    is_stalled: int
    progress_gap_pct: float
    key_risk_drivers: List[RiskDriver]
    status: str


class ProjectHistoryPoint(BaseModel):
    month: str
    physical_progress: float
    financial_progress_pct: float
    risk_score: float
    expenditure: float
    latest_cost: float


class ProjectHistory(BaseModel):
    uid: str
    months: List[str]
    physical_progress: List[float]
    financial_progress_pct: List[float]
    risk_score: List[Optional[float]]  # null where no risk score was computed for that month — never fabricate 0
    expenditure: List[float]
    latest_cost: List[float]


class SHAPFeature(BaseModel):
    feature: str
    label: str
    value: Optional[str]
    shap_value: float
    source: str


class ProjectSHAP(BaseModel):
    uid: str
    base_value: float
    features: List[SHAPFeature]


# Alerts
class AlertItem(BaseModel):
    uid: str
    project_name: str
    project_id: str
    ministry: str
    state: str
    alert_type: str
    risk_score: float
    risk_score_delta_1m: float
    key_reason: str
    alert_date: str
    recommended_action: str


class AlertSummary(BaseModel):
    rapidly_deteriorating: int
    newly_at_risk: int
    stalled_overdue: int
    high_cost_escalation: int
    rapidly_deteriorating_delta: int
    newly_at_risk_delta: int
    stalled_overdue_delta: int
    high_cost_escalation_delta: int


class AlertList(BaseModel):
    total: int
    page: int
    page_size: int
    summary: AlertSummary
    alerts: List[AlertItem]


class AlertDistributionSegment(BaseModel):
    type: str
    count: int
    pct: float


class AlertDistribution(BaseModel):
    total: int
    segments: List[AlertDistributionSegment]


class AlertTrend(BaseModel):
    months: List[str]
    rapidly_deteriorating: List[int]
    newly_at_risk: List[int]
    stalled_overdue: List[int]
    high_cost_escalation: List[int]


class LifecycleStage(BaseModel):
    stage: str        # e.g. "Early (0-25%)"
    green: int
    amber: int
    red: int
    total: int


class LifecycleRisk(BaseModel):
    stages: List[LifecycleStage]


# Analytics
class RiskDistributionSegment(BaseModel):
    tier: str
    count: int
    pct: float


class RiskDistribution(BaseModel):
    total: int
    segments: List[RiskDistributionSegment]


class ProjectStatus(BaseModel):
    total: int
    on_track: dict  # {"count": int, "pct": float}
    delayed: dict
    stalled: dict


class CostProgressTrend(BaseModel):
    months: List[str]
    revised_cost_lakh_cr: List[float]
    expenditure_lakh_cr: List[float]


class MinistryCount(BaseModel):
    ministry: str
    count: int


class MinistryDistribution(BaseModel):
    ministries: List[MinistryCount]


# Analytics — deep-dive schemas
class SectorRiskRow(BaseModel):
    sector: str
    green: int
    amber: int
    red: int
    total: int
    red_pct: float

class SectorRiskBreakdown(BaseModel):
    rows: List[SectorRiskRow]

class ProgressRiskRow(BaseModel):
    bucket: str       # "0-20", "20-40", etc.
    green: int
    amber: int
    red: int
    total: int

class ProgressRiskBreakdown(BaseModel):
    rows: List[ProgressRiskRow]

class SlipBucket(BaseModel):
    label: str
    count: int

class SlipDistribution(BaseModel):
    buckets: List[SlipBucket]

class CostOverrunRow(BaseModel):
    bucket: str
    green: int
    amber: int
    red: int
    total: int

class CostOverrunBreakdown(BaseModel):
    rows: List[CostOverrunRow]


# AI Insights
class WhatIfRequest(BaseModel):
    uid: str
    adjustments: dict  # {"increase_execution_pace_pct": 20, ...}


class WhatIfResult(BaseModel):
    original_risk_score: float
    projected_risk_score: float
    delta: float
    original_delay_months: int
    projected_delay_months: int
    delay_delta: int


class WhatIfV2Result(BaseModel):
    """Model-based counterfactual — re-runs model1_schedule_risk_6m.joblib on adjusted
    features, rather than applying a fixed point-reduction to the output score."""
    baseline_probability_6m: float
    projected_probability_6m: float
    delta: float
    unmodeled_adjustments: List[str] = []
    note: Optional[str] = None


class ProspectiveRiskResult(BaseModel):
    """model1_schedule_risk_6m's own baseline probability, no adjustments applied."""
    applicable: bool
    probability_6m: Optional[float] = None
    note: Optional[str] = None


class SimilarProject(BaseModel):
    uid: str
    project_name: str
    ministry: str
    state: str
    risk_score: float
    risk_tier: str


class SimilarProjectList(BaseModel):
    projects: List[SimilarProject]


class RiskFactor(BaseModel):
    factor: str
    share_pct: float


class RiskFactorList(BaseModel):
    factors: List[RiskFactor]


class GlobalSHAPFeature(BaseModel):
    feature: str
    label: str
    mean_abs_shap: float
    source: str


class GlobalSHAP(BaseModel):
    time_model: List[GlobalSHAPFeature]
    cost_model: List[GlobalSHAPFeature]
    cuf_signal_pct: float


# Filters
class FilterOptions(BaseModel):
    ministries: List[str]
    sectors: List[str]
    states: List[str]
    risk_tiers: List[str]
    alert_types: List[str]
    report_months: List[str]
    cost_range: dict  # {"min": float, "max": float}


# Analyst / jury-facing schemas (expose ML internals)
class ModelComparisonRow(BaseModel):
    target: str
    model: str
    roc_auc: Optional[str] = None
    pr_auc: Optional[str] = None
    precision_at_top10: Optional[str] = None
    other: Optional[str] = None


class FeatureImportanceRow(BaseModel):
    feature: str
    label: str
    mean_abs_shap_time: float
    mean_abs_shap_cost: float
