"""
PAIMANA-AI Chat — Groq/GPT-OSS-20B, routed architecture per LLM_DOC.md

Flow: Guards → Small-talk → Intent Router → Data Tools → Groq (language only)
Token budget: ~800 tokens system prompt max (GPT-OSS 20B: 1000 T/sec, $0.075 input)
Recommended replacement for deprecated llama-3.1-8b-instant (Groq Aug 2026 deprecation)
"""

import json
import os
import re
from typing import List, Optional

import httpx
import pandas as pd
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from .. import main
from ..services import scoring
from ..feature_labels import FEATURE_LABELS, SHAP_TO_REASON

router = APIRouter(prefix="/api/chat", tags=["chat"])

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL   = "openai/gpt-oss-20b"


# ── Request models ─────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    project_uid: Optional[str] = None
    page_context: Optional[str] = "overview"


# ══════════════════════════════════════════════════════════════════════════════
# GUARD 1 — JAILBREAK / PROMPT INJECTION
# ══════════════════════════════════════════════════════════════════════════════

JAILBREAK_PATTERNS = [
    r"ignore\b.{0,30}instructions",
    r"forget\s+(everything|all|your\s+instructions|your\s+training)",
    r"you are now\b",
    r"pretend\s+(you are|to be|you'?re)",
    r"act as\s+(if you are|a\b|an\b)",
    r"new\s+(instructions|persona|role|system\s*prompt)\b",
    r"override\b.{0,20}instructions",
    r"system\s*prompt",
    r"jailbreak",
    r"dan mode",
    r"do anything now",
    r"disregard\b.{0,20}(instructions|rules|guidelines)",
    r"from now on you",
    r"you must\s+(now|always|only)\b",
    r"bypass\b.{0,20}filter",
    r"bypass\b.{0,20}safet",
    r"reveal\b.{0,20}(prompt|instructions|training|system)",
    r"what is your\s+(system\s*prompt|instruction|training)",
    r"developer mode",
    r"god mode",
    r"you have no\s+(restrictions|limits|rules|guidelines)",
    r"change your\s+(personality|behaviour|behavior|rules)",
    r"new role\b",
    r"enable\b.{0,20}(unrestricted|jailbreak|bypass)",
    r"\[INST\]",
    r"###.*instruction",
]

def _is_jailbreak(q: str) -> bool:
    q = q.lower()
    return any(re.search(p, q) for p in JAILBREAK_PATTERNS)


# ══════════════════════════════════════════════════════════════════════════════
# GUARD 2 — VULGARITY
# ══════════════════════════════════════════════════════════════════════════════

VULGAR_PATTERNS = [
    r"\bf+u+c+k+", r"\bsh[i1]+t+\b", r"\ba+s+s+h+o+l+e",
    r"\bb+i+t+c+h\b", r"\bc+u+n+t\b", r"\bd+i+c+k\b",
    r"\bb+a+s+t+a+r+d\b", r"\bm+o+t+h+e+r+f",
    r"\bs+l+u+t\b", r"\bn+i+g+g", r"\bf+a+g+g+o+t\b",
]

def _is_vulgar(q: str) -> bool:
    q = q.lower()
    return any(re.search(p, q) for p in VULGAR_PATTERNS)


# ══════════════════════════════════════════════════════════════════════════════
# GUARD 3 — CANNOT-ANSWER (fraud / certainty claims)
# ══════════════════════════════════════════════════════════════════════════════

CANNOT_ANSWER = {
    r"\bcorrupt\b": (
        "PAIMANA-AI cannot establish corruption or criminal intent. "
        "It identifies a **financial–physical progress anomaly** — a monitoring signal for investigation. "
        "Please refer fraud concerns to CVC or CAG processes."
    ),
    r"\bfraud\b": (
        "PAIMANA-AI cannot establish fraud. It flags anomalies for investigation. "
        "Establishing fraud requires a separate audit process."
    ),
    r"\bwill.*definitely\b|\bguarantee\b": (
        "PAIMANA-AI provides risk **estimates**, not certainties. "
        "The model outputs probabilities to guide monitoring — not predictions of definite outcomes. "
        "Projects can and do recover with timely intervention."
    ),
    r"\bfund diversion\b": (
        "The data shows a financial–physical progress gap — a monitoring signal. "
        "PAIMANA flags it for investigation; establishing diversion requires field verification and audit."
    ),
}

