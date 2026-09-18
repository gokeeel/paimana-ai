const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

async function fetchAPI(endpoint, options = {}) {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...options.headers },
  });
  if (!response.ok) {
    throw new Error(`API Error ${response.status} on ${endpoint}`);
  }
  return response.json();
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
