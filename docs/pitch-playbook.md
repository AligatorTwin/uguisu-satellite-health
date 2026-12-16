# Pitch playbook

Deck: [uguisu-pitch.pptx](uguisu-pitch.pptx). Slide outline: [slides.md](slides.md).

Hard clock: **15 minutes**. Target **10 minutes of pitch + 5 minutes of questions**. The live front end is the spine; slides only support it.

## Team roles

| Role | Proposed owner | Responsibility |
| --- | --- | --- |
| Facilitator and timekeeper | Yara Ajak | Starts the slot, watches the clock, signals the 1/6/9-minute marks |
| Narrator and mission operator (Shimo) | Muhammad Ubaid Ur Rehman | Opens the story, plays the operator, runs the worklist and assignment |
| Systems engineer | Gülnisa Koçu | Runs the dashboard investigation and resolves the incident |
| Analyst | Habiba Darwish | Compares sessions and panels, explains the false-alarm problem |
| Technical presenter | Asim Arman Erdogan | ER diagram, SQL rule, constraints, evidence |
| Q&A support | Asmin Metin, Muhammad Ajak | Evidence, data source, dashboard and fallback questions |

Confirm these assignments with the whole team before the first rehearsal.

## Timing

Use **6 minutes of demo + 3 minutes of technical** inside the middle 9 minutes.

| Clock | Segment | Owner |
| --- | --- | --- |
| 0:00–1:00 | Problem story, no product yet | Narrator |
| 1:00–3:00 | Use case 1: Shimo sees the worklist and assigns an incident | Operator |
| 3:00–5:30 | Use case 2: engineer investigates on the dashboard and resolves | Engineer |
| 5:30–7:00 | Use case 3: analyst compares panels and sessions | Analyst |
| 7:00–10:00 | Technical: ER diagram, SQL rule, constraints, evidence, team | Technical presenter |
| 10:00–15:00 | Questions | Whole team |

## Before the slot

```sh
# Rehearse on a copy; keep the real database untouched for the fair.
# PowerShell: Copy-Item uguisu.db rehearsal.db
cp uguisu.db rehearsal.db

uv run --no-project python manage_incidents.py --db rehearsal.db worklist
$env:UGUISU_DB = "rehearsal.db"   # PowerShell
uv run --with streamlit --with pandas --with plotly streamlit run dashboard_app.py
```

For the fair, run the same commands against `uguisu.db` (or omit `UGUISU_DB`, because the app defaults to `uguisu.db`). Start the dashboard before the slot and keep the browser open.

## The play

### 0:00–1:00 — Problem (Narrator)

> This is UGUISU, a 10-centimetre CubeSat. It has solar panels on five sides, and every five seconds it records voltage, current and temperature.
>
> One panel has a damaged cell. The voltage still looks normal, but the current collapses, so the panel produces almost no power. Power is voltage times current: same voltage, different power.
>
> The obvious alarm is "current is low". But every orbit the satellite enters Earth's shadow, and current drops naturally. A simple alarm would scream at a healthy satellite every eclipse.
>
> The question for this project: how do we catch the damaged cell without drowning the operator in false alarms?

### 1:00–3:00 — Use case 1: the operator's worklist (Shimo)

The dashboard opens on **Overview**. Point at the 3D satellite and the panel list: +Y is weak (orange), the other panels are good (blue), and the timeline is at 10 min.

> I am Shimo, the mission operator. I do not need every raw reading. I need the incidents that are unresolved and critical, and I need to know who owns them.

Show the **Incidents** tab. It lists 20 incidents; the cards show 20 incidents, 7 critical, 20 open, 0 resolved. Optionally show the terminal worklist, which is the same view:

```sh
uv run --no-project python manage_incidents.py --db uguisu.db worklist
```

Assign incident 1 to the systems engineer:

```sh
uv run --no-project python manage_incidents.py --db uguisu.db assign 1 --operator "Elena Park"
```

Refresh the dashboard (press `R` in the browser). Incident 1 is now `assigned` and owned by Elena Park.

> The database enforced this: an incident starts detected with no owner, and it cannot move to investigating without an assignee.

### 3:00–5:30 — Use case 2: the engineer investigates (Engineer)

Switch to the **Over time** tab. Select session **10 Apr 2021** and panel **+Y**.

> I am the systems engineer. I open the panel that the operator assigned. The dashboard shows 598 flagged readings in six groups.

Point at the three stacked charts:

- The voltage chart highlights the 2,000–3,000 mV window in gray, and orange marks the flagged segments.
- The current stays near 4.66 mA, below the 50 mA threshold.
- The orange vertical bands are the six anomaly groups.

Start and resolve the incident:

```sh
uv run --no-project python manage_incidents.py --db uguisu.db start 1
uv run --no-project python manage_incidents.py --db uguisu.db resolve 1 --note "Panel +Y cell confirmed degraded; panel isolated"
```

Refresh. On the **Incidents** tab incident 1 is `resolved`, and the open count drops from 7 to 6.

> The event log records who assigned, who investigated and who resolved it. The trigger rejected any attempt to jump straight from detected to resolved.

