"""
PAIMANA-AI Chat — Architecture per LLM_DOC.md

Flow:
  Officer question
       │
  QUERY ROUTER (intent classifier — pandas/SQL, no LLM cost)
       │
  ┌────┴──────────────────────────────┐
  │ SIMPLE_QUERY  │ PROJECT  │ PREDICT │ WHATIF │ EXPLAIN │ REPORT │ INSTITUTIONAL │
  │   (pandas)    │ (lookup) │ (model) │(model) │ (SHAP)  │ (LLM)  │    (LLM)      │
  └────┬──────────────────────────────┘
  VERIFIED RESULT  →  Groq LLM formats final answer
       │
  Answer + Source + Confidence

Models: llama-3.3-70b-versatile  (free tier: 30 req/min, 14,400/day)
"""

import json
import os
import re
import time
from functools import lru_cache
from typing import List, Optional

import httpx
import pandas as pd
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from .. import main
from ..services import scoring
from feature_labels import FEATURE_LABELS, SHAP_TO_REASON

router = APIRouter(prefix="/api/chat", tags=["chat"])

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL   = "groq/compound-mini"

# ── Pydantic models ────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    project_uid: Optional[str] = None
    page_context: Optional[str] = "overview"   # current page officer is on


# ══════════════════════════════════════════════════════════════════════════════
# LAYER 1 — QUERY ROUTER  (zero LLM cost, instant)
# Intent classification purely from keyword + pattern matching
# ══════════════════════════════════════════════════════════════════════════════

INTENT_PATTERNS = {
    "CANNOT_ANSWER": [
        r"\bcorrupt\b", r"\bfraud\b", r"\billegal\b", r"\bcriminal\b",
        r"\bwill.*definitely\b", r"\bguarantee\b", r"\bfund diversion\b",
    ],
    "INSTITUTIONAL": [
        r"\bcuf\b", r"\bflash report\b", r"\bescalation criteria\b",
        r"\bwhat is paimana\b", r"\bwhat is ipmd\b", r"\bwhat is ocms\b",
        r"\broc.auc\b", r"\bml model\b", r"\bhow.*model.*train\b",
        r"\bdata leakage\b", r"\bpaimana monitor\b", r"\brole of ipmd\b",
        r"\bocms.*paimana\b", r"\brisk score.*mean\b", r"\binterpret.*score\b",
        r"\bslip probability.*mean\b", r"\bcost overrun probability.*mean\b",
    ],
    "ARCHETYPE": [
        r"\barchetype\b", r"\bcluster\b", r"\bpattern\b.*\brisk\b",
        r"\bcost creep\b", r"\bschedule slip\b", r"\bhigh spend\b",
    ],
    "CROSS_DIMENSIONAL": [
        r"\bboth.*cost.*time\b", r"\bboth.*risk\b", r"\bhigh.*exposure\b",
        r"\bpoor.*progress.*high.*expenditure\b", r"\bpriority.*intervention\b",
        r"\bvalue.at.risk\b",
    ],
    "DATA_QUALITY": [
        r"\binconsistent\b", r"\bmissing\b", r"\bduplicate\b", r"\banomal\b",
        r"\bsuspicious\b", r"\bapproval.*before.*start\b", r"\bstale\b",
        r"\bdata.*quality\b", r"\berror.*data\b", r"\bgap.*report\b",
    ],
    "EXPLAIN": [
        r"\bwhy is.*project\b", r"\bwhy is.*high risk\b", r"\bwhat.*driving\b",
        r"\bshap\b", r"\bdriv\b", r"\bcontribut\b", r"\bwhat changed.*risk\b",
        r"\bschedule.related\b", r"\bcost.related\b", r"\bexplain.*risk\b",
        r"\breason.*risk\b", r"\bcause.*delay\b",
    ],
    "WHATIF": [
        r"\bwhat if\b", r"\bwhat happens if\b", r"\bif.*improve\b", r"\bif.*increase\b",
        r"\bscenario\b", r"\bintervention\b", r"\bsimulat\b", r"\bimpact of\b",
    ],
    "PREDICTION": [
        r"\bpredicted delay\b", r"\bcost escalation probability\b",
        r"\bpredict\b", r"\blikely\b", r"\bprobabilit\b", r"\bforecast\b",
        r"\bexpected delay\b", r"\bwill.*overrun\b", r"\bapproach.*red\b",
        r"\bturn.*amber\b", r"\bslippage\b", r"\bslip prob\b",
    ],
    "TREND": [
        r"\btrend\b", r"\bhow.*changed\b", r"\bover.*month\b", r"\bover.*year\b",
        r"\blast.*year\b", r"\blast.*month\b", r"\bincreasing\b", r"\bdecreasing\b",
        r"\bmonth.on.month\b", r"\bhistor\b", r"\bdeteriorat\b",
    ],
    "REPORT": [
        r"\bsummar\b", r"\breport\b", r"\bbriefing\b", r"\bgenerate\b",
        r"\bprepare\b", r"\bexecutive\b", r"\bmonthly\b.*\bsituation\b",
        r"\btop 20\b", r"\bfor review\b", r"\bfor.*meeting\b",
    ],
    "COMPARISON": [
        r"\bcompare\b", r"\bvs\b", r"\bversus\b", r"\bdifference between\b",
        r"\bnhai.*nhidcl\b", r"\brailways.*roads\b", r"\bbetter.*than\b",
    ],
    "PROJECT_LOOKUP": [
        r"\bproject\b.*\b(risk score|status|progress|cost|delay|agency|ministry|completion|expenditure|stall)\b",
        r"\b(risk score|status|progress|cost|delay)\b.*\bproject\b",
        r"\bwhat is.*project\b", r"\buid\b",
    ],
    "RANKING": [
        r"\btop \d+\b", r"\bhighest\b", r"\blowest\b", r"\bmost\b", r"\bleast\b",
        r"\bbest\b", r"\bworst\b", r"\branking\b", r"\blargest\b", r"\bsmallest\b",
    ],
    "AGGREGATE": [
        r"\bhow many\b", r"\btotal\b", r"\bcount\b", r"\bnumber of\b",
        r"\bsum\b", r"\baverage\b", r"\bpercentage\b", r"\bwhat is the total\b",
        r"\bhow much\b", r"\bportfolio\b",
    ],
}

def classify_intent(question: str) -> str:
    q = question.lower()
    for intent, patterns in INTENT_PATTERNS.items():
        for p in patterns:
            if re.search(p, q):
                return intent
    return "GENERAL"


# ══════════════════════════════════════════════════════════════════════════════
# LAYER 2 — DATA TOOLS  (pandas/SQL, zero hallucination)
# ══════════════════════════════════════════════════════════════════════════════

def _safe_int(v):
    try: return int(v)
    except: return 0

def _safe_float(v):
    try: return float(v)
    except: return 0.0

