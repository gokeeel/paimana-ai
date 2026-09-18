#!/usr/bin/env python3
"""Real-data smoke check for the model-based What-If rework — actual numbers against real
panel.csv rows, not projected/expected output. Run from repo root:

    python model_data/whatif_v2_smoke_check.py
"""
import json
import sys
from pathlib import Path

import joblib
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from backend.app.services import whatif_v2  # noqa: E402

MODEL_PATH = REPO_ROOT / "model_data" / "model1_schedule_risk_6m.joblib"
PANEL_CSV = REPO_ROOT / "model_data" / "panel.csv"

SCENARIOS = [
    ("no_change", {}),
    ("pace_up_50", {"increase_execution_pace_pct": 50}),
    ("pace_up_100", {"increase_execution_pace_pct": 100}),
    ("cost_down_50", {"reduce_cost_escalation_pct": 50}),
    ("land_up_50_unmodeled", {"improve_land_acquisition_pct": 50}),
    ("pace_and_cost_combined", {"increase_execution_pace_pct": 50, "reduce_cost_escalation_pct": 50}),
]


def main():
    model = joblib.load(MODEL_PATH)  # our own artifact, built by train_schedule_risk_6m.py in this repo
    panel = pd.read_csv(PANEL_CSV, low_memory=False)
    latest_month = panel["report_month"].max()
    latest = panel[panel["report_month"] == latest_month]

    # 5 not-yet-overdue, currently-stalled projects — the population this tool is meant for.
    candidates = latest[(latest["is_past_orig_doc"] == 0) & (latest["is_stalled"] == 1)]
    sample = candidates.sample(n=min(5, len(candidates)), random_state=42)

    out = []
    for _, row in sample.iterrows():
        entry = {"uid": str(row["uid"]), "project_name": row.get("project_name", ""), "scenarios": {}}
        for name, adjustments in SCENARIOS:
            result = whatif_v2.run_whatif_v2(model, row, adjustments)
            entry["scenarios"][name] = {
                "baseline_probability_6m": round(result["baseline_probability_6m"], 4),
                "projected_probability_6m": round(result["projected_probability_6m"], 4),
                "delta": round(result["delta"], 4),
                "unmodeled_adjustments": result["unmodeled_adjustments"],
            }
        out.append(entry)

    (REPO_ROOT / "model_data" / "whatif_v2_smoke_results.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
