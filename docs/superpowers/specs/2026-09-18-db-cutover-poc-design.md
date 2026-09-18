# DB Layer Cutover — Proof of Concept — Design Spec

**Scope:** Item 4 of 4 in the "buildable without new external data" list from
`docs/superpowers/specs/2026-09-18-prd-v3-implementation-status.md` §4 — flagged there as
needing a decision before starting, unlike the other three. User's chosen scope: **read-only
proof on one endpoint** — `GET /api/projects` (the list endpoint only, not detail or history),
behind an env-var flag, off by default. Every other endpoint, including the other two
`/api/projects/*` routes, keeps reading pandas/CSV exactly as today.

## Why this endpoint

`GET /api/projects` is representative (pagination, filtering, sorting, a multi-table join) but
bounded — a single read path, no writes, easy to compare output against the existing pandas
implementation row-for-row.

## Design

**Flag:** `PROJECTS_LIST_FROM_DB` env var, unset/false by default. `backend/app/routers/
projects.py`'s `list_projects` branches on it at the top — same function signature and response
schema either way, so the frontend and every test that calls this endpoint is unaffected unless
the flag is explicitly set.

**Query:** the pandas path currently joins `latest_risk_scores()` (single-row-per-project,
denormalized: `original_cost`, `physical_progress`, etc. baked into `risk_scores.csv` alongside
the prediction) with `latest_panel()` for `revised_cost`. The DB layer's schema is normalized —
those denormalized fields live in `project_snapshots`/`progress_snapshots`, not on `predictions`
— so the DB path is a 4-table join: `predictions` (latest `report_month`) → `projects` (name/
ministry/sector/state) → `project_snapshots` (cost fields, same `report_month`) →
`progress_snapshots` (physical progress, same `report_month`). This is a real structural
difference worth surfacing, not glossed over: the DB schema is *more correct* (normalized,
point-in-time joined by `report_month`) but means every "give me the latest snapshot" query has
to do more work than reading one denormalized CSV row.

**Filtering, sorting, pagination:** pushed down to SQL (`WHERE`, `ORDER BY`, `LIMIT`/`OFFSET`),
not loaded into memory and filtered in Python — the actual point of proving this path works, not
just proving the ORM can load rows.

## Validation

- `backend/tests/test_db_projects_list.py` — seeds an in-memory/temp-file SQLite DB via the
  existing `backend/app/db/seed.py`, exercises the query function directly (filters, sort,
  pagination, search) against known seeded rows.
- Manual comparison: run the live app with the flag off (pandas, current behavior) and on (DB),
  same query params, same page — compare `total` and the returned `uid` list. Documented in
  `model_data/DB_CUTOVER_POC_RESULTS.md` (repo convention keeps result docs in `model_data/`
  even for backend-focused work, alongside every other sub-project's results doc).

## Explicitly out of scope

- `/api/projects/{uid}` and `/api/projects/{uid}/history` — pandas only, unchanged.
- Every other router — unchanged.
- Making the flag default-on, or removing the pandas path — that's the actual cutover decision,
  which this proof-of-concept exists to inform, not make.
- Wiring `DATABASE_URL` to a real Postgres instance in any deployed environment — this is
  validated against local SQLite (the same fallback `backend/app/db/session.py` already uses for
  dev/tests), consistent with the DB layer sub-project's own scope.
