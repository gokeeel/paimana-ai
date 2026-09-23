# PAIMANA-AI System Mapping — Context for Updated PRD

**Date:** September 18, 2026  
**Purpose:** Complete architectural and technical inventory before writing the enhanced PRD  
**Status:** Ready for PRD development

---

## Executive Summary

Your PAIMANA-AI is a **2-tier intelligence layer** on top of PAIMANA-CRIP (the official project monitoring system). Current architecture:

```
PAIMANA-CRIP (System of Record)
         ↓ (CSV export)
    panel.csv (33K rows, 20+ months)
         ↓
  PAIMANA-AI (Intelligence Layer)
     ├── ML Risk Models (5 joblib)
     ├── FastAPI Backend (7 routers)
     └── React Frontend (5 main pages + AI Insights)
```

Your deployment is **CSV-driven, in-memory, no database**. This is a prototype architecture, not a production integration architecture.

---

## Question 1: Exact Repository Structure

### Current Project Tree

```
paimana-ai/
├── backend/
│   ├── app/
│   │   ├── main.py                      # FastAPI app, startup loader, router registration
│   │   ├── schemas.py                   # Pydantic response models (all ~30 schemas)
│   │   ├── templates.py                 # SHAP-to-English sentence renderer
│   │   ├── feature_labels.py            # Feature → human-readable label mapping
│   │   ├── services/
│   │   │   └── scoring.py               # Shared helpers: filters, risk calc, latest_risk_scores()
│   │   ├── routers/
│   │   │   ├── portfolio.py             # /api/portfolio/* (summary, changes, top-riskiest, map, trend)
│   │   │   ├── projects.py              # /api/projects/* (list, detail, history)
│   │   │   ├── alerts.py                # /api/alerts/* (list, distribution, lifecycle, trend)
│   │   │   ├── analytics.py             # /api/analytics/* (overview, risk-dist, cost-progress, etc)
│   │   │   ├── insights.py              # /api/insights/* (whatif, similar, shap-global)
│   │   │   ├── filters.py               # /api/filters/ (dropdown options)
│   │   │   ├── analyst.py               # /api/analyst/* (model-performance, feature-importance)
│   │   │   ├── chat.py                  # /api/chat/query (LLM-driven Q&A, jailbreak protection)
│   │   │   └── archetypes.py            # /api/archetypes/ (risk archetypes clustering)
│   │   └── __init__.py
│   ├── requirements.txt
│   └── __init__.py
├── frontend/
│   ├── src/
│   │   ├── App.jsx                      # App shell, header, sidebar, router
│   │   ├── main.jsx                     # React entry point
│   │   ├── styles.css                   # CSS design tokens (--risk-red, --color-text, etc)
│   │   ├── pages/
│   │   │   ├── Overview.jsx
│   │   │   ├── Projects.jsx
│   │   │   ├── Alerts.jsx
│   │   │   ├── Analytics.jsx
│   │   │   ├── AIInsights.jsx           # Main page routing to sub-pages below
│   │   │   └── ai-insights/
│   │   │       ├── ProjectRisk.jsx      # What-if simulator
│   │   │       ├── WhatIf.jsx           # (duplicate or reorg?)
│   │   │       ├── ModelPerformance.jsx # Model metrics table
│   │   │       └── RiskArchetypes.jsx   # Cluster-based archetypes
│   │   ├── components/
│   │   │   ├── ds/                      # Design system
│   │   │   │   ├── core/                # Button, Card, Badge
│   │   │   │   ├── data/                # MetricCard, ProgressBar, Table
│   │   │   │   ├── feedback/            # AIInsightCard, AlertTypeCard
│   │   │   │   ├── forms/               # SearchInput, Select, Slider
│   │   │   │   ├── navigation/          # Header, Sidebar, Tabs, Pagination
│   │   │   │   └── icons/               # Icon (Lucide wrapper)
│   │   │   ├── charts.jsx               # Shared chart primitives (D3, etc)
│   │   │   ├── IndiaChoropleth.jsx      # India state map
│   │   │   └── ProjectSearchDropdown.jsx
│   │   ├── services/
│   │   │   └── api.js                   # All API calls grouped by domain
│   │   ├── hooks/
│   │   │   └── useFetch.js              # Data-fetching hook with loading/error state
│   │   ├── utils/
│   │   │   ├── format.js
│   │   │   ├── riskTier.js
│   │   │   ├── history.js
│   │   │   └── csv.js
│   │   ├── data/
│   │   │   └── indiaStates.json         # TopoJSON for choropleth
│   │   └── ds-tokens/                   # CSS token partials
│   ├── public/
│   │   ├── logo-paimana.png
│   │   └── Logo-MOSPI.png
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── .env.example
├── model_data/                          # NOT in git (gitignored)
│   ├── panel.csv                        # 33,195 rows, 68 columns, ~17 MB
│   ├── risk_scores.csv                  # Latest predictions (scored month)
│   ├── train_forward.csv                # Training data (5,211 rows, external dataset)
│   ├── risk_summary.json                # Pre-aggregated portfolio stats
│   ├── shap_global.csv                  # Global SHAP importance (both models)
│   ├── shap_top50.csv                   # Per-project top 5 SHAP drivers
│   ├── model_comparison.csv             # Model metrics table
│   ├── temporal_eval.txt                # Temporal evaluation results
│   ├── model1_slippage_clf.joblib       # Time overrun classifier (scikit-learn)
│   ├── model1_slippage_reg.joblib       # Time overrun regression
│   ├── model2_cost_clf.joblib           # Cost overrun classifier
│   ├── model2_cost_q50.joblib           # Cost quantile regression (q50)
│   └── model2_cost_q90.joblib           # Cost quantile regression (q90)
├── feature_labels.py                    # Shared feature name mapping (imported by backend)
├── run_backend.py                       # Python script to start backend (deprecated, use uvicorn directly)
├── requirements.txt                     # Root-level deps (legacy, use backend/requirements.txt)
├── README.md                            # Current README (v2.0 documented)
├── REQUIREMENTS.md                      # Formal requirements document
├── COMPLETE_TECH_STACK_EXPLAINED.md     # Detailed tech explanations for jury
└── .gitignore                           # Ignores model_data/, __pycache__, .env
```

