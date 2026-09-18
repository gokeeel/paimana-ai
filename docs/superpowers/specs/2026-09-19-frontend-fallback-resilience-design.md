# Frontend Fallback / Live Data Resilience — Design Spec

**Scope:** PRD v4.0 §13 ("Fallback / Live Data Resilience Strategy") — top priority ahead of the
SIH demo per explicit user direction: a cold/slow Render backend during a live jury demo must
not make the portal look broken.

## Problem

The portal had zero resilience: every page fires `useFetch` calls straight at the live API with
no timeout, no retry, and no fallback. A slow cold start (Render free/low tiers sleep after
inactivity) or any backend hiccup during a live demo would show indefinite "Loading..." spinners
or broken widgets in front of the jury.

## Design

**Single chokepoint, not a parallel abstraction.** Every API call in the app already funnels
through `fetchAPI()` in `services/api.js` — the PRD's own principle ("components must not
contain backend-vs-fallback branching logic") is already satisfied by this existing chokepoint,
so the fallback logic was added there directly rather than introducing a separate
`dataProvider.js` layer that would just wrap the same functions again.

**Mechanism (`services/api.js`):**
1. Every GET request races against a 4-second `AbortController` timeout.
2. On success: return live data, report `'live'` to `connectionStatus`.
3. On failure/timeout: look up `demoSnapshot.endpoints[endpoint]` (keyed by the exact
   endpoint+query string the call used) and return it if present, reporting `'snapshot'`.
   POST requests (What-If, etc.) are never faked from the snapshot — §13.2's rule ("Do not use
   static fallback values for live What-if calculations") is enforced structurally: the
   snapshot lookup is skipped entirely unless `options.method` is absent or `'GET'`.
4. If no snapshot entry exists either, the error propagates as before — a module with no
   snapshot coverage fails visibly rather than silently, matching §13.5 "Only affected module
   falls back; rest of portal remains live."

**Snapshot (`fallback/demo-snapshot.json`):** generated via `FastAPI TestClient` against the
real running app with real `panel.csv`/`risk_scores.csv` data and the production-cutover model —
not hand-typed (§13.2 requirement) — covering the 20 endpoints the golden path (Overview,
Projects, Alerts, Analytics, Filters, Archetypes) calls with default parameters on first mount.
Includes `_meta` (snapshot date, dataset/model version) for the status indicator's tooltip.

**Status indicator (`Header.jsx` + `services/connectionStatus.js`):** a compact Live/Snapshot
badge, per §13.2 ("do not hide data provenance completely"). Deliberately **not sticky** — it
reflects a rolling window of the last 8 fetch outcomes, so it self-heals back to "Live" the
moment the backend recovers, rather than permanently showing "Snapshot" for the rest of the
session after one early cold-start hiccup. This was found and fixed during live-browser testing
(see Verification) — the first implementation was sticky and stayed stuck on "Snapshot" long
after the backend had fully recovered, which would have been actively misleading during a demo.

## Coverage (explicit, not silently partial)

Snapshotted: Overview (6 endpoints), Projects list (default sort/filter), Alerts (list +
distribution + trend + lifecycle-risk), Analytics (6 endpoints), Filters, Archetypes.

**Not covered, by design:** paginated/filtered/searched variations of any list (different query
string = different snapshot key = no match = visible error if backend is down while a jury
member is actively filtering) — the PRD's golden path is "portal opens with a usable dashboard,"
not "works fully offline under every possible interaction." Also not covered: AI Insights
sub-pages (all require a selected project, no meaningful default snapshot), What-If (POST, must
be live per §13.2), `RiskArchetypes.jsx` (calls `fetch()` directly, bypassing `fetchAPI` —
pre-existing inconsistency, not introduced or fixed here, flagged for a future pass).

## Verification

Live browser testing (Claude-in-Chrome), not just build checks:
1. Backend up → Overview/Projects/Alerts all load real live data, badge shows "Live."
2. Backend killed entirely (`taskkill`) → reload → all three pages still render full real data
   from the snapshot (identical numbers), badge shows "Snapshot" with an amber dot.
3. Backend restarted → **without a page reload**, navigating back to Overview auto-recovers to
   "Live" — confirms §13's "replaces the snapshot state without a full page reload."
4. A real bug was caught during this process: the first (sticky) status implementation stayed
   on "Snapshot" after recovery. Fixed to the rolling-window design above and re-verified.

`npm run build`: 2006 modules, 0 errors, both before and after the fix.
