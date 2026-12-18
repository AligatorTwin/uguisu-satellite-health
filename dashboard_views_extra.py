"""Additional views for the UGUISU dashboard."""

import html
from pathlib import Path

import streamlit as st

from dashboard_charts import make_hist_figure, make_time_figure
from dashboard_data import (
    PANELS,
    display_panel,
    filter_readings,
    format_anomaly_totals,
    format_mmss,
    pretty_number,
    session_label,
)
from dashboard_views import inline_controls, interval_groups


def stat_card(title, with_value, without_value, with_text, without_text):
    max_value = max(abs(with_value), abs(without_value)) or 1
    with_width = abs(with_value) / max_value * 100
    without_width = abs(without_value) / max_value * 100
    return (
        '<div class="ug-card" style="height: 100%;">'
        f"<h3>{html.escape(title)}</h3>"
        f'<div class="ug-pair"><span>With anomaly</span><b>{html.escape(with_text)}</b></div>'
        f'<div class="ug-ratio"><i style="width:{with_width:.0f}%;background:var(--flag);"></i></div>'
        f'<div class="ug-pair"><span>Without anomaly</span><b>{html.escape(without_text)}</b></div>'
        f'<div class="ug-ratio"><i style="width:{without_width:.0f}%;background:var(--purple);"></i></div>'
        "</div>"
    )