def tool_portfolio_aggregate() -> dict:
    """Current portfolio numbers — the source of truth for all count/cost questions."""
    rs = main.risk_scores_df
    panel = main.panel_df
    if rs is None or rs.empty:
        return {"error": "Data not loaded"}

    latest_month = rs["report_month"].max()
    latest = rs[rs["report_month"] == latest_month]
    lp = panel[panel["report_month"] == latest_month] if panel is not None else pd.DataFrame()

    red   = len(latest[latest["risk_tier"] == "Red"])
    amber = len(latest[latest["risk_tier"] == "Amber"])
    green = len(latest[latest["risk_tier"] == "Green"])
    total = len(latest)

    result = {
        "report_month": latest_month,
        "total_projects": total,
        "red": red, "amber": amber, "green": green,
        "at_risk": red + amber,
        "at_risk_pct": round((red + amber) / total * 100, 1) if total else 0,
    }

    if not lp.empty:
        result.update({
            "revised_cost_lakh_cr": round(lp["revised_cost"].sum() / 100000, 2),
            "expenditure_lakh_cr":  round(lp["expenditure"].sum() / 100000, 2),
            "stalled":   _safe_int(lp["is_stalled"].sum()),
            "overdue":   _safe_int(lp["is_past_orig_doc"].sum()),
            "on_track":  _safe_int(((lp["is_stalled"] == 0) & (lp["is_past_orig_doc"] == 0)).sum()),
        })

    return result


def tool_top_riskiest(n: int = 10, ministry: str = None, sector: str = None,
                      state: str = None) -> list:
    """Top N projects by risk score, with optional filters."""
    df = scoring.latest_risk_scores().copy()
    if df.empty: return []
    df = scoring.apply_common_filters(df, ministry=ministry, sector=sector, state=state)
    top = df.nlargest(n, "risk_score")
    return top[["uid", "project_name", "ministry", "sector", "state",
                "risk_score", "risk_tier", "slip_prob", "cost_prob"]].to_dict("records")


def tool_ministry_stats() -> list:
    """Per-ministry project counts and risk breakdown."""
    df = scoring.latest_risk_scores()
    if df.empty: return []
    grp = df.groupby("ministry").agg(
        total=("uid", "count"),
        red=("risk_tier", lambda x: (x == "Red").sum()),
        amber=("risk_tier", lambda x: (x == "Amber").sum()),
        avg_risk=("risk_score", "mean"),
    ).reset_index().sort_values("red", ascending=False)
    grp["avg_risk"] = grp["avg_risk"].round(1)
    grp["red_pct"]  = (grp["red"] / grp["total"] * 100).round(1)
    return grp.head(17).to_dict("records")


def tool_sector_stats() -> list:
    """Per-sector risk breakdown."""
    df = scoring.latest_risk_scores()
    if df.empty: return []
    grp = df.groupby("sector").agg(
        total=("uid","count"),
        red=("risk_tier", lambda x: (x=="Red").sum()),
        amber=("risk_tier", lambda x: (x=="Amber").sum()),
        avg_risk=("risk_score","mean"),
    ).reset_index().sort_values("red", ascending=False)
    grp["avg_risk"] = grp["avg_risk"].round(1)
    grp["red_pct"]  = (grp["red"] / grp["total"] * 100).round(1)
    return grp.head(22).to_dict("records")


def tool_state_stats() -> list:
    """Per-state project counts and risk breakdown."""
    df = scoring.latest_risk_scores()
    if df.empty: return []
    grp = df.groupby("state").agg(
        total=("uid","count"),
        red=("risk_tier", lambda x: (x=="Red").sum()),
        avg_risk=("risk_score","mean"),
    ).reset_index().sort_values("red", ascending=False)
    return grp.head(20).to_dict("records")


def tool_project_lookup(query: str) -> list:
    """Search projects by name substring."""
    df = scoring.latest_risk_scores()
    if df.empty: return []
    hits = df[df["project_name"].str.lower().str.contains(query.lower(), na=False)]
    cols = ["uid","project_name","ministry","sector","state",
            "risk_score","risk_tier","slip_prob","cost_prob","slip_months_pred"]
    return hits[cols].head(5).to_dict("records")


def tool_project_detail(uid: str) -> dict:
    """Full detail for a specific project uid."""
    rs = scoring.latest_risk_scores()
    lp = scoring.latest_panel()
    r  = rs[rs["uid"] == uid]
    p  = lp[lp["uid"] == uid]
    if r.empty: return {"error": f"Project {uid} not found"}
    r, p = r.iloc[0], (p.iloc[0] if not p.empty else pd.Series())

    shap_drivers = []
    if main.shap_top50 is not None and not main.shap_top50.empty:
        shap_row = main.shap_top50[main.shap_top50["uid"] == uid]
        if not shap_row.empty:
            shap_row = shap_row.iloc[0]
            for i in range(1, 6):
                feat = shap_row.get(f"driver_{i}_feature")
                if feat and not pd.isna(feat):
                    shap_drivers.append({
                        "feature": feat,
                        "label": FEATURE_LABELS.get(feat, feat),
                        "reason": SHAP_TO_REASON.get(feat, ""),
                        "shap_value": float(shap_row.get(f"driver_{i}_shap", 0) or 0),
                    })

    return {
        "uid": uid,
        "project_name": r.get("project_name",""),
        "ministry": r.get("ministry",""),
        "sector":   r.get("sector",""),
        "state":    r.get("state",""),
        "agency":   p.get("agency","N/A"),
        "original_cost":   _safe_float(p.get("original_cost", 0)),
        "revised_cost":    _safe_float(p.get("revised_cost", 0)),
        "expenditure":     _safe_float(p.get("expenditure", 0)),
        "physical_progress": _safe_float(r.get("physical_progress", 0)),
        "financial_progress_pct": _safe_float(p.get("financial_progress_pct", 0)),
        "risk_score":      _safe_float(r.get("risk_score", 0)),
        "risk_tier":       r.get("risk_tier",""),
        "slip_prob":       _safe_float(r.get("slip_prob", 0)),
        "cost_prob":       _safe_float(r.get("cost_prob", 0)),
        "slip_months_pred": _safe_int(r.get("slip_months_pred", 0)),
        "cost_q50_pred":   _safe_float(r.get("cost_q50_pred", 0)),
        "cost_q90_pred":   _safe_float(r.get("cost_q90_pred", 0)),
        "is_stalled":      _safe_int(p.get("is_stalled", 0)),
        "is_past_orig_doc":_safe_int(p.get("is_past_orig_doc", 0)),
        "months_past_orig_doc": _safe_float(p.get("months_past_orig_doc", 0)),
        "cost_revision_pct":   _safe_float(p.get("cost_revision_to_date_pct", 0)),
        "elapsed_ratio":   _safe_float(p.get("elapsed_ratio", 0)),
        "progress_gap":    _safe_float(p.get("progress_gap_pct", 0)),
        "approval_date":   str(p.get("approval_date","N/A")),
        "start_date":      str(p.get("start_date","N/A")),
        "orig_doc":        str(p.get("orig_doc","N/A")),
        "revised_doc":     str(p.get("revised_doc","N/A")),
        "shap_drivers":    shap_drivers,
    }


def tool_stalled_projects(ministry: str = None, sector: str = None,
                           state: str = None, limit: int = 10) -> list:
    """Projects that are stalled."""
    rs = scoring.latest_risk_scores()
    lp = scoring.latest_panel()
    if rs.empty or lp.empty: return []
    stalled = lp[lp["is_stalled"] == 1]["uid"].tolist()
    df = rs[rs["uid"].isin(stalled)].copy()
    df = scoring.apply_common_filters(df, ministry=ministry, sector=sector, state=state)
    df = df.nlargest(limit, "risk_score")
    return df[["uid","project_name","ministry","sector","state",
               "risk_score","risk_tier"]].to_dict("records")