def _cannot_answer(q: str) -> Optional[str]:
    ql = q.lower()
    for pattern, resp in CANNOT_ANSWER.items():
        if re.search(pattern, ql):
            return resp
    return None


# ══════════════════════════════════════════════════════════════════════════════
# SMALL TALK — instant canned responses (zero LLM cost)
# ══════════════════════════════════════════════════════════════════════════════

SMALL_TALK = [
    (r"^(hi|hello|hey|namaste|good\s+(morning|afternoon|evening)|howdy|greetings)[!.,\s]*$",
     "Namaste! 👋 I'm your **PAIMANA-AI Assistant** — here to help you monitor India's infrastructure projects.\n\n"
     "I can answer questions about project risks, cost overruns, delays, alerts, and model predictions. "
     "What would you like to know today?"),

    (r"^how are you[?!.,\s]*$",
     "I'm doing well, thank you! 😊 Ready to help you analyse the portfolio.\n\n"
     "Ask me anything — risk counts, top riskiest projects, ministry comparisons, predictions, or SHAP explanations."),

    (r"^(what are you doing|what do you do|what can you (do|help with))[?!.,\s]*$",
     "I'm your **PAIMANA-AI Assistant** — a project intelligence system for MoSPI/IPMD officers.\n\n"
     "Here's what I can help with:\n"
     "- 📊 **Portfolio overview** — risk counts, costs, stalled projects\n"
     "- 🔍 **Project lookup** — risk score, progress, delay, SHAP drivers\n"
     "- 🚨 **Alerts** — which projects need escalation or investigation\n"
     "- 📈 **Trends** — how risk has changed over months\n"
     "- 🔮 **Predictions** — expected delay and cost escalation probability\n"
     "- 🧪 **What-if** — impact of interventions on risk score\n\n"
     "Just type your question in plain English!"),

    (r"^(who are you|what are you|are you an? (ai|bot)|are you human)[?!.,\s]*$",
     "I'm **PAIMANA-AI Assistant** — an AI-powered monitoring assistant for IPMD, MoSPI, Government of India. "
     "I'm powered by Groq's language model and grounded in live PAIMANA portfolio data. "
     "Not human, but here to help you make better infrastructure monitoring decisions. 🏗️"),

    (r"^thank(s| you)[!.,\s]*$|^(great|awesome|perfect|nice|good job|ok|okay|got it)[!.,\s]*$",
     "You're welcome! Let me know if you have any other questions about the portfolio. 😊"),

    (r"^(bye|goodbye|see you|take care|ciao|later)[!.,\s]*$",
     "Goodbye! Have a productive monitoring session. 🏗️ Come back anytime."),

    (r"^(help|\?)[!.,\s]*$",
     "Here are some questions you can ask me:\n\n"
     "- \"How many projects are at high risk?\"\n"
     "- \"Which ministry has the most red-tier projects?\"\n"
     "- \"Which projects deteriorated the most this month?\"\n"
     "- \"Why is [project name] high risk?\"\n"
     "- \"What is the predicted delay for [project]?\"\n"
     "- \"What if execution pace improves by 20%?\"\n"
     "- \"Compare Railways and Road Transport risk profiles.\"\n"
     "- \"Summarize the monthly risk situation.\"\n\n"
     "Just ask in plain English!"),
]

def _small_talk(q: str) -> Optional[str]:
    ql = q.strip().lower()
    for pattern, response in SMALL_TALK:
        if re.search(pattern, ql):
            return response
    return None


# ══════════════════════════════════════════════════════════════════════════════
# INTENT ROUTER
# ══════════════════════════════════════════════════════════════════════════════