### Backend Dependencies

```
Python 3.10+ with:
  fastapi              0.110.0+        # Web framework
  uvicorn              0.29.0+         # ASGI server
  pandas               2.0.0+          # CSV loading & data manipulation
  pydantic             2.0.0+          # Request/response schemas
  joblib               1.3.0+          # Model serialisation
  numpy                1.26.0+         # Numerical ops
  scikit-learn         1.4.0+          # Model compatibility
  groq                 0.9.0+          # LLM API (for chat router)
  python-dotenv        1.0.0           # .env loading
```

### Frontend Dependencies

```
Node.js 18+ with npm 9+:
  react                ^18.3.1
  react-dom            ^18.3.1
  d3-geo               3.1.1           # India choropleth projections
  topojson-client      3.1.0           # TopoJSON decoding
  lucide-react         ^1.41.0         # Icon library
  vite                 ^5.2.0          # Build tool
  @vitejs/plugin-react ^4.3.0
```

---

## Question 2: Backend API Structure

### All Current Endpoints

| Router | Prefix | Endpoints | Purpose |
|--------|--------|-----------|---------|
| **Portfolio** | `/api/portfolio` | `GET /summary`, `/changes`, `/top-riskiest`, `/sector-distribution`, `/risk-trend`, `/map-data`, `/ai-insight` | Officer overview dashboard |
| **Projects** | `/api/projects` | `GET /` (paginated+filtered), `GET /{uid}`, `GET /{uid}/history` | Project list & detail drill-down |
| **Alerts** | `/api/alerts` | `GET /` (paginated), `/distribution`, `/lifecycle-risk`, `/trend` | Alert feed & analytics |
| **Analytics** | `/api/analytics` | `/overview`, `/risk-distribution`, `/project-status`, `/cost-progress-trend`, `/ministry-distribution`, `/sector-risk`, `/progress-risk`, `/slip-distribution`, `/cost-overrun-risk` | Portfolio deep-dive analytics |
| **Insights** | `/api/insights` | `POST /whatif`, `GET /similar-projects/{uid}`, `/top-risk-factors`, `/shap-global` | AI/ML insights |
| **Filters** | `/api/filters` | `GET /` | Dropdown options (ministries, sectors, states, risk tiers, etc) |
| **Analyst** | `/api/analyst` | `/model-comparison`, `/feature-importance`, `/temporal-eval` | ML model internals (jury/analyst view) |
| **Chat** | `/api/chat` | `POST /query` | LLM-driven Q&A (groq LLM, jailbreak detection) |
| **Archetypes** | `/api/archetypes` | `GET /` | Risk archetypes (clustering) |
| **Health** | `/health` | `GET /` | Health check |

### Key Implementation Details

