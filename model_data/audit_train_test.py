import pandas as pd
import numpy as np

print("Loading data...")
panel = pd.read_csv('panel.csv', low_memory=False)
train_forward = pd.read_csv('train_forward.csv', low_memory=False)

# Split by cutoff
train = panel[pd.to_datetime(panel['report_month']) <= '2024-12-31'].copy()
test = panel[pd.to_datetime(panel['report_month']) >= '2025-01-01'].copy()

print("\n" + "="*80)
print("CRITICAL AUDIT: TRAIN/TEST SPLIT")
print("="*80)

# ============================================================================
# 1. UNIQUE PROJECTS (Most Important)
# ============================================================================
print("\n1️⃣  UNIQUE PROJECT COUNT")
print("-" * 80)
train_projects = train['uid'].nunique()
test_projects = test['uid'].nunique()
train_rows = len(train)
test_rows = len(test)

print(f"Train: {train_rows:,} rows / {train_projects:,} unique projects")
print(f"       → {train_rows/train_projects:.2f} rows per project (avg)")
print(f"\nTest:  {test_rows:,} rows / {test_projects:,} unique projects")
print(f"       → {test_rows/test_projects:.2f} rows per project (avg)")

# ============================================================================
# 2. PROJECT DISTRIBUTION PER TRAINING MONTH
# ============================================================================
print("\n2️⃣  UNIQUE PROJECTS PER TRAINING MONTH")
print("-" * 80)
projects_per_month = train.groupby('report_month')['uid'].nunique().sort_index()
print(projects_per_month.to_string())
print(f"\nDistribution stats:")
print(f"  Mean:   {projects_per_month.mean():.0f} projects/month")
print(f"  Std:    {projects_per_month.std():.0f}")
print(f"  Min:    {projects_per_month.min():.0f}")
print(f"  Max:    {projects_per_month.max():.0f}")
print(f"  Range:  {projects_per_month.max() - projects_per_month.min():.0f}")

# ============================================================================
# 3. POSITIVE/NEGATIVE CLASS DISTRIBUTION PER MONTH
# ============================================================================
print("\n3️⃣  CLASS BALANCE PER TRAINING MONTH")
print("-" * 80)

# Find available target columns
target_cols = [col for col in train.columns if 'flag' in col.lower() or 'slippage' in col.lower() or col in ['y_slippage_flag', 'is_past_orig_doc']]
print(f"Available target-like columns: {target_cols[:5]}")

# Use is_past_orig_doc if available
if 'is_past_orig_doc' in train.columns:
    target = 'is_past_orig_doc'
    print(f"Using target: {target}")
    
    # Monthly breakdown
    monthly_class = pd.crosstab(
        train['report_month'],
        train[target],
        normalize='index'
    ) * 100
    
    print("\nMonth-by-month class distribution (%):")
    print(monthly_class.to_string(float_format=lambda x: f'{x:.1f}'))
    
    # Overall
    train_positive_pct = (train[target].sum() / len(train)) * 100
    test_positive_pct = (test[target].sum() / len(test)) * 100
    
    print(f"\nOverall positive rate:")
    print(f"  Train: {train_positive_pct:.1f}%")
    print(f"  Test:  {test_positive_pct:.1f}%")
    print(f"  Drift: {test_positive_pct - train_positive_pct:+.1f} pp")
else:
    print("(is_past_orig_doc not found in panel.csv)")

# ============================================================================
# 4. PROJECT OVERLAP BETWEEN TRAIN AND TEST
# ============================================================================
print("\n4️⃣  PROJECT OVERLAP: TRAIN vs TEST")
print("-" * 80)
train_project_set = set(train['uid'].dropna())
test_project_set = set(test['uid'].dropna())
overlap = train_project_set & test_project_set

print(f"Train unique projects:    {len(train_project_set):,}")
print(f"Test unique projects:     {len(test_project_set):,}")
print(f"Projects in both:         {len(overlap):,}")
print(f"Overlap %:                {len(overlap)/len(test_project_set)*100:.1f}%")
print(f"\nInterpretation:")
if len(overlap) / len(test_project_set) > 0.8:
    print("  ✓ High overlap: Same projects continue forward → tests continuation")
elif len(overlap) / len(test_project_set) < 0.2:
    print("  ✓ Low overlap: Mostly new projects → tests generalization")
else:
    print("  ✓ Mixed: Both continuation and new projects")

