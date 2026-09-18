"""SQLAlchemy ORM models — 16 tables per PRD v3.0 section 7.2.

9 seeded from real data (projects, project_snapshots, progress_snapshots,
predictions, model_versions, ingestion_runs, alerts, revisions,
data_quality_checks). 7 schema-only, awaiting PAIMANA-CRIP integration or
the What-If rework sub-project (milestones, land_row, clearances, tenders,
pmg_issues, evidence_documents, interventions).
"""
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def _now():
    return datetime.now(timezone.utc)


# --- Seeded from real data ---------------------------------------------

class Project(Base):
    __tablename__ = "projects"

    uid = Column(String, primary_key=True)
    project_name = Column(String, nullable=False)
    agency = Column(String)
    project_code = Column(String)
    ministry = Column(String)
    sector = Column(String)
    state = Column(String)


class ProjectSnapshot(Base):
    __tablename__ = "project_snapshots"
    __table_args__ = (UniqueConstraint("uid", "report_month", name="uq_project_snapshot_uid_month"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    report_month = Column(String(7), nullable=False)
    original_cost = Column(Float)
    revised_cost = Column(Float)
    anticipated_cost = Column(Float)
    latest_cost = Column(Float)
    expenditure = Column(Float)
    approval_date = Column(String)
    start_date = Column(String)
    original_doc = Column(String)
    revised_doc = Column(String)
    anticipated_doc = Column(String)
    raw_row = Column(JSON, nullable=False)  # full panel.csv row (68 columns) — see spec Components


class ProgressSnapshot(Base):
    __tablename__ = "progress_snapshots"
    __table_args__ = (UniqueConstraint("uid", "report_month", name="uq_progress_snapshot_uid_month"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    report_month = Column(String(7), nullable=False)
    physical_progress = Column(Float)
    financial_progress_pct = Column(Float)
    progress_gap_pct = Column(Float)
    is_stalled = Column(Integer)


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (UniqueConstraint("uid", "report_month", name="uq_prediction_uid_month"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    report_month = Column(String(7), nullable=False)
    risk_score = Column(Float)
    risk_tier = Column(String)
    risk_score_delta = Column(Float)
    slip_prob = Column(Float)
    cost_prob = Column(Float)
    slip_months_pred = Column(Float)
    cost_q50_pred = Column(Float)
    cost_q90_pred = Column(Float)
    alert_type = Column(String)
    model_version_id = Column(Integer, ForeignKey("model_versions.id"))


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, unique=True, nullable=False)
    file_path = Column(String, nullable=False)
    file_sha256 = Column(String, nullable=False)
    file_mtime = Column(String, nullable=False)
    loaded_at = Column(DateTime, default=_now)


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String, nullable=False)
    received_at = Column(DateTime, default=_now)
    row_count = Column(Integer, nullable=False)
    validation_outcome = Column(String, nullable=False)
    notes = Column(String)


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    report_month = Column(String(7), nullable=False)
    alert_type = Column(String, nullable=False)
    risk_score = Column(Float)
    risk_score_delta = Column(Float)


class Revision(Base):
    __tablename__ = "revisions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    field_name = Column(String, nullable=False)
    old_value = Column(String)
    new_value = Column(String)
    effective_report_month = Column(String(7), nullable=False)


class DataQualityCheck(Base):
    __tablename__ = "data_quality_checks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ingestion_run_id = Column(Integer, ForeignKey("ingestion_runs.id"), nullable=False)
    check_name = Column(String, nullable=False)
    passed = Column(Boolean, nullable=False)
    detail = Column(String)


# --- Schema only — no source data yet (spec: 7 data-less tables) -------

class Milestone(Base):
    __tablename__ = "milestones"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    milestone_name = Column(String)
    scheduled_start = Column(String)
    scheduled_finish = Column(String)
    revised_finish = Column(String)
    actual_finish = Column(String)
    cost = Column(Float)


class LandRow(Base):
    __tablename__ = "land_row"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    area = Column(Float)
    remaining_pct = Column(Float)
    expected_acquisition_date = Column(String)
    row_status = Column(String)


class Clearance(Base):
    __tablename__ = "clearances"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    clearance_type = Column(String)
    required = Column(Boolean)
    status = Column(String)
    requested_at = Column(String)
    approved_at = Column(String)


class Tender(Base):
    __tablename__ = "tenders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    tender_id = Column(String)
    tender_type = Column(String)
    publish_date = Column(String)
    bid_due_date = Column(String)
    award_date = Column(String)


class PmgIssue(Base):
    __tablename__ = "pmg_issues"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    issue_id = Column(String)
    category = Column(String)
    opened_at = Column(String)
    status = Column(String)
    resolved_at = Column(String)
    linked_milestone_id = Column(Integer, ForeignKey("milestones.id"))


class EvidenceDocument(Base):
    __tablename__ = "evidence_documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    doc_type = Column(String)
    storage_reference = Column(String)
    extraction_status = Column(String)


class Intervention(Base):
    __tablename__ = "interventions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    uid = Column(String, ForeignKey("projects.uid"), nullable=False)
    created_at = Column(DateTime, default=_now)
    scenario_json = Column(JSON)
    baseline_risk_score = Column(Float)
    projected_risk_score = Column(Float)
