"""Plotly figures for the UGUISU dashboard."""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dashboard_data import COLORS, FONT, format_mmss


def style_plotly(fig, height, margin=None):
    margin = margin or dict(l=52, r=18, t=54, b=46)
    fig.update_layout(
        height=height,
        margin=margin,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=12, color=COLORS["ink2"]),
        showlegend=False,
        hovermode="closest",
        dragmode="zoom",
        hoverlabel=dict(
            bgcolor=COLORS["surface"],
            bordercolor=COLORS["grid"],
            font=dict(family=FONT, size=12, color=COLORS["ink"]),
        ),
        separators=".,",
    )
    for annotation in fig.layout.annotations:
        annotation.font = dict(family=FONT, size=14, color=COLORS["ink"])
    return fig


def split_trace_arrays(xs, ys, flags, want_flag):
    out_x = []
    out_y = []
    out_custom = []
    n = len(xs)
    i = 0
    found = False
    while i < n:
        if bool(flags[i]) != want_flag:
            i += 1
            continue
        j = i
        while j + 1 < n and bool(flags[j + 1]) == want_flag:
            j += 1
        start = max(0, i - 1)
        end = min(n - 1, j + 1)
        for k in range(start, end + 1):
            out_x.append(xs[k])
            out_y.append(ys[k])
            out_custom.append(format_mmss(xs[k]))
        out_x.append(None)
        out_y.append(None)
        out_custom.append(None)
        found = True
        i = j + 1
    return out_x, out_y, out_custom, found


def make_time_figure(rows, height):
    n = len(rows)
    fig = make_subplots(
        rows=n,
        cols=1,
        shared_xaxes=False,
        vertical_spacing=0.07 if n > 1 else 0.0,
        subplot_titles=[row["title"] for row in rows],
    )
    x_max = max(float(row["df"]["elapsed_seconds"].max()) for row in rows if not row["df"].empty)
    tick_vals = list(range(0, int(x_max) + 1, 600))
    tick_text = [format_mmss(value) for value in tick_vals]

    for index, row in enumerate(rows, start=1):
        df = row["df"]
        xs = df["elapsed_seconds"].astype(float).tolist()
        ys = df[row["metric"]].astype(float).tolist()
        flags = df["type2_status"].eq("flagged").tolist()
        unit = row["unit"]
        number_format = row.get("number_format", ",.0f")
        for want_flag, color in ((False, COLORS["normal"]), (True, COLORS["flag"])):
            txs, tys, custom, found = split_trace_arrays(xs, ys, flags, want_flag)
            if not found:
                continue
            fig.add_trace(
                go.Scatter(
                    x=txs,
                    y=tys,
                    mode="lines",
                    line=dict(color=color, width=2.2),
                    connectgaps=False,
                    customdata=custom,
                    hovertemplate="<b>%{customdata}</b><br>%{y:" + number_format + "} " + unit + "<extra></extra>",
                    showlegend=False,
                    name="Anomaly" if want_flag else "No anomaly",
                ),
                row=index,
                col=1,
            )
        for start, end in row.get("groups", []):
            fig.add_shape(
                type="rect",
                x0=float(start),
                x1=float(end),
                y0=row["y_range"][0],
                y1=row["y_range"][1],
                fillcolor=COLORS["wash"],
                line=dict(width=0),
                layer="below",
                row=index,
                col=1,
            )
        band = row.get("band")
        if band:
            fig.add_shape(
                type="rect",
                x0=0,
                x1=x_max,
                y0=band[0],
                y1=band[1],
                fillcolor=COLORS["band"],
                line=dict(width=0),
                layer="below",
                row=index,
                col=1,
            )
        fig.update_yaxes(
            range=row["y_range"],
            tickvals=row.get("y_ticks"),
            tickformat=",",
            gridcolor=COLORS["grid"],
            zeroline=False,
            showline=False,
            ticks="",
            tickfont=dict(size=11, color=COLORS["ink2"]),
            row=index,
            col=1,
        )
        fig.update_xaxes(
            range=[0, x_max],
            showticklabels=False,
            showgrid=True,
            gridcolor=COLORS["grid"],
            zeroline=False,
            showline=False,
            ticks="",
            row=index,
            col=1,
        )

    fig.update_xaxes(
        showticklabels=True,
        tickvals=tick_vals,
        ticktext=tick_text,
        gridcolor=COLORS["grid"],
        showgrid=True,
        zeroline=False,
        showline=False,
        ticks="",
        tickfont=dict(size=11, color=COLORS["ink2"]),
        title_text="Minutes:seconds since the session started",
        title_font=dict(size=12, color=COLORS["ink2"]),
        row=n,
        col=1,
    )
    return style_plotly(fig, height)


