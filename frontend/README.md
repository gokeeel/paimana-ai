# PAIMANA-AI Frontend

React + Vite frontend for the PAIMANA-AI infrastructure risk monitoring dashboard.

> For full project documentation including installation, architecture, and API reference,  
> see the [root README](../README.md).

---

## Quick Start

```bash
# Install dependencies
npm install

# Copy environment file
copy .env.example .env

# Start dev server (runs on http://localhost:5173)
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Lint
npm run lint
```

The dev server expects the FastAPI backend running at `http://localhost:8000`.  
See the root README for backend setup instructions.

---

## Architecture

```
src/
  App.jsx              # App shell: Header, Sidebar, page routing, Footer
  main.jsx             # React entry point
  styles.css           # Global CSS design tokens

  pages/               # Top-level pages
    Overview.jsx
    Projects.jsx
    Alerts.jsx
    Analytics.jsx
    AIInsights.jsx
    ai-insights/       # AI Insights sub-pages

  components/
    ds/                # Design system components
      core/            # Button, Card, Badge
      data/            # MetricCard, ProgressBar, Table
      feedback/        # AIInsightCard, AlertTypeCard
      forms/           # SearchInput, Select, Slider
      navigation/      # Header, Sidebar, Tabs, Pagination
      icons/           # Icon (Lucide wrapper)
    charts.jsx
    IndiaChoropleth.jsx
    ProjectSearchDropdown.jsx

  services/
    api.js             # All API calls (portfolioAPI, projectsAPI, alertsAPI, ...)

  hooks/
    useFetch.js        # Data-fetching hook

  utils/
    format.js
    riskTier.js
    history.js
    csv.js

  data/
    indiaStates.json   # TopoJSON for India choropleth

  ds-tokens/           # CSS custom property partials
```

---

## API Service Layer (`src/services/api.js`)

All API calls are grouped by domain:

| Export | Endpoints |
|---|---|
| `portfolioAPI` | `getSummary`, `getChanges`, `getTopRiskiest`, `getSectorDistribution`, `getRiskTrend`, `getMapData`, `getAIInsight` |
| `projectsAPI` | `getList`, `getDetail`, `getHistory` |
| `alertsAPI` | `getList`, `getDistribution`, `getLifecycleRisk`, `getTrend` |
| `analyticsAPI` | `getOverview`, `getRiskDistribution`, `getProjectStatus`, `getCostProgressTrend`, `getMinistryDistribution`, `getSectorRisk`, `getProgressRisk`, `getSlipDistribution`, `getCostOverrunRisk` |
| `insightsAPI` | `whatIf`, `getSimilarProjects`, `getTopRiskFactors`, `getGlobalSHAP` |
| `filtersAPI` | `getOptions` |

**Usage in a page component:**

```jsx
const { data, loading, error } = useFetch(() => portfolioAPI.getSummary());
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Base URL of the FastAPI backend |
