import pandas as pd
from pathlib import Path

base = Path(__file__).parent

# Read April 2021 dataset
df = pd.read_excel(
    base / "data" / "UGUISU.xlsx",
    sheet_name="10 April 2021"
)

# Define all five solar panels
panels = {
    "+Y": "py",
    "+X": "px",
    "-X": "mx",
    "+Z": "pz",
    "-Z": "mz"
}

# Extract timestamps
t = pd.to_numeric(df["Time Stamp"], errors="coerce")

# Only rows with a timestamp count as measurements
# (the April sheet has 10 rows without a timestamp at the end)
measured = int(t.notna().sum())

# Check valid consecutive timestamps
unique = t.notna() & ~t.duplicated(keep=False)

valid_sequence = (
    (t - t.shift(1) == 5)
    & (t.shift(-1) - t == 5)
    & unique
    & unique.shift(1, fill_value=False)
    & unique.shift(-1, fill_value=False)
)

all_anomalies = []

print("=== UGUISU: 10 April 2021 ===")
print("Total rows:", len(df))
print("Rows with timestamp:", measured)

# Test each solar panel independently
for panel_id, suffix in panels.items():

    v = pd.to_numeric(
        df[f"V{suffix} (mV)"], errors="coerce"
    )

    i = pd.to_numeric(
        df[f"I{suffix} (mA)"], errors="coerce"
    )

    temp = pd.to_numeric(
        df[f"T{suffix} (°C)"], errors="coerce"
    )

    # Type 2 anomaly rule
    condition = (
        v.shift(1).between(2000, 3000)
        & v.between(2000, 3000)
        & v.shift(-1).between(2000, 3000)
        & (i < 50)
        & valid_sequence
    )

    results = pd.DataFrame({
        "satellite": "UGUISU",
        "collection_date": "2021-04-10",
        "panel_id": panel_id,
        "timestamp_s": t,
        "previous_voltage_mv": v.shift(1),
        "voltage_mv": v,
        "next_voltage_mv": v.shift(-1),
        "current_ma": i,
        "temperature_c": temp,
        "anomaly_type": "Type 2"
    })

    anomalies = results[condition].copy()

    all_anomalies.append(anomalies)

    print(f"\nPanel {panel_id}")
    print("Measurements:", measured)
    print("Anomaly candidates:", len(anomalies))
    print(f"Flagged percentage: {len(anomalies)/measured*100:.2f}%")

# Combine results from all five panels
final_results = pd.concat(
    all_anomalies, ignore_index=True
)

# Export combined CSV
output = base / "data" / "anomalies_10apr2021.csv"

final_results.to_csv(output, index=False)

print("\n=== FINAL RESULTS ===")
print("Total panels tested:", len(panels))
print("Total panel measurements:", measured * len(panels))
print("Total anomaly candidates:", len(final_results))
print("Results saved to:", output)