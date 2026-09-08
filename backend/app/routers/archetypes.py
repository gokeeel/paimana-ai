"""Risk Archetypes endpoint — reads risk_archetypes.csv and archetype_summary.csv."""
from pathlib import Path
from fastapi import APIRouter, HTTPException
import pandas as pd
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter(prefix="/api/archetypes", tags=["archetypes"])

MODEL_DATA_DIR = Path(__file__).resolve().parents[3] / "model_data"

# ── Response models ────────────────────────────────────────────────────────────

class ArchetypeSummary(BaseModel):
    archetype_id: int
    label: str
    short_label: str
    n_projects: int
    avg_risk_score: float
    description: str
    color: str
    icon: str

class ArchetypeProject(BaseModel):
    uid: str
    project_name: str
    risk_score: float
    archetype_id: int

class ArchetypeDetail(BaseModel):
    summary: List[ArchetypeSummary]
    projects: List[ArchetypeProject]

# ── Archetype metadata — human labels and descriptions ───────────────────────

ARCHETYPE_META = {
    0: {
        "short_label": "Cost Creep + Long Runner",
        "description": (
            "Projects already significantly revised upward in cost, well past their planned "
            "duration, and originally long-duration schemes. These are chronic overrun cases — "
            "costs have escalated but physical completion is lagging. Often seen in large road "
            "and railway projects in difficult terrain."
        ),
        "color": "#e53935",
        "icon": "trending-up",
    },
    1: {
        "short_label": "High Spend, Slow Progress",
        "description": (
            "High cost revision combined with high financial burn but low physical progress. "
            "Budget is being consumed faster than work is being done — a classic signal of "
            "contractor inefficiency, re-tendering cycles, or scope creep without delivery. "
            "Immediate investigation of expenditure vs. milestone achievement is warranted."
        ),
        "color": "#f57c00",
        "icon": "alert-triangle",
    },
    2: {
        "short_label": "Schedule Slip + Deadline Missed",
        "description": (
            "Projects that have already slipped their original completion date and are now "
            "well beyond their planned schedule. Elapsed time far exceeds original duration. "
            "Financial progress is high but physical completion is not keeping pace — "
            "likely due to execution bottlenecks, land acquisition issues, or stalled works."
        ),
        "color": "#7b1fa2",
        "icon": "clock",
    },
    3: {
        "short_label": "Early Stage, Moderate Risk",
        "description": (
            "Relatively early-stage projects with cost revision already showing and schedule "
            "slippage beginning. Risk is moderate now but the trend is concerning — if not "
            "addressed early, these projects are likely to migrate to higher-risk archetypes. "
            "Good candidates for preventive monitoring and early intervention."
        ),
        "color": "#0288d1",
        "icon": "eye",
    },
}

def _clean_label(raw_label: str) -> str:
    """Shorten the raw feature-concatenated label for display."""
    parts = [p.strip() for p in raw_label.split('+')]
    return ' + '.join(parts[:2]) if len(parts) > 2 else raw_label


@router.get("", response_model=ArchetypeDetail)
def get_archetypes():
    summary_path = MODEL_DATA_DIR / "archetype_summary.csv"
    projects_path = MODEL_DATA_DIR / "risk_archetypes.csv"

    if not summary_path.exists() or not projects_path.exists():
        raise HTTPException(status_code=404, detail="Archetype data files not found in model_data/")

    summary_df = pd.read_csv(summary_path)
    projects_df = pd.read_csv(projects_path)

    summaries = []
    for _, row in summary_df.iterrows():
        aid = int(row["archetype_id"])
        meta = ARCHETYPE_META.get(aid, {
            "short_label": f"Archetype {aid}",
            "description": row["archetype_label"],
            "color": "#607d8b",
            "icon": "layers",
        })
        summaries.append(ArchetypeSummary(
            archetype_id=aid,
            label=row["archetype_label"],
            short_label=meta["short_label"],
            n_projects=int(row["n_projects"]),
            avg_risk_score=round(float(row["avg_risk_score"]), 1),
            description=meta["description"],
            color=meta["color"],
            icon=meta["icon"],
        ))

    # Sort by avg_risk_score descending
    summaries.sort(key=lambda x: -x.avg_risk_score)

    projects = [
        ArchetypeProject(
            uid=str(row["uid"]),
            project_name=str(row["project_name"]),
            risk_score=round(float(row["risk_score"]), 1),
            archetype_id=int(row["archetype_id"]),
        )
        for _, row in projects_df.iterrows()
    ]

    return ArchetypeDetail(summary=summaries, projects=projects)
