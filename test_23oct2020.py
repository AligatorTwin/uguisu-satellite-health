import pandas as pd
from pathlib import Path

path = Path(__file__).parent / "data" / "UGUISU.xlsx"

# Read only the first collection session
df = pd.read_excel(path, sheet_name=0)

print("Collection date: 23 October 2020")
print("Number of rows:", len(df))
print("Number of columns:", len(df.columns))

print(df.head())