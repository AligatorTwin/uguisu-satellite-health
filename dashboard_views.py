"""View helpers for the UGUISU dashboard."""

import html
import json
from pathlib import Path

import streamlit as st

from dashboard_charts import make_scatter_figure, make_time_figure
from dashboard_data import (
    PANELS,
    display_panel,
    filter_readings,
    format_mmss,
    groups_for,
    session_label,
)

BASE_DIR = Path(__file__).resolve().parent


def inject_css():
    css = (BASE_DIR / "dashboard.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def build_overview_html(readings, sessions):
    data = {"panels": list(PANELS), "sessions": []}
    for session in sessions:
        sdf = readings[readings.session_date == session]
        session_data = {"date": session, "label": session_label(session), "panels": {}}
        for panel in PANELS:
            pdf = sdf[sdf.panel_id == panel].sort_values("elapsed_seconds")
            points = []
            for row in pdf.itertuples():
                if row.type2_status == "flagged":
                    code = 1
                elif row.voltage_mv > 4000:
                    code = 0
                else:
                    code = 2
                points.append([
                    int(row.elapsed_seconds),
                    int(round(row.voltage_mv)),
                    code,
                    round(float(row.current_ma or 0), 1),
                ])
            session_data["panels"][panel] = points
        data["sessions"].append(session_data)
    json_data = json.dumps(data, separators=(",", ":"))
    css = (BASE_DIR / "overview_component.css").read_text(encoding="utf-8")
    script = (BASE_DIR / "overview_component.js").read_text(encoding="utf-8").replace("__DATA__", json_data)
    shell = (BASE_DIR / "overview_component.html").read_text(encoding="utf-8")
    return shell.replace("__CSS__", css).replace("__SCRIPT__", script)


def render_overview(readings, sessions):
    st.iframe(build_overview_html(readings, sessions), height=720)


def inline_controls(specs):
    weights = []
    for _, _, _, _, weight in specs:
        weights.extend([0.55, weight])
    cols = st.columns(weights, gap="small", vertical_alignment="center")
    values = []
    for index, (label, options, key, default, _) in enumerate(specs):
        with cols[index * 2]:
            st.markdown(
                f'<div class="ug-inline-label">{html.escape(label)}</div>',
                unsafe_allow_html=True,
            )
        with cols[index * 2 + 1]:
            value = st.segmented_control(
                label,
                options,
                key=key,
                default=default,
                label_visibility="collapsed",
            )
            values.append(value if value is not None else default)
    return values


def interval_groups(groups, session, panel=None):
    out = groups_for(groups, session, panel)
    return list(zip(out.start_second.tolist(), out.end_second.tolist()))


def time_rows_for_single_panel(readings, groups, session, panel):
    df = filter_readings(readings, [session], panel).sort_values("elapsed_seconds")
    intervals = interval_groups(groups, session, panel)
    return [
        {
            "title": "Voltage",
            "df": df,
            "metric": "voltage_mv",
            "unit": "mV",
            "number_format": ",.0f",
            "y_range": [0, 6000],
            "y_ticks": [0, 2000, 4000, 6000],
            "groups": intervals,
            "band": (2000, 3000),
        },
        {
            "title": "Current",
            "df": df,
            "metric": "current_ma",
            "unit": "mA",
            "number_format": ",.0f",
            "y_range": [0, 600],
            "y_ticks": [0, 200, 400, 600],
            "groups": intervals,
        },
        {
            "title": "Temperature",
            "df": df,
            "metric": "temperature_c",
            "unit": "\u00b0C",
            "number_format": ",.1f",
            "y_range": [-40, 50],
            "y_ticks": [-40, 0, 40],
            "groups": intervals,
        },
    ]


def render_overtime(readings, groups, sessions):
    session_labels = [session_label(item) for item in sessions]
    current_panel = st.session_state.get("ot_panel", "+Y")
    specs = [
        ("Session", session_labels, "ot_session", session_labels[0], 1.65),
        ("Panel", ["All"] + list(PANELS), "ot_panel", "+Y", 1.85),
    ]
    if current_panel == "All":
        specs.append(("Show", ["Voltage", "Current", "Temperature"], "ot_show", "Voltage", 1.3))
    values = inline_controls(specs)
    session_value = values[0]
    panel_value = values[1]
    show_value = values[2] if len(values) > 2 else "Voltage"
    session = sessions[session_labels.index(session_value)]

    st.markdown(
        '<div style="margin-top: 6px;"><h2 class="ug-lead">Voltage, current and temperature over time</h2>'
        '<p class="ug-muted">Orange parts are detected anomalies. 1,000 mV is 1 volt.</p></div>',
        unsafe_allow_html=True,
    )
    legend = (
        '<div class="ug-legend"><span><i class="ug-key normal"></i>No anomaly</span>'
        '<span><i class="ug-key flag"></i>Anomaly</span>'
        '<span><i class="ug-key box"></i>2,000–3,000 mV, the range the rule looks for</span></div>'
    )

    with st.container(border=True):
        if panel_value == "All":
            metric_map = {
                "Voltage": ("voltage_mv", "Voltage", "mV", [0, 6000], [0, 2000, 4000, 6000], ",.0f", (2000, 3000)),
                "Current": ("current_ma", "Current", "mA", [0, 600], [0, 200, 400, 600], ",.0f", None),
                "Temperature": ("temperature_c", "Temperature", "°C", [-40, 50], [-40, 0, 40], ",.1f", None),
            }
            column, metric_title, unit, y_range, y_ticks, number_format, band = metric_map[show_value]
            rows = []
            for panel in PANELS:
                df = filter_readings(readings, [session], panel).sort_values("elapsed_seconds")
                rows.append(
                    {
                        "title": display_panel(panel),
                        "df": df,
                        "metric": column,
                        "unit": unit,
                        "number_format": number_format,
                        "y_range": y_range,
                        "y_ticks": y_ticks,
                        "groups": interval_groups(groups, session, panel),
                        "band": band,
                    }
                )
            title = f"{metric_title} of all panels, {session_value}"
            height = 760
        else:
            rows = time_rows_for_single_panel(readings, groups, session, panel_value)
            title = f"Panel {display_panel(panel_value)}, {session_value}"
            height = 660
        st.markdown(
            f'<h2>{html.escape(title)}</h2>'
            '<p class="ug-muted">Drag across the chart to zoom in.</p>'
            + legend,
            unsafe_allow_html=True,
        )
        fig = make_time_figure(rows, height)
        st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})

    df = filter_readings(readings, [session], panel_value)
    render_overtime_scatter(df, panel_value)
    render_overtime_notes(groups, session, panel_value)