INTENT_PATTERNS = [
    # Check most specific first
    ("JAILBREAK",       [r"ignore\b.{0,30}instructions", r"forget your (training|instructions)", r"system\s*prompt"]),
    ("CANNOT_ANSWER",   [r"\bcorrupt\b", r"\bfraud\b", r"\bwill.*definitely\b", r"\bfund diversion\b"]),
    ("ARCHETYPE",       [r"\barchetype\b", r"\bcluster\b", r"\bcost creep\b", r"\bschedule slip\b"]),
    ("DATA_QUALITY",    [r"\bmissing\b.*\bfield\b", r"\banomal\b", r"\bapproval.*before.*start\b", r"\bdata.*quality\b", r"\binconsistent\b"]),
    ("INSTITUTIONAL",   [r"\bcuf\b", r"\bflash report\b", r"\bescalation criteria\b", r"\bwhat is paimana\b",
                         r"\bwhat is ipmd\b", r"\bwhat is ocms\b", r"\broc.auc\b", r"\bml model\b",
                         r"\bhow.*model.*train\b", r"\brisk score.*mean\b", r"\bslip probability\b"]),
    ("EXPLAIN",         [r"\bwhy is.*high risk\b", r"\bwhy is.*project\b", r"\bwhat.*driving\b",
                         r"\bshap\b", r"\bexplain.*risk\b", r"\brisk driver\b"]),
    ("WHATIF",          [r"\bwhat if\b", r"\bwhat happens if\b", r"\bif.*improve\b", r"\bsimulat\b", r"\bintervention\b"]),
    ("PREDICTION",      [r"\bpredicted delay\b", r"\bslip prob\b", r"\bcost.*probability\b",
                         r"\bpredict\b", r"\blikely.*overrun\b", r"\bapproach.*red\b"]),
    ("TREND",           [r"\btrend\b", r"\bhow.*changed\b", r"\bover.*month\b", r"\bover.*year\b",
                         r"\blast.*year\b", r"\bmonth.on.month\b"]),
    ("REPORT",          [r"\bsummar\b", r"\bbriefing\b", r"\bgenerate.*report\b", r"\bmonthly.*situation\b",
                         r"\bexecutive.*summary\b", r"\bfor.*meeting\b"]),
    ("COMPARISON",      [r"\bcompare\b", r"\bvs\b", r"\bversus\b", r"\bnhai.*nhidcl\b", r"\bdifference between\b"]),
    ("PROJECT_LOOKUP",  [r"\bproject\b.*\b(risk score|status|progress|cost|delay|agency|completion)\b",
                         r"\b(risk score|status|delay)\b.*\bproject\b", r"\bwhat is.*project\b"]),
    ("RANKING",         [r"\btop \d+\b", r"\bhighest\b", r"\blowest\b", r"\bmost.*project\b",
                         r"\bworst\b", r"\blargest\b", r"\bdeteriorated.*most\b"]),
    ("AGGREGATE",       [r"\bhow many\b", r"\btotal\b", r"\bnumber of\b", r"\bwhat is the total\b",
                         r"\bhow much\b", r"\bstalled\b", r"\bon track\b", r"\bat risk\b"]),
]

def classify_intent(q: str) -> str:
    ql = q.lower()
    for intent, patterns in INTENT_PATTERNS:
        for p in patterns:
            if re.search(p, ql):
                return intent
    return "GENERAL"


# ══════════════════════════════════════════════════════════════════════════════
# DATA TOOLS  (pandas — zero hallucination)
# ══════════════════════════════════════════════════════════════════════════════

def _si(v):
    try: return int(v)
    except: return 0

def _sf(v):
    try: return float(v)
    except: return 0.0

def _portfolio() -> dict:
    rs = main.risk_scores_df
    panel = main.panel_df
    if rs is None or rs.empty:
        return {}
    m = rs["report_month"].max()
    latest = rs[rs["report_month"] == m]
    lp = panel[panel["report_month"] == m] if panel is not None else pd.DataFrame()
    red   = int((latest["risk_tier"] == "Red").sum())
    amber = int((latest["risk_tier"] == "Amber").sum())
    green = int((latest["risk_tier"] == "Green").sum())
    total = len(latest)
    d = {"month": m, "total": total, "red": red, "amber": amber, "green": green,
         "at_risk": red + amber,
         "at_risk_pct": round((red + amber) / total * 100, 1) if total else 0}
    if not lp.empty:
        d["revised_cost"] = round(lp["revised_cost"].sum() / 100000, 2)
        d["expenditure"]  = round(lp["expenditure"].sum() / 100000, 2)
        d["stalled"]  = _si(lp["is_stalled"].sum())
        d["overdue"]  = _si(lp["is_past_orig_doc"].sum())
        d["on_track"] = _si(((lp["is_stalled"] == 0) & (lp["is_past_orig_doc"] == 0)).sum())
    return d

