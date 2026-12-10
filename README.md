# UGUISU Telemetry — Final Project

## Step 1 — Prepare the telemetry

Read `UGUISU.xlsx` and convert each timestamped measurement into one CSV row per panel. Preserve the session date, panel ID, elapsed time in seconds, voltage in mV, current in mA, and temperature in °C.

- Check for duplicate combinations of session date, panel ID, and elapsed time.
- Report measurements with missing timestamps before applying the anomaly rule.
- Generate `cleaned_uguisu.csv` for the SQLite import.

The first SQLite check will use the `+Y` panel. In the 23 October 2020 session, the readings at 0, 5, and 10 seconds should flag the 5-second reading under the Type 2 rule.

[Public UGUISU dataset](https://github.com/BIRDSOpenSource/EPS_dataset/blob/main/UGUISU.xlsx)
