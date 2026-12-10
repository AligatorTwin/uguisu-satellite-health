# UGUISU telemetry and Type 2 detection

The SQLite database contains all three sessions and all five panels. The dashboard CSVs cover all five panels on 23 October 2020 and +Y on 13 February and 10 April 2021.

## Rebuild

The source workbook is `data/UGUISU.xlsx` in the repository. Install uv and use Python with SQLite 3.37 or newer. From `FinalProject`, run these commands using a fresh `rebuild` directory.

```sh
mkdir rebuild
uv run --script ingest.py data/UGUISU.xlsx --output rebuild/cleaned_uguisu.csv
uv run --no-project python load_sqlite.py rebuild/cleaned_uguisu.csv --db rebuild/uguisu.db
uv run --no-project python export_dashboard.py --db rebuild/uguisu.db --output-dir rebuild
```

Choose a fresh database path when rebuilding from an updated workbook. The loader updates matching records in existing databases. Obtain the workbook from the [project data folder](https://github.com/asimarmanerdogan-crypto/Databases2026/tree/main/FinalProject/data).

## Source data and quality

`Time Stamp` is the elapsed time in seconds within each session. The source headers give voltage in mV, current in mA, and temperature in °C. Each timestamped Excel row produces five panel readings. A blank sensor cell becomes an empty CSV field and SQL `NULL`.

| Session | Readings per panel | Total readings | Source rows skipped for missing time |
|---|---:|---:|---:|
| 2020-10-23 | 1,079 | 5,395 | 0 |
| 2021-02-13 | 1,080 | 5,400 | 0 |
| 2021-04-10 | 1,101 | 5,505 | 10 |

Excel rows 1103–1112 on 10 April have no timestamp. Across the accepted readings, every panel has zero missing sensor values, duplicate keys, and intervals other than five seconds. The CSV and database contain the same 16,300 measurement keys.

## Dashboard files

| File | Rows | Purpose |
|---|---:|---|
| `panel_timeseries.csv` | 7,576 | All scoped measurements and their Type 2 status |
| `type2_readings.csv` | 1,743 | Flagged measurements, the three timestamps and voltages, central current, rule and group ID |
| `type2_groups.csv` | 20 | Consecutive flagged groups, their time bounds, counts and elapsed spans |

The three status values are `flagged`, `conditions_not_met`, and `not_evaluable`. Missing required neighbours or sensor values make a measurement unevaluable. A present neighbour with a gap other than five seconds fails the time condition. Group IDs contain the session date, panel and first flagged second. The elapsed span is end minus start, so a group with one reading has a zero-second span.

## Validation results

| Session | Type 2 readings | Consecutive groups | All readings at 4.66 mA | Flagged at 4.66 mA |
|---|---:|---:|---:|---:|
| 2021-02-13 | 589 | 7 | 1,069 | 588 |
| 2021-04-10 | 598 | 6 | 1,092 | 596 |

All 1,187 flagged keys match the two reference CSVs. Among the 4.66 mA readings that were not flagged, 479 in February and 494 in April failed the voltage window. Two readings in each session had a missing neighbour at a session boundary. The physical cause of the recurring current value requires information from the source.

The first February group, `2021-02-13/+Y/5`, contains 348 flagged readings from 5 to 1,740 seconds, a span of 1,735 seconds. Its first reading uses times 0, 5 and 10 seconds, voltages 2,573.26, 2,570.21 and 2,565.63 mV, and a central current of 4.66 mA.

All 556 October Type 2 keys matched the original [October export](data/anomalies_23oct2020.csv). The 7 consecutive groups were distributed across +Y (553 readings, 4 groups), +Z (2 readings, 2 groups), and -Z (1 reading, 1 group). +X and -X each contributed 1,079 time-series readings and zero Type 2 readings.