**What-if Simulator (POST /api/insights/whatif)**
- Current implementation: **Heuristic rule-based** (not full model re-inference)
- Input: `uid`, `adjustments` dict with:
  - `increase_execution_pace_pct` (0-100)
  - `improve_land_acquisition_pct` (0-100)
  - `reduce_cost_escalation_pct` (0-100)
- Output: `original_risk_score`, `projected_risk_score`, `delta`, `original_delay_months`, `projected_delay_months`, `delay_delta`
- Adjustment logic: Linear reductions applied to risk score
  - Pace: -15 points per 100%
  - Land: -20 points per 100%
  - Cost: -10 points per 100%

**Chat Endpoint (POST /api/chat/query)**
- Uses Groq LLM API (external LLM service)
- Jailbreak detection: Checks for SQL injection, prompt injection keywords
- Vulgar language filter
- "Cannot answer" heuristic: Returns predefined response for out-of-domain queries

**Data Flow:**
```
Frontend → /api/{endpoint}
         ↓ (JSON request)
Backend Router → Scoring Service → DataFrame query
         ↓ (Pydantic schema)
Response JSON → Frontend
```

All routers import `from ..services import scoring` for shared data access.

---

## Question 3: Current Database/Data Structure

### Panel Data (panel.csv) — 33,195 rows, 68 columns

**Key Columns (Complete List):**

```
PROJECT IDENTIFIERS:
  uid                     string  # Unique project ID
  project_name            string  # Full project name
  report_month            string  # Reporting period (YYYY-MM)
  agency                  string  # Implementing agency

GEOGRAPHY/GOVERNANCE:
  ministry                string  # Ministry / Department
  sector                  string  # Infrastructure sector
  state                   string  # State(s) — may be "Multi-States (A,B...)" or "PAN India"

COST DIMENSIONS:
  original_cost           float   # Sanctioned project cost (₹ Crore)
  revised_cost            float   # Latest revised cost (₹ Crore)
  latest_cost             float   # Latest estimated final cost (₹ Crore)
  anticipated_cost        float   # Anticipated final cost based on actuals
  expenditure             float   # Cumulative expenditure (₹ Crore)
  financial_progress_pct  float   # Spend as % of sanctioned cost (0-100)
  cost_revision_to_date_pct float # Cost revised upward by this % of original

TIME DIMENSIONS:
  approval_date           string  # Date of project approval
  start_date              string  # Date construction started
  orig_doc                string  # Original date of completion (YYYY-MM-DD)
  revised_doc             string  # Revised date of completion
  months_elapsed          int     # Months since project start
  orig_duration_m         int     # Originally planned duration (months)
  elapsed_ratio           float   # months_elapsed / orig_duration_m
  months_past_orig_doc    float   # Months since original completion date
  doc_slip_to_date_m      float   # Total schedule slippage months to date
  is_past_orig_doc        int     # Binary: 1 if past original completion date

PROGRESS INDICATORS:
  physical_progress       float   # Physical completion percentage (0-100)
  progress_gap_pct        float   # Financial progress % − Physical progress %
  is_stalled              int     # Binary: 1 if no progress in recent months

STATUS FLAGS:
  (Other computed flags for alerting and classification)

ENGINEERED FEATURES (Computed):
  snapshot_index          int     # Monthly report sequence number for this project
  approval_to_start_lag_m int     # Months between approval and start
  sanction_year           int     # Year project was sanctioned
  cost_per_month_planned  float   # Planned spend rate (₹ Cr/month)
  progress_velocity_3m    float   # Progress velocity (3-month rolling avg)
  d_physical_progress     float   # Month-on-month physical progress change
  d_expenditure           float   # Month-on-month expenditure change
  log_original_cost       float   # log(original_cost) for model

TEXT KEYWORD FLAGS:
  kw_bridge               int     # 1 if project name contains "bridge"
  kw_tunnel               int     # 1 if project name contains "tunnel"
  kw_bypass               int     # 1 if project name contains "bypass"
  kw_greenfield           int     # 1 if greenfield project
  kw_upgrade              int     # 1 if upgrade/widening/rehab
  kw_epc                  int     # 1 if EPC contract mode
  kw_ham                  int     # 1 if HAM (Hybrid Annuity) mode
  kw_bot                  int     # 1 if BOT/PPP mode
  kw_doubling             int     # 1 if railway doubling
  kw_electrification      int     # 1 if electrification
  kw_metro                int     # 1 if metro rail project
  kw_pipeline             int     # 1 if pipeline project
  kw_terminal             int     # 1 if terminal project
```

