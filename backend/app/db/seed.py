"""One-time idempotent seed: CSV/joblib files -> Postgres/SQLite tables.

Run as: python -m backend.app.db.seed
Truncate-and-reload — safe to re-run. Only the 9 tables backed by real
data (panel.csv, risk_scores.csv, the 5 joblib files) are populated; the
other 7 stay empty (see spec: docs/superpowers/specs/2026-09-18-db-layer-design.md).
"""
import csv
import hashlib
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from backend.app.db.models import (
    Alert, Clearance, DataQualityCheck, EvidenceDocument, IngestionRun,
    Intervention, LandRow, Milestone, ModelVersion, PmgIssue, Prediction,
    Project, ProjectSnapshot, ProgressSnapshot, Revision, Tender,
)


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


MODEL_FILE_STEMS = [
    "model1_slippage_clf", "model1_slippage_reg",
    "model2_cost_clf", "model2_cost_q50", "model2_cost_q90",
]


def seed_model_versions(session, model_data_dir: str) -> int:
    count = 0
    for name in MODEL_FILE_STEMS:
        path = Path(model_data_dir) / f"{name}.joblib"
        if not path.exists():
            continue
        sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()
        session.add(ModelVersion(
            name=name,
            file_path=str(path),
            file_sha256=sha256,
            file_mtime=mtime,
        ))
        count += 1
    session.commit()
    return count


