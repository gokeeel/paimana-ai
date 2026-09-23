import pandas as pd
import numpy as np

print("Loading data...")
panel = pd.read_csv('panel.csv', low_memory=False)
train_forward = pd.read_csv('train_forward.csv', low_memory=False)

# Split main dataset
train = panel[pd.to_datetime(panel['report_month']) <= '2024-12-31'].copy()
test = panel[pd.to_datetime(panel['report_month']) >= '2025-01-01'].copy()

print("\n" + "="*80)
print("INVESTIGATING train_forward.csv")
print("="*80)

# ============================================================================
# 1. WHAT IS train_forward.csv?
# ============================================================================
print("\n1️⃣  BASIC PROPERTIES")
print("-" * 80)
print(f"Total rows:           {len(train_forward):,}")
print(f"Total columns:        {len(train_forward.columns)}")
print(f"Unique projects:      {train_forward['uid'].nunique():,}")
print(f"Rows per project:     {len(train_forward) / train_forward['uid'].nunique():.2f} (avg)")

# ============================================================================
# 2. DATE RANGE
# ============================================================================
print("\n2️⃣  TEMPORAL COVERAGE")
print("-" * 80)
if 'report_month' in train_forward.columns:
    print(f"Date range:           {train_forward['report_month'].min()} to {train_forward['report_month'].max()}")
    
    # Break down by month
    monthly_dist = train_forward.groupby('report_month').size()
    print(f"\nRows per month:")
    for month, count in monthly_dist.items():
        print(f"  {month}: {count:,}")
    
    # Check which periods it covers
    train_start = pd.to_datetime(train_forward['report_month']).min()
    train_end = pd.to_datetime(train_forward['report_month']).max()
    
    if train_end <= pd.to_datetime('2024-12-31'):
        print(f"\n→ ENTIRELY in TRAINING period (≤2024-12)")
    elif train_start >= pd.to_datetime('2025-01-01'):
        print(f"\n→ ENTIRELY in TEST period (≥2025-01)")
    else:
        print(f"\n→ SPANS BOTH periods (crosses 2024-12 / 2025-01)")

# ============================================================================
# 3. PROJECT OVERLAP ANALYSIS
# ============================================================================
print("\n3️⃣  PROJECT OVERLAP")
print("-" * 80)

train_projects = set(train['uid'].dropna())
test_projects = set(test['uid'].dropna())
forward_projects = set(train_forward['uid'].dropna())

forward_in_train = len(forward_projects & train_projects)
forward_in_test = len(forward_projects & test_projects)
forward_only = len(forward_projects - train_projects - test_projects)

print(f"train_forward projects:       {len(forward_projects):,}")
print(f"  → In training set:          {forward_in_train:,} ({forward_in_train/len(forward_projects)*100:.1f}%)")
print(f"  → In test set:              {forward_in_test:,} ({forward_in_test/len(forward_projects)*100:.1f}%)")
print(f"  → In neither (external):    {forward_only:,} ({forward_only/len(forward_projects)*100:.1f}%)")

if forward_only > 0:
    print(f"\n⚠️  WARNING: {forward_only:,} projects are COMPLETELY external to panel.csv")
    print(f"    These projects don't appear in training or test!")

# ============================================================================
# 4. CLASS DISTRIBUTION
# ============================================================================
print("\n4️⃣  CLASS DISTRIBUTION")
print("-" * 80)

if 'is_past_orig_doc' in train_forward.columns:
    forward_positive = (train_forward['is_past_orig_doc'].sum() / len(train_forward)) * 100
    train_positive = (train['is_past_orig_doc'].sum() / len(train)) * 100
    test_positive = (test['is_past_orig_doc'].sum() / len(test)) * 100
    
    print(f"Positive rate (is_past_orig_doc):")
    print(f"  train_forward:    {forward_positive:.1f}%")
    print(f"  training:         {train_positive:.1f}%")
    print(f"  test:             {test_positive:.1f}%")
    
    if abs(forward_positive - train_positive) > 10:
        print(f"\n⚠️  DRIFT: train_forward differs from training by {abs(forward_positive - train_positive):.1f} pp")

# ============================================================================
# 5. FEATURE COMPARISON
# ============================================================================
print("\n5️⃣  FEATURE DISTRIBUTION")
print("-" * 80)

numerical_cols = train_forward.select_dtypes(include=[np.number]).columns.tolist()
key_features = [col for col in numerical_cols if any(
    keyword in col.lower() 
    for keyword in ['cost', 'progress', 'duration', 'expenditure']
)][:4]

if key_features:
    print("Key features (median):")
    print(f"{'Feature':<30} {'train_forward':>15} {'training':>15} {'test':>15}")
    print("-" * 75)
    for col in key_features:
        ff_med = train_forward[col].median()
        tr_med = train[col].median()
        te_med = test[col].median()
        print(f"{col:<30} {ff_med:>15.0f} {tr_med:>15.0f} {te_med:>15.0f}")

