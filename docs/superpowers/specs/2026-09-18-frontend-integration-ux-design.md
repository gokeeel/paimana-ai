# Frontend Integration UX Shells — Design Spec

**Scope:** Fourth of five sequenced sub-projects implementing PAIMANA-AI Updated Integration
PRD v3.0 (order: bug fixes (done) → DB layer (done) → ML correctness (done) → What-If
model-based rework (done) → **frontend integration UX shells (this spec)**). Maps to PRD §12
"Frontend and UX Requirements" and specifically §12.1 "Future-integration treatment in
prototype."

## Problem

Two things built in prior sub-projects are real and correct but **invisible in the UI**:
the prospective 6-month schedule-risk model (ML correctness) and the model-based What-If
re-inference (What-If rework) exist only as backend artifacts / a second endpoint nobody calls
from the frontend. Meanwhile PRD §12.1 requires that data domains PAIMANA-AI doesn't have yet
(milestones, land/ROW, clearances, tenders, PMG issues, evidence documents — the DB layer's 7
schema-only tables) be shown as a clear "Integration Planned" state, not silently absent.

## Scope

**In scope — Project Risk Analysis page (`AI Insights → Project Risk Analysis`):**
- New "Prospective Schedule Risk (6-Month, Model-Based)" card, backed by a new
  `GET /api/insights/prospective-risk/{uid}` endpoint (reuses `whatif_v2.run_whatif_v2` with
  no adjustments — no new modeling logic, just exposing what already exists).
- New "Data Integration Status" card — a static, client-side list (PRD §12.1's exact pattern:
  "Integration planned. Awaiting structured PAIMANA-CRIP land/ROW feed.") mirroring the DB
  layer's real schema split (3 available domains: cost/schedule snapshots, prospective risk,
  revision history; 6 planned: milestones, land/ROW, clearances, tenders, PMG issues, evidence
  documents). Static because this reflects repo architecture, not request-time state — no
  backend round trip needed for content that doesn't change per request.

**In scope — What-If Simulator page (`AI Insights → What-If Simulator`):**
- New "Model-Based Re-Run" card alongside the existing heuristic result, calling the What-If
  rework sub-project's `/api/insights/whatif-v2` in parallel with the legacy `/whatif` call.
  Both results render side by side, each labeled (`Heuristic` badge vs.
  `model1_schedule_risk_6m` badge), so the UI itself is honest about which number is a real
  model re-run and which is the fixed-reduction approximation — matching PRD §9.1 point 6: "UI
  labels the output as a model-based scenario, not proof of causality."
- Land-slider disclosure surfaces `whatif-v2`'s `unmodeled_adjustments` note when present.

**Out of scope (explicit deferral):**
- Overview/Analytics/Alerts/Chat screen updates from PRD §12's table (lifecycle bottlenecks,
  trajectory views, issue aging, lead-time display, source-type badges) — each is its own
  sub-project-sized slice; this one scoped to the two screens with new *real* capability to
  surface (everything else in that table needs data this repo doesn't have yet).
- Replacing `/api/insights/whatif` with `/whatif-v2` as the primary call — shown side by side
  for review first, cutover is a separate deliberate decision (same pattern as every prior
  sub-project).
- Wiring the DB layer or Alembic-migrated Postgres store into the frontend at all — the
  Integration Status card is a static description of what's true today, not a live query.

## Verification

- Backend: `GET /api/insights/prospective-risk/{uid}` exercised directly against the real
  running app (`uvicorn` + real `panel.csv`), confirmed correct JSON for both the
  not-yet-overdue and already-overdue (`applicable: false`) cases.
- Frontend: `npm run build` succeeds (2004 modules, zero errors) and the Vite dev server
  transforms both modified pages without error, confirmed by fetching the transformed module
  source directly. **Not confirmed:** pixel-level visual rendering in an actual browser — the
  Claude-in-Chrome extension was unavailable in this environment (not connected), so no
  screenshot-based check was possible. This is disclosed rather than assumed; a human should
  do a visual pass before considering this sub-project fully verified.
