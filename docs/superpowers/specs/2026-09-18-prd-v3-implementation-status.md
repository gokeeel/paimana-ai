# PRD v3.0 Implementation Status & Remaining Work

**Date:** September 18, 2026
**Purpose:** honest accounting of what's built, what's explicitly deferred (with the reason),
and what's genuinely blocked — so nothing gets assumed done that isn't, and nothing gets
re-discovered later that was already decided here.

This covers the "buildable without external PAIMANA-CRIP data/API access" sequence from
`docs/superpowers/specs/2026-09-18-db-layer-design.md`: bug fixes → DB layer → ML correctness →
What-If rework → frontend integration UX shells. All four named sub-projects after the bug
fixes are done and merged to `final-mvp`.

---

## 1. Done

### DB layer (Postgres/SQLAlchemy adapter)
16-table schema (PRD §7.2), Alembic migration, idempotent seed script for the 9 tables with
real source data. Additive — no router touches it yet, still reads pandas/CSV as before.
Merged commits `595ae2e`..`e75268a`.

### ML correctness (prospective 6-month schedule risk)
Replaced the retrospective `y_slippage_flag = is_past_orig_doc` target (confirmed definitional
leakage, ROC-AUC 1.0000 everywhere) with a real forward-looking target, temporal-holdout
ROC-AUC 0.934. Full results in `model_data/SCHEDULE_RISK_6M_RESULTS.md`. Merged `86d7abe`.

### What-If model-based rework
`POST /api/insights/whatif-v2` re-runs the real model on adjusted features instead of a fixed
point-reduction. Merged `082369c`.

### Frontend integration UX shells
Prospective risk and model-based What-If surfaced in the UI for the first time; static "Data
Integration Status" shell per PRD §12.1. Merged `357ec82`.

---

## 2. Deferred within "done" work — flagged when found, not silently dropped

These were surfaced honestly in each sub-project's own results doc. Listing them together here
so they don't get lost:

| Item | Where flagged | Why it matters |
|---|---|---|
| `HistGradientBoostingClassifier` has no monotonic constraint — "increase pace" sometimes *raises* predicted risk (4/5 sampled projects) | `model_data/WHATIF_V2_SMOKE_RESULTS.md` | Blocks trusting What-If as officer-facing guidance until retrained with `monotonic_cst` |
| Probability calibration is poor in the mid-range (0.35–0.68 predicted ≠ observed) | `model_data/SCHEDULE_RISK_6M_RESULTS.md` | Don't show "%" as a literal calibrated frequency yet; needs `CalibratedClassifierCV` pass |
| Train ROC-AUC hits exactly 1.0 on the schedule model (capacity, not leakage) | `model_data/SCHEDULE_RISK_6M_RESULTS.md` | Recommend `max_leaf_nodes`/`l2_regularization` tuning next time it's retrained |
| Cost-overrun target (`y_cost_overrun_flag`) is also retrospective, never fixed | ML correctness spec, "out of scope" | Same leakage-audit treatment the schedule target got, not yet done — cost What-If still N/A |
| Alembic `0001` migration is a frozen snapshot of the schema as of that commit | DB layer fix commit `e75268a` | A new column/table needs a **new** revision (`0002`, ...), not editing `0001` |
| DB layer is not the live read path | DB layer spec, "out of scope" | Every router still reads pandas/CSV; switching over is its own sub-project |
| No visual/browser verification of the frontend changes | Frontend UX spec | Claude-in-Chrome wasn't connected in this environment — a human should do one visual pass |

---

## 3. Genuinely blocked — needs something this repo doesn't have

These map to PRD §16 Phase 2/3/4 and cannot be meaningfully built further without an external
input arriving first. Not a scoping choice — a hard dependency.

### Phase 2 — PAIMANA-CRIP integration
**Blocked on:** an approved PAIMANA-CRIP API feed or structured export (PRD §3 confirms the
official manual describes this data existing, but nothing beyond `panel.csv`/`risk_scores.csv`
is actually available in this repo).
- Milestones, Land/ROW, Clearances, Tenders, PMG issues, Evidence documents — the DB layer's 7
  schema-only tables have zero source data anywhere in this repo. Nothing to seed, nothing to
  build a feature pipeline on, until a feed exists.
- `POST /api/integration/sync`, `GET /api/integration/status` (PRD §11 router table) — there is
  no PAIMANA-CRIP endpoint to sync *from* yet.

### Phase 3 — Intervention intelligence (the rest of it)
**Partially done:** execution-pace and cost-escalation counterfactuals exist (What-If rework).
**Blocked:** land acquisition, clearance resolution, and tender-cycle interventions (PRD §9.2's
other three rows) all need Phase 2 data first — there's no `land_row`/`clearances`/`tenders`
feature to nudge. Historical-similarity and evidence-retrieval (RAG) tooling also needs a real
document corpus that doesn't exist here yet.

### Phase 4 — Production MLOps
**Blocked on an operational decision, not a technical one:** SSO/RBAC needs MoSPI's approved
auth mechanism (PRD §14 — "current prototype remains unauthenticated" is stated as
*intentional*, not a gap to close unilaterally). Model registry, drift monitoring, and rollback
are real engineering work but low-value to build against a single model version with no
retraining cadence yet — worth doing once Phase 0/2 produce something to actually monitor.

---

## 4. If continuing without new external data

Ranked by what's buildable now vs. needs a decision first:

1. **Cost target leakage audit** — same treatment as the schedule target got (ML correctness
   sub-project), fully buildable now, no new data needed.
2. **Monotonic constraint retrain** — fixes the What-If pace-increase anomaly, buildable now.
3. **Probability calibration pass** — `CalibratedClassifierCV` on the existing schedule model,
   buildable now, improves both the schedule risk card and What-If's numbers.
4. **DB layer cutover** — point one router (start with `/api/projects`) at Postgres instead of
   pandas, as a validated proof before doing the rest. Buildable now, but a bigger, riskier
   change than the previous three — worth discussing before starting.
5. **Phase 2 (PAIMANA-CRIP integration)** — not buildable until an approved feed exists. This is
   a "wait for input," not a "next sprint" item.

No further action taken by this document — it's a status record. Say which of the four
buildable items (if any) to pick up next.
