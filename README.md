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
<a href="#-03--first-sqlite-check">SQLite check</a>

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

<h2 align="center">◈ <code>02</code> / Task status and evidence</h2>

| Task | Evidence | Status |
| --- | --- | --- |
| 1 - Prepare telemetry | [Excel importer](ingest.py) and first sample below | Exported 16,300 readings. Verified session totals, unique keys, and identical output on rerun. |
| 2 - Validate the Type 2 rule | First expected result below | First case checked by hand. SQLite verification pending. |
| 3 - Import to SQLite | Generated `cleaned_uguisu.csv` | Schema and repeat-import check pending. |

<h2 align="center">◈ <code>03</code> / First SQLite check</h2>

The query should identify the measurement at the **5-second** mark. Both neighboring data points are five seconds away; all three voltage values ​​fall within the range of 2,000 to 3,000 mV, while the current value at the center is below 50 mA.

| Elapsed time (s) | Voltage (mV) | Current (mA) |
| ---: | ---: | ---: |
| 0 | 2660.26 | 4.66 |
| 5 | 2689.26 | 4.66 |
| 10 | 2713.68 | 4.66 |

The query should identify the measurement at the **5-second** mark. Both neighboring data points are five seconds away; all three voltage values ​​fall within the range of 2,000 to 3,000 mV, while the current value at the center is below 50 mA.
---

<sub>FINAL PROJECT / UGUISU TELEMETRY</sub>
