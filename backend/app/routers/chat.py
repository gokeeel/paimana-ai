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
GROQ_MODEL   = "llama-3.3-70b-versatile"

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
    "AGGREGATE": [
        r"\bhow many\b", r"\btotal\b", r"\bcount\b", r"\bnumber of\b",
        r"\bsum\b", r"\baverage\b", r"\bpercentage\b", r"\bwhat is the total\b",
    ],
    "RANKING": [
        r"\btop \d+\b", r"\bhighest\b", r"\blowest\b", r"\bmost\b", r"\bleast\b",
        r"\bbest\b", r"\bworst\b", r"\branking\b", r"\brand \d+\b",
    ],
    "PROJECT_LOOKUP": [
        r"\bproject\b.*\b(risk score|status|progress|cost|delay|agency|ministry|completion|expenditure)\b",
        r"\b(risk score|status|progress|cost|delay)\b.*\bproject\b",
        r"\bwhy is\b", r"\bwhat is.*project\b",
    ],
    "PREDICTION": [
        r"\bpredict\b", r"\blikely\b", r"\bprobabilit\b", r"\bforecast\b",
        r"\bexpected delay\b", r"\bwill.*overrun\b", r"\bapproach.*red\b",
        r"\bturn.*amber\b", r"\bslippage\b",
    ],
    "WHATIF": [
        r"\bwhat if\b", r"\bwhat happens if\b", r"\bif.*improve\b", r"\bif.*increase\b",
        r"\bscenario\b", r"\bintervention\b", r"\bsimulat\b",
    ],
    "EXPLAIN": [
        r"\bwhy\b", r"\bdriv\b", r"\bexplain\b", r"\breason\b", r"\bcause\b",
        r"\bcontribut\b", r"\bSHAP\b", r"\bwhat.*driving\b",
    ],
    "TREND": [
        r"\btrend\b", r"\bover.*month\b", r"\bover.*year\b", r"\bchanged\b",
        r"\bimproved\b", r"\bdeteriorat\b", r"\bhistor\b", r"\bmonth.on.month\b",
    ],
    "COMPARISON": [
        r"\bcompare\b", r"\bvs\b", r"\bversus\b", r"\bdifference between\b",
        r"\bNHAI.*NHIDCL\b", r"\bRailways.*Roads\b",
    ],
    "REPORT": [
        r"\bsummar\b", r"\breport\b", r"\bbriefing\b", r"\bgenerate\b",
        r"\bprepare\b", r"\bexecutive\b", r"\bmonthly\b.*\bsituation\b",
    ],
    "INSTITUTIONAL": [
        r"\bwhat is PAIMANA\b", r"\bwhat is IPMD\b", r"\bwhat is OCMS\b",
        r"\bCUF\b", r"\bwhat does.*mean\b", r"\binterpret\b",
        r"\bROC.AUC\b", r"\bprecision.*top\b", r"\bML model\b",
        r"\bhow.*model.*train\b", r"\bdata leakage\b",
    ],
    "DATA_QUALITY": [
        r"\binconsistent\b", r"\bmissing\b", r"\bduplicate\b", r"\banomal\b",
        r"\bsuspicious\b", r"\bapproval.*before.*start\b", r"\bstale\b",
        r"\bgap.*report\b",
    ],
    "CANNOT_ANSWER": [
        r"\bcorrupt\b", r"\bfraud\b", r"\billegal\b", r"\bcriminal\b",
        r"\bwill.*definitely\b", r"\bguarantee\b",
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
EXAMPLE Q&A (use these response patterns):

Q: How many projects are at high risk?
A: Based on the latest portfolio data, **{red} projects are classified as Red (high risk)**
   and **{amber} as Amber (moderate risk)**, totalling {at_risk} projects at risk out of
   {total} monitored ({at_risk_pct}% of portfolio) as of {month}.
   Source: PAIMANA risk_scores.csv · As of: {month}

Q: Which ministry has the most red-tier projects?
A: **{top_ministry}** has the highest number of Red-tier projects ({top_red}).
   Top 3 by Red count: [from tool_ministry_stats]
   Source: PAIMANA latest risk scores · Query: risk_tier = Red, grouped by ministry

Q: Why is a project high risk?
A: The model identifies these key risk drivers for this project:
   1. **[Driver 1]** — [plain-English explanation]
   2. **[Driver 2]** — [plain-English explanation]
   3. **[Driver 3]** — [plain-English explanation]
   The risk score is **[score]/100** ([tier] tier). Slip probability: [slip_prob]%.
   Source: PAIMANA SHAP top-50 drivers · Model: HistGradientBoostingClassifier

Q: Is the contractor corrupt / is this fund diversion?
A: PAIMANA-AI identifies a **financial–physical progress anomaly** — financial expenditure
   is significantly ahead of physical completion. This is a monitoring signal that warrants
   investigation. The system cannot establish fraud, corruption, or intent — that requires
   a separate audit process.

Q: What is the probability this project will definitely fail?
A: PAIMANA-AI provides risk estimates, not certainties. The model assigns a **slip probability
   of [x]%** and a **cost overrun probability of [y]%**. These are probabilistic signals to
   guide monitoring priority — not predictions of project failure.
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
