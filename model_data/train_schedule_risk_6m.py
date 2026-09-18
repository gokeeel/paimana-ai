#!/usr/bin/env python3
"""Prospective 6-month schedule-risk target: label construction + training + validation.

Replaces the retrospective y_slippage_flag = is_past_orig_doc target (see
docs/superpowers/specs/2026-09-18-ml-correctness-phase0-design.md for why that target is
definitional leakage, confirmed by model_data/DIAGNOSTICS_ACTUAL_RESULTS.md).

New target: at month t (project not yet past its original completion date), will the project
become past due within the next 6 reporting months? Computed from real future snapshot rows,
not date arithmetic on a possibly-revised orig_doc.

Usage:
    python train_schedule_risk_6m.py --panel panel.csv --output-dir .
"""
import argparse
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, cross_validate
import joblib

warnings.filterwarnings("ignore")

HORIZON_MONTHS = 6
TRAIN_CUTOFF = "2024-12"

# Same feature definition as critical_diagnostics.py FEATURES_ALL — reused, not reinvented.
FEATURES_SANCTION_TIME = [
    "original_cost", "log_original_cost", "orig_duration_m", "approval_to_start_lag_m",
    "sanction_year", "cost_per_month_planned", "ministry", "sector", "state", "agency",
    "scope_km", "kw_bridge", "kw_tunnel", "kw_bypass", "kw_greenfield", "kw_upgrade",
    "kw_epc", "kw_ham", "kw_bot", "kw_doubling", "kw_electrification", "kw_metro",
    "kw_pipeline", "kw_terminal",
]
FEATURES_PROGRESS = [
    "months_elapsed", "elapsed_ratio", "physical_progress", "financial_progress_pct",
    "progress_gap_pct", "months_past_orig_doc", "is_past_orig_doc",
    "cost_revision_to_date_pct", "doc_slip_to_date_m", "d_physical_progress",
    "d_expenditure", "progress_velocity_3m", "is_stalled", "snapshot_index",
]
FEATURES_ALL = FEATURES_SANCTION_TIME + FEATURES_PROGRESS
FEATURES_NO_DEADLINE_PROXIMITY = [f for f in FEATURES_ALL if f not in ("months_past_orig_doc", "is_past_orig_doc")]
CATEGORICAL = ["ministry", "sector", "state", "agency"]


def build_labels(df: pd.DataFrame, horizon: int = HORIZON_MONTHS) -> pd.DataFrame:
    """One row per (uid, t) with is_past_orig_doc==0 at t, labeled from real future rows.

    label=1: crosses is_past_orig_doc within (t, t+horizon]
    label=0: full horizon coverage exists and it never crosses
    dropped: monitoring ends before horizon is covered (censored, unknown)
    """
    df = df.copy()
    df["_period"] = pd.PeriodIndex(df["report_month"], freq="M")
    return _build_labels_clean(df, horizon)


def _build_labels_clean(df: pd.DataFrame, horizon: int) -> pd.DataFrame:
    records = []
    for uid, g in df.groupby("uid", sort=False):
        g = g.sort_values("_period").reset_index()
        periods = g["_period"].tolist()
        past_due = g["is_past_orig_doc"].tolist()
        orig_index = g["index"].tolist()
        for i, t in enumerate(periods):
            if past_due[i] == 1:
                continue
            window_end = t + horizon
            future_idx = [j for j in range(i + 1, len(periods)) if periods[j] <= window_end]
            if not future_idx:
                continue
            crosses = any(past_due[j] == 1 for j in future_idx)
            reaches_horizon = periods[future_idx[-1]] >= window_end
            if crosses:
                records.append((orig_index[i], 1))
            elif reaches_horizon:
                records.append((orig_index[i], 0))
            # else: censored, drop
    idx, labels = zip(*records) if records else ([], [])
    out = df.loc[list(idx)].copy()
    out["y_schedule_risk_6m"] = labels
    return out.drop(columns=["_period"])


MAX_CATEGORIES = 200  # HistGradientBoosting's native categorical cap is 255; leave headroom