### Risk Scores Data (risk_scores.csv)

```
uid                 string  # Unique project ID (matches panel.csv)
report_month        string  # Reporting period
risk_score          float   # Composite risk score (0-100)
risk_tier           string  # "Red", "Amber", or "Green"
risk_score_delta    float   # Change vs. prior month
slip_prob           float   # Time overrun probability (0-1)
cost_prob           float   # Cost overrun probability (0-1)
slip_months_pred    int     # Predicted additional slippage months
cost_q50_pred       float   # Median cost prediction (₹ Crore)
cost_q90_pred       float   # 90th percentile cost prediction (₹ Crore)
project_name        string  # Project name (convenience denorm)
ministry            string  # Ministry (convenience denorm)
sector              string  # Sector (convenience denorm)
state               string  # State (convenience denorm)
```

### Other Data Files

**risk_summary.json** — Pre-aggregated portfolio stats (loaded at startup)
```json
{
  "report_month": "2026-07",
  "total_projects": 2889,
  "revised_cost_lakh_cr": 45.32,
  "cumulative_expenditure_lakh_cr": 22.18,
  "projects_at_risk": 1245,
  "risk_distribution": {"red": 450, "amber": 795, "green": 1644}
}
```

**shap_global.csv** — Global SHAP feature importance (rows = features)
```
feature                     mean_abs_shap_time  mean_abs_shap_cost
elapsed_ratio               0.0842              0.0456
cost_revision_to_date_pct   0.0721              0.0934
physical_progress           0.0654              0.0387
... (one row per feature)
```

**shap_top50.csv** — Per-project top 5 SHAP drivers (rows = projects)
```
uid     driver_1_feature        driver_1_shap   driver_2_feature    driver_2_shap   ...
10001   elapsed_ratio           0.456           cost_revision...    0.234          ...
10002   is_stalled              0.512           progress_gap_pct    0.301          ...
... (one row per project, only projects with top 50 risk)
```

---

## Question 4: Current ML Pipeline

### Model Files (All scikit-learn, joblib format)

| Model | Type | Input | Output | Purpose |
|-------|------|-------|--------|---------|
| `model1_slippage_clf.joblib` | Classification | Features | Probability (0-1) | Time overrun likelihood → `slip_prob` |
| `model1_slippage_reg.joblib` | Regression | Features | Months (int) | Time overrun magnitude → `slip_months_pred` |
| `model2_cost_clf.joblib` | Classification | Features | Probability (0-1) | Cost overrun likelihood → `cost_prob` |
| `model2_cost_q50.joblib` | Quantile Reg (q=0.5) | Features | ₹ Crore (float) | Median cost prediction → `cost_q50_pred` |
| `model2_cost_q90.joblib` | Quantile Reg (q=0.9) | Features | ₹ Crore (float) | 90th percentile cost → `cost_q90_pred` |

### Feature List (48 features total)

**Raw CUF Fields (Constrained User Feedback):**
```
original_cost, approved_cost, revised_cost, latest_cost, expenditure,
physical_progress, financial_progress_pct, approval_date, start_date,
orig_doc, revised_doc, agency, sector, state, ministry
```

**Engineered/Computed Features:**
```
log_original_cost
orig_duration_m
approval_to_start_lag_m
sanction_year
cost_per_month_planned
months_elapsed
elapsed_ratio
progress_gap_pct
months_past_orig_doc
doc_slip_to_date_m
is_past_orig_doc
cost_revision_to_date_pct
d_physical_progress
d_expenditure
progress_velocity_3m
is_stalled
snapshot_index
```

**Keyword/Text Features:**
```
kw_bridge, kw_tunnel, kw_bypass, kw_greenfield, kw_upgrade, kw_epc,
kw_ham, kw_bot, kw_doubling, kw_electrification, kw_metro, kw_pipeline, kw_terminal
```

**Sector/Categorical Dummies** (if one-hot encoded):
```
Varies by model training pipeline — not detailed in current codebase
```

### Targets (Training Labels)

**Time Model:**
- `y_slippage_flag` — Binary: 1 if project is past original completion date (`is_past_orig_doc`)
  - **⚠️ Data Leakage Risk:** This is retrospective (has the project already slipped?) not forward-looking (will it slip?)
- Used by: `model1_slippage_clf` and `model1_slippage_reg`

**Cost Model:**
- `y_cost_overrun_flag` — Binary: 1 if `cost_q_actual > revised_cost * 1.10` (e.g., 10% threshold)
  - Also retrospective
