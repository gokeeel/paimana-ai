"""DB-backed GET /api/projects (list) query — proof of concept for the DB layer cutover.

Read-only, one endpoint, behind the PROJECTS_LIST_FROM_DB flag in
backend/app/routers/projects.py. See
docs/superpowers/specs/2026-09-18-db-cutover-poc-design.md.

The pandas path reads risk_scores.csv, which denormalizes original_cost/physical_progress
onto each prediction row. The DB schema is normalized — those fields live in
project_snapshots/progress_snapshots — so this is a real 4-table join, pushed down to SQL
(WHERE/ORDER BY/LIMIT), not loaded into memory and filtered in Python.
"""
from sqlalchemy import func, or_, select

from ..db.models import Prediction, Project, ProjectSnapshot, ProgressSnapshot
from ..db.session import SessionLocal

SORT_COLUMNS = {
    "risk_score": Prediction.risk_score,
    "original_cost": ProjectSnapshot.original_cost,
    "physical_progress": ProgressSnapshot.physical_progress,
    "project_name": Project.project_name,
}


def list_projects_from_db(
    page: int, page_size: int, sort_by: str, sort_order: str,
    ministry: str = None, sector: str = None, state: str = None, risk_tier: str = None,
    cost_min: float = None, cost_max: float = None, search: str = None,
    session=None,  # injectable for tests; defaults to the app-wide SessionLocal
) -> dict:
    owns_session = session is None
    session = session or SessionLocal()
    try:
        latest_month = session.execute(select(func.max(Prediction.report_month))).scalar()
        if latest_month is None:
            return {"total": 0, "rows": []}

        base = (
            select(
                Project.uid, Project.project_name, Project.ministry, Project.sector, Project.state,
                ProjectSnapshot.original_cost, ProjectSnapshot.revised_cost,
                ProgressSnapshot.physical_progress,
                Prediction.risk_score, Prediction.risk_tier, Prediction.report_month,
            )
            .select_from(Prediction)
            .join(Project, Project.uid == Prediction.uid)
            .join(
                ProjectSnapshot,
                (ProjectSnapshot.uid == Prediction.uid) & (ProjectSnapshot.report_month == Prediction.report_month),
            )
            .join(
                ProgressSnapshot,
                (ProgressSnapshot.uid == Prediction.uid) & (ProgressSnapshot.report_month == Prediction.report_month),
            )
            .where(Prediction.report_month == latest_month)
        )

        if ministry:
            base = base.where(Project.ministry == ministry)
        if sector:
            base = base.where(Project.sector == sector)
        if state:
            base = base.where(Project.state == state)
        if risk_tier:
            base = base.where(Prediction.risk_tier == risk_tier)
        if cost_min is not None:
            base = base.where(ProjectSnapshot.original_cost >= cost_min)
        if cost_max is not None:
            base = base.where(ProjectSnapshot.original_cost <= cost_max)
        if search:
            base = base.where(or_(Project.project_name.ilike(f"%{search}%"), Project.uid.contains(search)))

        total = session.execute(select(func.count()).select_from(base.subquery())).scalar()

        sort_col = SORT_COLUMNS[sort_by]
        base = base.order_by(sort_col.desc() if sort_order == "desc" else sort_col.asc())
        base = base.offset((page - 1) * page_size).limit(page_size)

        rows = session.execute(base).all()
        return {
            "total": total,
            "rows": [
                {
                    "uid": r.uid, "project_name": r.project_name, "ministry": r.ministry,
                    "sector": r.sector, "state": r.state,
                    "original_cost": r.original_cost or 0, "revised_cost": r.revised_cost or 0,
                    "physical_progress": r.physical_progress or 0,
                    "risk_score": r.risk_score, "risk_tier": r.risk_tier,
                    "last_updated": r.report_month,
                }
                for r in rows
            ],
        }
    finally:
        if owns_session:
            session.close()
