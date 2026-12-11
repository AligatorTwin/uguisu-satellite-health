<div align="center">

<sub>DATABASES 2026 / FINAL PROJECT / OVERVIEW</sub>

<h1>UGUISU <em>Telemetry and Anomaly Detection</em></h1>

<table>
  <tr>
    <td align="center"><strong>3</strong><br><sub>MEASUREMENT SESSIONS</sub></td>
    <td align="center"><strong>3,260</strong><br><sub>TIMESTAMPED SOURCE ROWS</sub></td>
    <td align="center"><strong>5 s</strong><br><sub>SAMPLE INTERVAL</sub></td>
    <td align="center"><strong>+Y</strong><br><sub>FIRST PANEL TO TEST</sub></td>
  </tr>
</table>

<a href="#-01--data-preparation">Data preparation</a> ·
<a href="#-02--task-status-and-evidence">Task status</a> ·
<a href="#-03--first-sqlite-check">SQLite check</a> ·
<a href="#-04--export-the-type-2-results">Export results</a> ·
<a href="#-05--incident-workflow">Incident workflow</a> ·
<a href="#-06--dashboard">Dashboard</a>

</div>

---

[Course module](https://github.com/iotempire/iotempire-teaching/blob/main/full-classes/hsbi-databases-10d/modules/07-final-project-studio.md) · [Portfolio](../README.md) · [UGUISU dataset](https://github.com/BIRDSOpenSource/EPS_dataset/blob/main/UGUISU.xlsx)

<h2 align="center">◈ <code>01</code> / Data preparation</h2>

We begin with three measurement sessions contained in the `UGUISU.xlsx` file. Each row in the CSV file represents a specific moment for a given panel during a session. These rows include the session date, panel ID, elapsed time (in seconds), voltage (mV), current (mA), and temperature (°C).

The importer checks for repeated combinations of session date, panel ID, and elapsed time. It reports 10 rows without timestamps in the 10 April 2021 sheet and skips them when exporting the CSV. All three sessions produce 16,300 panel readings.

Download the linked workbook and run this command from the repository root:

```bash
uv run --script FinalProject/ingest.py UGUISU.xlsx --output cleaned_uguisu.csv
```
To check one session in detail, run its data check from the repository root, for example for 10 April 2021:

```bash
uv run --with pandas --with openpyxl python FinalProject/test_10apr2021.py
```

<h2 align="center">◈ <code>02</code> / Task status and evidence</h2>

| Task | Evidence | Status |
| --- | --- | --- |
| 1 - Prepare telemetry | [Excel importer](ingest.py) and first sample below | Exported 16,300 readings. Verified session totals, unique keys, and identical output on rerun. |
| 2 - Validate the Type 2 rule | [SQLite query](queries.sql) and sample below | Verified on 13 February and 10 April 2021. |
| 3 - Import to SQLite | [Schema](schema.sql) and [CSV loader](load_sqlite.py) | Loading the February and April subset twice kept 10,905 readings. |
| 4 - Incident workflow | [Incident schema](incidents.sql) and [manager](manage_incidents.py) | 20 incidents seeded from the validated Type 2 groups; status flow and Shimo worklist verified. |
| 5 - Dashboard | [Streamlit app](dashboard_app.py) | Session and panel selector, Type 2 charts, flagged groups and incident worklist. |

**10 April 2021 data check.** Result of [test_10apr2021.py](test_10apr2021.py), the same checks as [test_23oct2020.py](test_23oct2020.py):

| Check | Result |
| --- | ---: |
| Rows · columns | 1,111 · 37 |
| Missing values | 10, all in `Time Stamp` |
| Duplicate rows | 0 |
| First · last timestamp | 0 s · 5,500 s |
| Duplicate timestamps | 0 |
| Sampling intervals | 1,100 × 5 s |
| Irregular intervals | 0 |

The 10 rows without a timestamp are Excel rows 1103–1112, at the end of the sheet. They have sensor values but no time, so the importer skips them. The remaining 1,101 timestamped rows give 5,505 panel readings with no blank values and no gaps.

<h2 align="center">◈ <code>03</code> / First SQLite check</h2>

Load the generated CSV into SQLite from the repository root:

```bash
uv run --no-project python FinalProject/load_sqlite.py cleaned_uguisu.csv --db uguisu.db
```

The table below shows the first three `+Y` readings from 13 February 2021. The Type 2 query flagged the **5-second** reading. Both neighbours are five seconds away, all three voltages are between 2,000 and 3,000 mV, and the middle current is below 50 mA.

| Elapsed time (s) | Voltage (mV) | Current (mA) |
| ---: | ---: | ---: |
| 0 | 2573.26 | 4.66 |
| 5 | 2570.21 | 4.66 |
| 10 | 2565.63 | 4.66 |

The query flagged 589 readings on 13 February and 598 on 10 April for the `+Y` panel.

<h2 align="center">◈ <code>04</code> / Export the Type 2 results</h2>

Use the [CSV exporter](export_anomalies.py) to save the `+Y` results for the February and April sessions:

```bash
uv run --no-project python FinalProject/export_anomalies.py --db uguisu.db --session 2021-02-13 --session 2021-04-10 --output anomaly_results.csv
```

The export contains 1,187 flagged measurements. Each row includes the session date, panel ID, elapsed time in seconds, voltage in mV, and current in mA.

<h2 align="center">◈ <code>05</code> / Incident workflow</h2>

Seed the validated Type 2 groups as incidents and inspect the mission operator's worklist:

```bash
uv run --no-project python FinalProject/manage_incidents.py --db FinalProject/uguisu.db seed
uv run --no-project python FinalProject/manage_incidents.py --db FinalProject/uguisu.db worklist
```

Incidents move through `detected -> assigned -> investigating -> resolved`, and every change is recorded in `incident_events`. The `shimo_worklist` view lists unresolved critical incidents and their owner.

<h2 align="center">◈ <code>06</code> / Dashboard</h2>

Run the app from the repository root:

```bash
uv run --with streamlit --with pandas --with altair streamlit run FinalProject/dashboard_app.py
```

The app reads `FinalProject/uguisu.db` read-only. Select a session and panel to see voltage and current with Type 2 flags, the flagged groups, and the incident worklist.

---

<sub>FINAL PROJECT / UGUISU TELEMETRY</sub>
