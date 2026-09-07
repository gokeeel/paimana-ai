# PAIMANA-AI

**Portfolio Analytics & Intelligent Monitoring of National Assets — AI Edition**

An infrastructure risk monitoring and analytics dashboard for the Ministry of Statistics and Programme Implementation (MoSPI), Government of India. PAIMANA-AI uses machine learning to score central-sector infrastructure projects (₹150 crore and above) for time overrun and cost escalation risk, helping duty officers and analysts identify and act on at-risk projects early.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
  - [Backend Setup](#backend-setup)
  - [Frontend Setup](#frontend-setup)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Reference](#api-reference)
- [ML Models & Data Files](#ml-models--data-files)
- [Features](#features)
- [Design System](#design-system)
- [Contributing](#contributing)

---

## Overview

PAIMANA-AI provides two audiences with tailored views:

- **Duty Officers** — Portfolio overview, project drill-down, active alerts feed, analytics dashboards, and AI-generated insights.
- **Analysts / Jury** — ML model internals: SHAP feature importance, model performance metrics, and temporal evaluation results.

The system ingests monthly project panel data (CSV), runs pre-trained scikit-learn models at startup, and serves a React dashboard backed by a FastAPI REST API.

---

## Architecture

```
┌──────────────────────────────────────────────────────┐
│                    Browser (React)                    │
│  Overview │ Projects │ Alerts │ Analytics │ AI Insights│
└────────────────────┬─────────────────────────────────┘
                     │ HTTP (REST)
┌────────────────────▼─────────────────────────────────┐
│              FastAPI Backend (Python)                  │
│  Routers: portfolio, projects, alerts, analytics,     │
│           insights, filters, analyst                  │
│  Services: scoring helpers, SHAP driver rendering     │
└────────────────────┬─────────────────────────────────┘
                     │ pandas CSV reads + joblib
┌────────────────────▼─────────────────────────────────┐
│                  model_data/ (local files)             │
│  panel.csv │ risk_scores.csv │ *.joblib models        │
│  shap_*.csv │ risk_summary.json │ train_forward.csv   │
└──────────────────────────────────────────────────────┘
```

No external database is required. All project data is loaded from CSV files into memory at startup.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite 5 |
| Mapping | D3-geo 3.1, TopoJSON-client 3.1 |
| Icons | Lucide |
| Backend | FastAPI, Uvicorn |
| Data layer | Pandas (CSV-driven, no DB) |
| ML models | scikit-learn, Joblib |
| Schemas | Pydantic v2 |
| Styling | CSS custom properties (design tokens) |

---

## Project Structure

```
paimana-export/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, startup data loader, router registration
│   │   ├── schemas.py           # All Pydantic response models
│   │   ├── templates.py         # SHAP driver → human-readable sentence renderer
│   │   ├── routers/
│   │   │   ├── portfolio.py     # Overview/summary endpoints
│   │   │   ├── projects.py      # Project list + detail endpoints
│   │   │   ├── alerts.py        # Alerts feed endpoints
│   │   │   ├── analytics.py     # Portfolio analytics endpoints
│   │   │   ├── insights.py      # AI/ML insights endpoints
│   │   │   ├── filters.py       # Filter options dropdown endpoint
│   │   │   └── analyst.py       # ML-internal endpoints (jury/analyst view)
│   │   └── services/
│   │       └── scoring.py       # Shared helpers: filters, risk scoring, SHAP lookup
│   └── __init__.py
├── frontend/
│   ├── src/
│   │   ├── App.jsx              # App shell: Header, Sidebar, page routing, Footer
│   │   ├── main.jsx             # React entry point
│   │   ├── styles.css           # Global design tokens (CSS variables)
│   │   ├── pages/
│   │   │   ├── Overview.jsx
│   │   │   ├── Projects.jsx
│   │   │   ├── Alerts.jsx
│   │   │   ├── Analytics.jsx
│   │   │   ├── AIInsights.jsx
│   │   │   └── ai-insights/     # Sub-pages: ModelPerformance, RiskArchetypes, WhatIfSimulator
│   │   ├── components/
│   │   │   ├── ds/              # Design system components (see Design System section)
│   │   │   ├── charts.jsx       # Shared chart primitives
│   │   │   ├── IndiaChoropleth.jsx
│   │   │   └── ProjectSearchDropdown.jsx
│   │   ├── services/
│   │   │   └── api.js           # All API calls grouped by domain
│   │   ├── hooks/
│   │   │   └── useFetch.js      # Data-fetching hook
│   │   ├── utils/
│   │   │   ├── format.js
│   │   │   ├── riskTier.js
│   │   │   ├── history.js
│   │   │   └── csv.js
│   │   ├── data/
│   │   │   └── indiaStates.json # TopoJSON for India choropleth
│   │   └── ds-tokens/           # CSS design token partials
│   ├── public/
│   │   ├── logo-paimana.png
│   │   └── Logo-MOSPI.png
│   ├── index.html
│   ├── package.json
│   └── .env.example
├── model_data/                  # NOT in git — must be provided separately (see below)
├── feature_labels.py            # Feature name → human-readable label (shared by backend)
└── README.md
```

---

## Prerequisites

Make sure you have the following installed before getting started:

- **Node.js** 18+ and **npm** 9+
- **Python** 3.10+
- **pip** (Python package manager)

Optional but recommended:
- A Python virtual environment tool (`venv` or `conda`)

---

## Installation

### Backend Setup

**1. Create and activate a virtual environment**

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python -m venv .venv
source .venv/bin/activate
```

**2. Install Python dependencies**

```bash
pip install fastapi uvicorn pandas pydantic joblib numpy scikit-learn
```

Or if a `requirements.txt` is provided:

```bash
pip install -r requirements.txt
```

**3. Add the `model_data/` directory**

The `model_data/` folder is not included in this repository (it is gitignored due to file size). Obtain the data package separately and place it at the project root:

```
paimana-export/
└── model_data/
    ├── panel.csv              # ~33k rows, 20+ months of project panel data (~17 MB)
    ├── risk_scores.csv        # Latest scored month with predictions and risk tiers
    ├── risk_summary.json      # Pre-aggregated portfolio summary
    ├── shap_global.csv        # Global SHAP feature importance for both models
    ├── shap_top50.csv         # Per-project top 5 SHAP risk drivers
    ├── train_forward.csv      # Training data for model performance tab
    ├── model_comparison.csv   # Model evaluation metrics
    ├── temporal_eval.txt      # Temporal evaluation results
    ├── model1_slippage_clf.joblib
    ├── model1_slippage_reg.joblib
    ├── model2_cost_clf.joblib
    ├── model2_cost_q50.joblib
    └── model2_cost_q90.joblib
```

---

### Frontend Setup

**1. Navigate to the frontend directory**

```bash
cd frontend
```

**2. Install npm dependencies**

```bash
npm install
```

**3. Configure the environment**

Copy the example env file and edit if your backend runs on a different port:

```bash
copy .env.example .env
```

Default contents of `.env`:
```
VITE_API_BASE_URL=http://localhost:8000
```

---

## Configuration

### Frontend Environment Variables

| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Base URL of the FastAPI backend |

### Backend

The backend derives all paths from `__file__` and expects `model_data/` to be two directories above `backend/app/main.py` (i.e., at the project root). No additional `.env` file is needed for default local setup.

CORS is configured to allow requests from `http://localhost:5173` (the Vite dev server). To change this, edit `allow_origins` in `backend/app/main.py`.

---

## Running the Application

Both the backend and frontend must be running simultaneously.

### Start the Backend

From the **project root** (`paimana-export/`):

```bash
uvicorn backend.app.main:app --reload
```

The API will be available at `http://localhost:8000`.

Interactive API docs (Swagger UI): `http://localhost:8000/docs`

Health check: `http://localhost:8000/health`

### Start the Frontend

From the `frontend/` directory:

```bash
npm run dev
```

The dashboard will be available at `http://localhost:5173`.

### Production Build

```bash
# Build frontend
cd frontend
npm run build

# Preview the production build locally
npm run preview
```

The built files are output to `frontend/dist/`.

---

## API Reference

All officer-facing endpoints are prefixed with `/api/`.

| Router | Prefix | Key Endpoints |
|---|---|---|
| Portfolio | `/api/portfolio` | `GET /summary`, `/changes`, `/top-riskiest`, `/sector-distribution`, `/risk-trend`, `/map-data`, `/ai-insight` |
| Projects | `/api/projects` | `GET /` (paginated + filtered), `GET /{uid}`, `GET /{uid}/history` |
| Alerts | `/api/alerts` | `GET /` (paginated), `/distribution`, `/lifecycle-risk`, `/trend` |
| Analytics | `/api/analytics` | `/overview`, `/risk-distribution`, `/project-status`, `/cost-progress-trend`, `/ministry-distribution`, `/sector-risk`, `/progress-risk`, `/slip-distribution`, `/cost-overrun-risk` |
| Insights | `/api/insights` | `POST /whatif`, `GET /similar-projects/{uid}`, `/top-risk-factors`, `/shap-global` |
| Filters | `/api/filters` | `GET /` (all dropdown options) |
| Analyst | `/api/analyst` | `/model-comparison`, `/feature-importance`, `/temporal-eval` |
| Health | `/health` | `GET /health` |

Full interactive documentation is available at `http://localhost:8000/docs` when the backend is running.

---

## ML Models & Data Files

Five scikit-learn models are loaded at startup from `model_data/`:

| Model file | Purpose | Output field |
|---|---|---|
| `model1_slippage_clf.joblib` | Time overrun classifier | `slip_prob` |
| `model1_slippage_reg.joblib` | Slippage months regression | `slip_months_pred` |
| `model2_cost_clf.joblib` | Cost overrun classifier | `cost_prob` |
| `model2_cost_q50.joblib` | Cost quantile regression (median) | `cost_q50_pred` |
| `model2_cost_q90.joblib` | Cost quantile regression (90th pct) | `cost_q90_pred` |

**Risk tiers** are assigned based on a composite `risk_score`:
- 🔴 **Red** — High risk
- 🟡 **Amber** — Moderate risk
- 🟢 **Green** — Low risk

SHAP values pre-computed in `shap_top50.csv` and `shap_global.csv` are used to explain risk drivers per project without running the models at request time.

---

## Features

### Duty Officer Views

- **Overview** — Portfolio-level KPIs (total projects, revised cost, cumulative expenditure, projects at risk) with month-over-month deltas, India choropleth map, risk trend charts, top riskiest projects, and an AI-generated insight card.
- **Projects** — Searchable, filterable, sortable project list with pagination. Drill into any project for detailed metrics, historical progress trends, SHAP risk driver breakdown, and predictive outputs.
- **Alerts** — Active alert feed categorised by type: Rapidly Deteriorating, Newly at Risk, Stalled / Overdue, High Cost Escalation. Each alert includes the key risk reason and recommended action.
- **Analytics** — Portfolio-wide analytics: risk distribution, project status breakdown, cost and progress trends, ministry and sector distributions, slip distribution, and cost overrun risk breakdown.
- **AI Insights** — What-If Simulator (adjustable project parameters → projected risk score), similar project lookup, top global risk factors, and risk archetypes.

### Analyst / Jury Views

- **Model Performance** — ROC-AUC, PR-AUC, and Precision@Top10 for all five models.
- **Feature Importance** — Global SHAP mean absolute values for time and cost models across all features.
- **Temporal Evaluation** — Out-of-sample temporal evaluation results.

---

## Design System

UI components live in `frontend/src/components/ds/` and are organised by category:

| Category | Components |
|---|---|
| Core | `Button`, `Card`, `Badge` |
| Data | `MetricCard`, `ProgressBar`, `Table` |
| Feedback | `AIInsightCard`, `AlertTypeCard` |
| Forms | `SearchInput`, `Select`, `Slider` |
| Navigation | `Header`, `Sidebar`, `Tabs`, `Pagination` |
| Icons | `Icon` (Lucide wrapper) |

All brand colors, risk tier colors, spacing, and typography are defined as CSS custom properties in `src/styles.css` and `src/ds-tokens/`. Components reference tokens via `var(--token-name)`.

---

## Contributing

1. Fork the repository and create a feature branch.
2. Follow the existing code style — no CSS framework, use design tokens, match existing component patterns.
3. Test your changes against a local `model_data/` instance.
4. Submit a pull request with a clear description of the change.

---

*PAIMANA | Ministry of Statistics and Programme Implementation (MoSPI) | Government of India*  
*Building Infrastructure for a Developed India*
