// Data-domain integration status per PRD v3.0 §12.1 "Future-integration treatment in
// prototype": show a clear "Integration Planned" state rather than fabricating values for
// domains PAIMANA-CRIP hasn't fed yet. Static, not fetched — this reflects the DB layer
// sub-project's schema (9 data-backed tables vs. 7 schema-only, see
// docs/superpowers/specs/2026-09-18-db-layer-design.md), which doesn't change per request.
export const INTEGRATION_DOMAINS = [
  { label: 'Cost & Schedule Snapshots', status: 'available', detail: 'Monthly CUF data — cost, dates, physical/financial progress' },
  { label: 'Prospective Schedule Risk', status: 'available', detail: 'Model-based 6-month forecast (ML correctness sub-project)' },
  { label: 'Revision History', status: 'available', detail: 'Derived from month-over-month cost/date deltas' },
  { label: 'Milestones', status: 'planned', detail: 'Awaiting structured PAIMANA-CRIP milestone feed' },
  { label: 'Land & ROW', status: 'planned', detail: 'Awaiting structured PAIMANA-CRIP land/ROW feed' },
  { label: 'Clearances', status: 'planned', detail: 'Awaiting structured PAIMANA-CRIP clearance feed' },
  { label: 'Tenders', status: 'planned', detail: 'Awaiting structured PAIMANA-CRIP tender feed' },
  { label: 'PMG Issues', status: 'planned', detail: 'Awaiting PMG issue/feedback integration' },
  { label: 'Evidence Documents', status: 'planned', detail: 'Awaiting document management system integration' },
];
