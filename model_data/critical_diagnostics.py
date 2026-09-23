#!/usr/bin/env python3
"""
PAIMANA-AI Critical Overfitting Tests

Priority 1 & 2: Train-vs-CV gap + Leakage ablation

This script answers the two most important questions:
1. Is the model overfitting? (Train vs CV gap)
2. Is the model cheating through leakage? (Feature ablation)

Expected runtime: ~30-45 minutes (depending on CPU cores)

Usage:
    python critical_diagnostics.py --panel panel.csv --target y_slippage_flag
"""

import argparse
import json
import warnings
from pathlib import Path
from typing import Dict, Tuple, List

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.model_selection import GroupKFold, cross_validate
import sys

warnings.filterwarnings('ignore')


# ============================================================================
# FEATURE DEFINITIONS (from PAIMANA feature_summary.txt)
# ============================================================================

FEATURES_SANCTION_TIME = [
    "original_cost", "log_original_cost", "orig_duration_m", "approval_to_start_lag_m",
    "sanction_year", "cost_per_month_planned", "ministry", "sector", "state", "agency",
    "scope_km", "kw_bridge", "kw_tunnel", "kw_bypass", "kw_greenfield", "kw_upgrade",
    "kw_epc", "kw_ham", "kw_bot", "kw_doubling", "kw_electrification", "kw_metro",
    "kw_pipeline", "kw_terminal"
]

FEATURES_PROGRESS = [
    "months_elapsed", "elapsed_ratio", "physical_progress", "financial_progress_pct",
    "progress_gap_pct", "months_past_orig_doc", "is_past_orig_doc",
    "cost_revision_to_date_pct", "doc_slip_to_date_m", "d_physical_progress",
    "d_expenditure", "progress_velocity_3m", "is_stalled", "snapshot_index"
]

FEATURES_ALL = FEATURES_SANCTION_TIME + FEATURES_PROGRESS

# Subset: remove suspicious leakage features
FEATURES_NO_REVISIONS = [f for f in FEATURES_ALL
                         if f not in ["cost_revision_to_date_pct", "doc_slip_to_date_m"]]

# Early-warning mode: only sanction-time (info available at approval)
FEATURES_EARLY_WARNING = FEATURES_SANCTION_TIME


# ============================================================================
# PRIORITY 1: TRAIN-vs-CV FOLDING TEST
# ============================================================================