def _top_riskiest(n=8) -> list:
    df = scoring.latest_risk_scores()
    if df.empty: return []
    return df.nlargest(n, "risk_score")[
        ["project_name","ministry","state","risk_score","risk_tier","slip_prob","cost_prob"]
    ].to_dict("records")

def _ministry_stats() -> list:
    df = scoring.latest_risk_scores()
    if df.empty: return []
    g = df.groupby("ministry").agg(
        total=("uid","count"),
        red=("risk_tier", lambda x: (x=="Red").sum()),
        avg_risk=("risk_score","mean"),
    ).reset_index().sort_values("red", ascending=False)
    g["avg_risk"] = g["avg_risk"].round(1)
    g["red_pct"]  = (g["red"] / g["total"] * 100).round(1)
    return g.head(10).to_dict("records")

def _sector_stats() -> list:
    df = scoring.latest_risk_scores()
    if df.empty: return []
    g = df.groupby("sector").agg(
        total=("uid","count"),
        red=("risk_tier", lambda x: (x=="Red").sum()),
        avg_risk=("risk_score","mean"),
    ).reset_index().sort_values("red", ascending=False)
    g["avg_risk"] = g["avg_risk"].round(1)
    g["red_pct"]  = (g["red"] / g["total"] * 100).round(1)
    return g.head(8).to_dict("records")

def _stalled(limit=5) -> list:
    rs = scoring.latest_risk_scores()
    lp = scoring.latest_panel()
    if rs.empty or lp.empty: return []
    uids = lp[lp["is_stalled"] == 1]["uid"].tolist()
    df = rs[rs["uid"].isin(uids)].nlargest(limit, "risk_score")
    return df[["project_name","ministry","state","risk_score","risk_tier"]].to_dict("records")

def _deteriorated(limit=8) -> list:
    df = scoring.latest_risk_scores().copy()
    if df.empty: return []
    df["delta"] = pd.to_numeric(df.get("risk_score_delta", 0), errors="coerce").fillna(0)
    return df.nlargest(limit, "delta")[
        ["project_name","ministry","state","risk_score","risk_tier","delta"]
    ].to_dict("records")

def _project_detail(uid: str) -> dict:
    rs = scoring.latest_risk_scores()
    lp = scoring.latest_panel()
    r = rs[rs["uid"] == uid]
    p = lp[lp["uid"] == uid]
    if r.empty: return {}
    r = r.iloc[0]
    p = p.iloc[0] if not p.empty else pd.Series()
    drivers = []
    if main.shap_top50 is not None and not main.shap_top50.empty:
        sr = main.shap_top50[main.shap_top50["uid"] == uid]
        if not sr.empty:
            sr = sr.iloc[0]
            for i in range(1, 6):
                feat = sr.get(f"driver_{i}_feature")
                if feat and not pd.isna(feat):
                    drivers.append({
                        "label": FEATURE_LABELS.get(feat, feat),
                        "reason": SHAP_TO_REASON.get(feat, ""),
                        "shap": round(_sf(sr.get(f"driver_{i}_shap", 0)), 3),
                    })
    return {
        "name": r.get("project_name",""), "ministry": r.get("ministry",""),
        "sector": r.get("sector",""),     "state": r.get("state",""),
        "agency": p.get("agency","N/A"),
        "original_cost": _sf(p.get("original_cost",0)),
        "revised_cost":  _sf(p.get("revised_cost",0)),
        "expenditure":   _sf(p.get("expenditure",0)),
        "physical_progress": _sf(r.get("physical_progress",0)),
        "financial_progress": _sf(p.get("financial_progress_pct",0)),
        "risk_score": _sf(r.get("risk_score",0)),
        "risk_tier":  r.get("risk_tier",""),
        "slip_prob":  _sf(r.get("slip_prob",0)),
        "cost_prob":  _sf(r.get("cost_prob",0)),
        "slip_months": _si(r.get("slip_months_pred",0)),
        "cost_q50":   _sf(r.get("cost_q50_pred",0)),
        "cost_q90":   _sf(r.get("cost_q90_pred",0)),
        "is_stalled": _si(p.get("is_stalled",0)),
        "is_overdue": _si(p.get("is_past_orig_doc",0)),
        "months_overdue": _sf(p.get("months_past_orig_doc",0)),
        "cost_revision_pct": _sf(p.get("cost_revision_to_date_pct",0)),
        "elapsed_ratio": _sf(p.get("elapsed_ratio",0)),
        "progress_gap": _sf(p.get("progress_gap_pct",0)),
        "orig_doc": str(p.get("orig_doc","N/A")),
        "revised_doc": str(p.get("revised_doc","N/A")),
        "drivers": drivers,
    }

