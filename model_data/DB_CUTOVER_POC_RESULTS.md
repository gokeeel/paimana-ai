# DB Layer Cutover — Proof of Concept — ACTUAL RESULTS

**Date:** September 18, 2026
**Scope:** `GET /api/projects` (list only), behind `PROJECTS_LIST_FROM_DB` env flag, off by
default. Compared against the live pandas path with the flag off, same seeded SQLite DB, same
query parameters.

Real numbers from running both code paths side by side — not projected.

## Query mechanics: correct

| Check | Result |
|---|---|
| `total` count, unfiltered | Match exactly (1,775 both paths) |
| `uid` ordering, sort by `risk_score` desc, 50 rows | Match exactly |
| `original_cost`, `physical_progress`, `risk_score` values, 50 rows | 0/50 mismatches (risk_score differs only in float-precision noise at the 14th significant digit — SQLite REAL vs. pandas float64 round-tripping, not a real discrepancy) |
| Filtered query (`ministry` + `cost_min`/`cost_max`) total | Match exactly (568 both paths) |
| Pagination (page 1 vs. page 2, no overlap) | ✅ (unit test) |
| Sort by `project_name` asc, actually sorted | ✅ (unit test) |
| `risk_tier` filter returns only that tier | ✅ (unit test) |
| Case-insensitive search | ✅ (unit test) |

The SQL join (`predictions` → `projects` → `project_snapshots` → `progress_snapshots`, filtered
to the latest `report_month`, with `WHERE`/`ORDER BY`/`LIMIT` pushed to the database) produces
identical pagination, sorting, filtering, and numeric results to the pandas path. This part of
the cutover works.

## 🚩 Real finding: `project_name` and `sector` diverge between data sources

| Field | Mismatches (50-row sample) |
|---|---|
| `project_name` | 43/50 |
| `sector` | 46/50 |
| `original_cost` | 0/50 |
| `physical_progress` | 0/50 |

Example, uid `618544`:
- **Pandas path** (`risk_scores.csv`): `"4L twin tube tunnel including approaches from Digdol to
  Khuni Nallah North Bound..."`, sector `"Roads & Highways"`
- **DB path** (`panel.csv` → DB layer's `projects` table): `"4L TWIN TUBE TUNNEL INCLUDING
  APPROACHES FROM DIGDOL TO KHUNI NALLAH (NORTH BOUND CONNECTING WITH EX"`, sector `"ROAD
  TRANSPORT AND"`

**This is not a bug in the query** — both paths correctly return what's actually stored in their
respective source files. `risk_scores.csv` carries a cleaned-up, mixed-case `project_name` and a
renamed sector taxonomy (`"Roads & Highways"`); `panel.csv` (and therefore the DB layer's
`projects` table, seeded from it) carries the raw all-caps CUF `project_name` and an older sector
naming (`"ROAD TRANSPORT AND"`). Numeric fields (cost, progress) agree perfectly because both
files derive them from the same underlying CUF numbers; only the two free-text fields, which
went through some cleanup step between `panel.csv` and `risk_scores.csv` generation that this
repo doesn't document, disagree.

**This corroborates, independently, something `model_data/TRAIN_TEST_SPLIT_AUDIT.md` already
flagged from a completely different angle** (sector distribution mismatch between train/test
periods: `"Road Transport"` 26.3% vs. `"Roads & Highways"` 37.2%, noted there as "renamed or
recategorized... data cleansing issue, not modeling issue"). Two independent investigations
landed on the same root cause.

## What this means for an actual cutover

**Not a blocker for this proof-of-concept** (it did its job: prove the query mechanics work) —
**but a real blocker for cutting the live endpoint over.** Before `PROJECTS_LIST_FROM_DB` could
default to `true`, someone needs to decide: reseed the DB layer's `projects` table from
`risk_scores.csv`'s cleaner names instead of `panel.csv`'s raw ones (changes what `seed.py`
seeds `Project.project_name`/`sector` from), or accept the DB path showing raw CUF text
(arguably more "authentic" to source data, but a visible UI change from what's shown today), or
build a name/sector normalization step. This is a real decision, not a code fix — flagging it
here is the actual value of doing this proof-of-concept before a real cutover, not after.

## Verdict

| Question | Answer |
|---|---|
| Does the SQL join/filter/sort/paginate correctly? | ✅ Yes, verified against the live pandas path |
| Is performance viable? | Not benchmarked here (single-machine SQLite, 1,775 rows — not the
  question this proof-of-concept was scoped to answer; a real Postgres benchmark is separate work) |
| Is a full cutover ready to flip on? | **No** — the `project_name`/`sector` divergence needs a
  decision first, independent of the query-layer work, which is done and correct |

**Not in scope, unchanged:** `/api/projects/{uid}`, `/api/projects/{uid}/history`, every other
router, the live default (flag stays off).