def render_anomalies(readings, groups, sessions):
    session_labels = [session_label(item) for item in sessions]
    values = inline_controls(
        [
            ("Session", ["All three"] + session_labels, "an_session", "All three", 1.9),
            ("Panel", ["All"] + list(PANELS), "an_panel", "All", 1.9),
        ]
    )
    selected_sessions = sessions if values[0] == "All three" else [sessions[session_labels.index(values[0])]]
    panel_value = values[1]
    df = filter_readings(readings, selected_sessions, panel_value)
    flagged = df["type2_status"].eq("flagged")
    with_df = df[flagged]
    without_df = df[~flagged]
    avg_i_with = with_df.current_ma.mean() if len(with_df) else 0
    avg_i_without = without_df.current_ma.mean() if len(without_df) else 0
    st.markdown(
        f'<h2 class="ug-lead">Readings with an anomaly average {pretty_number(avg_i_with)} mA. '
        f'Readings without one average {pretty_number(avg_i_without)} mA.</h2>'
        f'<p class="ug-muted">{len(with_df):,} readings with an anomaly, {len(without_df):,} without. '
        '"Without" also includes the dark times, when every panel is low.</p>',
        unsafe_allow_html=True,
    )
    avg_v_with = with_df.voltage_mv.mean() / 1000 if len(with_df) else 0
    avg_v_without = without_df.voltage_mv.mean() / 1000 if len(without_df) else 0
    avg_t_with = with_df.temperature_c.mean() if len(with_df) else 0
    avg_t_without = without_df.temperature_c.mean() if len(without_df) else 0
    cards = [
        (
            "Average voltage",
            avg_v_with,
            avg_v_without,
            f"{avg_v_with:.1f} V",
            f"{avg_v_without:.1f} V",
        ),
        (
            "Average current",
            avg_i_with,
            avg_i_without,
            f"{avg_i_with:.0f} mA",
            f"{avg_i_without:.0f} mA",
        ),
        (
            "Average temperature",
            avg_t_with,
            avg_t_without,
            f"{pretty_number(avg_t_with, 1)} °C",
            f"{pretty_number(avg_t_without, 1)} °C",
        ),
    ]
    columns = st.columns(3, gap="medium")
    for column, card in zip(columns, cards):
        with column:
            st.markdown(stat_card(*card), unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown(
            '<h2>How the readings are spread</h2>'
            '<p class="ug-muted">Taller bars mean more readings with that value.</p>'
            '<div class="ug-legend">'
            '<span><i class="ug-key" style="background:var(--flag);height:12px;width:12px;"></i>Anomaly</span>'
            '<span><i class="ug-key" style="background:var(--normal);height:12px;width:12px;"></i>No anomaly, above 4 volts</span>'
            '<span><i class="ug-key" style="background:var(--low);height:12px;width:12px;"></i>No anomaly, 4 volts or less</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        if df.empty:
            st.info("No readings for this selection.")
        else:
            fig = make_hist_figure(df)
            st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


def session_card(row, panel):
    on_panel = row["by_panel"].get(panel, 0)
    share = row["share"]
    longest = round(row["longest"] / 60)
    return (
        '<div class="ug-card" style="height: 100%;">'
        f'<div class="ug-muted">{html.escape(row["label"])}</div>'
        f'<div class="ug-big">{row["flagged"]:,}</div>'
        f'<div class="ug-muted">anomalies in {row["total"]:,} readings</div>'
        f'<div class="ug-ratio" style="margin-top: 12px;"><i style="width:{min(100, share):.1f}%;background:var(--flag);"></i></div>'
        '<dl class="ug-kv">'
        f'<dt>Share of readings</dt><dd>{share:.1f}%</dd>'
        f'<dt>On panel {html.escape(display_panel(panel))}</dt><dd>{on_panel:,}</dd>'
        f'<dt>Groups</dt><dd>{row["groups"]:,}</dd>'
        f'<dt>Longest group</dt><dd>{longest:,} min</dd>'
        "</dl></div>"
    )


def render_sessions(readings, groups, sessions):
    values = inline_controls(
        [
            ("Panel", list(PANELS), "ss_panel", "+Y", 1.9),
            ("Show", ["Voltage", "Current", "Temperature"], "ss_show", "Voltage", 1.3),
        ]
    )
    panel_value = values[0]
    show_value = values[1]
    rows = format_anomaly_totals(readings, groups, sessions)
    min_share = min(row["share"] for row in rows)
    max_share = max(row["share"] for row in rows)
    total_by_panel = readings[readings.type2_status.eq("flagged")].groupby("panel_id").size()
    dominant = total_by_panel.idxmax() if not total_by_panel.empty else "+Y"
    st.markdown(
        f'<h2 class="ug-lead">All three sessions show the same problem: between {min_share:.0f}% and {max_share:.0f}% '
        f"of the readings are anomalies, almost all on {html.escape(display_panel(dominant))}.</h2>"
        '<p class="ug-muted">Each session is about 90 minutes long.</p>',
        unsafe_allow_html=True,
    )
    columns = st.columns(3, gap="medium")
    for column, row in zip(columns, rows):
        with column:
            st.markdown(session_card(row, panel_value), unsafe_allow_html=True)

    metric_map = {
        "Voltage": ("voltage_mv", "Voltage", "mV", [0, 6000], [0, 2000, 4000, 6000], ",.0f", (2000, 3000)),
        "Current": ("current_ma", "Current", "mA", [0, 600], [0, 200, 400, 600], ",.0f", None),
        "Temperature": ("temperature_c", "Temperature", "°C", [-40, 50], [-40, 0, 40], ",.1f", None),
    }
    column, metric_title, unit, y_range, y_ticks, number_format, band = metric_map[show_value]
    chart_rows = []
    for session in sessions:
        df = filter_readings(readings, [session], panel_value).sort_values("elapsed_seconds")
        chart_rows.append(
            {
                "title": session_label(session),
                "df": df,
                "metric": column,
                "unit": unit,
                "number_format": number_format,
                "y_range": y_range,
                "y_ticks": y_ticks,
                "groups": interval_groups(groups, session, panel_value),
                "band": band,
            }
        )
    legend = (
        '<div class="ug-legend"><span><i class="ug-key normal"></i>No anomaly</span>'
        '<span><i class="ug-key flag"></i>Anomaly</span>'
    )
    if show_value == "Voltage":
        legend += '<span><i class="ug-key box"></i>2,000–3,000 mV, the range the rule looks for</span>'
    legend += "</div>"
    with st.container(border=True):
        st.markdown(
            f'<h2>{html.escape(metric_title)} of panel {html.escape(display_panel(panel_value))} in the three sessions</h2>'
            '<p class="ug-muted">Drag across the chart to zoom in.</p>'
            + legend,
            unsafe_allow_html=True,
        )
        fig = make_time_figure(chart_rows, 660)
        st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})

    averages = []
    highest = []
    for session in sessions:
        sdf = filter_readings(readings, [session], panel_value)
        averages.append(
            (
                f"{sdf.voltage_mv.mean() / 1000:.1f} V",
                f"{pretty_number(sdf.current_ma.mean())} mA",
                f"{pretty_number(sdf.temperature_c.mean(), 1)} °C",
            )
        )
        highest.append(
            (
                f"{sdf.voltage_mv.max() / 1000:.1f} V",
                f"{pretty_number(sdf.current_ma.max())} mA",
                f"{int(sdf.type2_status.eq('flagged').sum()):,}",
            )
        )
    labels = [
        "Average voltage",
        "Average current",
        "Average temperature",
        "Highest voltage",
        "Highest current",
        "Anomalies",
    ]
    rows_table = [
        [item[0] for item in averages],
        [item[1] for item in averages],
        [item[2] for item in averages],
        [item[0] for item in highest],
        [item[1] for item in highest],
        [item[2] for item in highest],
    ]
    header = "".join(f"<th>{html.escape(session_label(item))}</th>" for item in sessions)
    body = "".join(
        f"<tr><td>{html.escape(label)}</td>"
        + "".join(f"<td>{html.escape(value)}</td>" for value in row)
        + "</tr>"
        for label, row in zip(labels, rows_table)
    )
    st.markdown(
        '<div class="ug-card"><h2>Panel '
        + html.escape(display_panel(panel_value))
        + " in numbers</h2>"
        '<div class="ug-table-wrap" style="margin-top: 14px;"><table class="ug-table">'
        f"<thead><tr><th></th>{header}</tr></thead><tbody>{body}</tbody></table></div></div>",
        unsafe_allow_html=True,
    )


