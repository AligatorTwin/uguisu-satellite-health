# ER diagram

Rendered image: [er-diagram.png](er-diagram.png). Mermaid source: [er-diagram.mmd](er-diagram.mmd).

```mermaid
erDiagram
    measurement_sessions ||--o{ panel_readings : has
    measurement_sessions ||--o{ type2_group_register : has
    type2_group_register ||--o{ incidents : detected_as
    operators ||--o{ incidents : assigned_to
    incidents ||--o{ incident_events : logs
    operators ||--o{ incident_events : performs

    measurement_sessions {
        TEXT session_date PK
    }

    panel_readings {
        TEXT session_date PK, FK
        TEXT panel_id PK
        INTEGER elapsed_seconds PK
        REAL voltage_mv
        REAL current_ma
        REAL temperature_c
    }

    type2_group_register {
        TEXT session_date PK, FK
        TEXT panel_id PK
        INTEGER group_start_second PK
        INTEGER group_end_second
        INTEGER reading_count
        INTEGER elapsed_span_seconds
    }

    operators {
        INTEGER operator_id PK
        TEXT name
        TEXT role
    }

    incidents {
        INTEGER incident_id PK
        TEXT session_date FK
        TEXT panel_id FK
        INTEGER group_start_second FK
        TEXT severity
        TEXT status
        INTEGER assigned_to FK
        TEXT created_at
        TEXT updated_at
        TEXT resolution
    }

    incident_events {
        INTEGER event_id PK
        INTEGER incident_id FK
        TEXT event_type
        INTEGER operator_id FK
        TEXT note
        TEXT event_time
    }
```

## Tables

| Table | Purpose |
| --- | --- |
| `measurement_sessions` | One row per measurement session; the date is the primary key |
| `panel_readings` | 16,300 voltage, current and temperature readings, keyed by session, panel and elapsed second |
| `type2_group_register` | Snapshot of the detected Type 2 groups, keyed by session, panel and first flagged second |
| `operators` | Mission operator, systems engineer and mission manager |
| `incidents` | One row per validated Type 2 group, with severity, status, owner and resolution |
| `incident_events` | Audit trail for every incident status change |

## Relationships

| Relationship | Cardinality | Meaning |
| --- | --- | --- |
| `measurement_sessions` → `panel_readings` | 1 : many | A session contains readings for five panels |
| `measurement_sessions` → `type2_group_register` | 1 : many | A session can contain several detected groups |
| `type2_group_register` → `incidents` | 1 : 0..1 | A group becomes an incident when seeded into the register |
| `operators` → `incidents` | 1 : many | An operator can own several incidents |
| `incidents` → `incident_events` | 1 : many | Every status change is logged |
| `operators` → `incident_events` | 1 : many | An event records who performed the change |

## Views

The detection and dashboard views are built on top of the tables:

| View | Purpose |
| --- | --- |
| `type2_evaluation` | Every reading with its Type 2 status: `flagged`, `conditions_not_met` or `not_evaluable` |
| `type2_readings` | Flagged readings with their three timestamps, three voltages, current and group ID |
| `type2_groups` | Consecutive flagged runs with start, end, reading count and elapsed span |
| `incident_worklist` | Incidents joined to their group measurements and owner name |
| `unresolved_incidents` | Incidents whose status is not `resolved` |
| `shimo_worklist` | Unresolved critical incidents and their owner |
| `incident_summary` | Incident counts by session, status and severity |

## Keys and constraints

- `panel_readings` uses the composite primary key `(session_date, panel_id, elapsed_seconds)`. SQLite creates a unique index for it, which the dashboard queries use.
- `type2_group_register` references `measurement_sessions` and is keyed by `(session_date, panel_id, group_start_second)`.
- `incidents` references `type2_group_register` on the same three columns and references `operators` through `assigned_to`.
- `incident_events` references both `incidents` and `operators`.
- A status-transition trigger allows only `detected -> assigned -> investigating -> resolved`.
- Checks enforce an owner from `assigned` onward and a resolution note when the status is `resolved`.
