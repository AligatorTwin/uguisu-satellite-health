"""Data loading and shared helpers for the UGUISU dashboard."""

import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DEFAULT_DB = Path(__file__).with_name("uguisu.db")
DB_PATH = Path(os.environ.get("UGUISU_DB", DEFAULT_DB))
PANELS = ("+X", "-X", "+Y", "+Z", "-Z")
VIEWS = ("Overview", "Over time", "Anomalies", "Sessions", "Incidents", "Library")
SESSION_LABELS = {
    "2020-10-23": "23 Oct 2020",
    "2021-02-13": "13 Feb 2021",
    "2021-04-10": "10 Apr 2021",
}
FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"
COLORS = {
    "page": "#0b0e13",
    "surface": "#161a21",
    "ink": "#eef1f5",
    "ink2": "#a3abb9",
    "grid": "#282e38",
    "axis": "#4a5260",
    "track": "#1f242d",
    "normal": "#338ced",
    "flag": "#f0702c",
    "low": "#465062",
    "wash": "rgba(240, 112, 44, 0.14)",
    "band": "rgba(255, 255, 255, 0.06)",
    "purple": "#a78bfa",
}


def read_query(query, parameters=()):
    uri = f"{DB_PATH.resolve().as_uri()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as db:
        return pd.read_sql_query(query, db, params=parameters)


@st.cache_data
def load_all():
    readings = read_query(
        "SELECT session_date, panel_id, elapsed_seconds, voltage_mv, current_ma, "
        "temperature_c, type2_status FROM type2_evaluation "
        "ORDER BY session_date, panel_id, elapsed_seconds"
    )
    groups = read_query(
        "SELECT session_date, panel_id, group_id, start_second, end_second, "
        "reading_count, elapsed_span_seconds FROM type2_groups "
        "ORDER BY session_date, start_second"
    )
    incidents = read_query(
        "SELECT incident_id, session_date, panel_id, group_start_second, group_end_second, "
        "reading_count, severity, status, COALESCE(assigned_to_name, 'unassigned') AS assigned_to_name, "
        "resolution FROM incident_worklist ORDER BY incident_id"
    )
    sessions = read_query(
        "SELECT session_date FROM measurement_sessions ORDER BY session_date"
    )["session_date"].tolist()
    return readings, groups, incidents, sessions


def session_label(session):
    return SESSION_LABELS.get(session, session)


def format_mmss(seconds):
    total = int(round(float(seconds)))
    return f"{total // 60}:{total % 60:02d}"


def display_panel(panel):
    return panel.replace("-", "\u2212")


def pretty_number(value, decimals=0):
    text = f"{value:,.{decimals}f}"
    if text.startswith("-"):
        text = "\u2212" + text[1:]
    return text


def filter_readings(readings, sessions, panel=None):
    df = readings[readings.session_date.isin(sessions)]
    if panel and panel != "All":
        df = df[df.panel_id == panel]
    return df


def groups_for(groups, session, panel=None):
    out = groups[groups.session_date == session]
    if panel and panel != "All":
        out = out[out.panel_id == panel]
    return out


def format_anomaly_totals(readings, groups, sessions):
    rows = []
    for session in sessions:
        sdf = readings[readings.session_date == session]
        sgroups = groups[groups.session_date == session]
        total = len(sdf)
        flagged = int(sdf.type2_status.eq("flagged").sum())
        share = flagged / total * 100 if total else 0
        panel_counts = sdf[sdf.type2_status.eq("flagged")].groupby("panel_id").size().to_dict()
        longest = int(sgroups.elapsed_span_seconds.max()) if not sgroups.empty else 0
        rows.append(
            {
                "session": session,
                "label": session_label(session),
                "total": total,
                "flagged": flagged,
                "share": share,
                "by_panel": panel_counts,
                "groups": len(sgroups),
                "longest": longest,
            }
        )
    return rows