def seed_predictions(session, risk_scores_csv_path: str) -> int:
    with open(risk_scores_csv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        session.add(Prediction(
            uid=row["uid"],
            report_month=row["report_month"],
            risk_score=_to_float(row.get("risk_score")),
            risk_tier=row.get("risk_tier"),
            risk_score_delta=_to_float(row.get("risk_score_delta")),
            slip_prob=_to_float(row.get("slip_prob")),
            cost_prob=_to_float(row.get("cost_prob")),
            slip_months_pred=_to_float(row.get("slip_months_pred")),
            cost_q50_pred=_to_float(row.get("cost_q50_pred")),
            cost_q90_pred=_to_float(row.get("cost_q90_pred")),
            alert_type=row.get("alert_type") or None,
        ))
    session.commit()
    return len(rows)


REVISION_FIELDS = ["revised_cost", "latest_cost", "anticipated_cost", "revised_doc", "anticipated_doc"]

# Mirrors backend/app/routers/alerts.py's ALERT_TYPE_NORMALISE + fallback-derivation
# logic, so the seeded alerts table matches what the live CSV-driven API reports.
ALERT_TYPE_NORMALISE = {
    "Rapidly Deteriorating": "Rapidly Deteriorating",
    "Newly At Risk":         "Newly at Risk",
    "Newly at Risk":         "Newly at Risk",
    "Stalled and Overdue":   "Stalled / Overdue",
    "Stalled / Overdue":     "Stalled / Overdue",
    "High Cost Escalation Risk": "High Cost Escalation Risk",
}


def _latest_panel_by_uid(panel_csv_path: str) -> dict:
    with open(panel_csv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return {}
    latest_month = max(r["report_month"] for r in rows)
    return {r["uid"]: r for r in rows if r["report_month"] == latest_month}


def _derive_alert_type(row: dict, panel_by_uid: dict) -> str:
    raw_alert = (row.get("alert_type") or "").strip()
    if raw_alert:
        return ALERT_TYPE_NORMALISE.get(raw_alert, raw_alert)

    delta = _to_float(row.get("risk_score_delta")) or 0
    cost_prob = _to_float(row.get("cost_prob")) or 0
    panel_row = panel_by_uid.get(row["uid"])
    is_stalled = int(_to_float(panel_row.get("is_stalled")) or 0) if panel_row else 0
    is_past = int(_to_float(panel_row.get("is_past_orig_doc")) or 0) if panel_row else 0

    if delta > 15:
        return "Rapidly Deteriorating"
    if cost_prob > 0.75:
        return "High Cost Escalation Risk"
    if is_stalled and is_past:
        return "Stalled / Overdue"
    return ""


def seed_alerts(session, risk_scores_csv_path: str, panel_csv_path: str) -> int:
    with open(risk_scores_csv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    panel_by_uid = _latest_panel_by_uid(panel_csv_path)

    count = 0
    for row in rows:
        alert_type = _derive_alert_type(row, panel_by_uid)
        if not alert_type:
            continue
        session.add(Alert(
            uid=row["uid"],
            report_month=row["report_month"],
            alert_type=alert_type,
            risk_score=_to_float(row.get("risk_score")),
            risk_score_delta=_to_float(row.get("risk_score_delta")),
        ))
        count += 1
    session.commit()
    return count


def seed_revisions(session, panel_csv_path: str) -> int:
    with open(panel_csv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    by_uid = defaultdict(list)
    for row in rows:
        by_uid[row["uid"]].append(row)

    count = 0
    for uid, uid_rows in by_uid.items():
        uid_rows.sort(key=lambda r: r["report_month"])
        for prev, curr in zip(uid_rows, uid_rows[1:]):
            for field in REVISION_FIELDS:
                old_value = prev.get(field)
                new_value = curr.get(field)
                if old_value != new_value and new_value not in (None, ""):
                    session.add(Revision(
                        uid=uid,
                        field_name=field,
                        old_value=old_value,
                        new_value=new_value,
                        effective_report_month=curr["report_month"],
                    ))
                    count += 1
    session.commit()
    return count


def log_ingestion_run(session, source: str, row_count: int, checks: list) -> IngestionRun:
    outcome = "pass" if all(passed for _, passed, _ in checks) else "fail"
    run = IngestionRun(source=source, row_count=row_count, validation_outcome=outcome)
    session.add(run)
    session.flush()  # assigns run.id before we reference it below

    for check_name, passed, detail in checks:
        session.add(DataQualityCheck(
            ingestion_run_id=run.id,
            check_name=check_name,
            passed=passed,
            detail=detail,
        ))
    session.commit()
    return run


ALL_TABLES_IN_FK_SAFE_DELETE_ORDER = [
    DataQualityCheck, IngestionRun, Intervention, EvidenceDocument,
    PmgIssue, Tender, Clearance, LandRow, Milestone, Revision, Alert,
    Prediction, ModelVersion, ProgressSnapshot, ProjectSnapshot, Project,
]


def _truncate_all(session):
    for model in ALL_TABLES_IN_FK_SAFE_DELETE_ORDER:
        session.query(model).delete()
    session.commit()


def _count_null_uids(csv_path: str) -> int:
    with open(csv_path, encoding="utf-8") as f:
        return sum(1 for row in csv.DictReader(f) if not (row.get("uid") or "").strip())


def main(panel_csv_path: str, risk_scores_csv_path: str, model_data_dir: str, session) -> dict:
    _truncate_all(session)

    project_counts = seed_projects_and_snapshots(session, panel_csv_path)
    model_count = seed_model_versions(session, model_data_dir)
    prediction_count = seed_predictions(session, risk_scores_csv_path)
    alert_count = seed_alerts(session, risk_scores_csv_path, panel_csv_path)
    revision_count = seed_revisions(session, panel_csv_path)

    panel_null_uids = _count_null_uids(panel_csv_path)
    panel_checks = [
        ("row_count_positive", project_counts["project_snapshots"] > 0, f"{project_counts['project_snapshots']} rows"),
        ("uid_not_null", panel_null_uids == 0, f"{panel_null_uids} rows with null/empty uid"),
    ]
    log_ingestion_run(session, source="panel.csv", row_count=project_counts["project_snapshots"], checks=panel_checks)

    risk_null_uids = _count_null_uids(risk_scores_csv_path)
    risk_checks = [
        ("row_count_positive", prediction_count > 0, f"{prediction_count} rows"),
        ("uid_not_null", risk_null_uids == 0, f"{risk_null_uids} rows with null/empty uid"),
    ]
    log_ingestion_run(session, source="risk_scores.csv", row_count=prediction_count, checks=risk_checks)

    return {
        "projects": project_counts["projects"],
        "project_snapshots": project_counts["project_snapshots"],
        "progress_snapshots": project_counts["progress_snapshots"],
        "predictions": prediction_count,
        "model_versions": model_count,
        "alerts": alert_count,
        "revisions": revision_count,
        "ingestion_runs": 2,
        "data_quality_checks": len(panel_checks) + len(risk_checks),
    }


if __name__ == "__main__":  # pragma: no cover
    from backend.app.db.models import Base
    from backend.app.db.session import SessionLocal
    from backend.app.db.session import engine as _engine

    _repo_root = Path(__file__).resolve().parents[3]
    Base.metadata.create_all(_engine)
    _session = SessionLocal()
    try:
        result = main(
            panel_csv_path=str(_repo_root / "model_data" / "panel.csv"),
            risk_scores_csv_path=str(_repo_root / "model_data" / "risk_scores.csv"),
            model_data_dir=str(_repo_root / "model_data"),
            session=_session,
        )
        print(f"[SEED] Done: {result}")
    finally:
        _session.close()
