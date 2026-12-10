import pandas as pd
from pathlib import Path

path = Path(__file__).parent / "data" / "UGUISU.xlsx"
SHEET = "10 April 2021"   # the 23 Oct script uses sheet 0 = "23 October 2020"

print("Reading Excel file...", flush=True)

df = pd.read_excel(path, sheet_name=SHEET)

print(f"\n=== UGUISU: {SHEET} ===")

# 1. Dataset dimensions
print("Total rows:", len(df))
print("Total columns:", len(df.columns))
print(df.head())

# 2. Missing values
missing = df.isna().sum()

print("\n--- Missing Values ---")
print("Total missing values:", missing.sum())
print(missing[missing > 0])

# 3. Duplicate rows
print("\n--- Duplicates ---")
print("Duplicate rows:", df.duplicated().sum())

# 4. Timestamp validation
t = pd.to_numeric(df["Time Stamp"], errors="coerce")
intervals = t.diff()

print("\n--- Timestamp Validation ---")
print("First timestamp:", t.min())
print("Last timestamp:", t.max())
print("Invalid timestamps:", t.isna().sum())
print("Duplicate timestamps:", t.dropna().duplicated().sum())

print("\nSampling intervals:")
print(intervals.value_counts())

irregular = intervals.notna() & (intervals != 5)
print("Irregular intervals:", irregular.sum())

print("\n=== Data Quality Test Completed ===")