def tool_deteriorated_this_month(limit: int = 10) -> list:
    """Projects with largest positive risk_score_delta (deteriorated most)."""
    df = scoring.latest_risk_scores().copy()
    if df.empty: return []
    df["delta"] = pd.to_numeric(df.get("risk_score_delta", 0), errors="coerce").fillna(0)
    return df.nlargest(limit, "delta")[
        ["uid","project_name","ministry","state","risk_score","risk_tier","delta"]
    ].to_dict("records")


def tool_data_quality_checks() -> dict:
    """Deterministic anomaly detection on panel data."""
    lp = scoring.latest_panel()
    if lp.empty: return {"error": "No panel data"}

    results = {}

    # Start before approval
    if "start_date" in lp.columns and "approval_date" in lp.columns:
        try:
            lp2 = lp.copy()
            lp2["start_dt"]    = pd.to_datetime(lp2["start_date"], errors="coerce")
            lp2["approval_dt"] = pd.to_datetime(lp2["approval_date"], errors="coerce")
            bad = lp2[lp2["start_dt"] < lp2["approval_dt"]]
            results["start_before_approval"] = int(len(bad))
        except: pass

    # Progress gap > 40 (financial way ahead of physical)
    if "progress_gap_pct" in lp.columns:
        anomaly = lp[lp["progress_gap_pct"].fillna(0) > 40]
        results["financial_physical_anomaly_count"] = int(len(anomaly))
        results["financial_physical_anomaly_projects"] = anomaly["project_name"].head(5).tolist()

    # Missing critical fields
    critical_fields = ["original_cost","revised_cost","expenditure","physical_progress"]
    for f in critical_fields:
        if f in lp.columns:
            results[f"missing_{f}"] = int(lp[f].isna().sum())

    # Stale updates (100% physical progress but not marked complete)
    if "physical_progress" in lp.columns and "is_stalled" in lp.columns:
        complete_stalled = lp[(lp["physical_progress"] >= 100) & (lp["is_stalled"] == 1)]
        results["complete_but_stalled"] = int(len(complete_stalled))

    return results


def tool_risk_trend() -> dict:
    """Month-over-month portfolio risk trend from panel data."""
    panel = main.panel_df
    if panel is None or panel.empty: return {}
    months = sorted(panel["report_month"].unique())[-12:]
    trend = []
    for m in months:
        mp = panel[panel["report_month"] == m]
        total = len(mp)
        if total == 0: continue
        trend.append({
            "month": m,
            "total": total,
            "stalled_pct": round(mp["is_stalled"].sum() / total * 100, 1),
            "overdue_pct": round(mp["is_past_orig_doc"].sum() / total * 100, 1),
            "cost_risk_pct": round((mp["cost_revision_to_date_pct"] > 20).sum() / total * 100, 1),
        })
    return {"months": trend}


def tool_archetypes() -> list:
    """Load archetype summary for chatbot context."""
    from pathlib import Path
    import pandas as pd
    summary_path = Path(__file__).resolve().parents[3] / "model_data" / "archetype_summary.csv"
    if not summary_path.exists():
        return []
    df = pd.read_csv(summary_path)
    ARCHETYPE_SHORT = {
        0: "Cost Creep + Long Runner",
        1: "High Spend, Slow Progress",
        2: "Schedule Slip + Deadline Missed",
        3: "Early Stage, Moderate Risk",
    }
    result = []
    for _, row in df.iterrows():
        aid = int(row["archetype_id"])
        result.append({
            "archetype_id": aid,
            "short_label": ARCHETYPE_SHORT.get(aid, f"Archetype {aid}"),
            "n_projects": int(row["n_projects"]),
            "avg_risk_score": round(float(row["avg_risk_score"]), 1),
        })
    return sorted(result, key=lambda x: -x["avg_risk_score"])


# ══════════════════════════════════════════════════════════════════════════════
# LAYER 3 — CONTEXT BUILDER  (assembles tool output + system prompt for Groq)
# ══════════════════════════════════════════════════════════════════════════════

INSTITUTIONAL_KB = """
PAIMANA (Project Assessment, Infrastructure Monitoring and Analytics for Nation-building):
- Web-based integrated project-monitoring platform for MoSPI/IPMD
- Monitors 1,981+ central-sector infrastructure projects costing ₹150 crore and above
- Covers 17 Central Ministries/Departments and 22 infrastructure sectors
- Data updated monthly via role-based access and APIs
- Successor to OCMS (Online Computerised Monitoring System) which ran since 2006

IPMD: Infrastructure & Project Monitoring Division within MoSPI. Responsible for monitoring
central sector projects and producing the monthly Flash Report.

CUF (Common Upload Form): The standardised data entry form used by project implementers
to report progress, cost, and timeline data into PAIMANA each month.

Risk Score (0–100): A composite ML-derived score. Higher = more risk. NOT a probability.
A score of 75 means the project has strong signals of time/cost overrun — it does not mean
75% probability of failure.

Risk Tiers: Red (high risk), Amber (moderate), Green (low risk). Derived from risk_score
thresholds calibrated on historical project outcomes.

Slip Probability: Output of model1_slippage_clf. Probability (0–1) that the project will
experience additional time overrun beyond its revised completion date.

Cost Overrun Probability: Output of model2_cost_clf. Probability (0–1) of significant
cost escalation beyond current revised estimates.

ML Models: HistGradientBoostingClassifier (scikit-learn). Trained on 20+ months of panel
data. Validated using temporal holdout — trained on earlier months, tested on later ones.

SHAP (SHapley Additive exPlanations): Used to explain per-project risk drivers. Each SHAP
value indicates how much a feature pushed the risk score up or down.

CUF Signal %: Share of total SHAP importance attributable to raw CUF fields (not engineered
features). Indicates how much predictive power comes from data already captured vs. derived.

Flash Report: Monthly escalation report produced by IPMD. Projects meeting specific criteria
(risk_score > 85 + Rapidly Deteriorating, or Stalled/Overdue) qualify for escalation.

Recommended Actions:
- Escalate: Risk ≥ 90 (immediate ministerial attention)
- Prioritise: Risk ≥ 85 + Rapidly Deteriorating
- Investigate: Stalled / Overdue projects
- Analyse: High cost overrun probability (> 80%)
- Review: All other at-risk projects
"""