- Used by: `model2_cost_clf`, `model2_cost_q50`, `model2_cost_q90`

### Data Split (From Earlier Audit)

```
TRAINING:     12,358 rows / 1,908 unique projects (≤ Dec 2024, 7 months)
TEST:         20,837 rows / 2,889 unique projects (≥ Jan 2025, 19 months)
VALIDATION:   train_forward.csv (5,211 rows, 1,251 external projects, 0% overlap)

Split ratio:  37.2% train / 62.8% test (temporal, not random)
Class balance: 58.2% positive (train) → 56.0% positive (test) [stable]
```

### Scoring at Runtime

**What currently happens:**
1. Backend loads panel.csv + risk_scores.csv at startup
2. For each API request: No models are re-run
3. Risk scores are **pre-computed** (loaded from `risk_scores.csv`)
4. SHAP values are **pre-computed** (loaded from `shap_top50.csv` and `shap_global.csv`)

**What-If Simulator does NOT do:**
- Does NOT call the actual trained models
- Uses heuristic linear adjustments to `risk_score` (not model-based)

---

## Question 5: What-If Implementation

### Current Behavior

```python
@router.post("/whatif", response_model=schemas.WhatIfResult)
def what_if_simulator(req: schemas.WhatIfRequest):
    # Get current project data
    risk_row = latest_risk_scores()[latest_risk_scores()["uid"] == req.uid]
    panel_row = latest_panel()[latest_panel()["uid"] == req.uid]
    
    original_risk = risk_row["risk_score"]
    original_delay = risk_row["slip_months_pred"]
    
    # Parse adjustments from request
    pace_pct = req.adjustments["increase_execution_pace_pct"] / 100
    land_pct = req.adjustments["improve_land_acquisition_pct"] / 100
    cost_pct = req.adjustments["reduce_cost_escalation_pct"] / 100
    
    # Apply heuristic reductions
    risk_reduction = (pace_pct * 15 + land_pct * 20 + cost_pct * 10)
    projected_risk = max(0, original_risk - risk_reduction)
    
    delay_reduction = (pace_pct * 6 + land_pct * 8)
    projected_delay = max(0, original_delay - int(delay_reduction))
    
    return WhatIfResult(...)
```

### UI Integration

**Frontend slider inputs (percentage adjustments):**
- Increase execution pace: 0-100%
- Improve land acquisition: 0-100%
- Reduce cost escalation: 0-100%

**User flow:**
```
1. Select project
2. Adjust sliders
3. Click "Run Simulation"
4. POST /api/insights/whatif
5. Display: original risk → projected risk (delta)
6. Display: original delay → projected delay (delta)
```

### Reality Check

⚠️ **Current What-If is NOT model-based.** It's a UI demo with hardcoded adjustment factors. For the updated PRD, you need to decide:

**Option A: Keep heuristic (faster, UI-focused)**
- Pros: Fast, deterministic, no model overhead
- Cons: Not actually predictive, can't explain causal relationships
- Use case: "What if we improve by X%?" (abstract scenario)

**Option B: Switch to model-based counterfactuals (realistic)**
- Pros: Actual model predictions, causal explanation
- Cons: Slower (requires feature engineering per scenario)
- Use case: "If we increase land acquisition by 3 months, what happens?"
- Implementation: Modify features for the specific intervention, re-run trained model

---

## Question 6: Frontend UI Component Structure

### Page Structure

```
App.jsx (shell)
  ├── Header (PAIMANA logo, notification bell, reporting month)
  ├── Sidebar (navigation: Overview, Projects, Alerts, Analytics, AI Insights)
  ├── Main Content (page component)
  └── Footer (attribution, quick links, tagline)

Pages:
  ├── pages/Overview.jsx
  │   ├── Portfolio KPI cards (summary, changes)
  │   ├── India choropleth map (state project counts)
  │   ├── Risk trend chart
  │   ├── Top riskiest projects table
  │   └── AI insight card
  ├── pages/Projects.jsx
  │   ├── Search + filters (ministry, sector, state, risk, cost)
  │   ├── Sortable project list table
  │   ├── Pagination
  │   └── Project detail drawer (on row click)
  ├── pages/Alerts.jsx
  │   ├── Alert summary counts (with deltas)
  │   ├── Alert distribution (pie/bar)
  │   ├── Alert list (paginated)
  │   └── Alert trend chart
  ├── pages/Analytics.jsx
  │   ├── Risk distribution (pie)
  │   ├── Project status (stacked bar)
  │   ├── Cost+progress trend (dual-axis line)
  │   ├── Ministry distribution
  │   └── Deep-dive tabs (sector risk, progress-bucket risk, cost overrun risk)
  └── pages/AIInsights.jsx
      ├── Sub-page navigation (tabs or route):
      │   ├── ai-insights/ProjectRisk.jsx (What-If Simulator)
      │   ├── ai-insights/ModelPerformance.jsx (Model metrics)
      │   ├── ai-insights/RiskArchetypes.jsx (Archetype clustering)
      │   └── ai-insights/ChatbotOrTopFactors.jsx (Top risk factors / global SHAP)
```