def test_train_vs_cv_gap(
    df: pd.DataFrame,
    target: str = 'y_slippage_flag',
    train_cutoff: str = '2024-12',
    n_splits: int = 5,
) -> Dict:
    """
    Train on historical data (≤ train_cutoff) using GroupKFold.
    Report train vs. validation metrics per fold.

    This directly answers: "Is the model overfitting?"

    Returns:
        Dictionary with per-fold and aggregate statistics.
    """

    # Filter to training period
    df_train = df[df['report_month'] <= train_cutoff].copy()
    print(f"  Training data: {len(df_train)} rows (period: ≤ {train_cutoff})")

    # Available features
    available_features = [f for f in FEATURES_ALL if f in df_train.columns]
    print(f"  Using {len(available_features)} features")

    # Remove missing values
    df_clean = df_train[available_features + [target, 'uid']].dropna()
    print(f"  After removing NaN: {len(df_clean)} rows")

    X = df_clean[available_features].copy()
    y = df_clean[target].copy()
    groups = df_clean['uid'].copy()

    # Encode categorical features
    print("  Encoding categorical features...")
    categorical_cols = ['ministry', 'sector', 'state', 'agency']
    for col in categorical_cols:
        if col in X.columns:
            X = pd.get_dummies(X, columns=[col], drop_first=True)

    print(f"  After encoding: {X.shape[1]} feature columns")

    # GroupKFold cross-validation
    cv = GroupKFold(n_splits=n_splits)
    model = HistGradientBoostingClassifier(
        random_state=42,
        max_iter=200,
        learning_rate=0.1,
        max_depth=5,
    )

    print(f"  Running {n_splits}-fold GroupKFold cross-validation...")
    print("  (This may take a few minutes)\n")

    results = cross_validate(
        model,
        X, y,
        groups=groups,
        cv=cv,
        scoring=['roc_auc', 'average_precision'],
        return_train_score=True,
        n_jobs=-1,  # Use all CPU cores
        verbose=1,
    )

    # Parse results
    report = {
        'model': 'HistGradientBoostingClassifier',
        'target': target,
        'training_period': f"≤ {train_cutoff}",
        'n_samples': len(df_clean),
        'n_folds': n_splits,
        'n_features': X.shape[1],
        'folds': []
    }

    for fold_idx in range(n_splits):
        train_roc = results['train_roc_auc'][fold_idx]
        val_roc = results['test_roc_auc'][fold_idx]
        gap = train_roc - val_roc

        train_pr = results['train_average_precision'][fold_idx]
        val_pr = results['test_average_precision'][fold_idx]

        report['folds'].append({
            'fold': fold_idx + 1,
            'train_roc_auc': f"{train_roc:.4f}",
            'val_roc_auc': f"{val_roc:.4f}",
            'gap_roc': f"{gap:.4f}",
            'train_pr_auc': f"{train_pr:.4f}",
            'val_pr_auc': f"{val_pr:.4f}",
            'gap_pr': f"{train_pr - val_pr:.4f}",
        })

    # Aggregate
    report['aggregate'] = {
        'mean_train_roc_auc': f"{results['train_roc_auc'].mean():.4f}",
        'std_train_roc_auc': f"{results['train_roc_auc'].std():.4f}",
        'mean_val_roc_auc': f"{results['test_roc_auc'].mean():.4f}",
        'std_val_roc_auc': f"{results['test_roc_auc'].std():.4f}",
        'mean_gap_roc_auc': f"{(results['train_roc_auc'] - results['test_roc_auc']).mean():.4f}",
        'std_gap_roc_auc': f"{(results['train_roc_auc'] - results['test_roc_auc']).std():.4f}",
        'mean_train_pr_auc': f"{results['train_average_precision'].mean():.4f}",
        'mean_val_pr_auc': f"{results['test_average_precision'].mean():.4f}",
        'mean_gap_pr_auc': f"{(results['train_average_precision'] - results['test_average_precision']).mean():.4f}",
    }

    # Interpretation
    mean_gap = float(report['aggregate']['mean_gap_roc_auc'])
    std_gap = float(report['aggregate']['std_gap_roc_auc'])
    fold_std = float(report['aggregate']['std_val_roc_auc'])

    if mean_gap < 0.08 and fold_std < 0.025:
        verdict = "✅ PASS: Minimal overfitting detected. Train-val gap is modest and stable across folds."
    elif mean_gap < 0.15 and fold_std < 0.05:
        verdict = "⚠️  WARNING: Moderate overfitting signal. Gap is notable but not alarming."
    else:
        verdict = "🚩 ALARM: Significant overfitting likely. Large gap or high fold variance."

    report['verdict'] = verdict

    return report


# ============================================================================
# PRIORITY 2: LEAKAGE ABLATION TEST
# ============================================================================

