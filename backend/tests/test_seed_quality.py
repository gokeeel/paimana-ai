from backend.app.db.models import Base, DataQualityCheck, IngestionRun


def test_log_ingestion_run_writes_run_and_checks(test_engine, db_session):
    from backend.app.db.seed import log_ingestion_run

    Base.metadata.create_all(test_engine)

    run = log_ingestion_run(
        db_session,
        source="panel.csv",
        row_count=33195,
        checks=[
            ("row_count_positive", True, "33195 rows"),
            ("uid_not_null", True, "0 null uids"),
        ],
    )

    assert run.id is not None
    assert db_session.query(IngestionRun).count() == 1
    saved = db_session.query(IngestionRun).first()
    assert saved.source == "panel.csv"
    assert saved.row_count == 33195
    assert saved.validation_outcome == "pass"

    checks = db_session.query(DataQualityCheck).filter_by(ingestion_run_id=run.id).all()
    assert len(checks) == 2
    assert {c.check_name for c in checks} == {"row_count_positive", "uid_not_null"}
    assert all(c.passed for c in checks)


def test_log_ingestion_run_fails_when_any_check_fails(test_engine, db_session):
    from backend.app.db.seed import log_ingestion_run

    Base.metadata.create_all(test_engine)

    run = log_ingestion_run(
        db_session,
        source="risk_scores.csv",
        row_count=1775,
        checks=[("uid_not_null", False, "3 null uids found")],
    )
    assert run.validation_outcome == "fail"
