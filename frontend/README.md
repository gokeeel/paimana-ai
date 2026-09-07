# PAIMANA-AI Frontend

React + Vite frontend for the PAIMANA-AI infrastructure risk monitoring dashboard.

## Architecture

```
src/
  components/          # Design System components (npm imports)
  pages/              # Page components (Overview, Projects, Alerts, Analytics, AIInsights)
  services/           # API service layer (connects to backend)
  hooks/              # Custom React hooks (useFetch)
  utils/              # Utility functions
  App.jsx             # Main app shell (routing, sidebar, header)
  main.jsx            # Entry point
  styles.css          # Global design tokens
```

## Setup

```bash
# Install dependencies
npm install

# Start dev server (runs on http://localhost:5173)
npm run dev

# Build for production
npm build
```

The dev server proxies API requests to `http://localhost:8000` (backend).

## Backend Integration

**API Service Layer** (`src/services/api.js`):
- `portfolioAPI.*` — Portfolio endpoints
- `projectsAPI.*` — Projects endpoints
- `alertsAPI.*` — Alerts endpoints
- `analyticsAPI.*` — Analytics endpoints
- `insightsAPI.*` — Insights endpoints
- `filtersAPI.*` — Filters endpoints

**Example Usage** (in a page component):
```jsx
const { data, loading, error } = useFetch(() => portfolioAPI.getSummary());
```

## Pages

1. **Overview** — Portfolio metrics, risk trend, top projects, AI insight
2. **Projects** — Searchable, filterable, sortable project list
3. **Alerts** — Active alerts feed
4. **Analytics** — Portfolio analytics and metrics
5. **AI Insights** — Risk archetypes, model performance, what-if simulator

## Design System Components

Components are imported from `src/components/ds/` (copied from PAIMANA Design System).

**Core:** Button, Card, Badge  
**Data:** MetricCard, ProgressBar, Table  
**Feedback:** AIInsightCard, AlertTypeCard  
**Forms:** SearchInput  
**Navigation:** Header, Sidebar  
**Icons:** Icon

## Color Tokens

All brand colors, risk tiers, and spacing are defined in `src/styles.css` as CSS custom properties. Components use `var(--token-name)` references.

## Next Steps

1. **Test Overview page** — Ensure backend APIs return correct data
2. **Add Project Detail drawer** — Click a project to see details + historical trend
3. **Connect What-If Simulator** — Add scenario inputs and predictions
4. **Add Similar Projects panel** — Show comparable historical projects
5. **Styling & polish** — Full branding pass from FRONTEND_DESIGN_SPEC.md
6. **State management** — Add global state (filters, selected project) if needed
