import pandas as pd

# Load the data
train_forward = pd.read_csv('train_forward.csv')
panel = pd.read_csv('panel.csv')

print('='*70)
print('DATA SPLIT ANALYSIS')
print('='*70)

# Check train_forward
print(f'\ntrain_forward.csv:')
print(f'  Total rows: {len(train_forward):,}')
if 'report_month' in train_forward.columns:
    print(f'  Date range: {train_forward["report_month"].min()} to {train_forward["report_month"].max()}')

# Check panel
print(f'\npanel.csv:')
print(f'  Total rows: {len(panel):,}')
print(f'  Date range: {panel["report_month"].min()} to {panel["report_month"].max()}')

# Split by cutoff (2024-12 vs 2025-01+)
panel['year_month'] = pd.to_datetime(panel['report_month']).dt.to_period('M')
train_mask = pd.to_datetime(panel['report_month']) <= '2024-12-31'
test_mask = pd.to_datetime(panel['report_month']) >= '2025-01-01'

train_count = train_mask.sum()
test_count = test_mask.sum()

print(f'\n' + '='*70)
print('TRAIN/TEST SPLIT (Temporal):')
print('='*70)
print(f'Training period:  ≤ 2024-12-31 → {train_count:,} samples')
print(f'Test period:      ≥ 2025-01-01 → {test_count:,} samples')
print(f'Total:            {train_count + test_count:,} samples')
print(f'Unused:           {len(panel) - (train_count + test_count):,} samples')
print(f'\nTrain:Test ratio: {train_count:,}:{test_count:,}')
print(f'Percentage split: {train_count/(train_count+test_count)*100:.1f}% train, {test_count/(train_count+test_count)*100:.1f}% test')

# Validation check
if len(train_forward) > 0:
    val_count = len(train_forward)
    print(f'\n' + '='*70)
    print('VALIDATION DATA:')
    print('='*70)
    print(f'Validation samples (train_forward.csv): {val_count:,}')
    print(f'Validation % of training data: {val_count/train_count*100:.1f}%')
