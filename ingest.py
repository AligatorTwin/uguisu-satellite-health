# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl==3.1.5"]
# ///

"""Convert UGUISU panel measurements from Excel to CSV."""

import argparse
import csv
import math
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

PANEL_SUFFIXES = {"+X": "px", "+Y": "py", "+Z": "pz", "-X": "mx", "-Z": "mz"}
CSV_COLUMNS = (
    "session_date",
    "panel_id",
    "elapsed_seconds",
    "voltage_mv",
    "current_ma",
    "temperature_c",
)


def session_date(sheet_title):
    for date_format in ("%d %B %Y", "%d %b %Y"):
        try:
            return datetime.strptime(sheet_title, date_format).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"Could not read the session date from sheet {sheet_title!r}")


def numeric_cell(value, location):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{location}: expected a number, got {value!r}")
    if not math.isfinite(value):
        raise ValueError(f"{location}: expected a finite number")
    return value


def read_telemetry(workbook_path):
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    records = []
    summaries = []
    seen = set()
    try:
        for sheet in workbook.worksheets:
            date = session_date(sheet.title)
            rows = sheet.values
            columns = {name: index for index, name in enumerate(next(rows, ()))}
            panel_columns = {
                panel: (
                    f"V{suffix} (mV)",
                    f"I{suffix} (mA)",
                    f"T{suffix} (°C)",
                )
                for panel, suffix in PANEL_SUFFIXES.items()
            }
            timestamp_column = columns["Time Stamp"]
            missing_timestamps = []
            missing_values = 0
            start = len(records)

            for row_number, row in enumerate(rows, start=2):
                if all(value is None for value in row):
                    continue
                location = f"{sheet.title}, Excel row {row_number}"
                elapsed = numeric_cell(row[timestamp_column], f"{location}, Time Stamp")
                if elapsed is None:
                    missing_timestamps.append(row_number)
                    continue
                if elapsed < 0 or int(elapsed) != elapsed:
                    raise ValueError(f"{location}: expected a nonnegative whole second")
                elapsed = int(elapsed)

                for panel, fields in panel_columns.items():
                    key = (date, panel, elapsed)
                    if key in seen:
                        raise ValueError(f"{location}: duplicate measurement {key}")
                    seen.add(key)
                    measurements = [
                        numeric_cell(row[columns[field]], f"{location}, {field}")
                        for field in fields
                    ]
                    missing_values += measurements.count(None)
                    records.append((*key, *measurements))

            summaries.append(
                (sheet.title, len(records) - start, missing_timestamps, missing_values)
            )
    finally:
        workbook.close()
    return records, summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path, help="Path to UGUISU.xlsx")
    parser.add_argument("--output", type=Path, required=True, help="Output CSV path")
    args = parser.parse_args()
    if args.workbook.resolve() == args.output.resolve():
        parser.error("The output path must differ from the workbook path.")

    try:
        records, summaries = read_telemetry(args.workbook)
        with args.output.open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(CSV_COLUMNS)
            writer.writerows(records)
    except (OSError, KeyError, ValueError) as error:
        parser.exit(1, f"Import failed: {error}\n")

    print(f"Wrote {len(records):,} panel readings to {args.output}")
    for sheet, count, missing_timestamps, missing_values in summaries:
        print(f"{sheet}: {count:,} panel readings, {missing_values} blank sensor values")
        if missing_timestamps:
            row_list = ", ".join(map(str, missing_timestamps))
            print(
                f"  Skipped {len(missing_timestamps)} source rows without timestamps: {row_list}",
                file=sys.stderr,
            )


if __name__ == "__main__":
    main()