def make_scatter_figure(df):
    fig = go.Figure()
    flagged = df["type2_status"].eq("flagged")
    high = (~flagged) & (df["voltage_mv"] > 4000)
    low = (~flagged) & (df["voltage_mv"] <= 4000)
    groups = [
        ("No anomaly, 4 volts or less", low, COLORS["low"]),
        ("No anomaly, above 4 volts", high, COLORS["normal"]),
        ("Anomaly", flagged, COLORS["flag"]),
    ]
    for name, mask, color in groups:
        sub = df[mask]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scattergl(
                x=sub["voltage_mv"],
                y=sub["current_ma"],
                mode="markers",
                name=name,
                marker=dict(color=color, size=5, opacity=0.78),
                hovertemplate="%{x:,.0f} mV<br>%{y:,.0f} mA<extra></extra>",
                showlegend=False,
            )
        )
    fig.add_shape(
        type="rect",
        x0=2000,
        x1=3000,
        y0=0,
        y1=50,
        line=dict(color=COLORS["ink"], width=1.5),
        fillcolor="rgba(0,0,0,0)",
        layer="above",
    )
    fig.add_annotation(
        x=2500,
        y=78,
        text="Anomaly area",
        showarrow=False,
        font=dict(family=FONT, size=11, color=COLORS["ink"]),
        bgcolor="rgba(11, 14, 19, 0.72)",
    )
    fig.update_xaxes(
        title_text="Voltage (mV)",
        title_font=dict(size=12, color=COLORS["ink2"]),
        range=[0, 6000],
        tickvals=[0, 2000, 4000, 6000],
        tickformat=",",
        gridcolor=COLORS["grid"],
        zeroline=False,
        showline=False,
        ticks="",
        tickfont=dict(size=11, color=COLORS["ink2"]),
    )
    fig.update_yaxes(
        title_text="Current (mA)",
        title_font=dict(size=12, color=COLORS["ink2"]),
        range=[0, 600],
        tickvals=[0, 200, 400, 600],
        gridcolor=COLORS["grid"],
        zeroline=False,
        showline=False,
        ticks="",
        tickfont=dict(size=11, color=COLORS["ink2"]),
    )
    return style_plotly(fig, 320, margin=dict(l=58, r=18, t=24, b=46))


def make_hist_figure(df):
    flagged = df["type2_status"].eq("flagged")
    high = (~flagged) & (df["voltage_mv"] > 4000)
    low = (~flagged) & (df["voltage_mv"] <= 4000)
    specs = [
        ("Voltage", "voltage_mv", 0, 6000, 24, "mV", ",.0f"),
        ("Current", "current_ma", 0, 600, 24, "mA", ",.0f"),
        ("Temperature", "temperature_c", -40, 50, 18, "\u00b0C", ",.1f"),
    ]
    fig = make_subplots(
        rows=1,
        cols=3,
        horizontal_spacing=0.08,
        subplot_titles=[spec[0] for spec in specs],
    )
    for col_index, spec in enumerate(specs, start=1):
        _, column, lo, hi, bins, unit, number_format = spec
        edges = np.linspace(lo, hi, bins + 1)
        centers = (edges[:-1] + edges[1:]) / 2
        bar_width = (edges[1] - edges[0]) * 0.88
        for name, mask, color in (
            ("No anomaly, 4 volts or less", low, COLORS["low"]),
            ("No anomaly, above 4 volts", high, COLORS["normal"]),
            ("Anomaly", flagged, COLORS["flag"]),
        ):
            values = df.loc[mask, column].dropna().to_numpy(dtype=float)
            counts, _ = np.histogram(values, bins=edges)
            fig.add_trace(
                go.Bar(
                    x=centers,
                    y=counts,
                    width=bar_width,
                    marker=dict(color=color, line=dict(width=0)),
                    hovertemplate=(
                        "<b>" + name + "</b><br>%{x:" + number_format + "} "
                        + unit + "<br>%{y:,} readings<extra></extra>"
                    ),
                    showlegend=False,
                ),
                row=1,
                col=col_index,
            )
        lo_text = f"{lo:,}" if lo >= 0 else f"{lo:.0f}"
        hi_text = f"{hi:,} {unit}"
        fig.update_xaxes(
            range=[lo, hi],
            tickvals=[lo, (lo + hi) / 2, hi],
            ticktext=[lo_text, "", hi_text],
            showgrid=False,
            zeroline=False,
            showline=False,
            ticks="",
            tickfont=dict(size=11, color=COLORS["ink2"]),
            row=1,
            col=col_index,
        )
        fig.update_yaxes(
            showticklabels=False,
            showgrid=False,
            zeroline=False,
            showline=False,
            row=1,
            col=col_index,
        )
    fig.update_layout(barmode="stack", bargap=0.08)
    return style_plotly(fig, 330, margin=dict(l=16, r=16, t=54, b=38))