def _top_categories(df: pd.DataFrame) -> dict:
    """Fit the allowed category set from one reference frame (train), so train/test/CV
    folds all map rare/unseen values to the same '__OTHER__' bucket consistently."""
    return {
        col: set(df[col].astype(str).value_counts().nlargest(MAX_CATEGORIES).index)
        for col in CATEGORICAL if col in df.columns
    }


def prep_xy(df: pd.DataFrame, features: list, top_categories: dict = None):
    X = df[features].copy()
    if top_categories is None:
        top_categories = _top_categories(df)
    for col in CATEGORICAL:
        if col in X.columns:
            s = X[col].astype(str)
            X[col] = s.where(s.isin(top_categories.get(col, set())), other="__OTHER__").astype("category")
    y = df["y_schedule_risk_6m"].astype(int)
    groups = df["uid"]
    return X, y, groups


def make_model():
    return HistGradientBoostingClassifier(random_state=42, categorical_features="from_dtype")


def test_train_vs_cv_gap(train_df: pd.DataFrame) -> dict:
    X, y, groups = prep_xy(train_df, FEATURES_ALL)
    cv = GroupKFold(n_splits=5)
    results = cross_validate(
        make_model(), X, y, groups=groups, cv=cv,
        scoring="roc_auc", return_train_score=True, n_jobs=-1,
    )
    train_scores = results["train_score"]
    val_scores = results["test_score"]
    gaps = train_scores - val_scores
    return {
        "per_fold": [
            {"fold": i, "train_roc_auc": float(tr), "val_roc_auc": float(va), "gap": float(tr - va)}
            for i, (tr, va) in enumerate(zip(train_scores, val_scores), start=1)
        ],
        "mean_train_roc_auc": float(train_scores.mean()),
        "mean_val_roc_auc": float(val_scores.mean()),
        "mean_gap": float(gaps.mean()),
        "std_val_roc_auc": float(val_scores.std()),
    }


def test_leakage_ablation(train_df: pd.DataFrame) -> dict:
    cv = GroupKFold(n_splits=5)
    out = {}
    for name, feats in [
        ("all_features", FEATURES_ALL),
        ("no_deadline_proximity", FEATURES_NO_DEADLINE_PROXIMITY),
        ("sanction_time_only", FEATURES_SANCTION_TIME),
    ]:
        X, y, groups = prep_xy(train_df, feats)
        results = cross_validate(make_model(), X, y, groups=groups, cv=cv, scoring="roc_auc", n_jobs=-1)
        out[name] = {"n_features": len(feats), "cv_roc_auc_mean": float(results["test_score"].mean())}
    out["drop_no_deadline_proximity"] = out["all_features"]["cv_roc_auc_mean"] - out["no_deadline_proximity"]["cv_roc_auc_mean"]
    out["drop_sanction_only"] = out["all_features"]["cv_roc_auc_mean"] - out["sanction_time_only"]["cv_roc_auc_mean"]
    return out


def test_temporal_holdout(train_df: pd.DataFrame, test_df: pd.DataFrame) -> dict:
    top_categories = _top_categories(train_df)
    Xtr, ytr, _ = prep_xy(train_df, FEATURES_ALL, top_categories)
    Xte, yte, _ = prep_xy(test_df, FEATURES_ALL, top_categories)
    model = make_model()
    model.fit(Xtr, ytr)
    proba = model.predict_proba(Xte)[:, 1]
    return {
        "train_rows": len(Xtr), "test_rows": len(Xte),
        "test_roc_auc": float(roc_auc_score(yte, proba)),
        "test_base_rate": float(yte.mean()),
        "train_base_rate": float(ytr.mean()),
    }, model, Xte, yte, proba


