"""UGUISU dashboard entry point."""

import sqlite3

import pandas as pd
import streamlit as st

from dashboard_data import DB_PATH, VIEWS, load_all

HEADER_HTML = """
<div class="ug-header">
  <svg viewBox="0 0 32 32" aria-hidden="true">
    <path fill="#6aaef5" d="M16 2 28 9 16 16 4 9z"/>
    <path fill="#338ced" d="M3.5 10.5 15.3 17.3V30.5L3.5 23.7z"/>
    <path fill="#f0702c" d="M28.5 10.5 16.7 17.3V30.5L28.5 23.7z"/>
  </svg>
  <h1>UGUISU Dashboard</h1>
</div>
"""


def main():
    st.set_page_config(
        page_title="UGUISU Dashboard",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    try:
        from dashboard_views import inject_css, render_overview, render_overtime
        from dashboard_views_extra import (
            render_anomalies,
            render_incidents,
            render_library,
            render_notes,
            render_sessions,
        )
    except ImportError:
        st.error(
            "Plotly is required. Run: uv run --with streamlit --with pandas "
            "--with plotly streamlit run dashboard_app.py"
        )
        st.stop()

    inject_css()
    if not DB_PATH.is_file():
        st.error(f"Database not found: {DB_PATH}")
        st.stop()
    try:
        readings, groups, incidents, sessions = load_all()
    except (OSError, sqlite3.Error, pd.errors.DatabaseError) as error:
        st.error(f"Could not read {DB_PATH.name}: {error}")
        st.stop()
    if not sessions:
        st.error("The database does not contain any measurement sessions.")
        st.stop()

    header_column, view_column = st.columns([2.2, 1], vertical_alignment="center")
    with header_column:
        st.markdown(HEADER_HTML, unsafe_allow_html=True)
    with view_column:
        view = st.segmented_control(
            "View",
            VIEWS,
            default="Overview",
            key="view",
            label_visibility="collapsed",
        )
        view = view or "Overview"

    if view == "Overview":
        render_overview(readings, sessions)
    elif view == "Over time":
        render_overtime(readings, groups, sessions)
    elif view == "Anomalies":
        render_anomalies(readings, groups, sessions)
    elif view == "Sessions":
        render_sessions(readings, groups, sessions)
    elif view == "Incidents":
        render_incidents(readings, groups, incidents)
    elif view == "Library":
        render_library()
    render_notes()


if __name__ == "__main__":
    main()