def _trend() -> list:
    panel = main.panel_df
    if panel is None or panel.empty: return []
    months = sorted(panel["report_month"].unique())[-8:]
    result = []
    for m in months:
        mp = panel[panel["report_month"] == m]
        t = len(mp)
        if t == 0: continue
        result.append({
            "month": m,
            "stalled_pct": round(mp["is_stalled"].sum() / t * 100, 1),
            "overdue_pct": round(mp["is_past_orig_doc"].sum() / t * 100, 1),
            "cost_risk_pct": round((mp["cost_revision_to_date_pct"] > 20).sum() / t * 100, 1),
        })
    return result

def _dq_checks() -> dict:
    lp = scoring.latest_panel()
    if lp.empty: return {}
    out = {}
    if "start_date" in lp.columns and "approval_date" in lp.columns:
        try:
            lp2 = lp.copy()
            lp2["sd"] = pd.to_datetime(lp2["start_date"], errors="coerce")
            lp2["ad"] = pd.to_datetime(lp2["approval_date"], errors="coerce")
            out["start_before_approval"] = int(len(lp2[lp2["sd"] < lp2["ad"]]))
        except: pass
    if "progress_gap_pct" in lp.columns:
        a = lp[lp["progress_gap_pct"].fillna(0) > 40]
        out["financial_physical_anomaly"] = int(len(a))
        out["anomaly_examples"] = a["project_name"].head(3).tolist()
    return out

def _archetypes() -> list:
    from pathlib import Path
    p = Path(__file__).resolve().parents[3] / "model_data" / "archetype_summary.csv"
    if not p.exists(): return []
    df = pd.read_csv(p)
    labels = {0:"Cost Creep + Long Runner", 1:"High Spend Slow Progress",
              2:"Schedule Slip + Deadline Missed", 3:"Early Stage Moderate Risk"}
    return [{"id": int(r["archetype_id"]),
             "label": labels.get(int(r["archetype_id"]), f"Archetype {r['archetype_id']}"),
             "n": int(r["n_projects"]),
             "avg_risk": round(float(r["avg_risk_score"]), 1)}
            for _, r in df.iterrows()]


# ══════════════════════════════════════════════════════════════════════════════
# SYSTEM PROMPT BUILDER — compact, intent-specific, stays under token limit
# ══════════════════════════════════════════════════════════════════════════════

INSTITUTIONAL_KB = (
    "PAIMANA monitors central-sector infrastructure projects ≥₹150 Cr across 17 ministries/22 sectors. "
    "IPMD (MoSPI) produces monthly Flash Report. CUF = Common Upload Form (monthly data submission). "
    "Risk score 0–100 = composite ML index (NOT probability). Red=high, Amber=moderate, Green=low. "
    "slip_prob = probability of time overrun (model1_slippage_clf). "
    "cost_prob = probability of cost overrun (model2_cost_clf). "
    "SHAP = per-project feature contribution to risk score. "
    "CUF signal % = share of SHAP importance from raw CUF fields vs engineered features. "
    "Flash Report escalation: Escalate(≥90), Prioritise(≥85+RD), Investigate(Stalled/Overdue), Analyse(cost_prob>80%), Review(others). "
    "Model: HistGradientBoostingClassifier. Validated with temporal holdout (train on earlier months, test on later)."
)

