"""FastAPI app — loads CSV data at startup, exposes officer-facing APIs."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    # Load backend/.env so GROQ_API_KEY is available to all routers
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
except ImportError:
    pass  # On Render, env vars are injected directly — dotenv not needed

import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import portfolio, projects, alerts, analytics, insights, filters, analyst, chat, archetypes

# Paths
ROOT = Path(__file__).resolve().parents[2]
MODEL_DATA_DIR = ROOT / "model_data"

# Global data — loaded at startup
panel_df = None
risk_scores_df = None
risk_summary = None
shap_global = None
shap_top50 = None
train_forward = None
models = {}

app = FastAPI(
    title="PAIMANA-AI",
    description="Infrastructure monitoring & risk analytics API",
    version="2.0",
)

# CORS setup for Vite dev server and deployed frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:4173",
        "https://paimana-ai-tau.vercel.app",
        "https://paimana-ai-cyan.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def load_data():
    """Load all static data files at startup."""
    global panel_df, risk_scores_df, risk_summary, shap_global, shap_top50, train_forward, models

    print("[STARTUP] Loading CSV files...")

    # Load panel data (17 MB, 33k rows)
    panel_df = pd.read_csv(MODEL_DATA_DIR / "panel.csv")
    panel_df["uid"] = panel_df["uid"].astype(str)  # normalize to str for consistency
    print(f"  OK panel.csv: {len(panel_df)} rows")

    # Load risk scores (latest month)
    risk_scores_df = pd.read_csv(MODEL_DATA_DIR / "risk_scores.csv")
    risk_scores_df["uid"] = risk_scores_df["uid"].astype(str)  # normalize to str
    print(f"  OK risk_scores.csv: {len(risk_scores_df)} rows")

    # Load aggregates
    import json
    with open(MODEL_DATA_DIR / "risk_summary.json") as f:
        risk_summary = json.load(f)
    print(f"  OK risk_summary.json")

    # Load SHAP data
    shap_global = pd.read_csv(MODEL_DATA_DIR / "shap_global.csv")
    print(f"  OK shap_global.csv: {len(shap_global)} rows")

    # Load training data (for model performance tab)
    train_forward = pd.read_csv(MODEL_DATA_DIR / "train_forward.csv")
    train_forward["uid"] = train_forward["uid"].astype(str)
    print(f"  OK train_forward.csv: {len(train_forward)} rows")

    # Load SHAP data
    shap_top50 = pd.read_csv(MODEL_DATA_DIR / "shap_top50.csv")
    shap_top50["uid"] = shap_top50["uid"].astype(str)
    print(f"  OK shap_top50.csv: {len(shap_top50)} rows")

    # Load joblib models
    import joblib
    print("[STARTUP] Loading joblib models...")
    model_names = [
        "model1_slippage_clf",
        "model1_slippage_reg",
        "model2_cost_clf",
        "model2_cost_q50",
        "model2_cost_q90",
        "model1_schedule_risk_6m",
    ]
    for name in model_names:
        path = MODEL_DATA_DIR / f"{name}.joblib"
        if path.exists():
            try:
                models[name] = joblib.load(path)
                print(f"  OK {name}.joblib")
            except Exception as e:
                print(f"  WARN {name}.joblib failed to load: {e}")
        else:
            print(f"  MISSING {name}.joblib NOT FOUND")

    print("[STARTUP] Done. Ready to serve.")


# Register routers
app.include_router(portfolio.router)
app.include_router(projects.router)
app.include_router(alerts.router)
app.include_router(analytics.router)
app.include_router(insights.router)
app.include_router(filters.router)
app.include_router(analyst.router)
app.include_router(chat.router)
app.include_router(archetypes.router)


@app.get("/health")
def health():
    return {"status": "ok"}