### 5:30–7:00 — Use case 3: the analyst compares (Analyst)

Open the **Sessions** tab, keep Panel +Y and Show Voltage. The three cards show 556, 594 and 608 anomalies (10.3%–11.0% of readings), with 553, 589 and 598 on +Y. Then switch the Panel filter to +X to show that the anomaly problem is concentrated on +Y.

> On 23 October, +X has zero anomalies while +Y has 553. Same satellite, same session, same eclipse. The rule is not alarmed by darkness; it is alarmed by the combination of normal voltage and collapsed current.

Open the **Anomalies** tab for all sessions and all panels. The headline reads 1,758 readings with an anomaly and 14,542 without; the average current is 5 mA with an anomaly and 47 mA without. The histograms show the voltage cluster in the 2,000–3,000 mV band and the low-current cluster.

> The rule survives three different sessions without retuning. That is why we trust it as a database rule and not a hand-tuned alarm.

### 7:00–10:00 — Technical (Technical presenter)

Use the ER diagram slide and the evidence slide.

1. **Pipeline (30 s):** Excel → `ingest.py` → CSV → `load_sqlite.py` → SQLite → views → dashboard. 16,300 readings, 3 sessions, 5 panels.
2. **ER diagram (60 s):** `measurement_sessions` and `panel_readings`; `type2_group_register`; `operators`, `incidents`, `incident_events`. Point out the composite keys, the foreign keys and the audit trail.
3. **SQL rule (45 s):** `LAG` and `LEAD` over each session/panel ordered by elapsed seconds; three voltages in range and the middle current below 50 mA; `flagged`, `conditions_not_met`, `not_evaluable`.
4. **Integrity (30 s):** status trigger, checks, unique constraint, foreign keys. One sentence on the injection test: the dashboard and loaders bind parameters.
5. **Evidence and team (15 s):** point at `docs/evidence.md`; the numbers are reproducible with `uv run --no-project python docs/verify_evidence.py`.

### 10:00–15:00 — Questions

Keep answers short; hand off to the owner of the area. Use the next section.

## Fallback plan

| Failure | Fallback |
| --- | --- |
| Streamlit will not start | Use the terminal worklist and `manage_incidents.py`; show the committed CSV exports (`type2_groups.csv`, `type2_readings.csv`) and the phone recording |
| Browser or port problem | Restart on another port: `uv run --with streamlit --with pandas --with plotly streamlit run dashboard_app.py --server.port 8502` |
| Database missing or corrupted | Rebuild from `data/UGUISU.xlsx` with the README rebuild commands |
| Live status change fails | Show `docs/evidence.md` and the recorded run; keep the story moving |
| Time running long | Cut use case 3 to one sentence and go straight to the ER diagram; never cut the demo and questions |

The phone recording of the last rehearsal is the backup, not a deliverable. Keep it on the presenting laptop.

## Rehearsal checklist

- [ ] Run the full 15 minutes twice.
- [ ] One run with a deliberate failure: stop Streamlit or select the wrong panel, then recover using the fallback.
- [ ] Record the last run on a phone and watch it once.
- [ ] Time each segment; the facilitator calls 1, 6 and 9 minutes.
- [ ] Test on the presentation laptop, not only the development machine.
- [ ] Reset the demo database before the fair (rehearse on a copy; keep `uguisu.db` fresh).

To reset a rehearsal database after a run:

```sh
uv run --no-project python -c "import sqlite3; db=sqlite3.connect('rehearsal.db'); db.execute('PRAGMA foreign_keys=ON'); db.execute('DELETE FROM incident_events'); db.execute('DELETE FROM incidents'); db.commit()"
uv run --no-project python manage_incidents.py --db rehearsal.db seed
```

## Likely questions

| Question | Short answer |
| --- | --- |
| Why not alarm on low current alone? | Eclipses drop current naturally, so the rule also requires three normal voltages around the low current. |
| Why does 4.66 mA repeat? | The data shows a recurring value; the physical cause needs source or spacecraft-engineering input. We do not hide it. |
| Why 25 groups but 20 incidents? | The incident register uses the validated dashboard scope: all panels in October and `+Y` in February/April. The five extra groups are tiny and unvalidated. |
| Why SQLite? | 16,300 rows, one laptop, zero server; SQLite gives strict tables, constraints and window functions, which is exactly what the project needs. |
| Why not machine learning? | The Type 2 rule is documented in the source data and explainable to an operator. ML is future work, not the course's database core. |
| How does the SQL rule work? | `LAG` and `LEAD` fetch the previous and next sample; the query checks the 5-second spacing, the three voltages and the middle current. |
| What happens at session boundaries? | Missing neighbours make the reading `not_evaluable`, so boundaries never produce false flags. |
| How do you prevent bad incident states? | A trigger only allows detected → assigned → investigating → resolved; checks require an owner and a resolution note. |
| How was AI used? | It drafted the incident schema, manager, dashboard and docs. Every claim was re-run with the evidence script; the team still has to understand and present it. |
| What would you do with more time? | Add RAAVANA, make the dashboard editable for incident updates, and test live ingestion. |
