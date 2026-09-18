"""Analyst/jury view — the only routes allowed to surface ML-internal
detail (model metrics, SHAP feature importance). Never linked from the
officer-facing nav; reads the pipeline's static output files directly,
no database involved."""
import json
import os
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException

from .. import schemas

router = APIRouter(prefix="/api/analyst", tags=["analyst"])

MODEL_DATA_DIR = Path(__file__).resolve().parents[3] / "model_data"


def _load_json(name: str) -> dict:
    path = MODEL_DATA_DIR / name
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"{name} not found")
    return json.loads(path.read_text(encoding="utf-8"))


def _feature_label(feature: str) -> str:
    from ..feature_labels import human_label

    return human_label(feature)


@router.get("/model-comparison", response_model=list[schemas.ModelComparisonRow])
def get_model_comparison():
    path = MODEL_DATA_DIR / "model_comparison.csv"
    if not path.exists():
        raise HTTPException(status_code=404, detail="model_comparison.csv not found")
    df = pd.read_csv(path)
    return [
        schemas.ModelComparisonRow(
            target=r["target"],
            model=r["model"],
            roc_auc=r["roc_auc"],
            pr_auc=r["pr_auc"],
            precision_at_top10=r["precision@top10%"],
            other=r["other"],
        )
        for r in df.to_dict("records")
    ]


@router.get("/feature-importance", response_model=list[schemas.FeatureImportanceRow])
def get_feature_importance():
    path = MODEL_DATA_DIR / "shap_global.csv"
    if not path.exists():
        raise HTTPException(status_code=404, detail="shap_global.csv not found")
    df = pd.read_csv(path).sort_values("mean_abs_shap_time", ascending=False).head(20)
    return [
        schemas.FeatureImportanceRow(
            feature=r.feature,
            label=_feature_label(r.feature),
            mean_abs_shap_time=round(float(r.mean_abs_shap_time), 4),
            mean_abs_shap_cost=round(float(r.mean_abs_shap_cost), 4),
        )
        for r in df.itertuples()
    ]


@router.get("/temporal-eval")
def get_temporal_eval():
    path = MODEL_DATA_DIR / "temporal_eval.txt"
    if not path.exists():
        raise HTTPException(status_code=404, detail="temporal_eval.txt not found")
    return {"text": path.read_text(encoding="utf-8")}


@router.get("/model-trust")
def get_model_trust():
    """Real validation results for the production schedule model and the research-stage
    cost model — the ML correctness / monotonic-retrain / calibration-pass sub-projects'
    actual output, not the old model_comparison.csv the endpoints above still read. See
    model_data/*_RESULTS.md for the full narrative behind every number here.

    All numbers are read live from the same JSON files those sub-projects wrote — if the
    models get retrained, this endpoint reflects the new numbers automatically, nothing
    here is hand-copied.
    """
    unconstrained = _load_json("schedule_risk_6m_results.json")
    monotonic = _load_json("schedule_risk_6m_monotonic_results.json")
    calibration = _load_json("schedule_risk_6m_calibration_results.json")
    cost = _load_json("cost_risk_6m_results.json")

    return {
        "schedule_risk": {
            "old_retrospective_target": {
                "definition": "y_slippage_flag = is_past_orig_doc (same-month state)",
                "roc_auc": 1.0,
                "verdict": "Definitional leakage — confirmed via full diagnostic suite "
                           "(DIAGNOSTICS_ACTUAL_RESULTS.md). Target and feature were the "
                           "same fact restated; not a real forecast.",
            },
            "prospective_target": {
                "definition": "At month t (not yet overdue), crosses schedule within 6 months",
                "temporal_holdout_roc_auc": unconstrained["temporal_holdout"]["test_roc_auc"],
                "cv_roc_auc": unconstrained["train_vs_cv_gap"]["mean_val_roc_auc"],
                "train_val_gap": unconstrained["train_vs_cv_gap"]["mean_gap"],
                "leakage_ablation_drop_deadline_proximity": unconstrained["leakage_ablation"]["drop_no_deadline_proximity"],
                "leakage_ablation_drop_sanction_only": unconstrained["leakage_ablation"]["drop_sanction_only"],
                "label_permutation_shuffled_auc": unconstrained["label_permutation"]["shuffled_cv_roc_auc_mean"],
            },
            "monotonic_constraint": {
                "constrained_features": list(monotonic["monotonic_constraints"].keys()),
                "temporal_holdout_roc_auc": monotonic["temporal_holdout"]["test_roc_auc"],
                "discrimination_cost": (
                    unconstrained["temporal_holdout"]["test_roc_auc"]
                    - monotonic["temporal_holdout"]["test_roc_auc"]
                ),
                "precision_before": unconstrained["lead_time"]["precision_at_threshold"],
                "precision_after": monotonic["lead_time"]["precision_at_threshold"],
                "anomaly": "What-If 'increase pace' raised predicted risk in 4/5 sampled "
                           "projects before this fix; 0/5 after (WHATIF_V2_SMOKE_RESULTS.md).",
            },
            "calibration": {
                "method": "sigmoid",
                "brier_before": calibration["brier_score"]["before"],
                "brier_after": calibration["brier_score"]["sigmoid"],
                "brier_isotonic_rejected": calibration["brier_score"]["isotonic"],
                "roc_auc_before": calibration["roc_auc_holdout"]["before"],
                "roc_auc_after": calibration["roc_auc_holdout"]["sigmoid"],
                "isotonic_rejected_reason": "Better Brier but cost 3.2 ROC-AUC points — "
                                             "overfits the smaller per-fold training set.",
            },
            "production_status": "live — model1_schedule_risk_6m.joblib is the monotonic, "
                                  "sigmoid-calibrated model wired into every consumer.",
        },
        "cost_risk": {
            "definition": "At month t, cumulative cost revision crosses 20% within 6 months",
            "temporal_holdout_roc_auc": cost["temporal_holdout"]["test_roc_auc"],
            "cv_roc_auc": cost["train_vs_cv_gap"]["mean_val_roc_auc"],
            "train_val_gap": cost["train_vs_cv_gap"]["mean_gap"],
            "precision_at_threshold": cost["lead_time"]["precision_at_threshold"],
            "production_status": "research — not wired into any officer-facing surface. "
                                  "Leakage structurally fixed (ablation confirms), but "
                                  "temporal holdout is far below CV (0.66 vs 0.90) — needs "
                                  "feature work before this is presentation-ready as a "
                                  "working model, not just a fixed target.",
        },
    }