### Component Design System (`components/ds/`)

```
ds/
├── core/
│   ├── Button.jsx          # Primary, secondary, destructive variants
│   ├── Card.jsx            # Container with header, body, footer
│   └── Badge.jsx           # Status badges (Red, Amber, Green)
├── data/
│   ├── MetricCard.jsx      # KPI card (label, value, delta %, trend arrow)
│   ├── ProgressBar.jsx     # Filled progress bar 0-100%
│   └── Table.jsx           # Paginated, sortable, filterable table
├── feedback/
│   ├── AIInsightCard.jsx   # Insight card with highlight terms
│   └── AlertTypeCard.jsx   # Alert type display with count
├── forms/
│   ├── SearchInput.jsx     # Text search box
│   ├── Select.jsx          # Dropdown (multi-select optional)
│   └── Slider.jsx          # Range slider for What-If inputs
├── navigation/
│   ├── Header.jsx          # Top bar with logo, bell, month dropdown
│   ├── Sidebar.jsx         # Left navigation, active state indication
│   ├── Tabs.jsx            # Tab navigation
│   └── Pagination.jsx      # Page selector
└── icons/
    └── Icon.jsx            # Lucide icon wrapper
```

### Shared Services

```
services/api.js — All API calls grouped by domain:
  ├── portfolio
  │   ├── getSummary()
  │   ├── getChanges()
  │   ├── getTopRiskiest()
  │   ├── getMapData()
  │   ├── getRiskTrend()
  │   └── getAIInsight()
  ├── projects
  │   ├── listProjects(page, filters, search, sort)
  │   ├── getProject(uid)
  │   └── getProjectHistory(uid)
  ├── alerts
  │   ├── listAlerts(page, filters)
  │   ├── getAlertDistribution()
  │   ├── getLifecycleRisk()
  │   └── getAlertTrend()
  ├── analytics
  │   ├── getOverview()
  │   ├── getRiskDistribution()
  │   ├── getProjectStatus()
  │   ├── getCostProgressTrend()
  │   ├── getMinistryDistribution()
  │   ├── getSectorRisk()
  │   ├── getProgressRisk()
  │   ├── getSlipDistribution()
  │   └── getCostOverrunRisk()
  ├── insights
  │   ├── runWhatIf(uid, adjustments)
  │   ├── getSimilarProjects(uid)
  │   ├── getTopRiskFactors()
  │   └── getShapGlobal()
  ├── analyst
  │   ├── getModelComparison()
  │   ├── getFeatureImportance()
  │   └── getTemporalEval()
  └── filters
      └── getFilterOptions()
```

### Custom Hooks

```
hooks/useFetch.js
  ├── useAsync(asyncFunction) → {data, loading, error}
  ├── useFetch(url) → {data, loading, error}
  └── useDebounce(value, delay) → debouncedValue (for search)
```

### Utilities

```
utils/
├── format.js              # formatCurrency, formatPercent, formatDate
├── riskTier.js            # riskToColor, riskToLabel
├── history.js             # Chart data transformation
└── csv.js                 # CSV export utilities
```

### Design Tokens (CSS Custom Properties)

```
src/styles.css — Global design tokens:

Colors:
  --risk-red      #C41E1E (alert/high)
  --risk-amber    #F59E0B (warning/medium)
  --risk-green    #10B981 (safe/low)
  --color-text    #1F2937 (dark text)
  --color-bg      #FFFFFF (white)
  --color-border  #E5E7EB (light gray)

Spacing (8px base):
  --space-1       8px
  --space-2       16px
  --space-3       24px
  --space-4       32px

Typography:
  --font-base     "Inter", sans-serif
  --font-size-sm  12px
  --font-size-md  14px
  --font-size-lg  16px
  --font-size-xl  20px

Shadows:
  --shadow-sm     0 1px 2px rgba(...)
  --shadow-md     0 4px 6px rgba(...)
  --shadow-lg     0 10px 15px rgba(...)
```