def test_lead_time(test_df: pd.DataFrame, proba: np.ndarray, threshold: float = 0.5) -> dict:
    """For predicted positives that are true positives, we only know 'crosses within 6mo,'
    not the exact crossing month here — report the coarse horizon-bucket lead time instead."""
    alerted = proba >= threshold
    true_pos = alerted & (test_df["y_schedule_risk_6m"].values == 1)
    return {
        "threshold": threshold,
        "n_test": int(len(test_df)),
        "n_alerted": int(alerted.sum()),
        "n_true_positive_alerts": int(true_pos.sum()),
        "precision_at_threshold": float(true_pos.sum() / alerted.sum()) if alerted.sum() else None,
        "note": "lead time bounded by horizon design (<=6 months); exact crossing month not tracked by this label",
    }


def test_calibration(y_true: np.ndarray, proba: np.ndarray, n_bins: int = 10) -> dict:
    df = pd.DataFrame({"y": y_true, "p": proba})
    df["bucket"] = pd.qcut(df["p"], q=n_bins, duplicates="drop")
    grouped = df.groupby("bucket", observed=True).agg(mean_pred=("p", "mean"), observed_rate=("y", "mean"), n=("y", "size"))
    return {"buckets": grouped.reset_index(drop=True).to_dict(orient="records")}


def test_label_permutation(train_df: pd.DataFrame) -> dict:
    X, y, groups = prep_xy(train_df, FEATURES_ALL)
    rng = np.random.RandomState(42)
    y_shuffled = y.sample(frac=1, random_state=42).reset_index(drop=True)
    cv = GroupKFold(n_splits=5)
    results = cross_validate(make_model(), X, y_shuffled, groups=groups, cv=cv, scoring="roc_auc", n_jobs=-1)
    return {"shuffled_cv_roc_auc_mean": float(results["test_score"].mean())}


def main(panel_csv: str, output_dir: str):
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(panel_csv, low_memory=False)
    labeled = build_labels(df, HORIZON_MONTHS)
    print(f"[LABEL] {len(labeled)} labeled rows from {len(df)} raw rows "
          f"({labeled['uid'].nunique()} unique projects)")
    print(f"[LABEL] base rate y_schedule_risk_6m=1: {labeled['y_schedule_risk_6m'].mean():.4f}")

    train_df = labeled[labeled["report_month"] <= TRAIN_CUTOFF]
    test_df = labeled[labeled["report_month"] > TRAIN_CUTOFF]
    print(f"[SPLIT] train={len(train_df)} rows / {train_df['uid'].nunique()} projects, "
          f"test={len(test_df)} rows / {test_df['uid'].nunique()} projects")

    results = {"horizon_months": HORIZON_MONTHS, "train_cutoff": TRAIN_CUTOFF}

    print("[TEST 1/6] Train-vs-CV gap...")
    results["train_vs_cv_gap"] = test_train_vs_cv_gap(train_df)

    print("[TEST 2/6] Leakage ablation...")
    results["leakage_ablation"] = test_leakage_ablation(train_df)

    print("[TEST 3/6] Temporal holdout...")
    holdout_result, model, Xte, yte, proba = test_temporal_holdout(train_df, test_df)
    results["temporal_holdout"] = holdout_result

    print("[TEST 4/6] Lead-time / precision at threshold...")
    results["lead_time"] = test_lead_time(test_df, proba)

    print("[TEST 5/6] Calibration...")
    results["calibration"] = test_calibration(yte.values, proba)

    print("[TEST 6/6] Label permutation sanity check...")
    results["label_permutation"] = test_label_permutation(train_df)

    (out_dir / "schedule_risk_6m_results.json").write_text(json.dumps(results, indent=2, default=str))
    joblib.dump(model, out_dir / "model1_schedule_risk_6m.joblib")
    labeled.drop(columns=[c for c in labeled.columns if c.startswith("_")]).to_csv(
        out_dir / "schedule_risk_6m_labeled_dataset.csv", index=False
    )

    print(f"[DONE] Results: {out_dir / 'schedule_risk_6m_results.json'}")
    print(f"[DONE] Model:   {out_dir / 'model1_schedule_risk_6m.joblib'}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel", default="panel.csv")
    parser.add_argument("--output-dir", default=".")
    args = parser.parse_args()
    main(args.panel, args.output_dir)
