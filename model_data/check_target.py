import pandas as pd

df = pd.read_csv('panel.csv')

print(f"Total rows: {len(df)}")
print(f"time_overrun_months nulls: {df['time_overrun_months'].isna().sum()}")
print(f"time_overrun_months distribution:")
print(df['time_overrun_months'].describe())
print(f"\nRows with time_overrun_months > 0: {(df['time_overrun_months'] > 0).sum()}")
print(f"Rows with time_overrun_months <= 0: {(df['time_overrun_months'] <= 0).sum()}")
print(f"Rows with time_overrun_months = 0: {(df['time_overrun_months'] == 0).sum()}")
print(f"Rows with time_overrun_months = NaN: {df['time_overrun_months'].isna().sum()}")

# Check cost_overrun too
print(f"\n\ncost_overrun nulls: {df['cost_overrun'].isna().sum()}")
print(f"cost_overrun distribution:")
print(df['cost_overrun'].describe())
print(f"\nRows with cost_overrun > 0: {(df['cost_overrun'] > 0).sum()}")
print(f"Rows with cost_overrun <= 0: {(df['cost_overrun'] <= 0).sum()}")