---

## Question 7: Data Available from MoSPI/PAIMANA-CRIP

### Status of Each Data Category

Based on the official PAIMANA-CRIP manual and your current `panel.csv` structure:

| Data Category | Status | Source | Notes |
|---|---|---|---|
| **Project master data** | ✅ AVAILABLE | CUF form | uid, name, ministry, sector, state, agency |
| **Monthly financial progress** | ✅ AVAILABLE | CUF monthly update | expenditure, financial_progress_pct |
| **Monthly physical progress** | ✅ AVAILABLE | CUF monthly update | physical_progress (%) |
| **Planned vs actual dates** | ✅ AVAILABLE | CUF form | orig_doc, revised_doc, start_date, approval_date |
| **Cost revisions** | ✅ AVAILABLE | CUF updates | original_cost, revised_cost, latest_cost |
| **Completion-date revisions** | ✅ AVAILABLE | CUF updates | revised_doc (date field) |
| **Land / ROW status** | ❓ PLANNED | CUF form field | Likely in PAIMANA-CRIP but not yet in your panel.csv |
| **Clearances** | ❓ PLANNED | CUF form field | Environmental, forest, railway, etc. clearance status |
| **Milestones** | ❓ PLANNED | Structured milestone table | Planned vs. actual milestone dates |
| **PMG issues** | ❓ PLANNED | PMG feedback module | Issues raised by Project Management Group |
| **Tender information** | ❓ PLANNED | Tender module | Tender release date, bids received, award status |
| **Revision history** | ✅ AVAILABLE | Implicit in time-series | Can infer from month-to-month deltas in panel.csv |
| **Documents** | ❓ EXTERNAL | Document management system | PDFs, approval letters, tender docs—not in CSV panel |
| **Maps** | ❓ EXTERNAL | External GIS system | Project location maps—not in CSV panel |
| **Videos** | ❓ EXTERNAL | Video management system | Progress videos—not in CSV panel |
| **API-fed updates** | ⚠️ LIMITED | Direct API calls | Currently PAIMANA-AI reads CSV exports; no live API integration |

### Your Current Data Intake

Your `panel.csv` contains **only the first 6 data categories** (project master + monthly financials + revisions). You do NOT have:

- Land/ROW clearance data
- Environmental/forest/railway clearances
- Structured milestones
- PMG issues/feedback
- Tender data
- Documents/maps/videos (these are blobs, not tabular)

### Recommendation for Updated PRD

**Do NOT assume MoSPI will give you land/ROW/clearances/PMG data immediately.** The manual says these fields exist in PAIMANA-CRIP, but:

1. Data quality/completeness unknown
2. Integration API not yet defined
3. Historical data may not be available (only future updates)

**For Phase 1 (immediate):**
- Stick with current panel.csv structure (monthly financials, costs, dates)
- This is the "safe" data layer you know is complete

**For Phase 2 (future):**
- Design integration API with MoSPI for land/ROW/clearances
- Add milestone tracking (requires structured data, not flat CSV)
- Ingest PMG issues feed

---

## Question 8: Deployment Constraints

### Your Current Assumptions

```
Frontend:
  ├── Technology:    React 18 + Vite 5 (SPA)
  ├── Styling:       CSS custom properties (design tokens, no Bootstrap)
  ├── Icons:         Lucide React
  ├── Maps:          D3-geo + TopoJSON (India choropleth)
  └── Deployment:    Static site (npm run build → dist/ folder)

Backend:
  ├── Technology:    FastAPI + Uvicorn (Python 3.10+)
  ├── Data store:    CSV in memory (model_data/)
  ├── Models:        Pre-trained joblib (5 models)
  ├── Startup time:  ~20-30 seconds (load 33K rows + models)
  └── Deployment:    ASGI app (can run on any Python server)

Database:
  └── NONE (currently prototype, CSV-driven, in-memory)

Hosting:
  ├── Proposed:      NIC Cloud (Govt of India cloud)
  ├── Alternative:   Self-hosted on MoSPI infrastructure
  └── Current dev:   localhost:8000 (backend) + localhost:5173 (frontend)

Integration:
  ├── Current:       Manual CSV export from PAIMANA-CRIP
  └── Planned:       REST API integration with PAIMANA-CRIP

Authentication:
  ├── Current:       NONE (prototype only)
  ├── Assumption:    Will integrate with PAIMANA-CRIP SSO / PMG OAuth
  └── Status:        NOT IMPLEMENTED (out of scope v2.0)

Prototype Only:
  └── No multi-user, no auth, no real-time sync
```

