"""initial schema — all 16 PRD entities

Frozen column-by-column snapshot of models.py as of this revision — NOT a
live Base.metadata.create_all(), so a future models.py change doesn't
retroactively rewrite this migration's history. New columns/tables need a
new revision (0002, ...).

Revision ID: 0001
Revises:
Create Date: 2026-09-18
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("uid", sa.String, primary_key=True),
        sa.Column("project_name", sa.String, nullable=False),
        sa.Column("agency", sa.String),
        sa.Column("project_code", sa.String),
        sa.Column("ministry", sa.String),
        sa.Column("sector", sa.String),
        sa.Column("state", sa.String),
    )

    op.create_table(
        "model_versions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("name", sa.String, nullable=False, unique=True),
        sa.Column("file_path", sa.String, nullable=False),
        sa.Column("file_sha256", sa.String, nullable=False),
        sa.Column("file_mtime", sa.String, nullable=False),
        sa.Column("loaded_at", sa.DateTime),
    )

    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("source", sa.String, nullable=False),
        sa.Column("received_at", sa.DateTime),
        sa.Column("row_count", sa.Integer, nullable=False),
        sa.Column("validation_outcome", sa.String, nullable=False),
        sa.Column("notes", sa.String),
    )

    op.create_table(
        "project_snapshots",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("report_month", sa.String(7), nullable=False),
        sa.Column("original_cost", sa.Float),
        sa.Column("revised_cost", sa.Float),
        sa.Column("anticipated_cost", sa.Float),
        sa.Column("latest_cost", sa.Float),
        sa.Column("expenditure", sa.Float),
        sa.Column("approval_date", sa.String),
        sa.Column("start_date", sa.String),
        sa.Column("original_doc", sa.String),
        sa.Column("revised_doc", sa.String),
        sa.Column("anticipated_doc", sa.String),
        sa.Column("raw_row", sa.JSON, nullable=False),
        sa.UniqueConstraint("uid", "report_month", name="uq_project_snapshot_uid_month"),
    )

    op.create_table(
        "progress_snapshots",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("report_month", sa.String(7), nullable=False),
        sa.Column("physical_progress", sa.Float),
        sa.Column("financial_progress_pct", sa.Float),
        sa.Column("progress_gap_pct", sa.Float),
        sa.Column("is_stalled", sa.Integer),
        sa.UniqueConstraint("uid", "report_month", name="uq_progress_snapshot_uid_month"),
    )

    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("report_month", sa.String(7), nullable=False),
        sa.Column("risk_score", sa.Float),
        sa.Column("risk_tier", sa.String),
        sa.Column("risk_score_delta", sa.Float),
        sa.Column("slip_prob", sa.Float),
        sa.Column("cost_prob", sa.Float),
        sa.Column("slip_months_pred", sa.Float),
        sa.Column("cost_q50_pred", sa.Float),
        sa.Column("cost_q90_pred", sa.Float),
        sa.Column("alert_type", sa.String),
        sa.Column("model_version_id", sa.Integer, sa.ForeignKey("model_versions.id")),
        sa.UniqueConstraint("uid", "report_month", name="uq_prediction_uid_month"),
    )

    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("report_month", sa.String(7), nullable=False),
        sa.Column("alert_type", sa.String, nullable=False),
        sa.Column("risk_score", sa.Float),
        sa.Column("risk_score_delta", sa.Float),
    )

    op.create_table(
        "revisions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("field_name", sa.String, nullable=False),
        sa.Column("old_value", sa.String),
        sa.Column("new_value", sa.String),
        sa.Column("effective_report_month", sa.String(7), nullable=False),
    )

    op.create_table(
        "data_quality_checks",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("ingestion_run_id", sa.Integer, sa.ForeignKey("ingestion_runs.id"), nullable=False),
        sa.Column("check_name", sa.String, nullable=False),
        sa.Column("passed", sa.Boolean, nullable=False),
        sa.Column("detail", sa.String),
    )

    op.create_table(
        "milestones",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("milestone_name", sa.String),
        sa.Column("scheduled_start", sa.String),
        sa.Column("scheduled_finish", sa.String),
        sa.Column("revised_finish", sa.String),
        sa.Column("actual_finish", sa.String),
        sa.Column("cost", sa.Float),
    )

    op.create_table(
        "land_row",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("area", sa.Float),
        sa.Column("remaining_pct", sa.Float),
        sa.Column("expected_acquisition_date", sa.String),
        sa.Column("row_status", sa.String),
    )

    op.create_table(
        "clearances",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("clearance_type", sa.String),
        sa.Column("required", sa.Boolean),
        sa.Column("status", sa.String),
        sa.Column("requested_at", sa.String),
        sa.Column("approved_at", sa.String),
    )

    op.create_table(
        "tenders",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("tender_id", sa.String),
        sa.Column("tender_type", sa.String),
        sa.Column("publish_date", sa.String),
        sa.Column("bid_due_date", sa.String),
        sa.Column("award_date", sa.String),
    )

    op.create_table(
        "pmg_issues",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("issue_id", sa.String),
        sa.Column("category", sa.String),
        sa.Column("opened_at", sa.String),
        sa.Column("status", sa.String),
        sa.Column("resolved_at", sa.String),
        sa.Column("linked_milestone_id", sa.Integer, sa.ForeignKey("milestones.id")),
    )

    op.create_table(
        "evidence_documents",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("doc_type", sa.String),
        sa.Column("storage_reference", sa.String),
        sa.Column("extraction_status", sa.String),
    )

    op.create_table(
        "interventions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("uid", sa.String, sa.ForeignKey("projects.uid"), nullable=False),
        sa.Column("created_at", sa.DateTime),
        sa.Column("scenario_json", sa.JSON),
        sa.Column("baseline_risk_score", sa.Float),
        sa.Column("projected_risk_score", sa.Float),
    )


def downgrade() -> None:
    for table in [
        "interventions", "evidence_documents", "pmg_issues", "tenders",
        "clearances", "land_row", "milestones", "data_quality_checks",
        "revisions", "alerts", "predictions", "progress_snapshots",
        "project_snapshots", "ingestion_runs", "model_versions", "projects",
    ]:
        op.drop_table(table)