def render_overtime_scatter(df, panel_value):
    scatter_title = (
        "Voltage and current together"
        if panel_value == "All"
        else f"Voltage and current of {display_panel(panel_value)}"
    )
    with st.container(border=True):
        left, right = st.columns([1.1, 0.9], gap="large")
        with left:
            st.markdown(
                f'<h2>{html.escape(scatter_title)}</h2>'
                '<p class="ug-muted">Each dot is one reading. The box is the area where the rule finds anomalies.</p>',
                unsafe_allow_html=True,
            )
            if df.empty:
                st.info("No readings for this selection.")
            else:
                fig = make_scatter_figure(df)
                st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
        with right:
            st.markdown(
                """
                <h2>When is a reading an anomaly?</h2>
                <p class="ug-muted">All three must be true (the project calls it the "Type 2" rule):</p>
                <ul class="ug-muted" style="padding-left: 18px; margin: 8px 0 0;">
                  <li>The readings before and after are exactly 5 seconds away.</li>
                  <li>All three voltages are between 2,000 and 3,000 mV.</li>
                  <li>The current of the middle reading is below 50 mA.</li>
                </ul>
                """,
                unsafe_allow_html=True,
            )


def render_overtime_notes(groups, session, panel_value):
    gdf = groups_for(groups, session, panel_value)
    with st.expander("All anomaly times and notes about the data"):
        if gdf.empty:
            st.info("No anomaly groups for this selection.")
        else:
            table_rows = []
            for row in gdf.itertuples():
                table_rows.append(
                    "<tr>"
                    f"<td>{html.escape(session_label(row.session_date))}</td>"
                    f"<td>{html.escape(display_panel(row.panel_id))}</td>"
                    f"<td>{format_mmss(row.start_second)}</td>"
                    f"<td>{format_mmss(row.end_second)}</td>"
                    f"<td>{int(row.reading_count):,}</td>"
                    f"<td>{int(row.elapsed_span_seconds):,} s</td>"
                    "</tr>"
                )
            st.markdown(
                '<div class="ug-table-wrap"><table class="ug-table">'
                "<thead><tr><th>Session</th><th>Panel</th><th>Start</th><th>End</th>"
                "<th>Readings</th><th>Span</th></tr></thead>"
                f"<tbody>{''.join(table_rows)}</tbody></table></div>",
                unsafe_allow_html=True,
            )
        st.markdown(
            """
            <p class="ug-muted" style="margin-top: 14px;">An anomaly is a suspicious reading. It doesn't prove a fault or explain its cause.
            The first and last reading of each panel can't be checked because a neighbour is missing.
            Ten rows from 10 April 2021 had no time and were left out. The dataset has no −Y panel.
            The data doesn't say when the satellite was in the dark; we assume it when all panels are low at once.
            Source: UGUISU.xlsx, BIRDS Open Source EPS dataset.</p>
            """,
            unsafe_allow_html=True,
        )