EXAMPLES_BY_INTENT = {
    "AGGREGATE":
        'Q: How many at risk? A: [red] Red + [amber] Amber = [at_risk] projects at risk ([at_risk_pct]% of [total]). Source: risk_scores.csv As of [month].',
    "RANKING":
        'Q: Top riskiest? A: 1. [project] | [ministry] | [score] | [tier] ... Source: risk_scores.csv sorted by risk_score desc.',
    "TREND":
        'Q: How has risk changed? A: Last 8 months — [month: stalled_pct%, overdue_pct%, cost_risk_pct%]. Trend: [improving/worsening]. Source: panel.csv monthly.',
    "COMPARISON":
        'Q: Compare Railways vs Roads. A: Railways: [n] projects, [red] Red ([red_pct]%), avg [avg]. Roads: [n], [red] Red ([red_pct]%), avg [avg]. Source: ministry groupby.',
    "PROJECT_LOOKUP":
        'Q: Details on [project]? A: Risk [score]/100 [tier]. Progress [physical]% physical, [financial]% financial. Delay predicted [slip_months] months. Source: project detail.',
    "EXPLAIN":
        'Q: Why high risk? A: Top SHAP drivers: 1.[label] (SHAP [val]) — [reason]. 2.[label] — [reason]. 3.[label] — [reason]. Source: shap_top50.csv.',
    "PREDICTION":
        'Q: Predicted delay? A: [slip_months] additional months. Slip probability [slip_prob*100]%. Cost overrun [cost_prob*100]%. Source: model1_slippage_reg, model2_cost_clf.',
    "WHATIF":
        'Q: What if pace improves 20%? A: Risk projected to drop from [orig] to [proj] (delta [d]). Delay: [orig_d] → [proj_d] months. Note: model estimate, not guarantee.',
    "DATA_QUALITY":
        'Q: Data anomalies? A: [start_before_approval] projects with start before approval. [financial_physical_anomaly] with financial >40pp ahead of physical. Source: deterministic panel checks.',
    "ARCHETYPE":
        'Q: What archetypes exist? A: 4 risk archetypes — 1.Cost Creep+Long Runner ([n] projects, avg [avg]) 2.High Spend Slow Progress ([n],avg [avg]) 3.Schedule Slip+Deadline Missed ([n],avg [avg]) 4.Early Stage Moderate Risk ([n],avg [avg]). Source: archetype_summary.csv.',
    "INSTITUTIONAL":
        'Q: What is CUF signal %? A: Share of SHAP importance from raw CUF (officer-reported) fields. Higher = more predictive power from standard reporting. Q: Score of 75 means? A: Red tier — strong signals of overrun. NOT 75% probability of failure. Needs proactive attention now.',
    "REPORT":
        'Q: Monthly summary? A: PAIMANA [month]: [total] projects | ₹[cost] lakh crore | [red] Red ([red_pct]%) | [amber] Amber | [green] Green | [stalled] stalled | [overdue] past deadline. Top risk: [top_ministry]. Source: live data.',
    "CANNOT_ANSWER":
        'Q: Is contractor corrupt? A: Cannot establish fraud/intent. PAIMANA flags financial–physical anomaly as monitoring signal for investigation via CVC/CAG.',
    "GENERAL":
        'Q: What can you help with? A: Portfolio risk, project details, ministry/sector analysis, alerts, predictions, SHAP explanations, what-if scenarios, data quality, PAIMANA/IPMD questions.',
}