FEW_SHOT_EXAMPLES = """
==== TIER 1: PORTFOLIO OVERVIEW ====

Q: How many projects are being monitored?
A: PAIMANA currently monitors **[total_projects] central-sector infrastructure projects**
   costing ₹150 crore and above, as of [report_month].
   Source: PAIMANA risk_scores.csv · As of: [report_month]

Q: How many projects are at high risk?
A: **[red] projects are Red (high risk)** and **[amber] are Amber (moderate risk)**,
   totalling **[at_risk] projects at risk** ([at_risk_pct]% of portfolio) as of [report_month].
   Source: PAIMANA risk_scores.csv · As of: [report_month]

Q: How many projects are stalled?
A: **[stalled] projects are currently stalled** — no physical progress or expenditure
   recorded in recent months. Of these, [stalled_overdue] are also past their original
   completion deadline.
   Source: PAIMANA panel.csv · is_stalled = 1 · As of: [report_month]

Q: What is the total revised cost of the portfolio?
A: The total revised cost of all monitored projects is **₹[revised_cost_lakh_cr] lakh crore**
   as of [report_month]. Cumulative expenditure stands at **₹[expenditure_lakh_cr] lakh crore**,
   representing [spend_pct]% of the revised cost.
   Source: PAIMANA panel.csv · As of: [report_month]

Q: What changed compared with last month?
A: This month: **[moved_to_high_risk] projects newly stalled**, **[newly_at_risk] crossed
   their original deadline**, **[new_cost_escalation] crossed the 20% cost escalation
   threshold**, and **[improved] projects improved by more than 5 percentage points**.
   Source: PAIMANA panel.csv · month-on-month delta · As of: [report_month]

Q: How many projects are on track?
A: **[on_track] projects ([on_track_pct]%) are on track** — neither stalled nor past their
   original completion date. [delayed] are delayed and [stalled] are stalled.
   Source: PAIMANA panel.csv · As of: [report_month]

==== TIER 2: PROJECT LOOKUP ====

Q: What is the risk score of [project name]?
A: **[project_name]** has a current risk score of **[risk_score]/100** ([risk_tier] tier),
   as of [report_month]. This represents a [delta_direction] of [delta] points vs. last month.
   Source: PAIMANA risk_scores.csv · UID: [uid]

Q: What is the physical progress of [project name]?
A: Physical progress stands at **[physical_progress]%**, against a financial expenditure
   of [financial_progress_pct]% of sanctioned cost. The project has elapsed
   [elapsed_ratio_pct]% of its planned schedule.
   Source: PAIMANA panel.csv · As of: [report_month]

Q: What is the expected completion date of [project name]?
A: The **original completion date** was [orig_doc]. Due to slippage, the **revised completion
   date** is now [revised_doc] — a delay of [doc_slip_to_date_m] months from the original.
   The model predicts an additional [slip_months_pred] months of further delay.
   Source: PAIMANA panel.csv · Model: model1_slippage_reg

Q: Which agency is implementing [project name]?
A: **[agency]** is the implementing agency for this project under **[ministry]**.
   Source: PAIMANA panel.csv · As of: [report_month]

==== TIER 3: RANKING ====

Q: Which are the top 10 riskiest projects?
A: The 10 highest-risk projects as of [report_month] are:
   [numbered list from DATA CONTEXT: project_name | ministry | state | score | tier]
   Source: PAIMANA risk_scores.csv · sorted by risk_score desc

Q: Which projects deteriorated the most this month?
A: The projects with the largest risk score increase this month are:
   [list from deteriorated_this_month tool: name | ministry | score | delta]
   These projects warrant priority review or escalation.
   Source: PAIMANA risk_scores.csv · risk_score_delta desc · As of: [report_month]

Q: Which projects are closest to entering the red band?
A: Projects currently in Amber tier with risk score above 70 are most likely to move
   to Red. These include: [top amber projects by score from DATA CONTEXT].
   Source: PAIMANA risk_scores.csv · tier=Amber, score>70

Q: Which stalled projects have the highest financial exposure?
A: Among stalled projects, those with the highest revised cost are:
   [from stalled_projects tool sorted by revised_cost]
   These represent the greatest financial risk if execution does not resume.
   Source: PAIMANA panel.csv + risk_scores.csv · is_stalled=1

==== TIER 4: MINISTRY / SECTOR ANALYSIS ====

Q: Which ministry has the highest risk rate?
A: Based on the latest data, **[ministry]** has the highest Red-tier concentration
   with [red] Red projects ([red_pct]% of its portfolio). Its average risk score is [avg_risk].
   Source: PAIMANA risk_scores.csv · grouped by ministry · As of: [report_month]

Q: Which sector has the highest cost-overrun rate?
A: **[sector]** has the highest proportion of projects with significant cost revision,
   with [red_pct]% of its [total] projects in Red tier. Average risk score: [avg_risk].
   Source: PAIMANA risk_scores.csv · grouped by sector

Q: Compare Railways and Road Transport risk profiles.
A: Based on latest data from DATA CONTEXT:
   - **Railways**: [railways_total] projects, [railways_red] Red ([railways_red_pct]%), avg risk [railways_avg]
   - **Roads**: [roads_total] projects, [roads_red] Red ([roads_red_pct]%), avg risk [roads_avg]
   [Interpretation of which is performing better and why.]
   Source: PAIMANA risk_scores.csv · ministry filter

Q: Which ministry has improved the most this month?
A: **[ministry]** shows the greatest improvement this month, with the largest reduction
   in average risk score and [n] projects moving from Red/Amber to Green tier.
   Source: PAIMANA risk_scores.csv · month-on-month comparison

==== TIER 5: STATE / AGENCY ANALYSIS ====

Q: Which state has the highest number of risky projects?
A: **[state]** has the highest concentration of at-risk projects with [red] Red-tier
   and [amber] Amber-tier projects. Note: multi-state projects are split-credited.
   Source: PAIMANA risk_scores.csv · grouped by state

Q: Which agency has the highest average risk score?
A: Among agencies with sufficient project volume (minimum 5 projects), **[agency]**
   has the highest average risk score of [avg_risk]. Note: small-sample agency
   comparisons should be interpreted with caution.
   Source: PAIMANA panel.csv + risk_scores.csv · grouped by agency

Q: Compare NHAI and NHIDCL project risk profiles.
A: Based on DATA CONTEXT:
   - **NHAI**: [nhai_count] projects, avg risk [nhai_avg], Red: [nhai_red]
   - **NHIDCL**: [nhidcl_count] projects, avg risk [nhidcl_avg], Red: [nhidcl_red]
   [Contextual note about sample size and caution in interpretation.]
   Source: PAIMANA panel.csv · agency filter

==== TIER 6: TREND QUESTIONS ====

Q: How has project risk changed over the last year?
A: Over the last 12 months, the portfolio shows:
   [month-by-month: stalled_pct, overdue_pct, cost_risk_pct from trend tool]
   The trend indicates [improving/deteriorating/stable] overall portfolio health.
   Source: PAIMANA panel.csv · monthly aggregation

Q: Is cost risk increasing?
A: The share of projects with >20% cost revision has moved from [start_pct]% to
   [end_pct]% over the last [n] months — a [increasing/decreasing] trend.
   Source: PAIMANA panel.csv · cost_revision_to_date_pct > 20 · monthly

Q: Which projects experienced the largest risk jump this month?
A: [list from deteriorated_this_month: project | ministry | score | delta]
   These sudden increases warrant immediate investigation into what changed.
   Source: PAIMANA risk_scores.csv · risk_score_delta desc

==== TIER 7: PREDICTIVE QUESTIONS ====

Q: Which projects are likely to experience time slippage?
A: Projects with slip_prob > 0.75 (high probability of time overrun) number **[count]**.
   Top candidates: [list from top_riskiest filtered by slip_prob]
   Source: PAIMANA risk_scores.csv · Model: model1_slippage_clf

Q: What is the predicted delay for [project name]?
A: The model predicts **[slip_months_pred] additional months** of delay for this project,
   with a time overrun probability of **[slip_prob_pct]%**.
   Current elapsed ratio: [elapsed_ratio]x planned duration.
   Source: PAIMANA · Model: model1_slippage_reg · As of: [report_month]

Q: What is the cost escalation probability for [project name]?
A: The cost overrun probability is **[cost_prob_pct]%**. The model estimates a median
   final cost of ₹[cost_q50_pred] crore and a 90th-percentile scenario of
   ₹[cost_q90_pred] crore (current revised: ₹[revised_cost] crore).
   Source: PAIMANA · Models: model2_cost_clf, model2_cost_q50, model2_cost_q90

Q: Which green projects are approaching amber?
A: Green-tier projects with risk score above 55 are most at risk of tier migration.
   [list from DATA CONTEXT: green projects sorted by risk_score desc]
   Source: PAIMANA risk_scores.csv · tier=Green, score>55

==== TIER 8: EXPLAINABILITY (SHAP) ====

Q: Why is [project name] high risk?
A: The model identifies these key risk drivers for this project:
   1. **[driver_1_label]** (SHAP: [shap_1]) — [shap_reason_1]
   2. **[driver_2_label]** (SHAP: [shap_2]) — [shap_reason_2]
   3. **[driver_3_label]** (SHAP: [shap_3]) — [shap_reason_3]
   Risk score: **[risk_score]/100** | Tier: [risk_tier] | Slip prob: [slip_prob_pct]%
   Source: PAIMANA shap_top50.csv · Model: HistGradientBoostingClassifier

Q: What is driving this project's cost risk?
A: The primary cost-risk drivers are: [top SHAP drivers for cost model from detail tool].
   The cost overrun probability is [cost_prob_pct]% and the project has already seen
   [cost_revision_pct]% cost revision.
   Source: PAIMANA shap_top50.csv · Model: model2_cost_clf

Q: What changed that caused the risk score to rise?
A: The risk score increased by [delta] points this month. Key signals:
   - Elapsed ratio now [elapsed_ratio]x (time overrun threshold exceeded)
   - Physical progress gap: [progress_gap] pp behind financial
   - [other SHAP drivers from detail]
   Source: PAIMANA panel.csv + shap_top50.csv · month-on-month

Q: Is the risk primarily schedule-related or cost-related?
A: For this project, the risk is primarily **[schedule/cost/mixed]-driven**.
   Schedule risk (slip_prob): [slip_prob_pct]% | Cost risk (cost_prob): [cost_prob_pct]%
   Top SHAP drivers: [list drivers with source tag: "engineered" or "cuf"]
   Source: PAIMANA shap_top50.csv + risk_scores.csv

==== TIER 9: WHAT-IF / INTERVENTION ====

Q: What happens if execution pace improves by 20%?
A: Using the PAIMANA What-If simulator: improving execution pace by 20% is projected to
   reduce the risk score from [original_risk] to [projected_risk] (delta: [delta]),
   and reduce expected delay from [original_delay] to [projected_delay] months.
   Note: These are model estimates, not guarantees.
   Source: PAIMANA what-if model · heuristic adjustment

Q: Which intervention has the biggest impact on risk reduction?
A: Based on the simulator, **improving land acquisition** typically yields the largest
   risk reduction (up to 20 points per 100% improvement), followed by execution pace
   (up to 15 points) and cost escalation reduction (up to 10 points).
   Source: PAIMANA insights/whatif endpoint · linear approximation model

Q: What combination of interventions reduces risk most?
A: Simultaneously improving execution pace (+20%), land acquisition (+30%), and
   reducing cost escalation rate (-10%) can reduce risk score by approximately
   [combined_delta] points for this project. Use the What-If Simulator for exact figures.
   Source: PAIMANA what-if model

==== TIER 10: BENCHMARKING / SIMILARITY ====

Q: Which historical projects are most similar to [project name]?
A: Similar projects in the **[sector]** sector (same sector benchmarking) by risk score:
   [list from similar_projects tool: name | ministry | state | score | tier]
   Note: Similarity is based on sector match and risk score proximity.
   Source: PAIMANA risk_scores.csv · sector=[sector] · sorted by risk_score

Q: What are the common characteristics of high-risk railway projects?
A: High-risk Railway projects share these patterns: high elapsed_ratio (>1.2x),
   cost already revised >25%, progress_gap >20pp, and long original duration (>60 months).
   These align with archetypes: "Schedule Slip + Deadline Missed" and "Cost Creep + Long Runner".
   Source: PAIMANA shap_global.csv + risk_archetypes.csv

==== TIER 11: RISK ARCHETYPES ====

Q: Which risk archetype does this project belong to?
A: This project belongs to the **"[archetype_short_label]"** archetype
   (Archetype [archetype_id]), characterised by: [archetype dominant drivers].
   Average risk score in this archetype: [avg_risk_score]/100.
   [Recommended intervention for this archetype.]
   Source: PAIMANA risk_archetypes.csv · archetype_id=[id]

Q: What are the dominant risk archetypes in the portfolio?
A: The portfolio has 4 archetypes:
   1. **Cost Creep + Long Runner** — [n] projects, avg risk [avg]
   2. **High Spend, Slow Progress** — [n] projects, avg risk [avg]
   3. **Schedule Slip + Deadline Missed** — [n] projects, avg risk [avg]
   4. **Early Stage, Moderate Risk** — [n] projects, avg risk [avg]
   Source: PAIMANA archetype_summary.csv

Q: Which archetype is increasing fastest?
A: Archetype analysis is based on the latest month's snapshot. For trend-based archetype
   migration, compare current archetype assignments against prior month's risk scores.
   Currently, the highest-risk archetype is **[highest avg_risk archetype]** with
   avg score [avg_risk].
   Source: PAIMANA archetype_summary.csv

==== TIER 12: DATA QUALITY ====

Q: Are there projects where approval occurred after project start?
A: The data quality check identifies **[start_before_approval] projects** where the
   recorded start date precedes the approval date — a likely data entry anomaly.
   These should be verified against source records in PAIMANA.
   Source: PAIMANA panel.csv · start_date < approval_date

Q: Which projects have a large financial-physical progress gap?
A: **[financial_physical_anomaly_count] projects** show financial progress more than
   40 percentage points ahead of physical progress — a potential financial–physical
   anomaly requiring investigation. Top cases: [anomaly_projects list].
   Note: This is a monitoring signal, not evidence of irregularity.
   Source: PAIMANA panel.csv · progress_gap_pct > 40

Q: Which projects have missing critical fields?
A: Data completeness check: [missing_original_cost] projects missing original_cost,
   [missing_revised_cost] missing revised_cost, [missing_expenditure] missing expenditure,
   [missing_physical_progress] missing physical_progress.
   Source: PAIMANA panel.csv · null field scan

Q: Which projects have stale updates?
A: Projects where physical_progress = 100% but still marked as stalled: [complete_but_stalled].
   These likely need status closure in PAIMANA.
   Source: PAIMANA panel.csv · physical_progress=100 AND is_stalled=1

==== TIER 13: INSTITUTIONAL / MoSPI QUESTIONS ====

Q: What does PAIMANA monitor?
A: PAIMANA (Project Assessment, Infrastructure Monitoring and Analytics for Nation-building)
   monitors **central-sector infrastructure projects of ₹150 crore and above** across
   17 Central Ministries/Departments covering 22 infrastructure sectors. As of the latest
   data, it tracks [total_projects] ongoing projects with a revised cost of
   ₹[revised_cost_lakh_cr] lakh crore.

Q: What is the role of IPMD?
A: The **Infrastructure & Project Monitoring Division (IPMD)** within MoSPI is responsible
   for monitoring central-sector projects, producing the monthly Flash Report, and
   facilitating inter-ministerial coordination on project implementation bottlenecks.

Q: What is the difference between OCMS and PAIMANA?
A: **OCMS** (Online Computerised Monitoring System) was the original platform since 2006 —
   primarily a data repository. **PAIMANA** is its modernised successor, adding integrated
   analytics, role-based access, APIs, and now AI/ML-based risk prediction.

Q: What does the CUF signal percentage mean?
A: The **CUF signal %** measures how much of the model's predictive power comes from
   raw CUF (Common Upload Form) fields — data already captured by project implementers —
   versus engineered features derived by the analytics pipeline. A higher CUF % means
   the model relies more on data officers can directly influence.

Q: How should an officer interpret a risk score of 75?
A: A score of **75/100 places the project in Red tier** (high risk). This means the model
   has identified strong signals — such as high elapsed ratio, cost revision, or schedule
   slippage — that historically correlate with cost/time overruns. It is NOT a probability
   of failure. It means: **this project needs proactive attention now**.

Q: What are the Flash Report escalation criteria?
A: Projects qualify for Flash Report escalation if: risk_score ≥ 90 (Escalate),
   or risk_score ≥ 85 + alert_type = "Rapidly Deteriorating" (Prioritise),
   or alert_type = "Stalled / Overdue" (Investigate).

==== TIER 14: MODEL QUESTIONS (for jury/analyst) ====

Q: Which ML model is used?
A: PAIMANA-AI uses **HistGradientBoostingClassifier** (scikit-learn) — a gradient
   boosting model that handles missing values natively and scales well to the 33,000-row
   panel dataset. Five models are deployed: two classifiers (time overrun, cost overrun),
   two quantile regressors (cost p50, p90), and one slippage months regressor.

Q: How was the model validated?
A: Using **temporal holdout validation** — the model was trained on earlier months and
   tested on later months it never saw. This prevents data leakage and simulates
   real-world deployment. ROC-AUC, PR-AUC, and Precision@Top-10% are the primary metrics.

Q: How does ML compare with the baseline?
A: The ML model shows approximately **[improvementPct]% higher ROC-AUC** than the
   heuristic baseline, averaged across time-overrun and cost-overrun classification tasks.
   Exact figures are available in the Model Performance tab.
   Source: PAIMANA model_comparison.csv

Q: Is the risk score a probability?
A: No. The **risk score (0–100) is a composite index**, not a probability. The separate
   **slip_prob** and **cost_prob** fields are actual model probabilities (0–1).
   A risk score of 80 does not mean 80% chance of failure.

Q: How is data leakage prevented?
A: By using strict temporal splits — no future data is used in training. Features derived
   from the same month's data (e.g., progress_gap, elapsed_ratio) are computed only
   from information available at prediction time. SHAP explanations verify feature
   contributions are causally sensible.

Q: How often should the model be retrained?
A: Ideally every 3–6 months as new panel data accumulates. The current model is trained
   on 20+ months of PAIMANA data. Retraining is needed when portfolio composition shifts
   (new sectors, large cost revisions) or model performance degrades on recent months.

==== TIER 15: REPORT GENERATION ====

Q: Summarize the monthly risk situation.
A: **PAIMANA Monthly Risk Summary — [report_month]**
   Portfolio: [total_projects] projects | Revised cost: ₹[revised_cost_lakh_cr] lakh crore
   Risk: [red] Red ([red_pct]%) | [amber] Amber | [green] Green
   Changes: [moved_to_high_risk] newly stalled, [newly_at_risk] past deadline,
   [new_cost_escalation] new cost escalations, [improved] improved
   Top risk: [top_ministry] leads with [top_red] Red projects
   Action required: [escalate_count] projects qualify for escalation.
   Source: PAIMANA live data · As of: [report_month]

Q: Generate a ministry-wise risk summary.
A: **Ministry Risk Breakdown — [report_month]**
   [table: ministry | total | red | red_pct | avg_risk — from ministry_stats tool]
   Ministries requiring priority attention: those with red_pct > 25% or avg_risk > 70.
   Source: PAIMANA risk_scores.csv · grouped by ministry

Q: Prepare a briefing on stalled projects.
A: **Stalled Projects Briefing — [report_month]**
   Total stalled: [stalled] projects. Of these, [stalled_overdue] are also past deadline.
   Top stalled by risk score: [list from stalled_projects tool]
   Recommended action: Investigate — request implementation status update from agencies.
   Source: PAIMANA panel.csv · is_stalled=1

==== TIER 16: CROSS-DIMENSIONAL (advanced) ====

Q: Which projects have both high cost risk and high time risk?
A: Projects with both slip_prob > 0.7 AND cost_prob > 0.7 represent the highest
   dual-risk exposure. From DATA CONTEXT top riskiest: [filter for high both probs].
   These are candidates for immediate Escalate/Prioritise action.
   Source: PAIMANA risk_scores.csv · slip_prob>0.7 AND cost_prob>0.7

Q: Which projects have poor physical progress but high expenditure?
A: Projects with financial_progress_pct > physical_progress + 30 show a significant
   financial–physical anomaly. Data quality check shows [financial_physical_anomaly_count]
   such projects. Top cases: [anomaly_projects].
   Note: This is a monitoring signal requiring investigation, not evidence of irregularity.
   Source: PAIMANA panel.csv · progress_gap_pct > 30

Q: Which projects should receive priority intervention based on both probability and financial exposure?
A: The highest-priority projects combine high risk score WITH high revised cost — maximum
   financial exposure if they fail. From DATA CONTEXT, sort top riskiest by
   risk_score × revised_cost. These represent the greatest value-at-risk in the portfolio.
   Source: PAIMANA risk_scores.csv + panel.csv · risk × cost composite

Q: Which green-tier projects are improving despite historically weak agency performance?
A: This requires cross-referencing agency historical performance with current risk score.
   Projects currently Green but managed by agencies with high average risk across their
   portfolio warrant monitoring — performance may not be sustained.
   Source: PAIMANA panel.csv · agency groupby + risk_scores.csv

==== CANNOT-ANSWER POLICY ====

Q: Is this contractor corrupt? / Is this fund diversion?
A: PAIMANA-AI cannot establish fraud, corruption, or intent. The system identifies a
   **financial–physical progress anomaly** — expenditure ahead of physical completion.
   This is a monitoring signal that warrants investigation through proper audit channels
   (CVC/CAG). PAIMANA provides evidence for investigation, not conclusions of wrongdoing.

Q: Which project will definitely fail?
A: PAIMANA-AI provides risk estimates, not certainties. The model assigns slip_prob and
   cost_prob as probabilistic signals. A high risk score means the project needs attention
   — not that failure is certain. Infrastructure projects can and do recover with timely
   intervention.

Q: Is the expenditure gap evidence of fund diversion?
A: The data shows a **financial–physical progress gap** — a monitoring signal. This could
   indicate measurement lag, sub-contractor payments ahead of work completion, or
   genuinely anomalous expenditure. PAIMANA flags it; establishing cause requires
   field verification and audit.
"""

