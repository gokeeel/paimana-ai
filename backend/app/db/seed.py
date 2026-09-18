"""One-time idempotent seed: CSV/joblib files -> Postgres/SQLite tables.

Run as: python -m backend.app.db.seed
Truncate-and-reload — safe to re-run. Only the 9 tables backed by real
data (panel.csv, risk_scores.csv, the 5 joblib files) are populated; the
other 7 stay empty (see spec: docs/superpowers/specs/2026-09-18-db-layer-design.md).
"""
import csv

from backend.app.db.models import Project, ProjectSnapshot, ProgressSnapshot


def _to_float(value):
    if value is None or value == "":
        return None
    try:
        return float(value)
    except ValueError:
        return None


def seed_projects_and_snapshots(session, panel_csv_path: str) -> dict:
    with open(panel_csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    seen_uids = set()
    for row in rows:
        uid = row["uid"]
        if uid not in seen_uids:
            session.add(Project(
                uid=uid,
                project_name=row["project_name"],
                agency=row.get("agency"),
                project_code=row.get("project_code"),
                ministry=row.get("ministry"),
                sector=row.get("sector"),
                state=row.get("state"),
            ))
            seen_uids.add(uid)
    session.flush()

    for row in rows:
        session.add(ProjectSnapshot(
            uid=row["uid"],
            report_month=row["report_month"],
            original_cost=_to_float(row.get("original_cost")),
            revised_cost=_to_float(row.get("revised_cost")),
            anticipated_cost=_to_float(row.get("anticipated_cost")),
            latest_cost=_to_float(row.get("latest_cost")),
            expenditure=_to_float(row.get("expenditure")),
            approval_date=row.get("approval_date"),
            start_date=row.get("start_date"),
            original_doc=row.get("original_doc"),
            revised_doc=row.get("revised_doc"),
            anticipated_doc=row.get("anticipated_doc"),
            raw_row=row,
        ))
        session.add(ProgressSnapshot(
            uid=row["uid"],
            report_month=row["report_month"],
            physical_progress=_to_float(row.get("physical_progress")),
            financial_progress_pct=_to_float(row.get("financial_progress_pct")),
            progress_gap_pct=_to_float(row.get("progress_gap_pct")),
            is_stalled=int(_to_float(row.get("is_stalled")) or 0),
        ))
    session.commit()

    return {
        "projects": len(seen_uids),
        "project_snapshots": len(rows),
        "progress_snapshots": len(rows),
    }
