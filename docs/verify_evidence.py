"""Reproduce the evidence required for the final project portfolio."""

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "uguisu.db"
MALICIOUS_SESSION = "2021-04-10' OR '1'='1"
QUERY_PLAN = """
EXPLAIN QUERY PLAN
SELECT session_date, panel_id, elapsed_seconds, voltage_mv, current_ma
FROM panel_readings
WHERE session_date = '2021-04-10' AND panel_id = '+Y'
ORDER BY elapsed_seconds
"""


def print_header(title):
    print()
    print(title)
    print("-" * len(title))


def file_size(path):
    size = path.stat().st_size
    return f"{size:,} bytes ({size / 1024:.1f} KiB)"


def integrity_cases(db):
    incident = db.execute(
        "SELECT incident_id FROM incidents WHERE status = 'detected' "
        "ORDER BY incident_id LIMIT 1"
    ).fetchone()
    if incident is None:
        print("FAIL no detected incident available for the integrity demo")
        return False
    incident_id = incident[0]
    cases = [
        (
            "rejected detected -> resolved",
            f"UPDATE incidents SET status = 'resolved' WHERE incident_id = {incident_id}",
        ),
        (
            "rejected assigned without an operator",
            f"UPDATE incidents SET status = 'assigned' WHERE incident_id = {incident_id}",
        ),
        (
            "rejected duplicate incident group",
            "INSERT INTO incidents (session_date, panel_id, group_start_second, severity, status) "
            "SELECT session_date, panel_id, group_start_second, severity, status "
            f"FROM incidents WHERE incident_id = {incident_id}",
        ),
        (
            "rejected orphan incident event",
            "INSERT INTO incident_events (incident_id, event_type, note) "
            "VALUES (999, 'detected', 'orphan event')",
        ),
    ]
    passed = True
    for label, statement in cases:
        try:
            db.execute(statement)
            print(f"FAIL {label}: statement unexpectedly succeeded")
            passed = False
        except sqlite3.IntegrityError as error:
            print(f"PASS {label}: {error}")
        finally:
            db.rollback()
    return passed


def main():
    if not DB_PATH.is_file():
        print(f"Database not found: {DB_PATH}")
        return 1

    db = sqlite3.connect(DB_PATH)
    db.execute("PRAGMA foreign_keys = ON")

    print("UGUISU evidence report")
    print(f"Database: {DB_PATH.relative_to(ROOT)}")
    print(f"SQLite: {sqlite3.sqlite_version}")

    print_header("Size")
    for name in (
        "uguisu.db",
        "cleaned_uguisu.csv",
        "panel_timeseries.csv",
        "type2_readings.csv",
        "type2_groups.csv",
        "data/UGUISU.xlsx",
    ):
        path = ROOT / name
        print(f"{name:24} {file_size(path)}")

    print_header("Row counts")
    counts = [
        ("measurement_sessions", "SELECT COUNT(*) FROM measurement_sessions"),
        ("panel_readings", "SELECT COUNT(*) FROM panel_readings"),
        ("type2 groups (all panels)", "SELECT COUNT(*) FROM type2_groups"),
        (
            "flagged readings (all panels)",
            "SELECT COUNT(*) FROM type2_evaluation WHERE type2_status = 'flagged'",
        ),
        ("operators", "SELECT COUNT(*) FROM operators"),
        ("incidents", "SELECT COUNT(*) FROM incidents"),
        (
            "critical incidents",
            "SELECT COUNT(*) FROM incidents WHERE severity = 'critical'",
        ),
        ("incident events", "SELECT COUNT(*) FROM incident_events"),
    ]
    for label, statement in counts:
        print(f"{label:30} {db.execute(statement).fetchone()[0]:,}")

    print_header("Flagged readings by session and panel")
    for row in db.execute(
        "SELECT session_date, panel_id, COUNT(*) AS flagged "
        "FROM type2_evaluation WHERE type2_status = 'flagged' "
        "GROUP BY session_date, panel_id "
        "ORDER BY session_date, panel_id"
    ):
        print(f"  {row[0]}  {row[1]:2}  {row[2]:4,}")

    print_header("Index proof")
    print("Indexes on panel_readings:")
    for row in db.execute("PRAGMA index_list('panel_readings')"):
        print(f"  {row[1]} (unique={row[2]}, origin={row[3]})")
        for column in db.execute(f"PRAGMA index_info('{row[1]}')"):
            print(f"    column {column[0] + 1}: {column[2]}")
    print("Query plan:")
    for row in db.execute(QUERY_PLAN):
        print(f"  {row[3]}")

    print_header("Injection test")
    sql = (
        "SELECT COUNT(*) FROM panel_readings "
        "WHERE session_date = ? AND panel_id = ?"
    )
    injected = db.execute(sql, (MALICIOUS_SESSION, "+Y")).fetchone()[0]
    total = db.execute("SELECT COUNT(*) FROM panel_readings").fetchone()[0]
    print(f"Malicious session value: {MALICIOUS_SESSION!r}")
    print(f"Rows matched by the parameterized query: {injected}")
    print(f"Rows still in panel_readings: {total:,}")
    injection_passed = injected == 0 and total == 16300

    print_header("Integrity demo")
    integrity_passed = integrity_cases(db)

    print_header("Result")
    print(f"injection test: {'PASS' if injection_passed else 'FAIL'}")
    print(f"integrity demo: {'PASS' if integrity_passed else 'FAIL'}")
    db.close()
    return 0 if injection_passed and integrity_passed else 1


if __name__ == "__main__":
    sys.exit(main())
