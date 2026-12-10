"""Load cleaned UGUISU panel readings into SQLite."""

import argparse
import csv
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql")
COLUMNS = (
    "session_date",
    "panel_id",
    "elapsed_seconds",
    "voltage_mv",
    "current_ma",
    "temperature_c",
)
UPSERT = """
INSERT INTO panel_readings (
    session_date, panel_id, elapsed_seconds, voltage_mv, current_ma, temperature_c
) VALUES (?, ?, ?, ?, ?, ?)
ON CONFLICT (session_date, panel_id, elapsed_seconds) DO UPDATE SET
    voltage_mv = excluded.voltage_mv,
    current_ma = excluded.current_ma,
    temperature_c = excluded.temperature_c;
"""


def read_csv(path):
    records = []
    keys = set()
    with path.open(encoding="utf-8", newline="") as source:
        rows = csv.DictReader(source)
        if tuple(rows.fieldnames or ()) != COLUMNS:
            raise ValueError("CSV headers do not match the output of ingest.py")
        for number, row in enumerate(rows, start=2):
            try:
                if None in row or None in row.values():
                    raise ValueError("row does not match the CSV headers")
                session = date.fromisoformat(row["session_date"]).isoformat()
                key = (session, row["panel_id"], int(row["elapsed_seconds"]))
                if key in keys:
                    raise ValueError(f"duplicate measurement {key}")
                values = tuple(float(row[name]) if row[name] else None for name in COLUMNS[3:])
            except ValueError as error:
                raise ValueError(f"CSV row {number}: {error}") from error
            keys.add(key)
            records.append((*key, *values))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()
    if args.csv_file.resolve() == args.db.resolve():
        parser.error("Use a different path for the database and input CSV.")

    try:
        records = read_csv(args.csv_file)
        sessions = sorted({(record[0],) for record in records})
        with closing(sqlite3.connect(args.db)) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript(SCHEMA.read_text(encoding="utf-8"))
            with connection:
                connection.executemany(
                    "INSERT INTO measurement_sessions VALUES (?) ON CONFLICT DO NOTHING",
                    sessions,
                )
                connection.executemany(UPSERT, records)
                total = connection.execute("SELECT COUNT(*) FROM panel_readings").fetchone()[0]
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"SQLite import failed: {error}\n")

    print(f"Processed {len(records):,} CSV readings. SQLite contains {total:,} readings.")


if __name__ == "__main__":
    main()
