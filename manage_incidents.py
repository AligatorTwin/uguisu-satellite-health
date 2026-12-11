"""Seed Type 2 groups as incidents and manage the incident workflow."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

SCHEMA = Path(__file__).with_name("incidents.sql")
DASHBOARD = Path(__file__).with_name("dashboard.sql")
CRITICAL_READING_COUNT = 50
SCOPE = ("2020-10-23", "+Y", "2021-02-13", "2021-04-10")
SCOPE_PARAMETERS = {
    "all_panels_session": SCOPE[0],
    "focus_panel": SCOPE[1],
    "focus_session_a": SCOPE[2],
    "focus_session_b": SCOPE[3],
    "critical_readings": CRITICAL_READING_COUNT,
}
STATUS_ORDER = ("detected", "assigned", "investigating", "resolved")


def connect(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys = ON")
    db.row_factory = sqlite3.Row
    return db


def install(db, path):
    db.executescript(path.read_text(encoding="utf-8"))


def fetch_incident(db, incident_id):
    incident = db.execute(
        "SELECT incident_id, status, assigned_to, assigned_to_name, severity "
        "FROM incident_worklist WHERE incident_id = ?",
        (incident_id,),
    ).fetchone()
    if incident is None:
        raise ValueError(f"incident {incident_id} does not exist")
    return incident


def fetch_operator_id(db, name):
    row = db.execute(
        "SELECT operator_id FROM operators WHERE name = ?", (name,)
    ).fetchone()
    if row is None:
        raise ValueError(f"unknown operator {name!r}")
    return row[0]


def log_event(db, incident_id, event_type, operator=None, note=None):
    db.execute(
        "INSERT INTO incident_events (incident_id, event_type, operator_id, note) "
        "VALUES (?, ?, ?, ?)",
        (incident_id, event_type, operator, note),
    )


def seed(db):
    install(db, DASHBOARD)
    install(db, SCHEMA)
    with db:
        db.execute(
            """
            INSERT INTO type2_group_register (
                session_date, panel_id, group_start_second,
                group_end_second, reading_count, elapsed_span_seconds
            )
            SELECT session_date, panel_id, start_second,
                   end_second, reading_count, elapsed_span_seconds
            FROM type2_groups
            WHERE 1
            ON CONFLICT (session_date, panel_id, group_start_second) DO UPDATE SET
                group_end_second = excluded.group_end_second,
                reading_count = excluded.reading_count,
                elapsed_span_seconds = excluded.elapsed_span_seconds
            """
        )
        db.execute(
            """
            INSERT INTO incidents (
                session_date, panel_id, group_start_second, severity, status
            )
            SELECT
                g.session_date,
                g.panel_id,
                g.group_start_second,
                CASE
                    WHEN g.reading_count >= :critical_readings THEN 'critical'
                    ELSE 'warning'
                END,
                'detected'
            FROM type2_group_register AS g
            WHERE (
                    g.session_date = :all_panels_session
                    OR (
                        g.panel_id = :focus_panel
                        AND g.session_date IN (:focus_session_a, :focus_session_b)
                    )
                )
              AND NOT EXISTS (
                    SELECT 1
                    FROM incidents AS i
                    WHERE i.session_date = g.session_date
                      AND i.panel_id = g.panel_id
                      AND i.group_start_second = g.group_start_second
                )
            """,
            SCOPE_PARAMETERS,
        )
        db.execute(
            """
            INSERT INTO incident_events (incident_id, event_type, note)
            SELECT i.incident_id, 'detected', 'Type 2 group detected'
            FROM incidents AS i
            WHERE NOT EXISTS (
                SELECT 1
                FROM incident_events AS e
                WHERE e.incident_id = i.incident_id
                  AND e.event_type = 'detected'
            )
            """
        )

    registered = db.execute("SELECT COUNT(*) FROM type2_group_register").fetchone()[0]
    incidents = db.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
    critical = db.execute(
        "SELECT COUNT(*) FROM incidents WHERE severity = 'critical'"
    ).fetchone()[0]
    print(
        f"Registered {registered} Type 2 groups; "
        f"database contains {incidents} incidents ({critical} critical)."
    )


def list_incidents(db, args):
    conditions = []
    parameters = []
    if args.status:
        conditions.append("status = ?")
        parameters.append(args.status)
    if args.severity:
        conditions.append("severity = ?")
        parameters.append(args.severity)
    if args.owner:
        conditions.append("COALESCE(assigned_to_name, 'unassigned') = ?")
        parameters.append(args.owner)
    query = (
        "SELECT incident_id, session_date, panel_id, group_start_second, reading_count, "
        "severity, status, COALESCE(assigned_to_name, 'unassigned') AS owner "
        "FROM incident_worklist"
    )
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY incident_id"

    rows = db.execute(query, parameters).fetchall()
    if not rows:
        print("No incidents match the filter.")
        return

    print(
        f"{'id':>3}  {'session':10}  {'panel':5}  {'start':>6}  {'reads':>5}  "
        f"{'severity':8}  {'status':13}  owner"
    )
    for row in rows:
        print(
            f"{row['incident_id']:>3}  {row['session_date']:10}  {row['panel_id']:5}  "
            f"{row['group_start_second']:>6}  {row['reading_count']:>5}  "
            f"{row['severity']:8}  {row['status']:13}  {row['owner']}"
        )


def show_worklist(db):
    rows = db.execute("SELECT * FROM shimo_worklist").fetchall()
    if not rows:
        print("Shimo has no unresolved critical incidents.")
        return

    print("Shimo's unresolved critical incidents")
    print(
        f"{'id':>3}  {'session':10}  {'panel':5}  {'start':>6}  {'reads':>5}  "
        f"{'status':13}  owner"
    )
    for row in rows:
        print(
            f"{row['incident_id']:>3}  {row['session_date']:10}  {row['panel_id']:5}  "
            f"{row['group_start_second']:>6}  {row['reading_count']:>5}  "
            f"{row['status']:13}  {row['owner']}"
        )


def assign(db, incident_id, name):
    incident = fetch_incident(db, incident_id)
    if incident["status"] == "resolved":
        raise ValueError("a resolved incident cannot be reassigned")
    assigned_to = fetch_operator_id(db, name)
    with db:
        if incident["status"] == "detected":
            db.execute(
                "UPDATE incidents SET status = 'assigned', assigned_to = ?, "
                "updated_at = datetime('now') WHERE incident_id = ?",
                (assigned_to, incident_id),
            )
            log_event(db, incident_id, "assigned", assigned_to, f"Assigned to {name}")
        else:
            db.execute(
                "UPDATE incidents SET assigned_to = ?, updated_at = datetime('now') "
                "WHERE incident_id = ?",
                (assigned_to, incident_id),
            )
            log_event(db, incident_id, "assigned", assigned_to, f"Reassigned to {name}")
    status = fetch_incident(db, incident_id)["status"]
    print(f"Incident {incident_id} assigned to {name} (status: {status}).")


def start(db, incident_id, name=None):
    incident = fetch_incident(db, incident_id)
    if incident["status"] != "assigned":
        raise ValueError("only an assigned incident can start investigation")
    actor = fetch_operator_id(db, name) if name else incident["assigned_to"]
    with db:
        db.execute(
            "UPDATE incidents SET status = 'investigating', updated_at = datetime('now') "
            "WHERE incident_id = ?",
            (incident_id,),
        )
        log_event(db, incident_id, "investigating", actor, "Investigation started")
    print(f"Incident {incident_id} is now investigating.")


def resolve(db, incident_id, note, name=None):
    incident = fetch_incident(db, incident_id)
    if incident["status"] != "investigating":
        raise ValueError("only an investigating incident can be resolved")
    if not note.strip():
        raise ValueError("a resolution note is required")
    actor = fetch_operator_id(db, name) if name else incident["assigned_to"]
    with db:
        db.execute(
            "UPDATE incidents SET status = 'resolved', resolution = ?, "
            "updated_at = datetime('now') WHERE incident_id = ?",
            (note.strip(), incident_id),
        )
        log_event(db, incident_id, "resolved", actor, note.strip())
    print(f"Incident {incident_id} resolved.")


def show(db, incident_id):
    row = db.execute(
        "SELECT * FROM incident_worklist WHERE incident_id = ?", (incident_id,)
    ).fetchone()
    if row is None:
        raise ValueError(f"incident {incident_id} does not exist")

    print(f"Incident {row['incident_id']}")
    print(f"  session     {row['session_date']}")
    print(f"  panel       {row['panel_id']}")
    print(
        f"  group       {row['group_start_second']} - {row['group_end_second']} s "
        f"({row['reading_count']} readings)"
    )
    print(f"  severity    {row['severity']}")
    print(f"  status      {row['status']}")
    print(f"  owner       {row['assigned_to_name'] or 'unassigned'}")
    print(f"  created     {row['created_at']}")
    print(f"  updated     {row['updated_at']}")
    if row["resolution"]:
        print(f"  resolution  {row['resolution']}")

    events = db.execute(
        "SELECT e.event_time, e.event_type, COALESCE(o.name, 'system'), e.note "
        "FROM incident_events AS e "
        "LEFT JOIN operators AS o ON o.operator_id = e.operator_id "
        "WHERE e.incident_id = ? ORDER BY e.event_id",
        (incident_id,),
    ).fetchall()
    print("  events:")
    for event in events:
        note = f" - {event[3]}" if event[3] else ""
        print(f"    {event[0]}  {event[1]:13}  {event[2]}{note}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="SQLite database from load_sqlite.py")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("seed", help="Install the incident schema and create incidents from Type 2 groups")

    list_parser = subparsers.add_parser("list", help="List incidents")
    list_parser.add_argument("--status", choices=STATUS_ORDER)
    list_parser.add_argument("--severity", choices=("critical", "warning"))
    list_parser.add_argument("--owner")

    subparsers.add_parser("worklist", help="Show Shimo's unresolved critical incidents")

    assign_parser = subparsers.add_parser("assign", help="Assign an incident to an operator")
    assign_parser.add_argument("incident_id", type=int)
    assign_parser.add_argument("--operator", required=True)

    start_parser = subparsers.add_parser("start", help="Start investigating an assigned incident")
    start_parser.add_argument("incident_id", type=int)
    start_parser.add_argument("--operator")

    resolve_parser = subparsers.add_parser("resolve", help="Resolve an investigating incident")
    resolve_parser.add_argument("incident_id", type=int)
    resolve_parser.add_argument("--note", required=True)
    resolve_parser.add_argument("--operator")

    show_parser = subparsers.add_parser("show", help="Show one incident and its event log")
    show_parser.add_argument("incident_id", type=int)

    args = parser.parse_args()
    if not args.db.is_file():
        parser.error("Provide an existing SQLite database from load_sqlite.py.")

    try:
        with closing(connect(args.db)) as db:
            if args.command == "seed":
                seed(db)
                return
            install(db, SCHEMA)
            if args.command == "list":
                list_incidents(db, args)
            elif args.command == "worklist":
                show_worklist(db)
            elif args.command == "assign":
                assign(db, args.incident_id, args.operator)
            elif args.command == "start":
                start(db, args.incident_id, args.operator)
            elif args.command == "resolve":
                resolve(db, args.incident_id, args.note, args.operator)
            elif args.command == "show":
                show(db, args.incident_id)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"Incident command failed: {error}\n")


if __name__ == "__main__":
    main()