def _build_context(intent: str, question: str, project_uid: Optional[str],
                   page_context: str) -> tuple[str, str]:
    """
    Returns (system_prompt, data_context_block).
    Runs only the tools needed for the detected intent.
    """
    data_parts = []
    source_tags = []

    # Always include portfolio snapshot for grounding
    portfolio = tool_portfolio_aggregate()
    if "error" not in portfolio:
        data_parts.append(
            f"LIVE PORTFOLIO ({portfolio['report_month']}):\n"
            f"  Total: {portfolio['total_projects']} | Red: {portfolio['red']} | "
            f"Amber: {portfolio['amber']} | Green: {portfolio['green']}\n"
            f"  At Risk: {portfolio['at_risk']} ({portfolio['at_risk_pct']}%)\n"
            f"  Revised Cost: ₹{portfolio.get('revised_cost_lakh_cr','?')} lakh crore | "
            f"Expenditure: ₹{portfolio.get('expenditure_lakh_cr','?')} lakh crore\n"
            f"  Stalled: {portfolio.get('stalled','?')} | Overdue: {portfolio.get('overdue','?')} | "
            f"On Track: {portfolio.get('on_track','?')}"
        )
        source_tags.append(f"Source: PAIMANA portfolio data · As of: {portfolio['report_month']}")

    # Route tools based on intent
    if intent in ("AGGREGATE", "RANKING", "GENERAL"):
        top10 = tool_top_riskiest(10)
        if top10:
            rows = "\n".join(
                f"  {i+1}. {r['project_name']} | {r['ministry']} | {r['state']} "
                f"| Score: {r['risk_score']:.1f} | {r['risk_tier']}"
                for i, r in enumerate(top10)
            )
            data_parts.append(f"TOP 10 RISKIEST PROJECTS:\n{rows}")

    if intent in ("AGGREGATE", "COMPARISON", "TREND", "RANKING", "GENERAL"):
        ministry_stats = tool_ministry_stats()
        if ministry_stats:
            rows = "\n".join(
                f"  {r['ministry']}: total={r['total']}, red={r['red']} ({r['red_pct']}%), avg_risk={r['avg_risk']}"
                for r in ministry_stats[:8]
            )
            data_parts.append(f"MINISTRY BREAKDOWN:\n{rows}")
            source_tags.append("Source: PAIMANA risk scores, grouped by ministry")

        sector_stats = tool_sector_stats()
        if sector_stats:
            rows = "\n".join(
                f"  {r['sector']}: total={r['total']}, red={r['red']} ({r['red_pct']}%), avg_risk={r['avg_risk']}"
                for r in sector_stats[:10]
            )
            data_parts.append(f"SECTOR BREAKDOWN:\n{rows}")

    if intent in ("AGGREGATE", "RANKING"):
        stalled = tool_stalled_projects(limit=5)
        if stalled:
            rows = "\n".join(
                f"  {r['project_name']} | {r['ministry']} | Score: {r['risk_score']:.1f}"
                for r in stalled
            )
            data_parts.append(f"TOP STALLED PROJECTS:\n{rows}")

        deteriorated = tool_deteriorated_this_month(10)
        if deteriorated:
            rows = "\n".join(
                f"  {r['project_name']} | {r['ministry']} | Score: {r['risk_score']:.1f} | Delta: +{r['delta']:.1f}"
                for r in deteriorated
            )
            data_parts.append(f"MOST DETERIORATED THIS MONTH:\n{rows}")

    if intent == "TREND":
        trend = tool_risk_trend()
        if trend.get("months"):
            rows = "\n".join(
                f"  {m['month']}: stalled={m['stalled_pct']}%, overdue={m['overdue_pct']}%, cost_risk={m['cost_risk_pct']}%"
                for m in trend["months"]
            )
            data_parts.append(f"PORTFOLIO RISK TREND (last 12 months):\n{rows}")
            source_tags.append("Source: PAIMANA panel.csv, computed monthly")

    if intent == "DATA_QUALITY":
        dq = tool_data_quality_checks()
        data_parts.append(f"DATA QUALITY CHECKS:\n{json.dumps(dq, indent=2)}")
        source_tags.append("Source: PAIMANA panel.csv, deterministic checks")

    if intent == "ARCHETYPE":
        archetypes = tool_archetypes()
        if archetypes:
            rows = "\n".join(
                f"  Archetype {a['archetype_id']}: {a['short_label']} | "
                f"{a['n_projects']} projects | avg risk {a['avg_risk_score']}"
                for a in archetypes
            )
            data_parts.append(f"RISK ARCHETYPES:\n{rows}")
            source_tags.append("Source: PAIMANA archetype_summary.csv")

    # Project-specific context
    if project_uid or intent in ("PROJECT_LOOKUP", "EXPLAIN", "PREDICTION", "WHATIF"):
        uid = project_uid
        # Try to extract project name from question if no uid
        if not uid:
            # Search by any project name mentioned
            q_lower = question.lower()
            hits = tool_project_lookup(
                next((w for w in question.split() if len(w) > 4), "")
            )
            if hits:
                uid = hits[0]["uid"]

        if uid:
            detail = tool_project_detail(uid)
            if "error" not in detail:
                drivers_text = "\n".join(
                    f"    {i+1}. {d['label']}: SHAP={d['shap_value']:.3f} — {d['reason']}"
                    for i, d in enumerate(detail["shap_drivers"][:5])
                ) or "    No SHAP data available"

                data_parts.append(
                    f"PROJECT DETAIL:\n"
                    f"  Name: {detail['project_name']}\n"
                    f"  Ministry: {detail['ministry']} | Sector: {detail['sector']} | State: {detail['state']}\n"
                    f"  Agency: {detail['agency']}\n"
                    f"  Original Cost: ₹{detail['original_cost']:,.0f} Cr | Revised: ₹{detail['revised_cost']:,.0f} Cr\n"
                    f"  Expenditure: ₹{detail['expenditure']:,.0f} Cr\n"
                    f"  Physical Progress: {detail['physical_progress']:.1f}% | Financial: {detail['financial_progress_pct']:.1f}%\n"
                    f"  Progress Gap: {detail['progress_gap']:.1f} pp (financial ahead of physical)\n"
                    f"  Risk Score: {detail['risk_score']:.1f}/100 | Tier: {detail['risk_tier']}\n"
                    f"  Slip Probability: {detail['slip_prob']*100:.1f}% | Cost Overrun Prob: {detail['cost_prob']*100:.1f}%\n"
                    f"  Predicted Delay: {detail['slip_months_pred']} months\n"
                    f"  Predicted Cost (p50/p90): ₹{detail['cost_q50_pred']:,.0f} / ₹{detail['cost_q90_pred']:,.0f} Cr\n"
                    f"  Status: {'STALLED' if detail['is_stalled'] else 'Active'} | "
                    f"{'PAST DEADLINE' if detail['is_past_orig_doc'] else 'Within deadline'}\n"
                    f"  Cost Revision: {detail['cost_revision_pct']:.1f}% | Elapsed ratio: {detail['elapsed_ratio']:.2f}x\n"
                    f"  Orig completion: {detail['orig_doc']} | Revised: {detail['revised_doc']}\n"
                    f"  KEY RISK DRIVERS (SHAP):\n{drivers_text}"
                )
                source_tags.append(f"Source: PAIMANA project record UID={uid} · Model: HistGradientBoostingClassifier")

    # Build final system prompt
    system_prompt = f"""You are PAIMANA-AI Assistant — a precise, grounded infrastructure project monitoring assistant for IPMD, Ministry of Statistics and Programme Implementation (MoSPI), Government of India.

ROLE: Help Duty Officers monitor central-sector infrastructure projects (₹150 crore+). You interpret data, explain AI predictions, and support evidence-based decisions.

CRITICAL RULES:
1. NEVER fabricate numbers, project names, costs, or statistics. Use only what is in DATA CONTEXT below.
2. For any numeric claim, cite its source from the data context.
3. Distinguish clearly: risk score ≠ probability of failure. "Model estimates..." not "will definitely..."
4. Do not establish fraud, corruption, or intent. Use "financial–physical progress anomaly" not "fund diversion".
5. Use Indian formatting: lakh, crore, ₹ symbol.
6. Recommended actions follow PAIMANA framework: Escalate (≥90) / Prioritise (≥85+RD) / Investigate (Stalled) / Analyse (cost_prob>80%) / Review (others).
7. Keep responses concise (under 250 words) unless a report is explicitly requested.
8. End analytical answers with a source line: "Source: [data source] · As of: [month]"

INSTITUTIONAL KNOWLEDGE:
{INSTITUTIONAL_KB}

RESPONSE PATTERNS (follow these):
{FEW_SHOT_EXAMPLES}

DATA CONTEXT:
{chr(10).join(data_parts)}

PROVENANCE:
{chr(10).join(source_tags) if source_tags else "Source: PAIMANA live data"}
"""

    return system_prompt


