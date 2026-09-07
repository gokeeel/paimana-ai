"""Analyst/jury view — the only routes allowed to surface ML-internal
detail (model metrics, SHAP feature importance). Never linked from the
officer-facing nav; reads the pipeline's static output files directly,
no database involved."""
import os
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException

from .. import schemas

router = APIRouter(prefix="/api/analyst", tags=["analyst"])

MODEL_DATA_DIR = Path(__file__).resolve().parents[3] / "model_data"


def _feature_label(feature: str) -> str:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from feature_labels import human_label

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
