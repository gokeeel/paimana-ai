// Tiny pub-sub so any component (the Header status badge) can know whether recent API
// reads came from the live backend or the fallback snapshot, without api.js importing
// React or components reaching into api.js internals. See PRD v4.0 §13 (Fallback / Live
// Data Resilience Strategy) — "Show a compact Live or Snapshot status indicator" and
// "When live data arrives, it replaces the snapshot state ... without a full page reload."
//
// Not sticky: reflects the outcome of a short rolling window of recent calls, so the
// badge self-heals back to "Live" as soon as the backend recovers, instead of showing
// "Snapshot" for the rest of the session over one early cold-start hiccup.
const listeners = new Set();
const WINDOW_SIZE = 8;
let recentOutcomes = [];
let snapshotDate = null;

function computeStatus() {
  if (recentOutcomes.length === 0) return 'live';
  if (recentOutcomes.every((o) => o === 'error')) return 'error';
  return recentOutcomes.includes('snapshot') || recentOutcomes.includes('error') ? 'snapshot' : 'live';
}

export function reportFetchOutcome(source, meta) {
  if (source === 'snapshot' && meta?.snapshot_date) snapshotDate = meta.snapshot_date;
  recentOutcomes.push(source);
  if (recentOutcomes.length > WINDOW_SIZE) recentOutcomes.shift();
  const status = computeStatus();
  listeners.forEach((fn) => fn({ status, snapshotDate }));
}

export function getConnectionStatus() {
  return { status: computeStatus(), snapshotDate };
}

export function subscribeConnectionStatus(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}
