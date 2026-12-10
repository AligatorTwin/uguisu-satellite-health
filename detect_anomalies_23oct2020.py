import pandas as pd
from pathlib import Path

base = Path(__file__).parent

# Read October dataset
df = pd.read_excel(
    base / "data" / "UGUISU.xlsx",
    sheet_name=0
)

# Extract converted measurements
t = pd.to_numeric(df["Time Stamp"], errors="coerce")
v = pd.to_numeric(df["Vpy (mV)"], errors="coerce")
i = pd.to_numeric(df["Ipy (mA)"], errors="coerce")

# Apply Type 2 anomaly rule
condition = (
    v.shift(1).between(2000, 3000)
    & v.between(2000, 3000)
    & v.shift(-1).between(2000, 3000)
    & (i < 50)
    & (t - t.shift(1) == 5)
    & (t.shift(-1) - t == 5)
    & ~t.duplicated(keep=False)
    & ~t.shift(1).isin(t[t.duplicated(keep=False)])
    & ~t.shift(-1).isin(t[t.duplicated(keep=False)])
)

# Prepare anomaly results
results = pd.DataFrame({
    "satellite": "UGUISU",
    "collection_date": "2020-10-23",
    "panel_id": "+Y",
    "timestamp_s": t,
    "previous_voltage_mv": v.shift(1),
    "voltage_mv": v,
    "next_voltage_mv": v.shift(-1),
    "current_ma": i,
    "temperature_c": df["Tpy (°C)"],
    "anomaly_type": "Type 2"
})

anomalies = results[condition].copy()

# Export results
output = base / "data" / "anomalies_23oct2020.csv"

anomalies.to_csv(output, index=False)

print("Total measurements:", len(df))
print("Detected anomalies:", len(anomalies))
print("Results saved to:", output)

print(anomalies.head())