def test_leakage_ablation(
    df: pd.DataFrame,
    target: str = 'y_slippage_flag',
    train_cutoff: str = '2024-12',
) -> Dict:
    """
    Train three models with progressively fewer suspicious features.

    This directly answers: "Is the model cheating through leakage?"

    Model 1: All features (baseline)
    Model 2: All except cost_revision_to_date_pct, doc_slip_to_date_m (remove revisions)
    Model 3: Only sanction-time features (early-warning mode)

    If performance drops significantly only for Model 3, that's healthy.
    If performance drops significantly for Model 2, that suggests leakage.

    Returns:
        Dictionary comparing the three model configurations.
    """

    # Filter to training period
    df_train = df[df['report_month'] <= train_cutoff].copy()
    print(f"  Training data: {len(df_train)} rows (period: ≤ {train_cutoff})")

    # Remove missing values
    df_clean = df_train[FEATURES_ALL + [target, 'uid']].dropna()
    print(f"  After removing NaN: {len(df_clean)} rows\n")

    X_base = df_clean[[f for f in FEATURES_ALL if f in df_clean.columns]].copy()
    y = df_clean[target].copy()
    groups = df_clean['uid'].copy()

    models_to_test = [
        ('Model A: All features', FEATURES_ALL),
        ('Model B: No revisions (safer)', FEATURES_NO_REVISIONS),
        ('Model C: Sanction-time only (early-warning)', FEATURES_EARLY_WARNING),
    ]

    report = {
        'target': target,
        'training_period': f"≤ {train_cutoff}",
        'n_samples': len(df_clean),
        'models': []
    }

    cv = GroupKFold(n_splits=5)

    for model_name, feature_set in models_to_test:
        print(f"  Testing {model_name}...")

        # Get available features
        available_features = [f for f in feature_set if f in X_base.columns]

        X = X_base[available_features].copy()

        # Encode categoricals
        categorical_cols = ['ministry', 'sector', 'state', 'agency']
        for col in categorical_cols:
            if col in X.columns:
                X = pd.get_dummies(X, columns=[col], drop_first=True)

        # Train and evaluate
        model = HistGradientBoostingClassifier(
            random_state=42,
            max_iter=200,
            learning_rate=0.1,
            max_depth=5,
        )

        results = cross_validate(
            model, X, y, groups=groups, cv=cv,
            scoring=['roc_auc', 'average_precision'],
            return_train_score=False,
            n_jobs=-1,
        )

        roc_auc_mean = results['test_roc_auc'].mean()
        roc_auc_std = results['test_roc_auc'].std()
        pr_auc_mean = results['test_average_precision'].mean()

        report['models'].append({
            'name': model_name,
            'n_features': len(available_features),
            'cv_roc_auc_mean': f"{roc_auc_mean:.4f}",
            'cv_roc_auc_std': f"{roc_auc_std:.4f}",
            'cv_pr_auc_mean': f"{pr_auc_mean:.4f}",
            'per_fold_roc_auc': [f"{v:.4f}" for v in results['test_roc_auc']],
        })

        print(f"    → ROC-AUC: {roc_auc_mean:.4f} ± {roc_auc_std:.4f}")

    # Calculate drops
    roc_model_a = float(report['models'][0]['cv_roc_auc_mean'])
    roc_model_b = float(report['models'][1]['cv_roc_auc_mean'])
    roc_model_c = float(report['models'][2]['cv_roc_auc_mean'])

    drop_b = roc_model_a - roc_model_b
    drop_c = roc_model_a - roc_model_c

    report['drops'] = {
        'model_a_vs_b': f"{drop_b:.4f}",
        'model_a_vs_c': f"{drop_c:.4f}",
    }

    # Interpretation
    print(f"\n  Performance drops:")
    print(f"    Model A → B (remove revisions):     {drop_b:.4f}")
    print(f"    Model A → C (sanction-time only):   {drop_c:.4f}\n")

    if drop_b < 0.05:
        leakage_verdict = "✅ PASS: Minimal leakage. Removing revised costs has negligible impact."
    elif drop_b < 0.10:
        leakage_verdict = "⚠️  WARNING: Moderate leakage signal. Revised costs contribute meaningfully."
    else:
        leakage_verdict = "🚩 ALARM: Strong leakage suspected. Revised costs are essential to performance."

    if drop_c < 0.10:
        early_warning_verdict = "✅ PASS: Early-warning capability exists without revision history."
    else:
        early_warning_verdict = "⚠️  Early-warning performance drops significantly (expected, but notable)."

    report['verdict_leakage'] = leakage_verdict
    report['verdict_early_warning'] = early_warning_verdict

    return report


# ============================================================================
# SECTOR-SPECIFIC INVESTIGATION (DPIIT concern)
# ============================================================================

