import pandas as pd
import numpy as np
from sklearn.model_selection import GroupKFold, cross_validate
from sklearn.ensemble import HistGradientBoostingClassifier

df = pd.read_csv('panel.csv')

# Create targets
df['y_slippage_flag'] = (df['time_overrun_months'] > 0).astype(int)
df['uid'] = df['uid'].astype(str)

FEATURES = ['original_cost', 'log_original_cost', 'orig_duration_m', 'approval_to_start_lag_m',
    'sanction_year', 'cost_per_month_planned', 'ministry', 'sector', 'state', 'agency',
    'scope_km', 'kw_bridge', 'kw_tunnel', 'kw_bypass', 'kw_greenfield', 'kw_upgrade',
    'kw_epc', 'kw_ham', 'kw_bot', 'kw_doubling', 'kw_electrification', 'kw_metro',
    'kw_pipeline', 'kw_terminal', 'months_elapsed', 'elapsed_ratio', 'physical_progress', 
    'financial_progress_pct', 'progress_gap_pct', 'months_past_orig_doc', 'is_past_orig_doc',
    'cost_revision_to_date_pct', 'doc_slip_to_date_m', 'd_physical_progress',
    'd_expenditure', 'progress_velocity_3m', 'is_stalled', 'snapshot_index']

df_clean = df[FEATURES + ['y_slippage_flag', 'uid']].dropna()
print(f'Clean shape: {df_clean.shape}')
print(f'Target dist: {df_clean["y_slippage_flag"].value_counts().to_dict()}')

X = df_clean[FEATURES].copy()
X = pd.get_dummies(X, columns=['ministry', 'sector', 'state', 'agency'], drop_first=True, dummy_na=False)
X = X.fillna(0)

print(f'X shape after encoding: {X.shape}')
print(f'X has NaN: {X.isna().sum().sum()}')
print(f'X dtypes sample: {X.dtypes.unique()[:5]}')

y = df_clean['y_slippage_flag'].copy()
groups = df_clean['uid'].copy()

# Test one fold
cv = GroupKFold(n_splits=5)
model = HistGradientBoostingClassifier(random_state=42, max_iter=200)

print('\nTesting cross_validate...')
try:
    results = cross_validate(
        model, X, y, groups=groups, cv=cv,
        scoring=['roc_auc', 'average_precision'],
        return_train_score=True, n_jobs=1
    )
    print(f'Results keys: {results.keys()}')
    print(f'test_roc_auc: {results["test_roc_auc"]}')
except Exception as e:
    print(f'Error: {e}')