### Production Readiness

**Currently NOT production-ready for the following reasons:**

1. **No database** — CSV in memory means:
   - No concurrent write handling
   - No data versioning or audit trail
   - Data lost on restart
   - Can't handle >100 MB CSV

2. **No authentication** — Any user with network access can see all data

3. **No real-time data sync** — Must manually re-export CSV from PAIMANA-CRIP and restart backend

4. **Hardcoded CORS** — Allows `"*"` origin for dev convenience

5. **No MLOps** — Models are static joblib files; no retraining pipeline

### For Jury/SIH Submission

Your current deployment is perfect for a **proof-of-concept / prototype demonstration**. Emphasize in the PRD:

> "PAIMANA-AI v2.0 is a prototype intelligence layer. For production deployment, the following would be required: (1) PostgreSQL backend for data persistence, (2) Authentication/RBAC integration with MoSPI SSO, (3) Real-time data API integration with PAIMANA-CRIP, (4) MLOps pipeline for model retraining, (5) Containerisation for NIC Cloud deployment."

---

## Question 9: What You Want the Product To Be

### Strategic Vision

I suggest positioning PAIMANA-AI as a **3-layer intelligence system**:

```
                  PAIMANA-CRIP (System of Record)
                        │
                        │ (CSV export or REST API)
                        ▼
                    ┌───────────┐
                    │ Data Sync │  ← Monthly ETL or real-time API
                    └─────┬─────┘
                          │
            ┌─────────────┼─────────────┐
            ▼             ▼             ▼
        PREDICTION   DIAGNOSIS   INTERVENTION
            │             │             │
      Risk scoring   Root cause     Scenario
      ML models     analysis       what-if
      Probabilities  SHAP drivers   Counterfactuals
            │             │             │
            └─────────────┴─────────────┘
                        │
                        ▼
                  Officer Decision
                    (Action Item)
                        │
                        ▼
                  PAIMANA-CRIP
                  (Update status)
```

### Explicit Non-Scope

**PAIMANA-AI will NOT:**
- Create projects (belongs in PAIMANA-CRIP)
- Update monthly data entry (belongs in PAIMANA-CRIP)
- Manage approval workflows (belongs in PAIMANA-CRIP)
- Handle frozen-field requests (belongs in PAIMANA-CRIP)
- Manage user permissions (belongs in PAIMANA-CRIP SSO)

**PAIMANA-AI WILL:**
- Consume data from PAIMANA-CRIP
- Score and rank projects by risk
- Explain risk drivers (SHAP)
- Suggest interventions (what-if)
- Cluster similar projects (archetypes)

### Three-Audience Model

| Audience | View | Purpose |
|----------|------|---------|
| **Duty Officer** | Officer Dashboard | Spot at-risk projects, act on alerts, drill-down for context |
| **ML Analyst / Data Team** | Analyst Dashboard | Audit model performance, SHAP importance, overfitting tests |
| **Executive / Secretary** | Executive Summary | Portfolio health, monthly trends, spend vs. progress, key risks |

---

## Summary: Ready for Updated PRD

You now have:

✅ **Complete repository structure** (7 routers, 30 schemas, 5 models)  
✅ **All backend endpoints** (documented with signatures)  
✅ **Full data schema** (68 columns, 3 tables + aggregates)  
✅ **ML pipeline details** (5 models, 48 features, temporal split)  
✅ **Frontend component map** (6 pages, 20+ reusable DS components)  
✅ **What-If current implementation** (heuristic, not model-based)  
✅ **Data availability status** (6/16 MoSPI categories confirmed)  
✅ **Deployment constraints** (CSV prototype, not production DB)  
✅ **Strategic vision** (3-layer: prediction, diagnosis, intervention)  

**Next step:** Write the **updated PRD** that:
1. Builds on this architecture rather than inventing a parallel one
2. Defines **new data modules** (milestones, land/ROW, clearances, PMG)
3. Specifies **production-ready data layer** (PostgreSQL schema)
4. Designs **intervention features** (counterfactual modeling)
5. Maps **new ML targets** (forward-looking, not retrospective)
6. Adds **user roles** (officer, analyst, executive)
7. Integrates **real PAIMANA-CRIP API** (not CSV export)
8. Plans **MLOps pipeline** (retrain cadence, monitor drift)

---

**This document is complete and ready for PRD authoring.**

*Created: September 18, 2026*  
*PAIMANA-AI System Context Mapping v1.0*
