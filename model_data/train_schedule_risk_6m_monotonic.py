#!/usr/bin/env python3
"""Retrain model1_schedule_risk_6m with monotonic constraints on the features the What-If
adjustment mapping (backend/app/services/whatif_v2.py) touches — fixes the pace-increase-
raises-risk anomaly found in model_data/WHATIF_V2_SMOKE_RESULTS.md. See
docs/superpowers/specs/2026-09-18-monotonic-constraint-retrain-design.md.

Reuses train_schedule_risk_6m.py's labeling, feature contract, and prep_xy unchanged. The
validation battery is re-implemented here (not monkeypatched) because monotonic_cst must be
sized to whichever feature subset is under test (ablation tests use 36/24-feature subsets,
not the full 38) — a zero-arg make_model() can't know that.

Usage:
    python train_schedule_risk_6m_monotonic.py --panel panel.csv --output-dir .
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, cross_validate

import train_schedule_risk_6m as base

MONOTONIC = {
    "physical_progress": -1,        # more progress -> risk cannot go up
    "progress_velocity_3m": -1,     # faster recent progress -> risk cannot go up
    "d_physical_progress": -1,      # month-on-month progress gain -> risk cannot go up
    "is_stalled": 1,                # stalled (0->1) -> risk cannot go down
    "cost_revision_to_date_pct": 1,  # more cost revision -> risk cannot go down
}


def make_model(features: list):
    monotonic_cst = [MONOTONIC.get(f, 0) for f in features]
    return HistGradientBoostingClassifier(
        random_state=42, categorical_features="from_dtype", monotonic_cst=monotonic_cst,
    )


def test_train_vs_cv_gap(train_df: pd.DataFrame) -> dict:
    X, y, groups = base.prep_xy(train_df, base.FEATURES_ALL)
    cv = GroupKFold(n_splits=5)
    results = cross_validate(
        make_model(base.FEATURES_ALL), X, y, groups=groups, cv=cv,
        scoring="roc_auc", return_train_score=True, n_jobs=-1,
    )
    train_scores, val_scores = results["train_score"], results["test_score"]
    return {
        "per_fold": [
            {"fold": i, "train_roc_auc": float(tr), "val_roc_auc": float(va), "gap": float(tr - va)}
            for i, (tr, va) in enumerate(zip(train_scores, val_scores), start=1)
        ],
        "mean_train_roc_auc": float(train_scores.mean()),
        "mean_val_roc_auc": float(val_scores.mean()),
        "mean_gap": float((train_scores - val_scores).mean()),
        "std_val_roc_auc": float(val_scores.std()),
    }


def test_leakage_ablation(train_df: pd.DataFrame) -> dict:
    cv = GroupKFold(n_splits=5)
    out = {}
    for name, feats in [
        ("all_features", base.FEATURES_ALL),
        ("no_deadline_proximity", base.FEATURES_NO_DEADLINE_PROXIMITY),
        ("sanction_time_only", base.FEATURES_SANCTION_TIME),
    ]:
        X, y, groups = base.prep_xy(train_df, feats)
        results = cross_validate(make_model(feats), X, y, groups=groups, cv=cv, scoring="roc_auc", n_jobs=-1)
        out[name] = {"n_features": len(feats), "cv_roc_auc_mean": float(results["test_score"].mean())}
    out["drop_no_deadline_proximity"] = out["all_features"]["cv_roc_auc_mean"] - out["no_deadline_proximity"]["cv_roc_auc_mean"]
    out["drop_sanction_only"] = out["all_features"]["cv_roc_auc_mean"] - out["sanction_time_only"]["cv_roc_auc_mean"]
    return out


def test_temporal_holdout(train_df: pd.DataFrame, test_df: pd.DataFrame):
    top_categories = base._top_categories(train_df)
    Xtr, ytr, _ = base.prep_xy(train_df, base.FEATURES_ALL, top_categories)
    Xte, yte, _ = base.prep_xy(test_df, base.FEATURES_ALL, top_categories)
    model = make_model(base.FEATURES_ALL)
    model.fit(Xtr, ytr)
    proba = model.predict_proba(Xte)[:, 1]
    return {
        "train_rows": len(Xtr), "test_rows": len(Xte),
        "test_roc_auc": float(roc_auc_score(yte, proba)),
        "test_base_rate": float(yte.mean()),
        "train_base_rate": float(ytr.mean()),
    }, model, Xte, yte, proba


def test_label_permutation(train_df: pd.DataFrame) -> dict:
    X, y, groups = base.prep_xy(train_df, base.FEATURES_ALL)
    y_shuffled = y.sample(frac=1, random_state=42).reset_index(drop=True)
    cv = GroupKFold(n_splits=5)
    results = cross_validate(make_model(base.FEATURES_ALL), X, y_shuffled, groups=groups, cv=cv, scoring="roc_auc", n_jobs=-1)
    return {"shuffled_cv_roc_auc_mean": float(results["test_score"].mean())}


def main(panel_csv: str, output_dir: str):
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(panel_csv, low_memory=False)
    labeled = base.build_labels(df, base.HORIZON_MONTHS)
    train_df = labeled[labeled["report_month"] <= base.TRAIN_CUTOFF]
    test_df = labeled[labeled["report_month"] > base.TRAIN_CUTOFF]
    print(f"[SPLIT] train={len(train_df)} rows / {train_df['uid'].nunique()} projects, "
          f"test={len(test_df)} rows / {test_df['uid'].nunique()} projects")

    results = {"horizon_months": base.HORIZON_MONTHS, "train_cutoff": base.TRAIN_CUTOFF, "monotonic_constraints": MONOTONIC}

    print("[TEST 1/6] Train-vs-CV gap (monotonic)...")
    results["train_vs_cv_gap"] = test_train_vs_cv_gap(train_df)

    print("[TEST 2/6] Leakage ablation (monotonic)...")
    results["leakage_ablation"] = test_leakage_ablation(train_df)

    print("[TEST 3/6] Temporal holdout (monotonic)...")
    holdout_result, model, Xte, yte, proba = test_temporal_holdout(train_df, test_df)
    results["temporal_holdout"] = holdout_result

    print("[TEST 4/6] Lead-time / precision at threshold (monotonic)...")
    results["lead_time"] = base.test_lead_time(test_df, proba)

    print("[TEST 5/6] Calibration (monotonic)...")
    results["calibration"] = base.test_calibration(yte.values, proba)

    print("[TEST 6/6] Label permutation sanity check (monotonic)...")
    results["label_permutation"] = test_label_permutation(train_df)

    (out_dir / "schedule_risk_6m_monotonic_results.json").write_text(json.dumps(results, indent=2, default=str))
    joblib.dump(model, out_dir / "model1_schedule_risk_6m_monotonic.joblib")

    print(f"[DONE] Results: {out_dir / 'schedule_risk_6m_monotonic_results.json'}")
    print(f"[DONE] Model:   {out_dir / 'model1_schedule_risk_6m_monotonic.joblib'}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel", default="panel.csv")
    parser.add_argument("--output-dir", default=".")
    args = parser.parse_args()
    main(args.panel, args.output_dir)
