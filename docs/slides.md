# Slides

Editable deck: [uguisu-pitch.pptx](uguisu-pitch.pptx). Rebuild it with `uv run --with python-pptx python docs/build_slides.py`.

Minimum for Thursday: the **ER diagram** slide and the **team and roles** slide. The live front end is the spine; keep the slides short.

## Slide 1 — Title

**UGUISU Satellite Health Monitoring**

Real CubeSat telemetry, SQL anomaly detection, incident workflow and a live dashboard

Databases 2026 · Final Project

Team: Asim Arman Erdogan · Habiba Darwish · Asmin Metin · Gülnisa Koçu · Yara Ajak · Muhammad Ajak · Muhammad Ubaid Ur Rehman

## Slide 2 — The problem

- UGUISU is a 1U CubeSat: 10 × 10 × 10 cm, five solar panels.
- One panel has a damaged cell: voltage looks normal, current collapses.
- Power is voltage × current, so the panel produces almost no power.
- Eclipses also drop current, so a simple low-current alarm false-alarms every orbit.
- The question: catch the damaged cell without drowning the operator.

## Slide 3 — The solution

```text
Excel telemetry → ingest.py → cleaned CSV → SQLite
      → SQL views (Type 2 rule) → dashboard
      → incidents: detected → assigned → investigating → resolved
```

- 16,300 readings from 3 sessions and 5 panels.
- One reproducible rule, one database, one live interface.

## Slide 4 — Live demo

Three stories, all through the front end:

1. **Shimo, mission operator:** sees 7 unresolved critical incidents, assigns one.
2. **Systems engineer:** opens `+Y`, sees the flagged voltage/current pattern and resolves the incident.
3. **Analyst:** compares panels and sessions; `+X` has zero flags, `+Y` has 553 in the same session.

## Slide 5 — ER diagram (mandatory)

![ER diagram](er-diagram-simple.png)

Full attribute diagram: [er-diagram.md](er-diagram.md).

Point out:

- `measurement_sessions` → `panel_readings` (1 : many)
- `type2_group_register` → `incidents` (1 : 0..1)
- `operators` → `incidents` (owner)
- `incidents` → `incident_events` (audit trail)

Keys: composite primary key on `(session_date, panel_id, elapsed_seconds)`; foreign keys connect the incident layer to the detected groups.

## Slide 6 — The Type 2 SQL rule

- Three consecutive samples, 5 seconds apart.
- All three voltages between 2,000 and 3,000 mV.
- Middle current below 50 mA.
- Implemented with `LAG` and `LEAD` window functions over each session/panel.
- Statuses: `flagged`, `conditions_not_met`, `not_evaluable`.
- The rule does not fire during an eclipse because the voltage window fails.

## Slide 7 — Evidence

| Result | Value |
| --- | ---: |
| Source readings | 16,300 |
| Flagged readings (full database) | 1,758 |
| Flagged readings (validated dashboard scope) | 1,743 |
| Detected groups | 25 |
| Incidents seeded | 20 |
| Critical incidents | 7 |
| Integrity checks | 4/4 pass |
| Injection test | pass |

Index proof: the dashboard query uses `sqlite_autoindex_panel_readings_1`, not a full table scan.

Reproduce with `docs/verify_evidence.py`.

## Slide 8 — Team and roles (mandatory)

| Role | Owner |
| --- | --- |
| Product owner and repository | Asim Arman Erdogan |
| Data engineering | Asmin Metin |
| SQL and anomaly validation | Habiba Darwish |
| Database and incident workflow | Muhammad Ubaid Ur Rehman |
| Dashboard and interface | Gülnisa Koçu |
| Presentation coordinator and timekeeper | Yara Ajak |
| Demo operator and Q&A support | Muhammad Ajak |

Confirm these assignments with the team before the fair.

## Slide 9 — Cut list and future work

Deliberately cut:

- Second satellite (RAAVANA) — real failure data exists, not enough time to validate.
- Machine learning — the deterministic rule is explainable and validated.
- Live telemetry ingestion — no ground-station access; the dataset is historical.
- Editable dashboard incidents — read-only v1, writes go through the CLI.
- 100,000 simulated readings — real data yields 16,300 readings and 20 incidents.

Future work:

- Add RAAVANA and the other BIRDS satellites.
- Make incident updates editable in the dashboard.
- Add live ingestion and alerting.
- Investigate the recurring 4.66 mA value with source data.

## Slide 10 — Close

- Repo: `https://github.com/AligatorTwin/uguisu-satellite-health`
- Evidence: `docs/evidence.md`
- ER diagram: `docs/er-diagram.md`
- Playbook: `docs/pitch-playbook.md`

> One real satellite, one validated rule, one database, one operator workflow.

## Speaker notes

Keep each slide under 45 seconds. The live demo owns the middle of the slot. If time is short, skip slide 9 and go straight to questions. Never skip the ER diagram or the team slide.
