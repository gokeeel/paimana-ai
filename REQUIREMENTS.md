# PAIMANA-AI — Requirements Document

**Version:** 2.0  
**Project:** Portfolio Analytics & Intelligent Monitoring of National Assets (PAIMANA-AI)  
**Organisation:** Ministry of Statistics and Programme Implementation (MoSPI), Government of India  

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Functional Requirements](#2-functional-requirements)
   - 2.1 [Portfolio Overview](#21-portfolio-overview)
   - 2.2 [Projects Module](#22-projects-module)
   - 2.3 [Alerts Module](#23-alerts-module)
   - 2.4 [Analytics Module](#24-analytics-module)
   - 2.5 [AI Insights Module](#25-ai-insights-module)
   - 2.6 [Analyst / Jury View](#26-analyst--jury-view)
   - 2.7 [Filtering & Search](#27-filtering--search)
3. [Non-Functional Requirements](#3-non-functional-requirements)
4. [Technical Requirements](#4-technical-requirements)
   - 4.1 [Backend](#41-backend)
   - 4.2 [Frontend](#42-frontend)
   - 4.3 [Data & Models](#43-data--models)
5. [API Requirements](#5-api-requirements)
6. [Data Requirements](#6-data-requirements)
7. [ML Model Requirements](#7-ml-model-requirements)
8. [UI / Design System Requirements](#8-ui--design-system-requirements)
9. [Environment & Configuration Requirements](#9-environment--configuration-requirements)
10. [Dependency Versions](#10-dependency-versions)
11. [Out of Scope](#11-out-of-scope)

---

## 1. System Overview

PAIMANA-AI is a web-based intelligence dashboard for monitoring central-sector infrastructure projects of ₹150 crore and above. The system processes monthly project panel data and applies machine learning models to score each project for risk of time overrun and cost escalation. It serves two primary audiences:

- **Duty Officers** — Monitor portfolio health, act on alerts, and drill into project risk details.
- **Analysts / Jury** — Inspect ML model internals, evaluate feature importance, and audit model performance.

The system is a two-tier web application:
- **Backend:** Python FastAPI serving a REST API, loading data from CSV files and pre-trained Joblib models at startup.
- **Frontend:** React single-page application consuming the REST API.

No external database or real-time data pipeline is required in the current version.

---

## 2. Functional Requirements

### 2.1 Portfolio Overview

| ID | Requirement |
|---|---|
| FR-OV-01 | Display total number of active projects with month-over-month percentage change. |
| FR-OV-02 | Display total revised cost (in ₹ lakh crore) with month-over-month percentage change. |
| FR-OV-03 | Display cumulative expenditure (in ₹ lakh crore) with month-over-month percentage change. |
| FR-OV-04 | Display number of projects at risk (Amber + Red tier) with month-over-month percentage change. |
| FR-OV-05 | Display "What Changed This Month" panel: newly stalled projects, newly past deadline, stalled + overdue, improved projects, new cost escalations. |
| FR-OV-06 | Display a choropleth map of India showing state-wise project counts, with fractional credit for multi-state projects. |
| FR-OV-07 | Map must normalise state name variations to canonical GeoJSON names. |
| FR-OV-08 | Display a risk trend time series showing cost overrun risk % and time overrun risk % across all available months. |
| FR-OV-09 | Display top N riskiest projects (configurable, default 5) with ministry, state, risk score, and month-over-month risk delta. |
| FR-OV-10 | Display one AI-generated insight card highlighting the number of projects at high time overrun risk, the top affected sectors, and a potential cost savings estimate. |
| FR-OV-11 | Display sector distribution (project counts per sector, with small sectors collapsed into "Others"). |
| FR-OV-12 | Display ministry distribution panel on the map view. |

### 2.2 Projects Module

| ID | Requirement |
|---|---|
| FR-PJ-01 | Display a paginated, sortable list of all projects with columns: name, ministry, sector, state, original cost, revised cost, physical progress, risk score, risk tier. |
| FR-PJ-02 | Support full-text search across project names. |
| FR-PJ-03 | Support filtering by: ministry, sector, state, risk tier, cost range. |
| FR-PJ-04 | Display project detail view on selection, including: all KPI fields, approval date, start date, original and revised completion dates, agency, expenditure, financial progress %. |
| FR-PJ-05 | Project detail must show computed indicators: elapsed ratio, months past original deadline, cost revision %, slippage months, stalled flag, progress gap. |
| FR-PJ-06 | Display ML predictions per project: slip probability, cost overrun probability, predicted slippage months, cost q50 and q90 predictions. |
| FR-PJ-07 | Display per-project SHAP risk drivers (top features contributing to risk score) with human-readable labels and SHAP values. |
| FR-PJ-08 | Display project historical trend: physical progress, financial progress %, risk score, expenditure, and latest cost over all available months. |
| FR-PJ-09 | Risk score history must allow null values (not zero-filled) for months where no score was computed. |

### 2.3 Alerts Module

| ID | Requirement |
|---|---|
| FR-AL-01 | Display a paginated alerts feed. |
| FR-AL-02 | Classify alerts into four types: Rapidly Deteriorating, Newly at Risk, Stalled / Overdue, High Cost Escalation. |
| FR-AL-03 | Each alert must show: project name, project ID, ministry, state, alert type, risk score, risk score delta, key risk reason (plain English), alert date, recommended action. |
| FR-AL-04 | Display alert summary counts (and month-over-month deltas) for each alert type. |
| FR-AL-05 | Display alert distribution: total count and percentage breakdown by alert type. |
| FR-AL-06 | Display alert trend time series (per alert type, per month). |
| FR-AL-07 | Display lifecycle risk breakdown: alert counts by project lifecycle stage (e.g., Early 0–25%, Mid 25–50%, Late 50–75%, Near-completion 75–100%). |
| FR-AL-08 | Recommended actions must be rule-based: Escalate (risk ≥ 90), Prioritise (risk ≥ 85 + Rapidly Deteriorating), Investigate (Stalled/Overdue), Analyse (cost prob > 0.8), Review (all others). |

### 2.4 Analytics Module

| ID | Requirement |
|---|---|
| FR-AN-01 | Display overall portfolio risk distribution: Red / Amber / Green counts and percentages. |
| FR-AN-02 | Display project status breakdown: On Track, Delayed, Stalled counts and percentages. |
| FR-AN-03 | Display cost and progress trend time series: revised cost (₹ lakh crore) and cumulative expenditure across all months. |
| FR-AN-04 | Display ministry distribution (project count per ministry). |
| FR-AN-05 | Display sector-level risk breakdown table: Green, Amber, Red counts and Red % per sector. |
| FR-AN-06 | Display progress-bucket risk breakdown: risk tier distribution across physical progress ranges (0–20%, 20–40%, 40–60%, 60–80%, 80–100%). |
| FR-AN-07 | Display slippage distribution: project count in buckets of months-past-original-deadline. |
| FR-AN-08 | Display cost overrun risk breakdown table: risk tier distribution across cost revision percentage buckets. |

### 2.5 AI Insights Module

| ID | Requirement |
|---|---|
| FR-AI-01 | Provide a What-If Simulator allowing users to input scenario adjustments (e.g., increase execution pace) for a selected project and return projected risk score, projected delay months, and deltas vs. the current state. |
| FR-AI-02 | Display similar historical projects for a selected project (comparable risk profile). |
| FR-AI-03 | Display top global risk factors: the most influential features across the portfolio with their share percentage. |
| FR-AI-04 | Display global SHAP feature importance for both the time overrun model and the cost overrun model. |
| FR-AI-05 | Display CUF (Constrained User Feedback) signal percentage — the share of risk explained by officer-editable fields. |

### 2.6 Analyst / Jury View

| ID | Requirement |
|---|---|
| FR-JR-01 | Provide a dedicated analyst view (not visible in officer navigation) accessible via the `/api/analyst` endpoints. |
| FR-JR-02 | Display model comparison table: ROC-AUC, PR-AUC, Precision@Top10, and other metrics for all five models. |
| FR-JR-03 | Display feature importance table: mean absolute SHAP values for both the time and cost models, per feature, with human-readable labels. |
| FR-JR-04 | Display temporal evaluation results (out-of-sample time-series evaluation). |

### 2.7 Filtering & Search

| ID | Requirement |
|---|---|
| FR-FL-01 | Provide a single `/api/filters` endpoint returning all available dropdown options: ministries, sectors, states, risk tiers, alert types, report months, and cost range (min/max). |
| FR-FL-02 | All list endpoints (projects, alerts, top-riskiest) must support filtering by ministry, sector, state, and risk tier as query parameters. |
| FR-FL-03 | Projects endpoint must additionally support cost range filtering (cost_min, cost_max). |

---

## 3. Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | **Performance:** All API endpoints must respond within 2 seconds under normal load (single-user dev environment with data fully loaded in memory). |
| NFR-02 | **Startup time:** Backend startup (data loading + model loading) must complete within 30 seconds on hardware with ≥8 GB RAM. |
| NFR-03 | **Availability:** The system is designed for internal use; no high-availability or load-balancing requirements in v2.0. |
| NFR-04 | **Browser support:** The frontend must function correctly in modern Chromium-based browsers and Firefox (latest two major releases). |
| NFR-05 | **Responsiveness:** The UI must be usable at desktop resolutions (1280×720 and above). Mobile layout is not required in v2.0. |
| NFR-06 | **Data integrity:** Risk score history must never fabricate zero values for months where no risk score was computed; null is required. |
| NFR-07 | **Security:** CORS must restrict API access to the configured frontend origin. No authentication is implemented in v2.0 (assumed internal network deployment). |
| NFR-08 | **Maintainability:** Feature names and human-readable labels must be maintained in a single source of truth (`feature_labels.py`) shared by all backend routers. |

---

## 4. Technical Requirements

### 4.1 Backend

| ID | Requirement |
|---|---|
| TR-BE-01 | Implemented in Python 3.10+. |
| TR-BE-02 | Uses FastAPI as the web framework. |
| TR-BE-03 | All data must be loaded from `model_data/` CSV and JSON files at application startup via a FastAPI `startup` event. |
| TR-BE-04 | All ML models must be loaded from `.joblib` files at startup; missing model files must log a warning rather than crash. |
| TR-BE-05 | All response shapes must be defined as Pydantic v2 `BaseModel` subclasses in `schemas.py`. |
| TR-BE-06 | Routers must be registered in `main.py` using `app.include_router()`. |
| TR-BE-07 | CORS must be configured to allow requests from the Vite dev server origin (`http://localhost:5173` by default). |
| TR-BE-08 | A `/health` endpoint must return `{"status": "ok"}` when the application is running. |
| TR-BE-09 | Shared data-access logic (latest risk scores, filter application, SHAP lookup) must reside in `services/scoring.py` and be imported by routers rather than duplicated. |

### 4.2 Frontend

| ID | Requirement |
|---|---|
| TR-FE-01 | Implemented in React 18 using JSX. |
| TR-FE-02 | Built and served with Vite 5. |
| TR-FE-03 | No client-side router library; page navigation is managed via `useState` in `App.jsx`. |
| TR-FE-04 | All API calls must be made through the service layer in `src/services/api.js`. |
| TR-FE-05 | Data fetching must use the `useFetch` hook (`src/hooks/useFetch.js`) to provide consistent loading/error state handling. |
| TR-FE-06 | The backend API base URL must be read from the `VITE_API_BASE_URL` environment variable. |
| TR-FE-07 | No external CSS framework; styling must use CSS custom properties (design tokens) defined in `src/styles.css` and `src/ds-tokens/`. |
| TR-FE-08 | The India choropleth map must use D3-geo and TopoJSON with state centroid data from `services/scoring.py` (passed via API). |

### 4.3 Data & Models

| ID | Requirement |
|---|---|
| TR-DM-01 | The `model_data/` directory must not be committed to version control (gitignored). |
| TR-DM-02 | All `uid` fields must be normalised to `str` type after CSV load to ensure consistent key matching across DataFrames. |
| TR-DM-03 | `panel.csv` must contain at minimum: `uid`, `report_month`, `project_name`, `ministry`, `sector`, `state`, `agency`, `original_cost`, `revised_cost`, `expenditure`, `physical_progress`, `is_stalled`, `is_past_orig_doc`, `cost_revision_to_date_pct`, `approval_date`, `start_date`, `orig_doc`, `revised_doc`. |
| TR-DM-04 | `risk_scores.csv` must contain at minimum: `uid`, `report_month`, `risk_score`, `risk_tier`, `risk_score_delta`, `slip_prob`, `cost_prob`, `slip_months_pred`, `cost_q50_pred`, `cost_q90_pred`. |

---

## 5. API Requirements

### Endpoint Contract Rules

| ID | Requirement |
|---|---|
| AP-01 | All endpoints must return valid JSON matching the Pydantic schema; no raw pandas objects may be returned. |
| AP-02 | Paginated endpoints (projects, alerts) must accept `page` (1-indexed) and `page_size` query parameters and return `total`, `page`, `page_size`, and the data array. |
| AP-03 | Filter parameters on list endpoints must be optional; omitting them returns unfiltered results. |
| AP-04 | SHAP-based endpoints must use `feature_labels.py` to convert feature names to human-readable labels before returning data. |
| AP-05 | Endpoints depending on data not yet loaded must return empty/zero-filled schema instances rather than raising 500 errors. |

---

## 6. Data Requirements

### Panel Data (`panel.csv`)

| Field | Type | Description |
|---|---|---|
| `uid` | string | Unique project identifier |
| `report_month` | string | Reporting month (YYYY-MM or similar) |
| `project_name` | string | Full project name |
| `ministry` | string | Ministry / Department |
| `sector` | string | Infrastructure sector |
| `state` | string | State(s) — may be "Multi-States (A, B, ...)" or "PAN India" |
| `agency` | string | Implementing agency |
| `original_cost` | float | Sanctioned project cost (₹ crore) |
| `revised_cost` | float | Latest revised cost (₹ crore) |
| `expenditure` | float | Cumulative expenditure (₹ crore) |
| `physical_progress` | float | Physical completion percentage (0–100) |
| `is_stalled` | int | 1 if stalled (no progress or expenditure in recent months) |
| `is_past_orig_doc` | int | 1 if past original date of completion |
| `cost_revision_to_date_pct` | float | Cost revised upward by this % of original |
| `months_elapsed` | int | Months elapsed since project start |
| `orig_duration_m` | int | Originally planned duration in months |
| `elapsed_ratio` | float | months_elapsed / orig_duration_m |
| `months_past_orig_doc` | float | Months since original completion date (0 if not past) |
| `doc_slip_to_date_m` | float | Total schedule slippage months to date |
| `progress_gap_pct` | float | Financial progress % − Physical progress % |
| `approval_date` | string | Date of project approval |
| `start_date` | string | Date construction started |
| `orig_doc` | string | Original date of completion |
| `revised_doc` | string | Revised date of completion |

### Risk Scores (`risk_scores.csv`)

| Field | Type | Description |
|---|---|---|
| `uid` | string | Unique project identifier (matches panel.csv) |
| `report_month` | string | Reporting month |
| `risk_score` | float | Composite risk score (0–100) |
| `risk_tier` | string | "Red", "Amber", or "Green" |
| `risk_score_delta` | float | Change in risk score vs. prior month |
| `slip_prob` | float | Probability of time overrun (0–1) |
| `cost_prob` | float | Probability of cost overrun (0–1) |
| `slip_months_pred` | int | Predicted additional slippage months |
| `cost_q50_pred` | float | Median cost prediction (₹ crore) |
| `cost_q90_pred` | float | 90th percentile cost prediction (₹ crore) |
| `project_name` | string | Project name (for display without join) |
| `ministry` | string | Ministry |
| `sector` | string | Sector |
| `state` | string | State |

---

## 7. ML Model Requirements

| ID | Requirement |
|---|---|
| ML-01 | Five models must be present in `model_data/`: `model1_slippage_clf`, `model1_slippage_reg`, `model2_cost_clf`, `model2_cost_q50`, `model2_cost_q90` (all `.joblib` format). |
| ML-02 | Models must be scikit-learn compatible objects loadable via `joblib.load()`. |
| ML-03 | `model1_slippage_clf` outputs a probability of time overrun (used as `slip_prob`). |
| ML-04 | `model1_slippage_reg` outputs predicted additional months of slippage. |
| ML-05 | `model2_cost_clf` outputs a probability of cost overrun (used as `cost_prob`). |
| ML-06 | `model2_cost_q50` and `model2_cost_q90` output quantile regression estimates at the 50th and 90th percentile of final cost. |
| ML-07 | SHAP values must be pre-computed and stored in `shap_top50.csv` (per-project, top 5 drivers) and `shap_global.csv` (global feature importance for both models). |
| ML-08 | Per-project SHAP values in `shap_top50.csv` must use columns `driver_1_feature` through `driver_5_feature` (and corresponding value columns). |
| ML-09 | The What-If Simulator endpoint may apply heuristic rule-based adjustments to risk scores rather than full model re-inference. |

---

## 8. UI / Design System Requirements

| ID | Requirement |
|---|---|
| DS-01 | All reusable UI components must reside in `src/components/ds/` organised by category: `core/`, `data/`, `feedback/`, `forms/`, `navigation/`, `icons/`. |
| DS-02 | Brand colors, risk tier colors, spacing, and typography must be defined as CSS custom properties in `src/styles.css` and `src/ds-tokens/`. |
| DS-03 | Risk tier colors must consistently use: Red → `var(--risk-red)`, Amber → `var(--risk-amber)`, Green → `var(--risk-green)`. |
| DS-04 | The `Icon` component must wrap Lucide icons. |
| DS-05 | The `Header` component must display the PAIMANA and MoSPI logos, a notification bell with alert count, the reporting month, and user information. |
| DS-06 | The `Sidebar` must display navigation links for: Overview, Projects, Alerts, Analytics, AI Insights, with active state indication. |
| DS-07 | The footer must display the PAIMANA attribution, quick links (About, Help, Feedback, Privacy Policy, Disclaimer), and the tagline "Building Infrastructure for a Developed India". |

---

## 9. Environment & Configuration Requirements

| ID | Requirement |
|---|---|
| ENV-01 | A `.env.example` file must be present in `frontend/` documenting all required environment variables. |
| ENV-02 | `VITE_API_BASE_URL` must default to `http://localhost:8000`. |
| ENV-03 | The `model_data/` directory must be listed in `.gitignore`. |
| ENV-04 | The backend must not require any environment variables for default local operation; all paths are derived from `__file__`. |
| ENV-05 | A `requirements.txt` must document all Python dependencies with pinned or minimum versions for reproducibility. |

---

## 10. Dependency Versions

### Python (Backend)

| Package | Minimum Version | Purpose |
|---|---|---|
| `fastapi` | 0.110.0 | Web framework |
| `uvicorn` | 0.29.0 | ASGI server |
| `pandas` | 2.0.0 | Data loading and manipulation |
| `pydantic` | 2.0.0 | Request/response schemas |
| `joblib` | 1.3.0 | Model serialisation/loading |
| `numpy` | 1.26.0 | Numerical operations |
| `scikit-learn` | 1.4.0 | ML model compatibility |

### JavaScript (Frontend)

| Package | Version | Purpose |
|---|---|---|
| `react` | ^18.3.1 | UI framework |
| `react-dom` | ^18.3.1 | DOM rendering |
| `d3-geo` | 3.1.1 | India choropleth map projections |
| `topojson-client` | 3.1.0 | TopoJSON decoding |
| `lucide` | ^1.41.0 | Icon library |
| `vite` | ^5.2.0 | Build tool and dev server |
| `@vitejs/plugin-react` | ^4.3.0 | Vite React plugin |

---

## 11. Out of Scope

The following are explicitly out of scope for PAIMANA-AI v2.0:

- User authentication and authorisation
- Real-time data ingestion or streaming
- Database backend (PostgreSQL, MongoDB, etc.)
- Mobile / responsive design for small screens
- Multi-user or multi-tenant support
- Automated ML retraining pipelines
- Deployment configuration (Docker, Kubernetes, cloud)
- Internationalisation (i18n) or multilingual support
- Email / SMS notifications or alerting
- Role-based access control (RBAC)

---

*Document maintained alongside the codebase at `REQUIREMENTS.md`.*  
*Last updated: v2.0*