# ============================================================================
# 5. PROJECT LIFECYCLE DIVERSITY (Stage/Sector)
# ============================================================================
print("\n5️⃣  PROJECT LIFECYCLE & POPULATION DIVERSITY")
print("-" * 80)

if 'stage' in train.columns:
    print("\nStage distribution:")
    print("TRAIN:")
    print(train['stage'].value_counts(normalize=True).head(6).to_string(float_format=lambda x: f'{x:.1%}'))
    print("\nTEST:")
    print(test['stage'].value_counts(normalize=True).head(6).to_string(float_format=lambda x: f'{x:.1%}'))

if 'sector' in train.columns or 'ministry' in train.columns:
    sector_col = 'sector' if 'sector' in train.columns else 'ministry'
    print(f"\nTop sectors ({sector_col}):")
    print("TRAIN:")
    print(train[sector_col].value_counts(normalize=True).head(6).to_string(float_format=lambda x: f'{x:.1%}'))
    print("\nTEST:")
    print(test[sector_col].value_counts(normalize=True).head(6).to_string(float_format=lambda x: f'{x:.1%}'))

# ============================================================================
# 6. FEATURE DISTRIBUTION DRIFT
# ============================================================================
print("\n6️⃣  FEATURE DISTRIBUTION DRIFT (Numerical Features)")
print("-" * 80)

numerical_cols = train.select_dtypes(include=[np.number]).columns.tolist()
# Focus on key features
key_features = [col for col in numerical_cols if any(
    keyword in col.lower() 
    for keyword in ['cost', 'progress', 'duration', 'expenditure', 'budget']
)][:5]

if key_features:
    print("\nKey feature comparison (median):")
    for col in key_features:
        train_median = train[col].median()
        test_median = test[col].median()
        pct_change = ((test_median - train_median) / train_median * 100) if train_median != 0 else 0
        print(f"  {col:30s}: Train {train_median:12.0f} → Test {test_median:12.0f} ({pct_change:+.1f}%)")

# ============================================================================
# 7. TEMPORAL STRUCTURE & train_forward.csv
# ============================================================================
print("\n7️⃣  TEMPORAL STRUCTURE & train_forward.csv")
print("-" * 80)

print(f"\ntrain_forward.csv:")
print(f"  Rows: {len(train_forward):,}")
print(f"  Unique projects: {train_forward['uid'].nunique():,}")
if 'report_month' in train_forward.columns:
    print(f"  Date range: {train_forward['report_month'].min()} to {train_forward['report_month'].max()}")

# Check overlap with training set
forward_projects = set(train_forward['uid'].dropna())
forward_in_train = len(forward_projects & train_project_set)
print(f"  Projects also in training: {forward_in_train:,} / {len(forward_projects):,} ({forward_in_train/len(forward_projects)*100:.1f}%)")

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "="*80)
print("SUMMARY: IS 37.2% TRAINING SUFFICIENT?")
print("="*80)

verdict = []

# Check 1: Unique projects
if train_projects >= 5000:
    verdict.append("✓ HIGH: 5,000+ unique training projects")
elif train_projects >= 2000:
    verdict.append("⚠ MODERATE: 2,000–5,000 unique training projects")
else:
    verdict.append("✗ LOW: <2,000 unique training projects")

# Check 2: Monthly distribution
if projects_per_month.std() / projects_per_month.mean() < 0.3:
    verdict.append("✓ BALANCED: Projects distributed evenly across months")
else:
    verdict.append("⚠ SKEWED: Project count varies significantly by month")

# Check 3: Class balance drift
if 'is_past_orig_doc' in train.columns:
    drift = abs(test_positive_pct - train_positive_pct)
    if drift < 5:
        verdict.append("✓ STABLE: Class balance drift <5 percentage points")
    else:
        verdict.append(f"⚠ DRIFTED: Class balance shifted {drift:.1f} pp")

# Check 4: Overlap
if len(overlap) / len(test_project_set) > 0.7:
    verdict.append("✓ CONTINUOUS: Most test projects appear in training (valid continuation test)")
elif len(overlap) / len(test_project_set) < 0.3:
    verdict.append("✓ GENERALIZABLE: Most test projects are new (valid generalization test)")
else:
    verdict.append("✓ MIXED: Both types represented")

for v in verdict:
    print(f"\n{v}")

print("\n" + "="*80)
