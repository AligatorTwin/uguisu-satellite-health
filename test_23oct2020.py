import pandas as pd
from pathlib import Path

path = Path(__file__).parent / "data" / "UGUISU.xlsx"

# Read only the first collection session
df = pd.read_excel(path, sheet_name=0)

print("Collection date: 23 October 2020")
print("Number of rows:", len(df))
print("Number of columns:", len(df.columns))

print(df.head())

import pandas as pd
from pathlib import Path

path = Path(__file__).parent / "data" / "UGUISU.xlsx"

print("Reading Excel file...", flush=True)

df = pd.read_excel(path, sheet_name=0)

print("\n=== UGUISU: 23 October 2020 ===")

# 1. Dataset dimensions
print("Total rows:", len(df))
print("Total columns:", len(df.columns))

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