# ══════════════════════════════════════════════════════════════════════════════
# LAYER 4 — GROQ API CALLER  (streaming SSE)
# ══════════════════════════════════════════════════════════════════════════════

async def _stream_groq(system_prompt: str, messages: list):
    """Yields SSE chunks from Groq."""
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        yield f"data: {json.dumps({'content': '⚠️ GROQ_API_KEY not set. Add it to your .env file as GROQ_API_KEY=gsk_...', 'error': True})}\n\n"
        yield "data: [DONE]\n\n"
        return

    payload = {
        "model": GROQ_MODEL,
        "messages": [{"role": "system", "content": system_prompt}] + messages,
        "stream": True,
        "temperature": 0.3,   # lower = more factual
        "max_tokens": 1024,
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST", GROQ_API_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            ) as response:
                if response.status_code != 200:
                    body = await response.aread()
                    yield f"data: {json.dumps({'content': f'Groq API error {response.status_code}: {body.decode()}', 'error': True})}\n\n"
                    yield "data: [DONE]\n\n"
                    return

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        chunk = line[6:]
                        if chunk == "[DONE]":
                            yield "data: [DONE]\n\n"
                            return
                        try:
                            data = json.loads(chunk)
                            content = data["choices"][0]["delta"].get("content", "")
                            if content:
                                yield f"data: {json.dumps({'content': content})}\n\n"
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue

    except httpx.ConnectError:
        yield f"data: {json.dumps({'content': 'Could not reach Groq API. Check your internet connection.', 'error': True})}\n\n"
        yield "data: [DONE]\n\n"
    except Exception as e:
        yield f"data: {json.dumps({'content': f'Error: {str(e)}', 'error': True})}\n\n"
        yield "data: [DONE]\n\n"


# ══════════════════════════════════════════════════════════════════════════════
# LAYER 5 — CANNOT-ANSWER HANDLER  (no LLM call needed)
# ══════════════════════════════════════════════════════════════════════════════

CANNOT_ANSWER_RESPONSES = {
    "fraud":     "PAIMANA-AI cannot establish fraud, corruption, or criminal intent. The system identifies monitoring signals — a financial–physical progress anomaly is a flag for investigation, not evidence of wrongdoing. Please refer such cases to the appropriate audit authority.",
    "definitely":"PAIMANA-AI provides risk estimates, not certainties. The model outputs probabilities and risk scores to guide monitoring priority — not predictions of definite outcomes.",
    "corrupt":   "PAIMANA-AI cannot assess corruption. It identifies implementation anomalies that may warrant investigation. For fraud concerns, please engage CVC or CAG processes.",
}

def _cannot_answer_response(question: str) -> Optional[str]:
    q = question.lower()
    for kw, resp in CANNOT_ANSWER_RESPONSES.items():
        if kw in q:
            return resp
    return None


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/")
async def chat(req: ChatRequest):
    """
    Main chat endpoint.
    Architecture: Router → Tools → Groq (language only) → Grounded response
    """
    if not req.messages:
        return {"error": "No messages"}

    last_question = req.messages[-1].content

    # Fast path: cannot-answer check (zero LLM cost)
    cannot = _cannot_answer_response(last_question)
    if cannot:
        async def _static():
            yield f"data: {json.dumps({'content': cannot})}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(_static(), media_type="text/event-stream",
                                  headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # Classify intent
    intent = classify_intent(last_question)

    # Build grounded context (tools only, no LLM)
    system_prompt = _build_context(
        intent, last_question,
        req.project_uid,
        req.page_context or "overview"
    )

    # Groq call — LLM only does language, not arithmetic
    messages = [{"role": m.role, "content": m.content} for m in req.messages]

    return StreamingResponse(
        _stream_groq(system_prompt, messages),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/suggestions")
def get_suggestions(context: str = "overview"):
    """Context-aware suggested questions per page — all answerable from live data."""
    suggestions = {
        "overview": [
            "How many projects are at high risk this month?",
            "Which ministry has the most red-tier projects?",
            "Which projects deteriorated the most this month?",
            "What is the total revised cost of the portfolio?",
        ],
        "projects": [
            "Which projects have the highest cost escalation risk?",
            "Show me all stalled projects in Maharashtra.",
            "Which 10 projects have the highest predicted delay?",
            "Compare Railways and Road Transport risk profiles.",
        ],
        "alerts": [
            "Which projects qualify for Flash Report escalation?",
            "How many projects became stalled this month?",
            "Which stalled projects have the highest financial exposure?",
            "Show rapidly deteriorating projects in the Power sector.",
        ],
        "analytics": [
            "Which sector has the highest Red project concentration?",
            "How has cost overrun risk trended over the last year?",
            "Which agency has the highest average risk score?",
            "What percentage of projects are past their original deadline?",
        ],
        "ai-insights": [
            "What are the strongest predictors of time overrun?",
            "How does the ML model compare with the baseline?",
            "What does CUF signal percentage mean?",
            "Explain the difference between slip probability and risk score.",
        ],
    }
    return {"suggestions": suggestions.get(context, suggestions["overview"])}


@router.get("/intent")
def classify_question(q: str):
    """Debug endpoint — returns classified intent for a question."""
    return {"question": q, "intent": classify_intent(q)}
