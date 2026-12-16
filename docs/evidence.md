# Evidence

This page collects the four evidence items requested for the final project: index proof, injection test, integrity demo, AI log, and database size. Every number is produced by the script below against the committed `uguisu.db`.

## Reproduce

From the repository root:

```sh
uv run --no-project python docs/verify_evidence.py
uv run --with streamlit --with pandas --with plotly python docs/test_dashboard.py
```

The first script is read-only except for the integrity attempts, which are rolled back. It exits with status 0 only when the injection test and integrity demo pass. The second script runs the dashboard headlessly and checks all five views and the All-panels filter.

## Environment

| Item | Value |
| --- | --- |
| SQLite | 3.50.4 |
| Python | 3.14 (through `uv`) |
| Database | `uguisu.db` |
| Source workbook | `data/UGUISU.xlsx` |

## Size

| File | Size |
| --- | ---: |
| `uguisu.db` | 1,294,336 bytes (1,264.0 KiB) |
| `cleaned_uguisu.csv` | 636,897 bytes (622.0 KiB) |
| `panel_timeseries.csv` | 420,296 bytes (410.4 KiB) |
| `type2_readings.csv` | 270,329 bytes (264.0 KiB) |
| `type2_groups.csv` | 1,078 bytes (1.1 KiB) |
| `data/UGUISU.xlsx` | 737,659 bytes (720.4 KiB) |

The database is small enough to run from a laptop and to commit with the project.

## Row counts

| Object | Rows |
| --- | ---: |
| `measurement_sessions` | 3 |
| `panel_readings` | 16,300 |
| Type 2 groups (all panels) | 25 |
| Flagged readings (all panels) | 1,758 |
| `operators` | 3 |
| `incidents` | 20 |
| Critical incidents | 7 |
| `incident_events` | 20 |

Flagged readings by session and panel:

| Session | Panel | Flagged |
| --- | --- | ---: |
| 2020-10-23 | +Y | 553 |
| 2020-10-23 | +Z | 2 |
| 2020-10-23 | -Z | 1 |
| 2021-02-13 | +Y | 589 |
| 2021-02-13 | -Z | 5 |
| 2021-04-10 | +X | 9 |
| 2021-04-10 | +Y | 598 |
| 2021-04-10 | +Z | 1 |

The validated dashboard scope covers all panels on 23 October 2020 and `+Y` on 13 February and 10 April 2021. That scope produces the 1,743 flagged readings in `type2_readings.csv` and the 20 incidents. The full database also contains five small groups outside that scope (15 readings), which is why the database total is 1,758 flagged readings and 25 groups.

## Index proof

The primary key on `panel_readings` is `(session_date, panel_id, elapsed_seconds)`. SQLite creates a unique index for it:

```text
sqlite_autoindex_panel_readings_1 (unique=1, origin=pk)
  column 1: session_date
  column 2: panel_id
  column 3: elapsed_seconds
```

The dashboard and detection queries filter by session and panel and order by elapsed time. The query plan confirms the index is used instead of scanning the table:

```text
EXPLAIN QUERY PLAN
SELECT session_date, panel_id, elapsed_seconds, voltage_mv, current_ma
FROM panel_readings
WHERE session_date = '2021-04-10' AND panel_id = '+Y'
ORDER BY elapsed_seconds;

SEARCH panel_readings USING INDEX sqlite_autoindex_panel_readings_1
  (session_date=? AND panel_id=?)
```

This is the index proof: the composite key supports the equality filters and the ordering, so the dashboard does not sort 16,300 rows for every selection.

## Injection test

The Python loaders and exporters use bound parameters, not string concatenation. The test passes a hostile session value to the same query shape used by the dashboard:

```python
malicious = "2021-04-10' OR '1'='1"
sql = "SELECT COUNT(*) FROM panel_readings WHERE session_date = ? AND panel_id = ?"
rows = db.execute(sql, (malicious, "+Y")).fetchone()[0]
```

Result:

```text
Malicious session value: "2021-04-10' OR '1'='1"
Rows matched by the parameterized query: 0
Rows still in panel_readings: 16,300
```

The value is treated as data, not SQL. The table remains intact, and the query returns no rows because no session has that literal name. The `queries.sql` file uses named parameters for the same reason.

## Integrity demo

The incident schema enforces the workflow with checks, a trigger, foreign keys and a unique constraint. The script attempts four invalid operations and expects each one to fail:

```text
PASS rejected detected -> resolved: invalid incident status transition
PASS rejected assigned without an operator: CHECK constraint failed: (status = 'detected') = (assigned_to IS NULL)
PASS rejected duplicate incident group: UNIQUE constraint failed: incidents.session_date, incidents.panel_id, incidents.group_start_second
PASS rejected orphan incident event: FOREIGN KEY constraint failed
```

What each failure proves:

| Attempt | Guard |
| --- | --- |
| `detected` directly to `resolved` | `incidents_status_transition` trigger |
| `assigned` with no operator | `CHECK` on status and `assigned_to` |
| Duplicate incident for the same Type 2 group | `UNIQUE (session_date, panel_id, group_start_second)` |
| Event pointing at a missing incident | Foreign key on `incident_events.incident_id` |

The trigger only allows `detected -> assigned -> investigating -> resolved`; the checks require an owner before investigation and a resolution note before closing.

## AI log

AI assistance was used in this phase of the project through the Command Code coding assistant. The original ingestion, Type 2 SQL, schema and dashboard exports already existed in the team repository before this phase.

| Task | AI assistance | Human verification |
| --- | --- | --- |
| Incident schema (`incidents.sql`) | Drafted the tables, views, status trigger and checks | Seeded a copy of the database, ran the four invalid operations above, checked the trigger and constraints fire |
| Incident manager (`manage_incidents.py`) | Drafted the CLI and SQL updates | Ran `seed`, `list`, `worklist`, `assign`, `start`, `resolve` and `show`; confirmed seed is idempotent and invalid transitions are rejected |
| Dashboard (`dashboard_app.py`, `dashboard_*.py`, `dashboard.css`, `overview_component.*`) | Drafted the dark multi-view Streamlit dashboard with 3D satellite overview, Plotly charts and the incident worklist | Ran Streamlit's `AppTest` across all five views and the All-panels filter; checked screenshots of every view |
| Dashboard regression test (`docs/test_dashboard.py`) | Drafted the headless user-story test | Ran it; the test prints `PASS: dashboard user story` |
| Evidence (`docs/verify_evidence.py`) | Drafted the verification script | Re-ran it; all checks pass and the output is copied above |
| Documentation | Drafted README sections, ER diagram, playbook and slides | Team still needs to confirm names, roles and final wording |

The AI did not invent the Type 2 rule or the reference results. Those come from the BIRDS EPS dataset and the team's earlier SQL work. Every claim in this document is backed by a query or a script that can be re-run.

## Known limitations

- The full database detects 25 groups, while the incident register contains the 20 validated groups in the dashboard scope. The five extra groups are small (1–9 readings) and are kept out of the incident demo to avoid presenting unvalidated flags as incidents.
- The recurring 4.66 mA current value still needs an explanation from the source or a spacecraft engineer.
- The dashboard is read-only. Incident changes are made through `manage_incidents.py` so the demo has a clear write path.
- Only UGUISU is analysed. RAAVANA, NEPALISAT and TSURU are available in the BIRDS dataset and are listed as future work.
