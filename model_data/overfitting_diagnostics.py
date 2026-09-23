#!/usr/bin/env python3
"""
PAIMANA-AI Overfitting Diagnostic Suite

Run this script to generate a comprehensive overfitting analysis for your SIH jury presentation.
Outputs JSON, CSV, and PNG plots for easy inclusion in your report.

Usage:
    python overfitting_diagnostics.py --panel panel.csv --output results/
"""

import argparse
import json
import warnings
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import (
    roc_auc_score, average_precision_score, mean_absolute_error,
    confusion_matrix, precision_recall_curve
)
from sklearn.model_selection import GroupKFold, cross_validate, learning_curve, cross_val_score

warnings.filterwarnings('ignore')

# Matplotlib for plots
try:
    import matplotlib.pyplot as plt
    PLOT_AVAILABLE = True
except ImportError:
    PLOT_AVAILABLE = False
    print("⚠️  Matplotlib not found. Plots will be skipped.")


# ============================================================================
# CONFIGURATION
# ============================================================================

# Features used in the original training (from feature_summary.txt and model usage)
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

FEATURES_SANCTION_AND_PROGRESS = FEATURES_SANCTION_TIME + FEATURES_PROGRESS

# Subset: remove suspicious features (revised costs, slippage data)
FEATURES_NO_REVISIONS = [f for f in FEATURES_SANCTION_AND_PROGRESS
                         if f not in ["cost_revision_to_date_pct", "doc_slip_to_date_m"]]


# ============================================================================
# TARGET CREATION
# ============================================================================

