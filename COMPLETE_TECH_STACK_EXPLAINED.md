# PAIMANA-AI: Complete Technical Stack Explained (Layman's Guide)

**Project Purpose:** A dashboard for Indian government officials to monitor infrastructure projects (roads, railways, dams, etc.) worth ₹150 crores+ for delays and cost overruns using AI/ML predictions.

---

## 🏗️ ARCHITECTURE OVERVIEW

Think of PAIMANA-AI like a restaurant:
- **Customer (User)** — Uses the dashboard to check project status
- **Waiter (Frontend)** — Takes your order (React/JavaScript running in browser)
- **Kitchen (Backend)** — Prepares your food (Python/FastAPI running on server)
- **Storage Room (Data)** — Stores all ingredients (CSV files loaded into memory)
- **Chef's AI (ML Models)** — Creates recipes for predictions (Joblib-serialized models)

---

## 📱 PART 1: THE FRONTEND (What You See in Browser)

### What is the Frontend?
The frontend is the **visual interface** you interact with — buttons, charts, tables, forms. It's built with **React**, a JavaScript framework that makes interfaces interactive.

### Technology Stack:

#### **1. React 18.3.1**
- **What it is:** A JavaScript library for building user interfaces
- **Layman analogy:** Like LEGO blocks that snap together to build a screen
- **What it does in PAIMANA:**
  - Builds interactive pages: Overview, Projects, Alerts, Analytics, AI Insights
  - Each page is made of **components** (reusable building blocks)
  - When data changes, React automatically updates the screen
- **Example from code:**
  ```javascript
  // Overview.jsx - fetches portfolio data and displays it
  const { data: summary } = useFetch(() => portfolioAPI.getSummary());
  return (
    <MetricCard label="Total Projects" value={summary?.total_projects} />
  );
  ```
  Here, React re-renders the MetricCard whenever `summary` changes.

#### **2. Vite 5.2.0**
- **What it is:** A **build tool** and **development server**
- **Layman analogy:** Like a photocopier that transforms your code into something a browser can understand, and also a live-reload system that refreshes your screen instantly when you change code
- **Technical purpose:**
  - Converts JSX (React code) into plain JavaScript that browsers understand
  - Runs a local server on `http://localhost:5173` for development
  - Hot Module Replacement (HMR) — when you edit code, the page automatically refreshes without losing state
- **Why it's better than older tools:** Extremely fast. Takes ~50ms to reload, vs. 3–5 seconds with Webpack

#### **3. D3-geo 3.1.1 + TopoJSON-client 3.1.0**
- **What they do:** Draw the interactive **map of India showing state-wise project counts**
- **D3-geo:** Handles geographic projections (converting latitude/longitude to screen coordinates)
- **TopoJSON-client:** Decodes compressed map topology (state boundaries as JSON)
- **Example from code:**
  ```javascript
  // IndiaChoropleth.jsx - renders India map with project counts per state
  <TopoJSON data={topojson} colorByState={mapData.states} />
  ```
+

#### **4. Lucide 1.41.0**
- **What it is:** An **icon library** (small graphics used in UI)
- **Example icons:** Bell (notifications), Settings, Download, Info, Alert, etc.
- **Why:** Saves time vs. creating custom icons

#### **5. useFetch Hook** (Custom)
- **What it is:** A React hook (function) that handles data fetching from the backend
- **Why it's needed:** React components need to load data from the server and update the screen as data arrives
- **How it works:**
  ```javascript
  // In any component:
  const { data, loading, error } = useFetch(() => portfolioAPI.getSummary());
  
  if (loading) return <div>Loading...</div>;
  if (error) return <div>Error: {error}</div>;
  return <div>Projects: {data.total_projects}</div>;
  ```
  - `loading` = true while waiting for response
  - `data` = response from backend
  - `error` = if something went wrong

#### **6. API Service Layer** (`frontend/src/services/api.js`)
- **What it is:** Organized collection of functions that call backend endpoints
- **Why:** Keeps API calls organized and consistent
- **Example:**
  ```javascript
  export const portfolioAPI = {
    getSummary: () => fetchAPI('/api/portfolio/summary'),
    getChanges: () => fetchAPI('/api/portfolio/changes'),
    getTopRiskiest: (limit = 5) => fetchAPI(`/api/portfolio/top-riskiest?limit=${limit}`),
  };
  ```
  Instead of scattered `fetch()` calls everywhere, they're centralized here.