# ============================================================================
# 6. SECTOR/STAGE DIVERSITY
# ============================================================================
print("\n6️⃣  SECTOR & STAGE DISTRIBUTION")
print("-" * 80)

if 'sector' in train_forward.columns:
    print("Top 3 sectors:")
    print("train_forward:")
    print(train_forward['sector'].value_counts(normalize=True).head(3).to_string(float_format=lambda x: f'{x:.1%}'))
    print("\ntraining:")
    print(train['sector'].value_counts(normalize=True).head(3).to_string(float_format=lambda x: f'{x:.1%}'))

if 'stage' in train_forward.columns:
    print("\n\nStage distribution:")
    print("train_forward:")
    print(train_forward['stage'].value_counts(normalize=True).to_string(float_format=lambda x: f'{x:.1%}'))
    print("\ntraining:")
    print(train['stage'].value_counts(normalize=True).to_string(float_format=lambda x: f'{x:.1%}'))

# ============================================================================
# 7. HYPOTHESIS: IS IT A FORWARD VALIDATION SET?
# ============================================================================
print("\n7️⃣  HYPOTHESIS: WHAT IS train_forward.csv?")
print("-" * 80)

# Check if it's a time-shifted version
if 'report_month' in train_forward.columns and 'uid' in train_forward.columns:
    # For each project in train_forward, check if it appears earlier in training
    forward_dates = train_forward[['uid', 'report_month']].copy()
    forward_dates['report_month'] = pd.to_datetime(forward_dates['report_month'])
    
    train_copy = train[['uid', 'report_month']].copy()
    train_copy['report_month'] = pd.to_datetime(train_copy['report_month'])
    
    # Check temporal relationship
    forward_min_dates = forward_dates.groupby('uid')['report_month'].min()
    
    # If projects exist in training, what's the time gap?
    gaps = []
    for uid in forward_projects & train_projects:
        train_dates = train_copy[train_copy['uid'] == uid]['report_month']
        forward_dates_for_uid = forward_dates[forward_dates['uid'] == uid]['report_month']
        
        train_max = train_dates.max()
        forward_min = forward_dates_for_uid.min()
        
        gap = (forward_min - train_max).days / 30  # months
        gaps.append(gap)
    
    if gaps:
        avg_gap = np.mean(gaps)
        min_gap = np.min(gaps)
        max_gap = np.max(gaps)
        
        print(f"For projects in both train and train_forward:")
        print(f"  Average time gap:  {avg_gap:.1f} months (from last training observation)")
        print(f"  Min gap:           {min_gap:.1f} months")
        print(f"  Max gap:           {max_gap:.1f} months")
        
        if avg_gap > 3:
            print(f"\n→ Looks like FORWARD VALIDATION (gap of {avg_gap:.0f} months)")
            print(f"  This is future observations of training projects")
        elif avg_gap < 1:
            print(f"\n→ Might be OVERLAPPING subset (gap < 1 month)")

# ============================================================================
# 8. DATA QUALITY CHECKS
# ============================================================================
print("\n8️⃣  DATA QUALITY")
print("-" * 80)

print(f"Missing values:")
print(f"  uid:           {train_forward['uid'].isna().sum():,}")
print(f"  report_month:  {train_forward['report_month'].isna().sum():,}")

print(f"\nDuplicate rows (uid + month):")
duplicates = train_forward[['uid', 'report_month']].duplicated().sum()
print(f"  {duplicates:,}")

# ============================================================================
# VERDICT
# ============================================================================
print("\n" + "="*80)
print("VERDICT")
print("="*80)

print(f"""
train_forward.csv appears to be:

Size:         5,211 rows of 1,251 unique projects
Dates:        {train_forward['report_month'].min()} to {train_forward['report_month'].max()}
Overlap:      {forward_in_train:,} projects from training, {forward_only:,} external

Most likely purpose:
""")

if forward_only > 1000:
    print("  ❌ EXTERNAL DATASET - These projects don't exist in panel.csv")
    print("     This is NOT a validation set from your main data")
    print("     Likely: A separate incoming batch or test dataset")
elif forward_in_train == 0 and len(forward_projects) > 1000:
    print("  ⚠️  COMPLETELY SEPARATE - Different projects, different time period")
    print("     Could be: A holdout set created during initial data prep")
elif forward_in_train / len(forward_projects) > 0.8:
    print("  ✓ FORWARD VALIDATION - Future observations of training projects")
    print("     This is legitimate for validating time-series generalization")
else:
    print("  ? MIXED - Requires clarification from your data engineering team")

print(f"""
Recommendation:
  1. Check the origin of train_forward.csv (data pipeline, README, or creator)
  2. If it's meant to be validation: Use projects in both train & train_forward
  3. If it's external: Keep separate and report separately
  4. For jury: Clarify which dataset supports your 37.2% split claim
""")