def test_sector_dpiit(
    df: pd.DataFrame,
    target: str = 'y_slippage_flag',
    train_cutoff: str = '2024-12',
    test_cutoff: str = '2024-12',
) -> Dict:
    """
    Investigate DPIIT sector specifically.

    The existing temporal_eval.txt reports DPIIT as having ROC-AUC = 1.000 with
    only n=27 samples. This is suspicious and needs investigation.

    Returns:
        Dictionary with DPIIT-specific diagnostics.
    """

    df_test = df[df['report_month'] > test_cutoff].copy()

    dpiit_data = df_test[df_test['sector'] == 'DPIIT'].copy()

    if len(dpiit_data) == 0:
        return {'status': 'No DPIIT data in test period', 'n_samples': 0}

    report = {
        'sector': 'DPIIT',
        'n_test_samples': len(dpiit_data),
        'positive_rate': f"{dpiit_data[target].mean():.3f}",
        'class_distribution': {
            'negative': int((dpiit_data[target] == 0).sum()),
            'positive': int((dpiit_data[target] == 1).sum()),
        }
    }

    # Check for class imbalance
    if (dpiit_data[target] == 0).sum() == 0 or (dpiit_data[target] == 1).sum() == 0:
        report['warning'] = (
            "⚠️  DPIIT has only one class present in test set. "
            "This explains the perfect ROC-AUC but indicates a trivial classification."
        )
    elif len(dpiit_data) < 30:
        report['warning'] = (
            f"⚠️  DPIIT has only {len(dpiit_data)} test samples. "
            "Perfect ROC-AUC with this few samples should be treated with skepticism. "
            "Do not report DPIIT performance separately to the jury."
        )
    else:
        report['status'] = 'Sufficient data and balanced classes. ROC-AUC=1.0 may be genuine.'

    return report