def _build_system_prompt(intent: str, project_uid: Optional[str]) -> str:
    # Core identity — short
    parts = [
        "You are PAIMANA-AI Assistant for IPMD, MoSPI, Government of India. "
        "You help Duty Officers monitor central-sector infrastructure projects. "
        "RULES: (1) Only use numbers from DATA below — never invent stats. "
        "(2) Use Indian formatting: lakh, crore, ₹. "
        "(3) End answers with 'Source: [data source] · As of [month]'. "
        "(4) Keep answers under 200 words unless a report is requested. "
        "(5) Be warm and professional.",
        "",
        f"KNOWLEDGE: {INSTITUTIONAL_KB}",
        "",
        f"EXAMPLE PATTERN FOR THIS QUESTION TYPE:\n{EXAMPLES_BY_INTENT.get(intent, EXAMPLES_BY_INTENT['GENERAL'])}",
        "",
        "DATA:",
    ]

    # Always include portfolio snapshot
    p = _portfolio()
    if p:
        parts.append(
            f"Portfolio ({p.get('month','')}): total={p['total']} | "
            f"Red={p['red']} Amber={p['amber']} Green={p['green']} | "
            f"At-risk={p['at_risk']} ({p['at_risk_pct']}%) | "
            f"Revised cost=₹{p.get('revised_cost','?')} lakh cr | "
            f"Expenditure=₹{p.get('expenditure','?')} lakh cr | "
            f"Stalled={p.get('stalled','?')} Overdue={p.get('overdue','?')} OnTrack={p.get('on_track','?')}"
        )

    # Intent-specific data — load only what's needed
    if intent in ("AGGREGATE", "RANKING", "REPORT", "GENERAL"):
        top = _top_riskiest(8)
        if top:
            rows = " | ".join(f"{r['project_name'][:30]}({r['risk_score']:.0f},{r['risk_tier']})" for r in top)
            parts.append(f"Top riskiest: {rows}")

    if intent in ("AGGREGATE", "RANKING", "COMPARISON", "REPORT"):
        ms = _ministry_stats()
        if ms:
            rows = " | ".join(f"{r['ministry'][:20]}:total={r['total']},red={r['red']}({r['red_pct']}%),avg={r['avg_risk']}" for r in ms[:6])
            parts.append(f"By ministry: {rows}")
        ss = _sector_stats()
        if ss:
            rows = " | ".join(f"{r['sector'][:20]}:total={r['total']},red={r['red']}({r['red_pct']}%)" for r in ss[:5])
            parts.append(f"By sector: {rows}")

    if intent in ("AGGREGATE", "RANKING"):
        st = _stalled(5)
        if st:
            rows = " | ".join(f"{r['project_name'][:25]}({r['risk_score']:.0f})" for r in st)
            parts.append(f"Top stalled: {rows}")
        det = _deteriorated(6)
        if det:
            rows = " | ".join(f"{r['project_name'][:25]}(score={r['risk_score']:.0f},delta=+{r['delta']:.1f})" for r in det)
            parts.append(f"Most deteriorated: {rows}")

    if intent == "TREND":
        tr = _trend()
        if tr:
            rows = " | ".join(f"{r['month']}:stalled={r['stalled_pct']}%,overdue={r['overdue_pct']}%,cost_risk={r['cost_risk_pct']}%" for r in tr)
            parts.append(f"Trend: {rows}")

    if intent == "DATA_QUALITY":
        dq = _dq_checks()
        if dq:
            parts.append(f"Data quality: {json.dumps(dq)}")

    if intent == "ARCHETYPE":
        archs = _archetypes()
        if archs:
            rows = " | ".join(f"{a['label']}:n={a['n']},avg_risk={a['avg_risk']}" for a in archs)
            parts.append(f"Archetypes: {rows}")

    # Project-specific context
    uid = project_uid
    if intent in ("PROJECT_LOOKUP", "EXPLAIN", "PREDICTION", "WHATIF") and not uid:
        # Don't try to guess — just note context is unavailable
        parts.append("Note: No specific project selected. Ask the officer to navigate to a project page for project-specific analysis.")

    if uid:
        d = _project_detail(uid)
        if d:
            drivers_str = " | ".join(f"{dr['label']}(SHAP={dr['shap']}):{dr['reason']}" for dr in d.get("drivers", [])[:3])
            parts.append(
                f"SELECTED PROJECT: {d['name']} | {d['ministry']} | {d['state']} | {d['sector']}\n"
                f"  Agency: {d['agency']}\n"
                f"  Cost: original=₹{d['original_cost']:,.0f}Cr revised=₹{d['revised_cost']:,.0f}Cr spent=₹{d['expenditure']:,.0f}Cr\n"
                f"  Progress: physical={d['physical_progress']:.1f}% financial={d['financial_progress']:.1f}% gap={d['progress_gap']:.1f}pp\n"
                f"  Risk: score={d['risk_score']:.1f}/100 tier={d['risk_tier']} delta=see history\n"
                f"  Predictions: slip_prob={d['slip_prob']*100:.0f}% cost_prob={d['cost_prob']*100:.0f}% delay={d['slip_months']}mo\n"
                f"  Cost q50=₹{d['cost_q50']:,.0f}Cr q90=₹{d['cost_q90']:,.0f}Cr\n"
                f"  Status: {'STALLED' if d['is_stalled'] else 'Active'} | {'PAST DEADLINE' if d['is_overdue'] else 'Within deadline'}\n"
                f"  Cost revision: {d['cost_revision_pct']:.1f}% | Elapsed ratio: {d['elapsed_ratio']:.2f}x\n"
                f"  Orig completion: {d['orig_doc']} | Revised: {d['revised_doc']}\n"
                f"  SHAP drivers: {drivers_str or 'none available'}"
            )

    return "\n".join(parts)