def create_targets(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create target labels from raw data if they don't exist.
    
    y_slippage_flag: 1 if is_past_orig_doc == 1, else 0 (project is past original deadline)
    y_cost_overrun_flag: 1 if cost_revision_to_date_pct > 20, else 0 (significant cost revision)
    """
    df_copy = df.copy()
    
    # Fix uid column (convert to string)
    if 'uid' in df_copy.columns:
        df_copy['uid'] = df_copy['uid'].astype(str)
    
    if 'y_slippage_flag' not in df_copy.columns:
        if 'is_past_orig_doc' in df_copy.columns:
            df_copy['y_slippage_flag'] = df_copy['is_past_orig_doc'].astype(int)
            print("Created y_slippage_flag from is_past_orig_doc")
        else:
            raise ValueError("Cannot create y_slippage_flag: is_past_orig_doc not found")
    
    if 'y_cost_overrun_flag' not in df_copy.columns:
        if 'cost_revision_to_date_pct' in df_copy.columns:
            df_copy['y_cost_overrun_flag'] = (df_copy['cost_revision_to_date_pct'] > 20).astype(int)
            print("Created y_cost_overrun_flag from cost_revision_to_date_pct (>20%)")
        else:
            raise ValueError("Cannot create y_cost_overrun_flag: cost_revision_to_date_pct not found")
    
    return df_copy


# ============================================================================
# TEST 1: FOLD STABILITY & TRAIN/VAL GAP
# ============================================================================

def test_fold_stability(df: pd.DataFrame, target: str = 'y_slippage_flag',
                        features: list = None, n_splits: int = 5) -> Dict:
    """
    Perform GroupKFold cross-validation and report per-fold metrics.
    
    Returns: Dictionary with fold-by-fold and aggregate statistics.
    """
    if features is None:
        features = FEATURES_SANCTION_AND_PROGRESS
    
    # Filter to available features
    available_features = [f for f in features if f in df.columns]
    
    # Remove rows with NaN in features or target
    df_clean = df[[*available_features, target, 'uid']].dropna()
    
    # Ensure uid is string type
    df_clean = df_clean.copy()
    df_clean['uid'] = df_clean['uid'].astype(str)
    
    X = df_clean[available_features].copy()
    y = df_clean[target].copy()
    groups = df_clean['uid'].copy()
    
    # One-hot encode categorical features
    categorical_cols = ['ministry', 'sector', 'state', 'agency']
    for col in categorical_cols:
        if col in X.columns:
            X = pd.get_dummies(X, columns=[col], drop_first=True, dummy_na=False)
    
    # Fill any remaining NaN
    X = X.fillna(0)
    
    cv = GroupKFold(n_splits=n_splits)
    
    model = HistGradientBoostingClassifier(random_state=42, max_iter=200)
    
    try:
        results = cross_validate(
            model, X, y, groups=groups, cv=cv,
            scoring=['roc_auc', 'average_precision'],
            return_train_score=True, n_jobs=1
        )
    except Exception as e:
        return {'error': str(e), 'n_samples': len(X), 'n_features': X.shape[1]}
    
    report = {
        'test': {
            'roc_auc': {
                'per_fold': [f"{v:.4f}" for v in results['test_roc_auc']],
                'mean': f"{results['test_roc_auc'].mean():.4f}",
                'std': f"{results['test_roc_auc'].std():.4f}",
            },
            'pr_auc': {
                'per_fold': [f"{v:.4f}" for v in results['test_average_precision']],
                'mean': f"{results['test_average_precision'].mean():.4f}",
                'std': f"{results['test_average_precision'].std():.4f}",
            }
        },
        'train': {
            'roc_auc': {
                'per_fold': [f"{v:.4f}" for v in results['train_roc_auc']],
                'mean': f"{results['train_roc_auc'].mean():.4f}",
                'std': f"{results['train_roc_auc'].std():.4f}",
            },
            'pr_auc': {
                'per_fold': [f"{v:.4f}" for v in results['train_average_precision']],
                'mean': f"{results['train_average_precision'].mean():.4f}",
                'std': f"{results['train_average_precision'].std():.4f}",
            }
        },
        'gap': {
            'roc_auc': f"{(results['train_roc_auc'] - results['test_roc_auc']).mean():.4f}",
            'pr_auc': f"{(results['train_average_precision'] - results['test_average_precision']).mean():.4f}",
        },
        'n_samples': len(df_clean),
        'n_folds': n_splits,
    }
    
    return report


# ============================================================================
# TEST 2: FEATURE ABLATION (Leakage Check)
# ============================================================================

def test_feature_ablation(df: pd.DataFrame, target: str = 'y_slippage_flag') -> Dict:
    """
    Train three models:
    1. All features
    2. Without revised costs/dates (potential leakage)
    3. Sanction-time only (early-warning mode)
    
    Compare CV performance to detect leakage.
    """
    df_clean = df.dropna(subset=[target, 'uid'])
    
    results_abl = {}
    
    feature_sets = {
        'All features': FEATURES_SANCTION_AND_PROGRESS,
        'No revisions (safer)': FEATURES_NO_REVISIONS,
        'Sanction-time only (early-warning)': FEATURES_SANCTION_TIME,
    }
    
    for name, features in feature_sets.items():
        available_features = [f for f in features if f in df_clean.columns]
        
        X = df_clean[available_features].copy()
        y = df_clean[target].copy()
        groups = df_clean['uid'].copy()
        
        # Encode categoricals
        X = pd.get_dummies(X, columns=['ministry', 'sector', 'state', 'agency'], drop_first=True)
        
        cv = GroupKFold(n_splits=5)
        model = HistGradientBoostingClassifier(random_state=42, max_iter=200)
        
        cv_results = cross_validate(
            model, X, y, groups=groups, cv=cv,
            scoring=['roc_auc', 'average_precision'],
            return_train_score=False, n_jobs=1
        )
        
        results_abl[name] = {
            'roc_auc': f"{cv_results['test_roc_auc'].mean():.4f}",
            'roc_auc_std': f"{cv_results['test_roc_auc'].std():.4f}",
            'pr_auc': f"{cv_results['test_average_precision'].mean():.4f}",
            'n_features': len(available_features),
        }
    
    return results_abl


# ============================================================================
# TEST 3: OUT-OF-TIME TEST (Future Generalization)
# ============================================================================

def test_out_of_time(df: pd.DataFrame, target: str = 'y_slippage_flag',
                    train_cutoff: str = '2024-12', test_min: str = '2025-01') -> Dict:
    """
    Train on historical data (≤ train_cutoff), test on future months (≥ test_min).
    Compare performance across time periods.
    """
    
    available_features = [f for f in FEATURES_SANCTION_AND_PROGRESS if f in df.columns]
    
    train_df = df[df['report_month'] <= train_cutoff].dropna(subset=[target])
    test_df = df[df['report_month'] >= test_min].dropna(subset=[target])
    
    if len(test_df) == 0:
        return {'error': 'No test data available in specified range'}
    
    X_train = train_df[available_features].copy()
    y_train = train_df[target].copy()
    
    X_test = test_df[available_features].copy()
    y_test = test_df[target].copy()
    
    # Encode
    X_train = pd.get_dummies(X_train, columns=['ministry', 'sector', 'state', 'agency'], drop_first=True)
    X_test = pd.get_dummies(X_test, columns=['ministry', 'sector', 'state', 'agency'], drop_first=True)
    
    # Align columns
    for col in X_train.columns:
        if col not in X_test.columns:
            X_test[col] = 0
    for col in X_test.columns:
        if col not in X_train.columns:
            X_train[col] = 0
    X_test = X_test[X_train.columns]
    
    # Train
    model = HistGradientBoostingClassifier(random_state=42, max_iter=200)
    model.fit(X_train, y_train)
    
    # Predict
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    
    test_roc = roc_auc_score(y_test, y_pred_proba)
    test_pr = average_precision_score(y_test, y_pred_proba)
    
    return {
        'train_period': f"≤ {train_cutoff}",
        'test_period': f"≥ {test_min}",
        'train_samples': len(X_train),
        'test_samples': len(X_test),
        'test_roc_auc': f"{test_roc:.4f}",
        'test_pr_auc': f"{test_pr:.4f}",
        'base_rate_train': f"{y_train.mean():.3f}",
        'base_rate_test': f"{y_test.mean():.3f}",
    }


# ============================================================================
# TEST 4: LABEL PERMUTATION (Sanity Check)
# ============================================================================

def test_label_permutation(df: pd.DataFrame, target: str = 'y_slippage_flag',
                          n_trials: int = 5) -> Dict:
    """
    Shuffle target labels and train. Model should get ~0.50 ROC-AUC (random).
    """
    
    available_features = [f for f in FEATURES_SANCTION_AND_PROGRESS if f in df.columns]
    
    df_clean = df[available_features + [target, 'uid']].dropna()
    
    X = df_clean[available_features].copy()
    y = df_clean[target].copy()
    groups = df_clean['uid'].copy()
    
    # One-hot encode categorical features
    categorical_cols = ['ministry', 'sector', 'state', 'agency']
    for col in categorical_cols:
        if col in X.columns:
            X = pd.get_dummies(X, columns=[col], drop_first=True, dummy_na=False)
    
    X = X.fillna(0)
    
    cv = GroupKFold(n_splits=5)
    model = HistGradientBoostingClassifier(random_state=42, max_iter=200)
    
    # Real labels
    try:
        results_real = cross_validate(
            model, X, y, groups=groups, cv=cv,
            scoring='roc_auc', return_train_score=False, n_jobs=1
        )
        real_roc_mean = results_real.get('test_roc_auc', [np.nan]).mean()
        real_roc_std = results_real.get('test_roc_auc', [np.nan]).std()
    except Exception as e:
        return {'error': f'Failed on real labels: {str(e)}'} 
    
    # Permuted labels
    permuted_scores = []
    for _ in range(n_trials):
        y_perm = y.copy()
        np.random.shuffle(y_perm.values)
        
        try:
            results_perm = cross_validate(
                model, X, y_perm, groups=groups, cv=cv,
                scoring='roc_auc', return_train_score=False, n_jobs=1
            )
            if 'test_roc_auc' in results_perm:
                permuted_scores.extend(results_perm['test_roc_auc'])
        except Exception as e:
            pass  # Skip permutations that fail
    
    if len(permuted_scores) == 0:
        return {'error': 'Label permutation test failed - no valid results'}
    
    perm_mean = np.mean(permuted_scores)
    perm_std = np.std(permuted_scores)
    
    return {
        'real_labels_mean_roc': f"{real_roc_mean:.4f}",
        'real_labels_std': f"{real_roc_std:.4f}",
        'shuffled_labels_mean_roc': f"{perm_mean:.4f}",
        'shuffled_labels_std': f"{perm_std:.4f}",
        'interpretation': 'PASS' if perm_mean < 0.55 else 'FAIL: Possible pipeline issue',
    }


# ============================================================================
# TEST 5: LEARNING CURVES
# ============================================================================

def test_learning_curves(df: pd.DataFrame, target: str = 'y_slippage_flag',
                        output_dir: Path = None) -> Dict:
    """
    Generate learning curves: training set size vs. performance.
    Plots saved to output_dir if provided.
    """
    
    if not PLOT_AVAILABLE or output_dir is None:
        return {'status': 'skipped - no matplotlib or output_dir'}
    
    available_features = [f for f in FEATURES_SANCTION_AND_PROGRESS if f in df.columns]
    
    df_clean = df[available_features + [target, 'uid']].dropna()
    
    X = df_clean[available_features].copy()
    y = df_clean[target].copy()
    groups = df_clean['uid'].copy()
    
    X = pd.get_dummies(X, columns=['ministry', 'sector', 'state', 'agency'], drop_first=True)
    
    cv = GroupKFold(n_splits=5)
    model = HistGradientBoostingClassifier(random_state=42, max_iter=200)
    
    train_sizes, train_scores, val_scores = learning_curve(
        model, X, y, groups=groups, cv=cv,
        train_sizes=np.linspace(0.1, 1.0, 8),
        scoring='roc_auc', n_jobs=1
    )
    
    # Plot
    plt.figure(figsize=(10, 6))
    plt.plot(train_sizes, train_scores.mean(axis=1), 'o-', label='Train', linewidth=2, markersize=8)
    plt.plot(train_sizes, val_scores.mean(axis=1), 's-', label='Validation', linewidth=2, markersize=8)
    
    plt.fill_between(train_sizes,
        train_scores.mean(axis=1) - train_scores.std(axis=1),
        train_scores.mean(axis=1) + train_scores.std(axis=1),
        alpha=0.15)
    plt.fill_between(train_sizes,
        val_scores.mean(axis=1) - val_scores.std(axis=1),
        val_scores.mean(axis=1) + val_scores.std(axis=1),
        alpha=0.15)
    
    plt.xlabel('Training Set Size', fontsize=12)
    plt.ylabel('ROC-AUC', fontsize=12)
    plt.title(f'Learning Curve: {target}', fontsize=14)
    plt.legend(fontsize=11)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    
    output_path = output_dir / f'learning_curve_{target}.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    return {
        'status': 'complete',
        'plot_saved': str(output_path),
        'final_train_roc': f"{train_scores.mean(axis=1)[-1]:.4f}",
        'final_val_roc': f"{val_scores.mean(axis=1)[-1]:.4f}",
        'final_gap': f"{(train_scores.mean(axis=1) - val_scores.mean(axis=1))[-1]:.4f}",
    }


# ============================================================================
# TEST 6: SECTOR/MINISTRY CONSISTENCY
# ============================================================================

def test_sector_consistency(df: pd.DataFrame, target: str = 'y_slippage_flag',
                           train_cutoff: str = '2024-12') -> Dict:
    """
    Train on historical data, evaluate per-sector on test set.
    High variance across sectors indicates overfitting or weak signal in some groups.
    """
    
    available_features = [f for f in FEATURES_SANCTION_AND_PROGRESS if f in df.columns]
    
    train_df = df[df['report_month'] <= train_cutoff].dropna(subset=[target])
    test_df = df[df['report_month'] > train_cutoff].dropna(subset=[target])
    
    X_train = train_df[available_features].copy()
    y_train = train_df[target].copy()
    
    X_test = test_df[available_features].copy()
    y_test = test_df[target].copy()
    sectors_test = test_df['sector'].copy()
    
    # Encode
    X_train = pd.get_dummies(X_train, columns=['ministry', 'sector', 'state', 'agency'], drop_first=True)
    X_test = pd.get_dummies(X_test, columns=['ministry', 'sector', 'state', 'agency'], drop_first=True)
    
    for col in X_train.columns:
        if col not in X_test.columns:
            X_test[col] = 0
    for col in X_test.columns:
        if col not in X_train.columns:
            X_train[col] = 0
    X_test = X_test[X_train.columns]
    
    model = HistGradientBoostingClassifier(random_state=42, max_iter=200)
    model.fit(X_train, y_train)
    
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    
    sector_results = []
    for sector in sorted(sectors_test.unique()):
        mask = sectors_test == sector
        if mask.sum() >= 20:
            y_true_sector = y_test[mask]
            y_pred_sector = y_pred_proba[mask]
            
            try:
                roc_auc = roc_auc_score(y_true_sector, y_pred_sector)
                sector_results.append({
                    'sector': sector,
                    'roc_auc': f"{roc_auc:.4f}",
                    'n_samples': int(mask.sum()),
                    'base_rate': f"{y_true_sector.mean():.3f}",
                })
            except ValueError:
                pass
    
    df_sector = pd.DataFrame(sector_results)
    
    if len(df_sector) > 0:
        auc_values = df_sector['roc_auc'].astype(float).values
        return {
            'sectors': sector_results,
            'mean_roc_auc': f"{auc_values.mean():.4f}",
            'std_roc_auc': f"{auc_values.std():.4f}",
            'min_roc_auc': f"{auc_values.min():.4f}",
            'max_roc_auc': f"{auc_values.max():.4f}",
            'interpretation': 'PASS' if auc_values.std() < 0.10 else f'WARNING: High variance (std={auc_values.std():.3f})',
        }
    else:
        return {'error': 'Insufficient sector samples (minimum 20 per sector)'}


# ============================================================================
# MAIN DRIVER
# ============================================================================

def main():
    parser = argparse.ArgumentParser(description='PAIMANA-AI Overfitting Diagnostics')
    parser.add_argument('--panel', type=str, default='model_data/panel.csv',
                       help='Path to panel.csv')
    parser.add_argument('--output', type=str, default='model_data/overfitting_results/',
                       help='Output directory for results')
    parser.add_argument('--target', type=str, choices=['y_slippage_flag', 'y_cost_overrun_flag'],
                       default='y_slippage_flag',
                       help='Target variable to diagnose')
    
    args = parser.parse_args()
    
    # Setup
    panel_path = Path(args.panel)
    output_dir = Path(args.output)
    output_dir.mkdir(exist_ok=True, parents=True)
    
    if not panel_path.exists():
        print(f"ERROR: File not found: {panel_path}")
        return
    
    print(f"[*] Loading {panel_path}...")
    df = pd.read_csv(panel_path)
    print(f"    {len(df)} rows, {len(df.columns)} columns")
    
    # Create targets if they don't exist
    df = create_targets(df)
    
    # Run all tests
    results = {}
    
    print("\n[TEST 1] Fold Stability & Train/Val Gap...")
    results['fold_stability'] = test_fold_stability(df, target=args.target)
    print(f"    CV ROC-AUC: {results['fold_stability']['test']['roc_auc']['mean']} "
          f"(+/- {results['fold_stability']['test']['roc_auc']['std']})")
    print(f"    Train-Val Gap: {results['fold_stability']['gap']['roc_auc']}")
    
    print("\n[TEST 2] Feature Ablation (Leakage Check)...")
    results['feature_ablation'] = test_feature_ablation(df, target=args.target)
    for name, scores in results['feature_ablation'].items():
        print(f"    {name:40} ROC-AUC={scores['roc_auc']}")
    
    print("\n[TEST 3] Out-of-Time Test...")
    results['out_of_time'] = test_out_of_time(df, target=args.target)
    if 'error' not in results['out_of_time']:
        print(f"    Test ROC-AUC: {results['out_of_time']['test_roc_auc']}")
        print(f"    Samples: train={results['out_of_time']['train_samples']}, "
              f"test={results['out_of_time']['test_samples']}")
    
    print("\n[TEST 4] Label Permutation Sanity Check...")
    results['label_permutation'] = test_label_permutation(df, target=args.target)
    if 'error' not in results['label_permutation']:
        print(f"    Real labels: {results['label_permutation']['real_labels_mean_roc']}")
        print(f"    Shuffled:    {results['label_permutation']['shuffled_labels_mean_roc']}")
        print(f"    Status:      {results['label_permutation']['interpretation']}")
    else:
        print(f"    ERROR: {results['label_permutation']['error']}")
    
    print("\n[TEST 5] Learning Curves...")
    results['learning_curves'] = test_learning_curves(df, target=args.target, output_dir=output_dir)
    if 'plot_saved' in results['learning_curves']:
        print(f"    Saved: {results['learning_curves']['plot_saved']}")
    
    print("\n[TEST 6] Sector/Ministry Consistency...")
    results['sector_consistency'] = test_sector_consistency(df, target=args.target)
    if 'error' not in results['sector_consistency']:
        print(f"    Mean ROC-AUC: {results['sector_consistency']['mean_roc_auc']}")
        print(f"    Std Dev:      {results['sector_consistency']['std_roc_auc']}")
        print(f"    Status:       {results['sector_consistency']['interpretation']}")
    
    # Save results
    json_path = output_dir / f'diagnostics_{args.target}.json'
    with open(json_path, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\n[OK] Results saved to {json_path}")
    
    # Summary
    print("\n" + "="*70)
    print("OVERFITTING DIAGNOSIS SUMMARY")
    print("="*70)
    
    train_gap = float(results['fold_stability'].get('gap', {}).get('roc_auc', 'nan'))
    fold_std = float(results['fold_stability'].get('test', {}).get('roc_auc', {}).get('std', 'nan'))
    perm_status = results['label_permutation'].get('interpretation', 'ERROR')
    sector_status = results['sector_consistency'].get('interpretation', 'N/A')
    
    if train_gap < 0.08 and fold_std < 0.025 and 'PASS' in perm_status and 'PASS' in sector_status:
        print("\n[PASS] Model shows minimal overfitting and stable generalization.")
        print("       Ready for jury presentation.")
    else:
        print("\n[WARNING] Issues detected:")
        if train_gap >= 0.08:
            print(f"   - Large train-val gap: {train_gap:.4f} (check for overfitting)")
        if fold_std >= 0.025:
            print(f"   - High fold variance: {fold_std:.4f} (model is unstable)")
        if 'FAIL' in perm_status:
            print(f"   - Label permutation check failed: {perm_status}")
        if 'WARNING' in sector_status:
            print(f"   - Sector variance: {sector_status}")


if __name__ == '__main__':
    main()
