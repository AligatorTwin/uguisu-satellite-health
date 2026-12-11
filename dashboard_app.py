"""Simple UGUISU telemetry and incident dashboard."""

import os
import sqlite3
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DEFAULT_DB = Path(__file__).with_name("uguisu.db")
DB_PATH = Path(os.environ.get("UGUISU_DB", DEFAULT_DB))
PANELS = ("+Y", "+X", "+Z", "-X", "-Z")


def read_query(query, parameters=()):
    uri = f"{DB_PATH.resolve().as_uri()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as db:
        return pd.read_sql_query(query, db, params=parameters)


@st.cache_data
def load_sessions():
    return read_query(
        "SELECT session_date FROM measurement_sessions ORDER BY session_date"
    )["session_date"].tolist()


def load_telemetry(session, panel):
    return read_query(
        "SELECT elapsed_seconds, voltage_mv, current_ma, temperature_c, type2_status "
        "FROM type2_evaluation "
        "WHERE session_date = ? AND panel_id = ? "
        "ORDER BY elapsed_seconds",
        (session, panel),
    )


def load_groups(session, panel):
    return read_query(
        "SELECT group_id, start_second, end_second, reading_count, elapsed_span_seconds "
        "FROM type2_groups "
        "WHERE session_date = ? AND panel_id = ? "
        "ORDER BY start_second",
        (session, panel),
    )


def load_incidents(session, panel, show_all):
    query = (
        "SELECT incident_id, session_date, panel_id, group_start_second, group_end_second, "
        "reading_count, severity, status, assigned_to_name, resolution "
        "FROM incident_worklist"
    )
    parameters = ()
    if not show_all:
        query += " WHERE session_date = ? AND panel_id = ?"
        parameters = (session, panel)
    query += " ORDER BY incident_id"
    return read_query(query, parameters)


def telemetry_chart(frame, field, title, unit, color):
    base = alt.Chart(frame).encode(
        x=alt.X("elapsed_seconds", title="Elapsed time (s)"),
        y=alt.Y(field, title=f"{title} ({unit})", scale=alt.Scale(zero=False)),
    )
    line = base.mark_line(color=color)
    flagged = base.transform_filter(
        alt.datum.type2_status == "flagged"
    ).mark_point(color="#e45756", filled=True, size=25)
    return (line + flagged).properties(height=280)


def main():
    st.set_page_config(page_title="UGUISU telemetry", layout="wide")

    if not DB_PATH.is_file():
        st.error(f"Database not found: {DB_PATH}")
        st.stop()
    try:
        sessions = load_sessions()
    except (OSError, sqlite3.Error, pd.errors.DatabaseError) as error:
        st.error(f"Could not read {DB_PATH.name}: {error}")
        st.stop()
    if not sessions:
        st.error("The database does not contain any measurement sessions.")
        st.stop()

    st.sidebar.title("UGUISU dashboard")
    session = st.sidebar.selectbox("Session", sessions)
    panel = st.sidebar.selectbox("Solar panel", PANELS)
    st.sidebar.caption(f"Database: {DB_PATH.name}")

    frame = load_telemetry(session, panel)
    groups = load_groups(session, panel)
    selected_incidents = load_incidents(session, panel, show_all=False)

    flagged = int((frame["type2_status"] == "flagged").sum())
    open_incidents = int((selected_incidents["status"] != "resolved").sum())

    st.title("UGUISU satellite health")
    st.caption(
        "Type 2 rule: three consecutive voltages between 2000 and 3000 mV "
        "with the middle current below 50 mA."
    )

    columns = st.columns(4)
    columns[0].metric("Readings", f"{len(frame):,}")
    columns[1].metric("Type 2 flagged", f"{flagged:,}")
    columns[2].metric("Flagged groups", f"{len(groups):,}")
    columns[3].metric("Open incidents", f"{open_incidents:,}")

    telemetry_tab, groups_tab, incidents_tab = st.tabs(
        ["Telemetry", "Type 2 groups", "Incidents"]
    )

    with telemetry_tab:
        st.subheader(f"{panel} on {session}")
        st.altair_chart(
            telemetry_chart(frame, "voltage_mv", "Voltage", "mV", "#4c78a8"),
            width="stretch",
        )
        st.altair_chart(
            telemetry_chart(frame, "current_ma", "Current", "mA", "#54a24b"),
            width="stretch",
        )
        with st.expander("Temperature"):
            st.altair_chart(
                telemetry_chart(frame, "temperature_c", "Temperature", "°C", "#eeca3b"),
                width="stretch",
            )
        st.caption("Red points are readings flagged by the Type 2 rule.")
        with st.expander(f"Flagged readings ({flagged:,})"):
            flagged_frame = frame[frame["type2_status"] == "flagged"]
            st.dataframe(
                flagged_frame[
                    ["elapsed_seconds", "voltage_mv", "current_ma", "temperature_c"]
                ].rename(
                    columns={
                        "elapsed_seconds": "Elapsed (s)",
                        "voltage_mv": "Voltage (mV)",
                        "current_ma": "Current (mA)",
                        "temperature_c": "Temperature (°C)",
                    }
                ),
                hide_index=True,
                width="stretch",
            )

    with groups_tab:
        st.subheader("Consecutive flagged groups")
        if groups.empty:
            st.info("No Type 2 groups for this session and panel.")
        else:
            st.dataframe(
                groups.rename(
                    columns={
                        "group_id": "Group",
                        "start_second": "Start (s)",
                        "end_second": "End (s)",
                        "reading_count": "Readings",
                        "elapsed_span_seconds": "Span (s)",
                    }
                ),
                hide_index=True,
                width="stretch",
            )

    with incidents_tab:
        show_all = st.checkbox("Show incidents for all sessions and panels")
        incident_frame = load_incidents(session, panel, show_all=show_all)
        st.subheader("Incident worklist")
        if incident_frame.empty:
            st.info("No incidents for this selection.")
        else:
            st.dataframe(
                incident_frame.rename(
                    columns={
                        "incident_id": "ID",
                        "session_date": "Session",
                        "panel_id": "Panel",
                        "group_start_second": "Group start (s)",
                        "group_end_second": "Group end (s)",
                        "reading_count": "Readings",
                        "severity": "Severity",
                        "status": "Status",
                        "assigned_to_name": "Owner",
                        "resolution": "Resolution",
                    }
                ),
                hide_index=True,
                width="stretch",
            )
        st.caption(
            "Update incidents with manage_incidents.py: assign, start, resolve."
        )


if __name__ == "__main__":
    main()