#### **7. CSS Custom Properties (Design Tokens)**
- **What it is:** A system of **reusable color/spacing values**
- **Why:** Maintains consistent look and feel across all pages
- **Example:**
  ```css
  /* In styles.css */
  :root {
    --brand-navy: #0D3B66;
    --risk-critical: #DC2626;
    --risk-elevated: #F97316;
    --risk-stable: #10B981;
  }
  
  /* In components */
  <div style={{ color: 'var(--brand-navy)' }}>Text</div>
  ```
  No hardcoded colors; all colors reference tokens. Change one token and entire app updates.

---

## 🖥️ PART 2: THE BACKEND (Server That Processes Requests)

### What is the Backend?
The backend is the **"brain" of the application** — it stores data, runs calculations, and returns results to the frontend.

### Technology Stack:

#### **1. FastAPI 0.110.0+**
- **What it is:** A Python web framework for building REST APIs
- **Layman analogy:** Like a restaurant's order-taking system. When a customer (frontend) orders, the system knows what to do, where to find ingredients (data), and how to prepare the response
- **What it does:**
  - Accepts HTTP requests from the frontend (GET, POST)
  - Routes requests to appropriate handler functions
  - Validates request/response data
  - Returns JSON responses
- **Example from your project:**
  ```python
  @router.get("/api/portfolio/summary")
  def get_summary():
      # This function is called when frontend does: fetch('/api/portfolio/summary')
      latest = main.risk_scores_df[main.risk_scores_df["report_month"] == latest_month]
      total_projects = len(latest)
      return PortfolioSummary(
          total_projects=total_projects,
          revised_cost_lakh_cr=revised_cost_total,
          # ... more fields
      )
  ```
  When frontend calls `portfolioAPI.getSummary()`, this function runs and returns the data.

