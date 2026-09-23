import demoSnapshot from '../fallback/demo-snapshot.json';
import { reportFetchOutcome } from './connectionStatus';

let API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
// Remove trailing slash if present to avoid double slashes
API_BASE = API_BASE.replace(/\/$/, '');

// Fallback / Live Data Resilience (PRD v4.0 §13): a GET read that times out or fails
// returns the build-time snapshot instead of breaking the page, so a cold/slow backend
// during a demo degrades gracefully rather than looking broken. Snapshot data is the
// exact same normalized schema as the live API — it's a captured real response, not
// hand-typed (see model_data/ — generated via FastAPI TestClient against real data).
// Write actions (POST) are never faked from the snapshot: What-If must use live model
// inference or fail visibly, never a stale precomputed number (§13.2).
const FALLBACK_TIMEOUT_MS = 4000;

async function fetchAPI(endpoint, options = {}) {
  const isRead = !options.method || options.method === 'GET';
  const snapshotEntry = isRead ? demoSnapshot.endpoints[endpoint] : undefined;

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), FALLBACK_TIMEOUT_MS);
    let response;
    try {
      response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers: { 'Content-Type': 'application/json', ...options.headers },
        signal: controller.signal,
      });
    } finally {
      clearTimeout(timeoutId);
    }
    if (!response.ok) {
      throw new Error(`API Error ${response.status} on ${endpoint}`);
    }
    const data = await response.json();
    reportFetchOutcome('live');
    return data;
  } catch (err) {
    if (snapshotEntry !== undefined) {
      reportFetchOutcome('snapshot', demoSnapshot._meta);
      return snapshotEntry;
    }
    reportFetchOutcome('error');
    throw err;
  }
}

export const portfolioAPI = {
  getSummary: () => fetchAPI('/api/portfolio/summary'),
  getChanges: () => fetchAPI('/api/portfolio/changes'),
  getTopRiskiest: (limit = 5, filters = {}) => {
    const params = new URLSearchParams({ limit, ...filters });
    return fetchAPI(`/api/portfolio/top-riskiest?${params}`);
  },
  getSectorDistribution: () => fetchAPI('/api/portfolio/sector-distribution'),
  getRiskTrend: () => fetchAPI('/api/portfolio/risk-trend'),
  getMapData: () => fetchAPI('/api/portfolio/map-data'),
  getAIInsight: () => fetchAPI('/api/portfolio/ai-insight'),
};

export const projectsAPI = {
  list: (page = 1, pageSize = 10, filters = {}) => {
    const clean = Object.fromEntries(Object.entries(filters).filter(([, v]) => v !== '' && v != null));
    const params = new URLSearchParams({ page, page_size: pageSize, ...clean });
    return fetchAPI(`/api/projects?${params}`);
  },
  getDetail: (uid) => fetchAPI(`/api/projects/${uid}`),
  getHistory: (uid) => fetchAPI(`/api/projects/${uid}/history`),
};

export const alertsAPI = {
  list: (page = 1, pageSize = 8) => {
    const params = new URLSearchParams({ page, page_size: pageSize });
    return fetchAPI(`/api/alerts?${params}`);
  },
  getDistribution: () => fetchAPI('/api/alerts/distribution'),
  getTrend: () => fetchAPI('/api/alerts/trend'),
  getLifecycleRisk: () => fetchAPI('/api/alerts/lifecycle-risk'),
};

export const analyticsAPI = {
  getOverview: () => fetchAPI('/api/analytics/overview'),
  getRiskDistribution: () => fetchAPI('/api/analytics/risk-distribution'),
  getProjectStatus: () => fetchAPI('/api/analytics/project-status'),
  getCostProgressTrend: () => fetchAPI('/api/analytics/cost-progress-trend'),
  getMinistryDistribution: () => fetchAPI('/api/analytics/ministry-distribution'),
  getSectorRisk: () => fetchAPI('/api/analytics/sector-risk'),
  getProgressRisk: () => fetchAPI('/api/analytics/progress-risk'),
  getSlipDistribution: () => fetchAPI('/api/analytics/slip-distribution'),
  getCostOverrunRisk: () => fetchAPI('/api/analytics/cost-overrun-risk'),
};

export const insightsAPI = {
  whatIf: (uid, adjustments) => fetchAPI('/api/insights/whatif', {
    method: 'POST',
    body: JSON.stringify({ uid, adjustments }),
  }),
  // Model-based counterfactual (re-runs model1_schedule_risk_6m on adjusted features) —
  // additive alongside whatIf(), which stays on the legacy heuristic.
  whatIfV2: (uid, adjustments) => fetchAPI('/api/insights/whatif-v2', {
    method: 'POST',
    body: JSON.stringify({ uid, adjustments }),
  }),
  getProspectiveRisk: (uid) => fetchAPI(`/api/insights/prospective-risk/${uid}`),
  getSimilarProjects: (uid, limit = 5) => fetchAPI(`/api/insights/similar-projects/${uid}?limit=${limit}`),
  getTopRiskFactors: () => fetchAPI('/api/insights/top-risk-factors'),
  getShapGlobal: () => fetchAPI('/api/insights/shap-global'),
};

// Real, computed-from-pipeline-output metrics (analyst/jury view) — use these
// instead of insightsAPI.getModelPerformanceIllustrative for actual numbers.
export const analystAPI = {
  getModelComparison: () => fetchAPI('/api/analyst/model-comparison'),
  getFeatureImportance: () => fetchAPI('/api/analyst/feature-importance'),
  getTemporalEval: () => fetchAPI('/api/analyst/temporal-eval'),
  // Real leakage-audit / monotonic-retrain / calibration-pass results — see
  // docs/superpowers/specs/2026-09-18-ml-correctness-phase0-design.md and its siblings.
  getModelTrust: () => fetchAPI('/api/analyst/model-trust'),
};

export const filtersAPI = {
  // Single endpoint returns all filter option groups together.
  getAll: () => fetchAPI('/api/filters'),
};

export const chatAPI = {
  getSuggestions: (context = 'overview') => fetchAPI(`/api/chat/suggestions?context=${context}`),
};

export const archetypesAPI = {
  getAll: () => fetchAPI('/api/archetypes'),
};