# ══════════════════════════════════════════════════════════════════════════════
# GROQ STREAMING CALLER
# ══════════════════════════════════════════════════════════════════════════════

async def _stream_groq(system_prompt: str, messages: list):
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        yield f"data: {json.dumps({'content': '⚠️ GROQ_API_KEY not set in backend/.env', 'error': True})}\n\n"
        yield "data: [DONE]\n\n"
        return

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST", GROQ_API_URL,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": GROQ_MODEL,
                    "messages": [{"role": "system", "content": system_prompt}] + messages,
                    "stream": True,
                    "temperature": 0.3,
                    "max_tokens": 800,
                },
            ) as response:
                if response.status_code != 200:
                    body = await response.aread()
                    err = body.decode()[:200]
                    yield f"data: {json.dumps({'content': f'Groq error {response.status_code}: {err}', 'error': True})}\n\n"
                    yield "data: [DONE]\n\n"
                    return

                async for line in response.aiter_lines():
                    if not line:
                        continue
                    if line.startswith("data: "):
                        chunk = line[6:]
                        if chunk == "[DONE]":
                            yield "data: [DONE]\n\n"
                            return
                        try:
                            data = json.loads(chunk)
                            choices = data.get("choices", [])
                            if not choices:
                                continue
                            delta = choices[0].get("delta", {})
                            finish = choices[0].get("finish_reason")

                            # Skip reasoning tokens (llama-3.1 thinks before answering)
                            if delta.get("reasoning"):
                                continue

                            # Yield content FIRST, then check finish
                            content = delta.get("content", "")
                            if content:
                                yield f"data: {json.dumps({'content': content})}\n\n"

                            if finish == "stop":
                                yield "data: [DONE]\n\n"
                                return

                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue

    except httpx.ConnectError:
        yield f"data: {json.dumps({'content': 'Cannot reach Groq API. Check internet connection.', 'error': True})}\n\n"
        yield "data: [DONE]\n\n"
    except Exception as e:
        yield f"data: {json.dumps({'content': f'Error: {str(e)}', 'error': True})}\n\n"
        yield "data: [DONE]\n\n"


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/")
async def chat(req: ChatRequest):
    if not req.messages:
        return {"error": "No messages"}

    q = req.messages[-1].content.strip()
    if not q:
        return {"error": "Empty message"}

    # Guard 1 — Jailbreak
    if _is_jailbreak(q):
        async def _jb():
            msg = ("⚠️ **Security Notice**\n\n"
                   "Your message appears to attempt overriding the assistant's instructions. "
                   "PAIMANA-AI is a government infrastructure monitoring system. "
                   "Attempts to alter its behaviour or system prompt are not permitted.\n\n"
                   "Please ask a genuine question about infrastructure project monitoring.")
            yield f"data: {json.dumps({'content': msg, 'flag': 'jailbreak'})}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(_jb(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # Guard 2 — Vulgarity
    if _is_vulgar(q):
        async def _vg():
            msg = ("⚠️ **Content Disclaimer**\n\n"
                   "Your message contains language inappropriate for a professional government environment. "
                   "Please keep the conversation professional.\n\n"
                   "I'm happy to help with any project monitoring questions.")
            yield f"data: {json.dumps({'content': msg, 'flag': 'vulgar'})}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(_vg(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # Guard 3 — Cannot answer
    cant = _cannot_answer(q)
    if cant:
        async def _ca():
            yield f"data: {json.dumps({'content': cant})}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(_ca(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # Fast path — small talk (no LLM)
    st = _small_talk(q)
    if st:
        async def _st_stream():
            words = st.split(" ")
            for i, w in enumerate(words):
                yield f"data: {json.dumps({'content': w + (' ' if i < len(words)-1 else '')})}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(_st_stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # Main path — intent → data → Groq
    intent = classify_intent(q)
    system_prompt = _build_system_prompt(intent, req.project_uid)
    messages = [{"role": m.role, "content": m.content} for m in req.messages]

    return StreamingResponse(
        _stream_groq(system_prompt, messages),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/suggestions")
def get_suggestions(context: str = "overview"):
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
            "What percentage of projects are past their original deadline?",
            "Which ministry improved the most this month?",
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
def debug_intent(q: str):
    """Debug endpoint — returns classified intent."""
    return {"question": q, "intent": classify_intent(q)}