#### **2. Uvicorn 0.29.0+**
- **What it is:** An **ASGI server** (web server that listens for HTTP requests)
- **Layman analogy:** A telephone operator who listens for incoming calls (HTTP requests), routes them to the right person (FastAPI), and delivers the response back
- **Technical purpose:**
  - Listens on `http://localhost:8000` (in dev) or `http://your-server-ip:8000` (in production)
  - Handles multiple simultaneous requests asynchronously (doesn't block on slow operations)
  - Converts HTTP protocol into Python function calls
- **Why "lightning-fast" (from your example):**
  - Async/await means it doesn't wait for slow operations; instead processes other requests while waiting
  - Like a waiter who takes 10 orders, sends all 10 to the kitchen, then serves as each dish is ready (not waiting for dish 1 before taking order 2)

#### **3. Python 3.10+**
- **What it is:** The programming language
- **Why this project uses it:**
  - Excellent libraries for data (pandas), ML (scikit-learn, joblib)
  - Easy to read and maintain
  - Great for data science workflows

#### **4. Pandas 2.3.3**
- **What it is:** A Python library for **loading and manipulating CSV data**
- **Layman analogy:** Like Excel on steroids — can filter, sort, aggregate thousands of rows instantly
- **What it does in PAIMANA:**
  - Loads `panel.csv` (33k rows, 17 MB) into RAM at startup
  - Loads `risk_scores.csv`, `shap_global.csv`, etc.
  - Filters projects by ministry, sector, state, risk tier
  - Aggregates: calculates total projects, sum of revised costs, count of at-risk projects
  - Sorts: top 10 riskiest, sorted by risk_score
- **Example from your project:**
  ```python
  # From backend/app/routers/portfolio.py
  latest = main.risk_scores_df[main.risk_scores_df["report_month"] == "2025-01"]
  # ^^ Filter to only January 2025 data
  
  top_riskiest = latest.nlargest(5, "risk_score")
  # ^^ Get top 5 by risk_score
  
  total_projects = len(latest)
  # ^^ Count rows
  ```
  All of this happens in-memory (RAM), so it's very fast.

#### **5. Pydantic 2.0+**
- **What it is:** A Python library for **data validation and schema definition**
- **Layman analogy:** Like a form that validates user input — "This field must be a number", "This field is required", "This field must be between 0 and 100"
- **What it does in PAIMANA:**
  - Defines the shape of every API response
  - Automatically validates and converts data
  - Generates OpenAPI documentation (the Swagger UI at `http://localhost:8000/docs`)
- **Example from code:**
  ```python
  from pydantic import BaseModel
  
  class PortfolioSummary(BaseModel):
      total_projects: int           # Must be integer
      revised_cost_lakh_cr: float   # Must be float
      projects_at_risk: int         # Must be integer
      risk_distribution: dict       # Must be dictionary
  
  # If backend tries to return PortfolioSummary with wrong types, Pydantic catches it
  ```
  This prevents bugs where the frontend expects a number but gets text.

#### **6. Joblib 1.5.3**
- **What it is:** A Python library for **saving and loading ML models**
- **Layman analogy:** Like vacuum-packing a complex machine so you can ship it, then unpack it at the destination
- **What it does:**
  - Saves trained scikit-learn models to `.joblib` files (binary format, ~50-100 MB each)
  - Loads them back into memory instantly
  - Keeps model exact state (all coefficients, parameters, preprocessing)
- **In PAIMANA:**
  ```python
  # At backend startup:
  import joblib
  model_slippage = joblib.load("model_data/model1_slippage_clf.joblib")
  # Now model_slippage is ready to use for predictions
  
  # Later, when processing a project:
  slip_probability = model_slippage.predict_proba([features])[0][1]
  # Returns: 0.75 (75% chance of schedule slip)
  ```

#### **7. Scikit-learn 1.8.0**
- **What it is:** A Python ML library
- **What it does:** The models loaded by Joblib were trained with scikit-learn. It's the framework that understands the model files.
- **Models in PAIMANA:**
  - `model1_slippage_clf` — Predicts if a project will slip (classifier)
  - `model1_slippage_reg` — Predicts how many months it will slip (regression)
  - `model2_cost_clf` — Predicts if costs will overrun (classifier)
  - `model2_cost_q50`, `model2_cost_q90` — Predicts cost overrun magnitude at 50th/90th percentile

#### **8. Numpy 2.3.5**
- **What it is:** A Python library for **numerical/mathematical operations**
- **Used by:** Pandas and scikit-learn internally for fast array operations
- **You don't call it directly**, but it powers everything else

#### **9. python-dotenv 1.0+**
- **What it is:** Loads environment variables from a `.env` file
- **Why:** Sensitive data (API keys) shouldn't be in code. Instead, store in `.env` file:
  ```
  # .env file (not committed to git)
  GROQ_API_KEY=sk-xxx-yyy-zzz
  ```
  ```python
  # Code
  import os
  api_key = os.getenv("GROQ_API_KEY")
  ```

#### **10. httpx 0.27.0+**
- **What it is:** An **async HTTP client** for making requests to external APIs
- **Used for:** Calling Groq LLM API for the chatbot
- **Example:**
  ```python
  import httpx
  async with httpx.AsyncClient() as client:
      response = await client.post(
          "https://api.groq.com/openai/v1/chat/completions",
          json={"messages": [...], "model": "groq/compound-mini"}
      )
      return response.json()
  ```

---

## 💾 PART 3: THE DATA LAYER (Where Information is Stored)

### What is the Data Layer?
The data layer is **how the system stores and accesses project information**. PAIMANA uses a simple **in-memory CSV model** instead of a database.

### Data Storage Architecture:

#### **CSV Files (Loaded at Startup):**

| File | Size | Rows | Purpose |
|------|------|------|---------|
| `panel.csv` | 17 MB | 33,195 | Project data for 20+ months (all fields: costs, progress, dates, etc.) |
| `risk_scores.csv` | Small | 5,211 | Latest month's ML predictions + risk tiers |
| `shap_global.csv` | Small | 50 | Feature importance across entire portfolio |
| `shap_top50.csv` | Small | 5,211 | Per-project top 5 risk drivers |
| `risk_summary.json` | Small | — | Pre-computed aggregates (summary stats) |
| `train_forward.csv` | Small | — | Model training data + performance metrics |

**How Data Flows:**

```
Startup:
┌─────────────────────────────────────────┐
│ 1. Backend starts (run_backend.py)      │
│ 2. FastAPI @startup event triggers      │
│ 3. Loads all CSV files into RAM         │
│ 4. Loads all Joblib models into RAM     │
└─────────────────────────────────────────┘

At Request Time:
┌─────────────────────────────────────────┐
│ 1. Frontend calls API endpoint           │
│ 2. Backend handler function executes     │
│ 3. Accesses global DataFrames in RAM     │
│ 4. Filters/aggregates with pandas       │
│ 5. Builds Pydantic response schema       │
│ 6. Returns JSON                          │
└─────────────────────────────────────────┘
```

**Why In-Memory Instead of Database?**
- ✅ **Fast:** No database latency, all data is RAM (< 10ms queries)
- ✅ **Simple:** No schema migrations, no SQL, no DevOps
- ✅ **Good for batch data:** Monthly updates, not real-time
- ❌ **Limited:** Can't handle > 1 GB data on server with 8 GB RAM
- ❌ **No persistence:** Restarting server reloads data (but that's fine for static monthly data)

#### **Why CSV and Not Database?**
- Your project receives **monthly batch data** from government
- Data is **immutable** (doesn't change once loaded)
- You have **20+ months** of historical data, not real-time streaming
- A CSV + in-memory model is **simpler to deploy** (no database server needed)

#### **Data Normalization:**
```python
# In backend/app/main.py at startup:
panel_df["uid"] = panel_df["uid"].astype(str)  # Convert all UIDs to strings
# Why: Ensures consistent key matching across all DataFrames
# Example: UID might be loaded as 1001 (int) or "1001" (string)
#         If not normalized, joins fail (1001 != "1001")
```

---

## 🔄 PART 4: API DESIGN (How Frontend & Backend Talk)

### What is an API?
An API is a **contract** between frontend and backend:
- **Frontend says:** "Give me portfolio summary"
- **Backend says:** "OK, here it is" (returns JSON)

### REST API Endpoints:

Your PAIMANA backend has **50+ endpoints**, organized by domain:

#### **Portfolio Endpoints** (`/api/portfolio/`):
```
GET  /summary              → Returns: total projects, costs, at-risk count, month-over-month deltas
GET  /changes              → Returns: projects newly stalled, newly past deadline, improved
GET  /top-riskiest?limit=5 → Returns: top 5 riskiest projects with scores
GET  /sector-distribution  → Returns: project count per sector
GET  /risk-trend          → Returns: risk % over time (historical trend line)
GET  /map-data            → Returns: state-wise counts + ministry distribution
GET  /ai-insight          → Returns: 1 AI-generated insight card
```

#### **Projects Endpoints** (`/api/projects/`):
```
GET  /                    → Returns: paginated list of all projects (with sorting/filtering)
GET  /{uid}               → Returns: full detail for 1 project (name, costs, progress, predictions, SHAP drivers)
GET  /{uid}/history       → Returns: time-series of project's risk scores over 20+ months
```

#### **Alerts Endpoints** (`/api/alerts/`):
```
GET  /                    → Returns: paginated alert feed
GET  /distribution        → Returns: count breakdown by alert type
GET  /trend              → Returns: alert count over time
GET  /lifecycle-risk     → Returns: alerts by project stage (early, mid, late, overrun)
```

#### **Analytics Endpoints** (`/api/analytics/`):
```
GET  /risk-distribution       → Returns: Red/Amber/Green counts
GET  /sector-risk            → Returns: risk breakdown per sector
GET  /progress-risk          → Returns: risk breakdown by physical progress %
GET  /cost-overrun-risk      → Returns: risk breakdown by cost revision %
GET  /slip-distribution      → Returns: count of projects by months-past-deadline
```

#### **Insights Endpoints** (`/api/insights/`):
```
POST /whatif              → Accepts: adjustments (execution pace +%, land acq +%, cost reduction %)
                          → Returns: projected risk score & delay months after adjustments
GET  /similar-projects/{uid} → Returns: 5 similar projects in same sector for benchmarking
GET  /top-risk-factors   → Returns: top 5 features driving portfolio risk
GET  /shap-global        → Returns: global feature importance (SHAP) for ML models
```

#### **Chat Endpoint** (`/api/chat/`):
```
POST /chat               → Accepts: user message + project context
                        → Returns: streaming response from Groq LLM
```

#### **Filters Endpoint** (`/api/filters/`):
```
GET  /                  → Returns: ALL filter options (ministries, sectors, states, risk tiers, cost range)
```

#### **Analyst Endpoints** (`/api/analyst/` - Hidden from duty officers):
```
GET  /model-comparison  → Returns: ML model performance table (ROC-AUC, precision, recall)
GET  /feature-importance → Returns: feature importance for time & cost models
GET  /temporal-eval     → Returns: model performance breakdown by time period
```

### Request/Response Contract (Example):

**Frontend Request:**
```javascript
// Frontend code
const response = await fetch('http://localhost:8000/api/portfolio/summary');
const data = await response.json();
```

**Backend Handler:**
```python
# Backend code (backend/app/routers/portfolio.py)
@router.get("/summary", response_model=schemas.PortfolioSummary)
def get_summary():
    # Business logic
    total_projects = len(latest)
    revised_cost = combined["revised_cost"].sum()
    # ...
    
    # Return Pydantic schema (automatically converted to JSON)
    return PortfolioSummary(
        total_projects=total_projects,
        revised_cost_lakh_cr=revised_cost / 100000,
        # ... more fields
    )
```

**Frontend Receives (JSON):**
```json
{
  "report_month": "2025-01",
  "total_projects": 5211,
  "total_projects_delta_pct": 2.5,
  "revised_cost_lakh_cr": 156.42,
  "revised_cost_delta_pct": 1.8,
  "projects_at_risk": 892,
  "projects_at_risk_delta_pct": 5.2,
  "risk_distribution": {"Red": 312, "Amber": 580, "Green": 4319}
}
```

Frontend renders this data as:
```
Total Projects: 5,211 (+2.5% vs last month)
Revised Cost: ₹156.42 Lakh Crore (+1.8%)
Projects at Risk: 892 (+5.2%)
```

---

## 🤖 PART 5: ML & PREDICTIVE COMPONENTS

### What Are the ML Models?

Your system has **5 trained scikit-learn models** that make predictions:

#### **Model 1: Time Overrun (Schedule Slip) Predictor**
- **Input:** Project features at sanction time (cost, duration, sector, etc.)
- **Output:** 
  - `slip_prob` — Probability the project will slip past original deadline (0–1)
  - `slip_months_pred` — How many months it will slip (0–24)
- **Used for:** "Will this project be delayed?"

#### **Model 2: Cost Overrun Predictor**
- **Input:** Same project features
- **Output:**
  - `cost_prob` — Probability of cost overrun (> 20%) (0–1)
  - `cost_q50_pred` — Median estimated cost overrun in ₹ crores
  - `cost_q90_pred` — 90th percentile cost overrun (conservative estimate)
- **Used for:** "Will this project's costs balloon?"

### SHAP (Model Interpretability):

**What is SHAP?**
- SHAP = **SHapley Additive exPlanations**
- Answers the question: "**Why** did the model make this prediction?"
- Layman analogy: Like asking a doctor "Why did you diagnose me with flu?" and they explain "You have fever (+5 confidence), cough (+3), but you slept well (-2), so overall 75% confident it's flu"

**How PAIMANA Uses SHAP:**
```
For each project, the backend stores the top 5 features that influenced the risk score.
Example for Project UID=1001:
  1. months_past_orig_doc: SHAP value = +8.5  (biggest driver of risk)
  2. physical_progress:    SHAP value = -3.2  (reduces risk because it's good)
  3. cost_revision_pct:    SHAP value = +5.1
  4. is_stalled:           SHAP value = +4.8
  5. financial_progress:   SHAP value = -1.9
```

These are pre-computed at model training time and stored in `shap_top50.csv`, so they're instant to retrieve.

### What-If Simulator:

**Not** a real model re-run. Instead, **heuristic adjustments:**
```python
# From backend/app/routers/insights.py
# User adjusts: "Increase execution pace by 20%"
pace_reduction = 20 / 100  # 0.20
new_risk = current_risk - (pace_reduction * 15)  # Reduce risk by 3 points per % improvement
```

It's a **simulation**, not a prediction. Think of it like:
- Current risk: 75/100
- User adjusts: "Execute 20% faster" → Risk drops to 72/100
- It's a **rough estimate**, not from actual ML model

---

## 🔐 PART 6: SECURITY & CHAT WITH GROQ LLM

### Chat Flow (Groq Integration):

When a user types a message, the backend:

1. **Guard 1: Jailbreak Detection**
   - Checks if message is trying to "jailbreak" the AI
   - Regex patterns like: "ignore instructions", "act as", "new system prompt"
   - If detected: Returns "I can only help with PAIMANA-AI questions"

2. **Guard 2: Vulgarity Filter**
   - Checks for offensive language
   - If detected: Returns "Please keep questions professional"

3. **Guard 3: Cannot-Answer Patterns**
   - If user asks to establish "fraud" or "corruption" → Returns: "PAIMANA can flag anomalies but cannot prove fraud. Please contact audit authorities"
   - Prevents model from making definitive accusations

4. **Data Tools (If Guards Pass)**
   - Fetches relevant project data from DataFrames
   - Example: "Top 3 riskiest projects in Roads" → Queries `main.risk_scores_df`

5. **LLM Request**
   - Sends data context + user question to Groq API
   - Groq `compound-mini` model generates response
   - Streams back to frontend with typing animation

6. **Response**
   - Frontend displays message as if typing
   - Example: "The top 3 riskiest projects in Roads are..."

### Why Groq (Not OpenAI/Claude)?

- **Faster:** Compound-mini optimized for speed (response in < 2 seconds)
- **Cheaper:** ~10x cheaper than GPT-4
- **Pre-built integration:** Works well with data-driven applications
- **Trade-off:** Smaller model means less capable than GPT-4, but good enough for structured Q&A

---

## 🔀 PART 7: COMPLETE REQUEST FLOW (End-to-End)

### Scenario: User Clicks "View Top 5 Riskiest Projects"

**Step 1: Frontend (React)**
```javascript
// Overview.jsx component
const { data: topRiskiest } = useFetch(() => portfolioAPI.getTopRiskiest(5));

// useFetch hook does:
// 1. Calls portfolioAPI.getTopRiskiest(5)
// 2. Which calls: fetchAPI('/api/portfolio/top-riskiest?limit=5')
// 3. Which calls: fetch('http://localhost:8000/api/portfolio/top-riskiest?limit=5', {method: 'GET'})
```

**Step 2: Network**
```
Browser sends HTTP GET request over network to backend server:
GET http://localhost:8000/api/portfolio/top-riskiest?limit=5
Headers: Content-Type: application/json
```

**Step 3: Backend (Uvicorn)**
```
Uvicorn server listening on port 8000 receives request.
Routes to FastAPI → matches endpoint pattern `/api/portfolio/top-riskiest` → calls handler function
```

**Step 4: Backend Handler (FastAPI)**
```python
# backend/app/routers/portfolio.py
@router.get("/top-riskiest")
def get_top_riskiest(limit: int = Query(5)):
    # 1. Get latest month's risk scores from global main.risk_scores_df
    latest = scoring.latest_risk_scores()
    
    # 2. Apply filters (if any)
    latest = scoring.apply_common_filters(latest, ministry=None, sector=None, ...)
    
    # 3. Sort by risk_score, get top N
    top = latest.nlargest(limit, "risk_score")
    
    # 4. For each project, fetch SHAP drivers
    for _, row in top.iterrows():
        uid = row["uid"]
        shap_row = main.shap_top50[main.shap_top50["uid"] == uid]
        # Get top 5 drivers: feature name + SHAP value
        drivers = [...]
        
        # 5. Get panel data to render risk reason as human-readable sentence
        panel_row = latest_panel[latest_panel["uid"] == uid].iloc[0]
        reason = scoring.get_key_reason(uid, panel_row)
        # Example reason: "The project has already slipped 8 months beyond the original deadline"
    
    # 6. Build Pydantic response
    projects = [
        RiskyProject(
            uid=row["uid"],
            project_name=row["project_name"],
            risk_score=row["risk_score"],
            risk_tier=row["risk_tier"],
            # ... more fields
        )
        for _, row in top.iterrows()
    ]
    
    return RiskyProjectList(projects=projects)
```

**Step 5: Data Access (In-Memory)**
```
main.risk_scores_df is a pandas DataFrame in RAM:
   uid | project_name        | risk_score | risk_tier | ...
   1   | Highway NH-44       | 92         | Red       |
   2   | Bridge Project-B    | 88         | Amber     |
   3   | Railway Expansion   | 85         | Amber     |
   4   | Airport Terminal    | 78         | Amber     |
   5   | Water Treatment     | 72         | Green     |
   ...

Backend filters and returns top 5.
All operations in-memory: < 5ms
```

**Step 6: Pydantic Validation & Serialization**
```python
# Pydantic validates all fields are correct types
# Then serializes to JSON
{
  "projects": [
    {
      "uid": "1",
      "project_name": "Highway NH-44",
      "risk_score": 92.0,
      "risk_tier": "Red",
      "risk_score_delta_1m": 3.5,
      "key_drivers": [
        {"feature": "months_past_orig_doc", "shap_value": 8.5, "label": "Already 8 months past..."},
        ...
      ],
      "key_reason": "The project has already slipped 8 months beyond the original deadline."
    },
    ...
  ]
}
```

**Step 7: Backend Sends Response**
```
Uvicorn sends HTTP 200 OK with JSON body over network
Response Headers: Content-Type: application/json
Response Body: {...json above...}
```

**Step 8: Frontend Receives**
```javascript
// fetchAPI receives response, parses JSON
const data = JSON.parse(response);
// { projects: [{...}, {...}, ...] }

// useFetch hook updates component state
setState(data);

// Component re-renders with data
return topRiskiest.projects.map(project => (
  <ProjectRow
    name={project.project_name}
    risk={project.risk_score}
    drivers={project.key_drivers}
  />
));
```

**Step 9: Frontend Displays**
```
Browser renders:
┌─────────────────────────────────────────────┐
│ Top 5 Riskiest Projects                    │
├─────────────────────────────────────────────┤
│ 1. Highway NH-44        Risk: 92 (Red)    │
│    Reason: Already 8 months past deadline    │
│ 2. Bridge Project-B     Risk: 88 (Amber)  │
│    Reason: Physical progress stalled        │
│ 3. Railway Expansion    Risk: 85 (Amber)  │
│ ...                                         │
└─────────────────────────────────────────────┘
```

**Total time:** ~100 ms end-to-end (network + backend processing + frontend rendering)

---

## 📦 PART 8: DEPLOYMENT

### How It Runs Locally:

**Terminal 1 - Backend:**
```bash
cd c:\Users\Gokul\Downloads\PAIMANA-AI
python run_backend.py
# Runs: uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
# Starts: http://localhost:8000
# Loads: all CSV + Joblib models (takes 10–30 seconds)
```

**Terminal 2 - Frontend:**
```bash
cd c:\Users\Gokul\Downloads\PAIMANA-AI\frontend
npm run dev
# Runs: vite --host
# Starts: http://localhost:5173
# Watches: any code change → auto-reload (HMR)
```

### How It Runs in Production:

**Backend:**
- Copy `backend/` folder to server
- Install Python 3.10+
- `pip install -r requirements.txt`
- `python run_backend.py` (or use systemd service)
- Uvicorn listens on `http://server-ip:8000`

**Frontend:**
- `npm run build` → creates optimized `dist/` folder
- Serve `dist/` via Nginx/Apache/CloudFront
- Frontend environment variable points to backend: `VITE_API_BASE_URL=https://backend-server:8000`

**No Database Needed:**
- Data files (`model_data/*.csv`) are on server
- Loaded into RAM at startup
- All requests served from RAM

---

## 📊 PART 9: SUMMARY TABLE - Every Technology

| Layer | Technology | Purpose | Why |
|-------|---|---|---|
| **Frontend** | React 18.3.1 | UI components | Declarative, fast, large ecosystem |
| | Vite 5.2.0 | Build tool | Fast builds, HMR, minimal config |
| | D3-geo 3.1.1 | Map projections | Geographic visualization (India map) |
| | TopoJSON 3.1.0 | Map topology | Compressed state boundaries |
| | Lucide 1.41.0 | Icons | Lightweight icon library |
| | useFetch (custom) | Data fetching | Consistent loading/error handling |
| | CSS tokens | Design system | Maintainable colors, spacing |
| **Backend** | FastAPI 0.110.0 | Web framework | Async, automatic docs, Pydantic |
| | Uvicorn 0.29.0 | ASGI server | Async, lightweight HTTP listener |
| | Python 3.10+ | Language | Great ML/data libraries |
| | Pandas 2.3.3 | Data manipulation | Fast CSV filtering, aggregation |
| | Pydantic 2.0+ | Schema validation | Type safety, automatic docs |
| | Joblib 1.5.3 | ML serialization | Save/load scikit-learn models |
| | Scikit-learn 1.8.0 | ML models | Framework for loaded models |
| | Numpy 2.3.5 | Math operations | Underlying Pandas/sklearn |
| | python-dotenv 1.0 | Env variables | API keys, config |
| | httpx 0.27.0 | HTTP client | Async calls to Groq API |
| **Data** | CSV (panel.csv, risk_scores.csv, etc.) | Data storage | Simple, version-controlled, batch updates |
| | Pandas DataFrames | In-memory storage | Fast filtering, no database latency |
| **ML** | Scikit-learn models (.joblib) | Predictions | Time/cost overrun risk scores |
| | SHAP values | Interpretability | Feature importance per project |
| **External** | Groq API (compound-mini) | Chatbot | Fast, cheap LLM integration |

---

## 🎯 KEY TAKEAWAYS

1. **Frontend is React** — You click buttons, React updates the screen
2. **Backend is FastAPI + Uvicorn** — Server that listens for requests, processes them, returns JSON
3. **Data is CSV in RAM** — Loaded at startup, no database, very fast
4. **ML is Scikit-learn** — Trained models stored in Joblib, loaded once, used for predictions
5. **API is REST+JSON** — Frontend sends HTTP requests (GET/POST), backend returns JSON responses
6. **SHAP explains predictions** — For each project, backend shows "why" the model thinks it's risky
7. **Chat uses Groq LLM** — User types, guards validate, data tools fetch context, LLM generates response
8. **No database** — Trades scalability for simplicity (good for 33k projects, bad for 1M)
9. **Deployment is simple** — Copy code, install deps, run. No Docker, no Kubernetes
10. **Everything is in-memory** — Speed (< 100ms responses) but limited by RAM

---

## 🚀 TECH STACK AT A GLANCE

```
┌──────────────────────────────────────────────────────────┐
│ USER BROWSER (React 18.3.1 + Vite 5.2.0)                │
│ ├─ Pages: Overview, Projects, Alerts, Analytics         │
│ ├─ Components: Charts, Tables, Cards, Map (D3+TopoJSON) │
│ └─ API Client: portfolioAPI, projectsAPI, etc.          │
└──────────────────────────────────────────────────────────┘
                           ↓ HTTP/JSON
┌──────────────────────────────────────────────────────────┐
│ BACKEND (FastAPI 0.110.0 + Uvicorn 0.29.0)              │
│ ├─ 9 Routers: portfolio, projects, alerts, etc.         │
│ ├─ Services: scoring.py (shared logic)                  │
│ ├─ Schemas: Pydantic models for validation              │
│ └─ Startup Event: Load CSV + Joblib models              │
└──────────────────────────────────────────────────────────┘
                           ↓ Reads/Writes
┌──────────────────────────────────────────────────────────┐
│ DATA LAYER (Pandas DataFrames in RAM)                    │
│ ├─ panel.csv (33k rows): Project data 20+ months        │
│ ├─ risk_scores.csv: Latest predictions                  │
│ ├─ shap_top50.csv: SHAP per project                     │
│ ├─ Models (Joblib): 5 scikit-learn ML models            │
│ └─ Other: risk_summary, train_forward, etc.             │
└──────────────────────────────────────────────────────────┘

External Services:
├─ Groq API → Chatbot LLM responses
└─ (No database, no external data source)
```

**That's PAIMANA-AI!** 🎉

A full-stack infrastructure monitoring system:
- **Fast:** In-memory data, < 100ms responses
- **Simple:** No database, minimal deployment
- **Smart:** ML predictions + SHAP interpretability
- **User-friendly:** React UI + Groq chatbot
- **Government-ready:** For monitoring ₹1000s of crores in national projects

---

