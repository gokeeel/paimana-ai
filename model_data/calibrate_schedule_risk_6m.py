#!/usr/bin/env python3
"""Probability calibration pass on model1_schedule_risk_6m_monotonic — fixes the mid-range
miscalibration found in model_data/SCHEDULE_RISK_6M_RESULTS.md. See
docs/superpowers/specs/2026-09-18-calibration-pass-design.md.

Reuses train_schedule_risk_6m.py's labeling/feature contract and
train_schedule_risk_6m_monotonic.py's monotonic model factory unchanged — wraps that model in
CalibratedClassifierCV(method="isotonic", cv=GroupKFold(5)) and compares Brier score, ROC-AUC,
and the calibration bucket table on the same temporal holdout, before vs. after.

Usage:
    python calibrate_schedule_risk_6m.py --panel panel.csv --output-dir . \
        --baseline-model model1_schedule_risk_6m_monotonic.joblib
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold

import train_schedule_risk_6m as base
import train_schedule_risk_6m_monotonic as mono


def _calibration_buckets(y_true: np.ndarray, proba: np.ndarray, n_bins: int = 10) -> list:
    df = pd.DataFrame({"y": y_true, "p": proba})
    df["bucket"] = pd.qcut(df["p"], q=n_bins, duplicates="drop")
    grouped = df.groupby("bucket", observed=True).agg(mean_pred=("p", "mean"), observed_rate=("y", "mean"), n=("y", "size"))
    return grouped.reset_index(drop=True).to_dict(orient="records")


def main(panel_csv: str, output_dir: str, baseline_model_path: str):
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(panel_csv, low_memory=False)
    labeled = base.build_labels(df, base.HORIZON_MONTHS)
    train_df = labeled[labeled["report_month"] <= base.TRAIN_CUTOFF]
    test_df = labeled[labeled["report_month"] > base.TRAIN_CUTOFF]

    top_categories = base._top_categories(train_df)
    Xtr, ytr, groups_tr = base.prep_xy(train_df, base.FEATURES_ALL, top_categories)
    Xte, yte, _ = base.prep_xy(test_df, base.FEATURES_ALL, top_categories)

    # "Before": the already-trained monotonic model (same holdout comparison as its own report).
    baseline_model = joblib.load(baseline_model_path)  # our own artifact, from this repo's training script
    proba_before = baseline_model.predict_proba(Xte)[:, 1]

    # "After": isotonic calibration via GroupKFold, same project-leakage discipline as every
    # other fold in this codebase.
    # Pre-split into explicit (train_idx, test_idx) folds rather than passing the GroupKFold
    # splitter + groups= to fit(): CalibratedClassifierCV's metadata routing for `groups`
    # requires extra sklearn config wiring that buys nothing here — a plain fold list is the
    # same GroupKFold-on-uid split, just computed once upfront.
    folds = list(GroupKFold(n_splits=5).split(Xtr, ytr, groups_tr))

    proba_by_method = {}
    for method in ("isotonic", "sigmoid"):
        print(f"[CALIBRATE] Fitting CalibratedClassifierCV({method}, GroupKFold(5))...")
        calibrated = CalibratedClassifierCV(mono.make_model(base.FEATURES_ALL), method=method, cv=folds)
        calibrated.fit(Xtr, ytr)
        proba_by_method[method] = calibrated.predict_proba(Xte)[:, 1]
        joblib.dump(calibrated, out_dir / f"model1_schedule_risk_6m_calibrated_{method}.joblib")

    # Sigmoid preserves discrimination while isotonic doesn't (see results doc) — sigmoid is
    # the recommended output, kept under the plain "_calibrated" name; isotonic stays as the
    # rejected-alternative artifact for transparency, not deleted.
    (out_dir / f"model1_schedule_risk_6m_calibrated_sigmoid.joblib").replace(
        out_dir / "model1_schedule_risk_6m_calibrated.joblib"
    )

    results = {
        "brier_score": {"before": float(brier_score_loss(yte, proba_before))},
        "roc_auc_holdout": {"before": float(roc_auc_score(yte, proba_before))},
        "calibration_buckets": {"before": _calibration_buckets(yte.values, proba_before)},
    }
    for method, proba in proba_by_method.items():
        results["brier_score"][method] = float(brier_score_loss(yte, proba))
        results["roc_auc_holdout"][method] = float(roc_auc_score(yte, proba))
        results["calibration_buckets"][method] = _calibration_buckets(yte.values, proba)

    (out_dir / "schedule_risk_6m_calibration_results.json").write_text(json.dumps(results, indent=2, default=str))

    print(f"[DONE] Brier: {results['brier_score']}")
    print(f"[DONE] ROC-AUC: {results['roc_auc_holdout']}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel", default="panel.csv")
    parser.add_argument("--output-dir", default=".")
    parser.add_argument("--baseline-model", default="model1_schedule_risk_6m_monotonic.joblib")
    args = parser.parse_args()
    main(args.panel, args.output_dir, args.baseline_model)