# ============================================================================
# MAIN DRIVER
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description='PAIMANA-AI Critical Overfitting Tests (Priority 1 & 2)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python critical_diagnostics.py --panel panel.csv --target y_slippage_flag
  python critical_diagnostics.py --panel panel.csv --target y_cost_overrun_flag
        """
    )

    parser.add_argument(
        '--panel', type=str, default='panel.csv',
        help='Path to panel.csv'
    )
    parser.add_argument(
        '--target', type=str,
        choices=['y_slippage_flag', 'y_cost_overrun_flag'],
        default='y_slippage_flag',
        help='Target variable to test'
    )
    parser.add_argument(
        '--output', type=str, default='critical_results.json',
        help='Output JSON file for results'
    )

    args = parser.parse_args()

    panel_path = Path(args.panel)

    if not panel_path.exists():
        print(f"❌ File not found: {panel_path}")
        sys.exit(1)

    print("=" * 80)
    print("PAIMANA-AI CRITICAL OVERFITTING TESTS")
    print("=" * 80)
    print(f"\nTarget: {args.target}")
    print(f"Loading {panel_path}...\n")

    df = pd.read_csv(panel_path)
    print(f"✓ Loaded {len(df):,} rows, {len(df.columns)} columns\n")

    results = {}

    # ========================================================================
    # PRIORITY 1: TRAIN-vs-CV GAP
    # ========================================================================

    print("=" * 80)
    print("PRIORITY 1: TRAIN-vs-CV GAP TEST")
    print("=" * 80)
    print("\nThis test answers: 'Is the model overfitting?'\n")

    results['priority_1_train_vs_cv'] = test_train_vs_cv_gap(
        df, target=args.target, train_cutoff='2024-12', n_splits=5
    )

    print("\n" + "-" * 80)
    print("PRIORITY 1 RESULTS")
    print("-" * 80)

    for i, fold in enumerate(results['priority_1_train_vs_cv']['folds'], 1):
        print(f"\nFold {i}:")
        print(f"  Train ROC-AUC:  {fold['train_roc_auc']}")
        print(f"  Val ROC-AUC:    {fold['val_roc_auc']}")
        print(f"  Gap:            {fold['gap_roc']}")

    agg = results['priority_1_train_vs_cv']['aggregate']
    print(f"\n{'Aggregate:':>16}")
    print(f"  Train ROC-AUC:  {agg['mean_train_roc_auc']} ± {agg['std_train_roc_auc']}")
    print(f"  Val ROC-AUC:    {agg['mean_val_roc_auc']} ± {agg['std_val_roc_auc']}")
    print(f"  Mean Gap:       {agg['mean_gap_roc_auc']} ± {agg['std_gap_roc_auc']}")

    print(f"\n{results['priority_1_train_vs_cv']['verdict']}\n")

    # ========================================================================
    # PRIORITY 2: LEAKAGE ABLATION
    # ========================================================================

    print("=" * 80)
    print("PRIORITY 2: LEAKAGE ABLATION TEST")
    print("=" * 80)
    print("\nThis test answers: 'Is the model cheating through leakage?'\n")

    results['priority_2_leakage_ablation'] = test_leakage_ablation(
        df, target=args.target, train_cutoff='2024-12'
    )

    print("\n" + "-" * 80)
    print("PRIORITY 2 RESULTS")
    print("-" * 80)

    for model in results['priority_2_leakage_ablation']['models']:
        print(f"\n{model['name']}")
        print(f"  Features:   {model['n_features']}")
        print(f"  CV ROC-AUC: {model['cv_roc_auc_mean']} ± {model['cv_roc_auc_std']}")

    print(f"\n{results['priority_2_leakage_ablation']['verdict_leakage']}")
    print(f"{results['priority_2_leakage_ablation']['verdict_early_warning']}\n")

    # ========================================================================
    # DPIIT INVESTIGATION
    # ========================================================================

    print("=" * 80)
    print("BONUS: DPIIT SECTOR INVESTIGATION")
    print("=" * 80)
    print("\nThe existing evaluation reports DPIIT ROC-AUC = 1.0 (suspicious).\n")

    results['dpiit_investigation'] = test_sector_dpiit(df, target=args.target)

    dpiit = results['dpiit_investigation']
    print(f"DPIIT test samples:  {dpiit.get('n_test_samples', 'N/A')}")
    if 'positive_rate' in dpiit:
        print(f"Positive rate:       {dpiit['positive_rate']}")
        print(f"Class distribution:  {dpiit['class_distribution']}")
        if 'warning' in dpiit:
            print(f"\n{dpiit['warning']}")

    # ========================================================================
    # SAVE RESULTS
    # ========================================================================

    output_path = Path(args.output)
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)

    print("\n" + "=" * 80)
    print("RESULTS SAVED")
    print("=" * 80)
    print(f"\n✅ Full results saved to: {output_path}\n")

    # ========================================================================
    # SUMMARY FOR JURY
    # ========================================================================

    print("=" * 80)
    print("JURY PRESENTATION SUMMARY")
    print("=" * 80)

    mean_train = float(agg['mean_train_roc_auc'])
    mean_val = float(agg['mean_val_roc_auc'])
    mean_gap = float(agg['mean_gap_roc_auc'])

    leakage_drop = float(results['priority_2_leakage_ablation']['drops']['model_a_vs_b'])

    print(f"\n{args.target} ({args.target.replace('y_', '').replace('_flag', '')}):\n")

    print(f"  Training performance (5-fold mean):  {mean_train:.4f}")
    print(f"  Validation performance (5-fold):    {mean_val:.4f}")
    print(f"  Train-validation gap:               {mean_gap:.4f}")
    print(f"\n  Overfitting status: ", end="")

    if mean_gap < 0.08:
        print("✅ Minimal (healthy)")
    elif mean_gap < 0.15:
        print("⚠️  Moderate (acceptable)")
    else:
        print("🚩 Significant (concerning)")

    print(f"\n  Performance drop when removing revised costs: {leakage_drop:.4f}")
    print(f"  Leakage status: ", end="")

    if leakage_drop < 0.05:
        print("✅ Minimal (safe)")
    elif leakage_drop < 0.10:
        print("⚠️  Moderate (under control)")
    else:
        print("🚩 Strong (concerning)")

    print("\n")


if __name__ == '__main__':
    main()