LIBRARY_CAPTIONS = [
    "Coast and deep blue ocean",
    "The Sun next to Earth's edge",
    "Coastline with a wide bay",
    "Coast below the horizon",
    "Thin lines of cloud over the ocean",
    "The Sun and Earth in one photo",
    "An island under clouds",
    "Swirling clouds",
    "Land and sunlight on the water",
    "Looking straight into the Sun",
    "Long rows of clouds",
    "Islands and coast at Earth's edge",
]


def render_library():
    st.markdown(
        '<h2 class="ug-lead">Photos from orbit</h2>'
        '<p class="ug-muted">Earth, coastline, cloud and Sun images from the orbit view. '
        "Captions follow the reference gallery.</p>",
        unsafe_allow_html=True,
    )
    folder = Path(__file__).resolve().parent / "docs" / "assets" / "library"
    columns = st.columns(4)
    for index, caption in enumerate(LIBRARY_CAPTIONS):
        image = folder / f"library-{index + 1:02d}.jpg"
        with columns[index % 4]:
            if image.exists():
                st.image(str(image), caption=caption, width="stretch")
            else:
                st.caption(caption)


def render_incidents(readings, groups, incidents):
    total = len(incidents)
    critical = int(incidents.severity.eq("critical").sum()) if total else 0
    open_count = int(incidents.status.ne("resolved").sum()) if total else 0
    resolved_count = total - open_count
    cards = [
        ("Incidents", total),
        ("Critical", critical),
        ("Open", open_count),
        ("Resolved", resolved_count),
    ]
    columns = st.columns(4, gap="medium")
    for column, (label, value) in zip(columns, cards):
        with column:
            st.markdown(
                f'<div class="ug-card"><div class="ug-muted">{html.escape(label)}</div>'
                f'<div class="ug-big">{value:,}</div></div>',
                unsafe_allow_html=True,
            )
    st.markdown(
        '<h2 class="ug-lead">Incident worklist</h2>'
        '<p class="ug-muted">20 incidents seeded from the validated Type 2 groups. '
        "Update status with manage_incidents.py: assign, start, resolve.</p>",
        unsafe_allow_html=True,
    )
    if incidents.empty:
        st.info("No incidents found. Run manage_incidents.py seed first.")
        return
    rows = []
    for row in incidents.itertuples():
        severity_class = "critical" if row.severity == "critical" else "warning"
        status_class = (
            row.status
            if row.status in ("detected", "assigned", "investigating", "resolved")
            else "detected"
        )
        resolution = (
            html.escape(row.resolution)
            if isinstance(row.resolution, str) and row.resolution
            else "\u2013"
        )
        rows.append(
            "<tr>"
            f"<td>{int(row.incident_id)}</td>"
            f"<td>{html.escape(session_label(row.session_date))}</td>"
            f"<td>{html.escape(display_panel(row.panel_id))}</td>"
            f"<td>{format_mmss(row.group_start_second)}</td>"
            f"<td>{int(row.reading_count):,}</td>"
            f'<td><span class="ug-badge {severity_class}">{html.escape(row.severity)}</span></td>'
            f'<td><span class="ug-badge {status_class}">{html.escape(row.status)}</span></td>'
            f"<td>{html.escape(row.assigned_to_name)}</td>"
            f"<td>{resolution}</td>"
            "</tr>"
        )
    st.markdown(
        '<div class="ug-card"><div class="ug-table-wrap"><table class="ug-table">'
        "<thead><tr><th>ID</th><th>Session</th><th>Panel</th><th>Start</th><th>Readings</th>"
        "<th>Severity</th><th>Status</th><th>Owner</th><th>Resolution</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div></div>",
        unsafe_allow_html=True,
    )


def render_notes():
    with st.expander("Good to know"):
        st.markdown(
            """
            - An anomaly is a suspicious reading. It doesn't prove a fault or explain its cause.
            - The first and last reading of each panel can't be checked, because a neighbour is missing.
            - 10 rows from 10 April 2021 had no time and were left out.
            - The dataset has no −Y panel.
            - The 3D model shows which side each panel is on. It doesn't show how the satellite was turned in orbit, because the data doesn't include that.
            - The data doesn't say when the satellite was in the dark. We assume it when all panels are low at once.
            - Source: UGUISU.xlsx, BIRDS Open Source EPS dataset.
            """
        )
