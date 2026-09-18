# DB Layer (Additive Adapter) — Design Spec

**Date:** 2026-09-18
**Status:** Approved, ready for implementation plan
**Scope:** First of five sequenced sub-projects implementing PAIMANA-AI Updated Integration PRD v3.0 in what's buildable without external PAIMANA-CRIP data/API access. Order: bug fixes (done) → **DB layer (this spec)** → ML correctness (Phase 0 targets) → What-If model-based rework → frontend integration UX shells.

## Context

PAIMANA-AI currently has no database — `backend/app/main.py` loads `panel.csv`, `risk_scores.csv`, `risk_summary.json`, `shap_global.csv`, `shap_top50.csv`, `train_forward.csv`, and 5 `.joblib` models into memory at FastAPI startup. All 9 routers query these in-memory pandas DataFrames directly.

PRD v3.0 §7.2 calls for a persistent relational store ("Production implementation should replace the CSV/in-memory approach... PostgreSQL is the current proposed application database") with 16 minimum entities: `projects`, `project_snapshots`, `progress_snapshots`, `milestones`, `land_row`, `clearances`, `tenders`, `pmg_issues`, `revisions`, `evidence_documents`, `predictions`, `alerts`, `interventions`, `model_versions`, `data_quality_checks`, `ingestion_runs`. (Corrected from an earlier miscount of 15 — `data_quality_checks` was omitted on first pass.)

Of these, 9 tables have real, currently-available source data (panel.csv, risk_scores.csv, the 5 joblib model files, and validation results computed during seeding). 7 tables (`milestones`, `land_row`, `clearances`, `tenders`, `pmg_issues`, `evidence_documents`, `interventions`) have **zero data anywhere in this repo** — they depend on PAIMANA-CRIP integration or later sub-projects not yet built (PRD §18, Open Decisions).

## Decision: Additive adapter, not full replace

The DB is added **alongside** the existing CSV/pandas path, not instead of it. No router changes in this sub-project. This is explicitly allowed by PRD §7.2 ("prototype may continue with adapters") and keeps this a bounded, low-risk change — the live API keeps working exactly as it does today while the persistent store is built and validated independently.

Full replacement of router-level pandas queries with DB queries is deferred to a future sub-project, after the DB has been running and validated.

## Decision: Full 16-table schema now, even for data-less tables

Even though 7 tables have no source data today, all 16 are created now per PRD §7.2's full entity list. The 7 data-less tables get schema only — no seed step, 0 rows, ready for Phase 2/3 ingestion once PAIMANA-CRIP integration and the What-If rework provide real data. This was an explicit user choice (over the leaner "minimal now" alternative) to keep the schema PRD-complete from the start.

## Technology choice: SQLAlchemy 2.0 + Alembic + psycopg2

Rejected alternatives:
- **Raw SQL + hand-written `schema.sql`** — no migration history; every future schema change (expected across Phase 2/3/4) becomes a manual, unversioned ALTER in production. Not acceptable for a schema that will evolve.
- **SQLModel** — combines Pydantic + SQLAlchemy in one class, which is appealing given the existing Pydantic v2 `schemas.py`, but its Alembic migration story is less mature and mixing it with the existing hand-written `backend/app/schemas.py` would create two competing model patterns for the same data.

SQLAlchemy + Alembic is the standard, well-supported combination for FastAPI + Postgres and gives versioned, reviewable migrations.

Hosting: **Render Postgres** (same platform as the existing Render-deployed backend, per commit history — `ebe32e3`, `6e1ed54`, `7ec3bd2` show active Render deployment work). Connection via `DATABASE_URL` env var, standard Render convention.

## Components

```
backend/app/db/
  __init__.py
  session.py       # engine + sessionmaker, reads DATABASE_URL
  models.py        # 16 SQLAlchemy ORM model classes
  seed.py          # one-time seed script: CSV/joblib -> DB rows

alembic/
  env.py
  versions/
    0001_initial_schema.py   # creates all 16 tables

alembic.ini
requirements.txt              # + sqlalchemy, alembic, psycopg2-binary
backend/requirements.txt      # + sqlalchemy, alembic, psycopg2-binary

backend/tests/test_db.py      # seed + schema assertions
```

### Table → source data mapping

| Table | Source | Seeded now? |
|---|---|---|
| `projects` | `panel.csv` (distinct uid + master fields) | Yes |
| `project_snapshots` | `panel.csv` (one row per uid × report_month) | Yes |
| `progress_snapshots` | `panel.csv` (physical/financial progress columns) | Yes |
| `predictions` | `risk_scores.csv` | Yes |
| `model_versions` | the 5 `.joblib` filenames + file hash/mtime | Yes |
| `ingestion_runs` | one row per seed script execution (source, received_at, row counts, validation outcome) | Yes |
| `milestones` | — | No (schema only) |
| `land_row` | — | No (schema only) |
| `clearances` | — | No (schema only) |
| `tenders` | — | No (schema only) |
| `pmg_issues` | — | No (schema only) |
| `evidence_documents` | — | No (schema only) |
| `alerts` | derived from existing alert logic in `backend/app/routers/alerts.py` at seed time | Yes |
| `revisions` | derived from `panel.csv` month-over-month cost/date deltas per project | Yes |
| `data_quality_checks` | computed during seed: row-count, uid-uniqueness, required-field-null checks per source file | Yes |
| `interventions` | — | No (schema only; populated once What-If rework sub-project runs real scenarios) |

## Data flow

Unchanged for all existing API endpoints — they keep reading pandas DataFrames exactly as today. The DB is populated via a standalone command:

```
python -m backend.app.db.seed
```

This is idempotent (truncate-and-reload on each run, not append) so it can be re-run safely during development. It is **not** wired into `@app.on_event("startup")` in this sub-project — DB population is an explicit, separate operational step, not a side effect of every backend boot. (Revisit this once the DB becomes the actual read path in the full-replace sub-project.)

## Testing

`backend/tests/test_db.py`:
- Runs `alembic upgrade head` against a test database, asserts all 16 tables exist with expected columns.
- Runs the seed script, asserts `project_snapshots` row count matches `panel.csv` row count, `predictions` row count matches `risk_scores.csv`, `model_versions` has exactly 5 rows.
- Asserts the 7 data-less tables exist and have 0 rows after seeding.
- Re-runs the seed script a second time, asserts row counts are unchanged (idempotency check).

## Out of scope for this sub-project

- Any router querying Postgres instead of pandas (full replace — separate future sub-project)
- Connection pooling tuning, read replicas, backup/DR — no real traffic yet, premature
- Populating the 7 data-less tables — blocked on PAIMANA-CRIP integration or the What-If rework sub-project (PRD §18)
- A `/api/data-quality/*` endpoint exposing `ingestion_runs`/`data_quality_checks` data — that's frontend/API surface work belonging to the Phase 1 integration-UX sub-project, not the DB sub-project
