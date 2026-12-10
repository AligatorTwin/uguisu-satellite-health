"""Export Type 2 measurements for the selected UGUISU sessions and panel."""

import argparse
import csv
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

QUERY_FILE = Path(__file__).with_name("queries.sql")
CSV_COLUMNS = ("session_date", "panel_id", "elapsed_seconds", "voltage_mv", "current_ma")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="Existing SQLite database")
    parser.add_argument(
        "--session", type=date.fromisoformat, action="append", required=True,
        help="Session date in YYYY-MM-DD format. Repeat for more than one session.",
    )
    parser.add_argument("--panel", default="+Y", choices=("+X", "+Y", "+Z", "-X", "-Z"))
    parser.add_argument("--output", type=Path, required=True, help="Output CSV path")
    args = parser.parse_args()
    if args.db.resolve() == args.output.resolve():
        parser.error("Use a different path for the database and output CSV.")

    try:
        sessions = sorted({session.isoformat() for session in args.session})
        query = QUERY_FILE.read_text(encoding="utf-8")
        results = {}
        with closing(sqlite3.connect(f"{args.db.resolve().as_uri()}?mode=ro", uri=True)) as db:
            for session in sessions:
                parameters = {"session_date": session, "panel_id": args.panel}
                has_readings = db.execute(
                    "SELECT 1 FROM panel_readings "
                    "WHERE session_date = :session_date AND panel_id = :panel_id LIMIT 1",
                    parameters,
                ).fetchone()
                if not has_readings:
                    raise ValueError(f"No readings for {args.panel} on {session}")
                results[session] = db.execute(query, parameters).fetchall()

        with args.output.open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(CSV_COLUMNS)
            for readings in results.values():
                writer.writerows(readings)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"CSV export failed: {error}\n")

    for session, readings in results.items():
        print(f"{session} / {args.panel}: {len(readings):,} flagged readings")
    print(f"Wrote {sum(map(len, results.values())):,} flagged readings to {args.output}")


if __name__ == "__main__":
    main()
