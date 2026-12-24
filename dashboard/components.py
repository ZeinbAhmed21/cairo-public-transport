"""Shared chart, table and header rendering for the neon-glass dashboard."""
import pandas as pd
import plotly.express as px
import streamlit as st
from dashboard.theme import FONT_STACK, SERIES, TOKENS
from html import escape


GRID = "rgba(148,163,184,.10)"
AXIS = "rgba(148,163,184,.18)"


def chart(fig, *, height=340, key=None, legend=None, margin=None):
    fig.update_layout(template=TOKENS["template"], height=height,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      colorway=SERIES,
                      font={"color": TOKENS["text"], "family": FONT_STACK, "size": 12},
                      margin=margin or {"l": 16, "r": 22, "t": 38, "b": 19},
                      legend=legend or {"orientation": "h", "y": 1.02, "yanchor": "bottom", "itemsizing": "constant",
                                        "font": {"color": TOKENS["muted"], "size": 11.5, "family": FONT_STACK}},
                      hoverlabel={"bgcolor": "#0E1725", "bordercolor": "rgba(34,211,238,.45)",
                                  "font": {"color": TOKENS["text"], "family": FONT_STACK, "size": 12}})
    for axis in (fig.update_xaxes, fig.update_yaxes):
        axis(gridcolor=GRID, zerolinecolor=AXIS, linecolor=AXIS,
             showline=True, mirror=False, tickfont={"color": TOKENS["muted"], "size": 11, "family": FONT_STACK},
             title_font={"color": TOKENS["muted"], "size": 12, "family": FONT_STACK})
    st.plotly_chart(fig, width="stretch", key=key,
                    config={"displaylogo": False, "scrollZoom": True, "displayModeBar": False})


def section(title):
    st.subheader(title, anchor=False)


def grid(frame, key, height=320, empty="No records match these filters."):
    if frame.empty:
        st.info(empty)
    else:
        st.dataframe(frame, hide_index=True, width="stretch", height=height)
    st.download_button("Download CSV", frame.to_csv(index=False).encode("utf-8-sig"), f"{key}.csv", "text/csv", key=f"dl-{key}")


AXIS_LABELS = {"station_count": "Stations", "transport_mode": "Mode", "line_name": "Line", "stations": "Stations",
               "pairs": "Pairs", "relationships": "Relationships", "entities": "Entities", "year": "Year", "decade": "Decade",
               "precision": "Precision", "mode": "Mode", "line": "Line", "value": "Sources", "sources": "Sources"}


def bar(frame, x, y, *, colors=None, by=None, horizontal=False, key=None, legend=True):
    if frame.empty:
        st.info("No data to chart for this selection.")
        return
    fig = px.bar(frame, x=x, y=y, color=by, color_discrete_map=colors or {}, orientation="h" if horizontal else "v",
                 text=x if horizontal else y,
                 labels={k: v for k, v in AXIS_LABELS.items() if k in frame.columns})
    fig.update_traces(textposition="outside", cliponaxis=False, textfont={"size": 11, "color": TOKENS["muted"]},
                      marker_line_width=0)
    values = pd.to_numeric(frame[x if horizontal else y], errors="coerce").fillna(0)
    top = float(values.max()) if len(values) else 0.0
    headroom = top * 1.18 if top > 0 else 1.0
    if horizontal:
        fig.update_xaxes(rangemode="tozero", range=[0, headroom])
    else:
        fig.update_yaxes(rangemode="tozero", range=[0, headroom])
    if not legend:
        fig.update_layout(showlegend=False)
    if by:
        fig.update_layout(legend_title_text="")
    chart(fig, key=key)


def donut(frame, name, value, colors, *, center=None, center_label="", height=310, key=None):
    """A ring chart with the total (or a share) written in the hole."""
    fig = px.pie(frame, names=name, values=value, hole=.66, color=name, color_discrete_map=colors)
    fig.update_traces(textinfo="none", marker={"line": {"color": "#0A111C", "width": 2}},
                      hovertemplate="%{label}: %{value:,} (%{percent})<extra></extra>", sort=False)
    if center is not None:
        fig.add_annotation(x=.5, y=.5, showarrow=False, xanchor="center", yanchor="middle",
                           text=(f"<span style='font-size:27px;font-weight:800;color:#F2F8FF'>{escape(str(center))}</span>"
                                 f"<br><span style='font-size:11px;letter-spacing:.08em;color:{TOKENS['muted']}'>"
                                 f"{escape(center_label)}</span>"))
    chart(fig, height=height, key=key,
          legend={"orientation": "h", "y": -.06, "x": .5, "xanchor": "center", "yanchor": "top",
                  "itemsizing": "constant", "font": {"color": TOKENS["muted"], "size": 11.5, "family": FONT_STACK}},
          margin={"l": 6, "r": 6, "t": 12, "b": 4})


ICON_NAMES = {"train", "lines", "link", "bus", "check", "rows", "swap", "shield", "warn", "dot",
              "map", "clock", "spark", "route"}


def kpi_cards(cards):
    cells = "".join(
        f'<div class="kpi-card" style="--accent:{accent}">'
        f'<div class="kpi-icon-wrap"><span class="kpi-icon icon-{icon if icon in ICON_NAMES else "dot"}"></span></div>'
        f'<div class="kpi-text"><div class="kpi-label">{escape(label)}</div>'
        f'<div class="kpi-value">{escape(str(value))}</div>'
        f'<div class="kpi-note">{escape(note)}</div></div></div>'
        for icon, label, value, note, accent in cards)
    st.html(f'<div class="kpi-grid">{cells}</div>')


def rings(items):
    """Progress dials: (label, value, share 0-1, note, accent). Pure CSS, no images."""
    cells = ""
    for label, value, share, note, accent in items:
        pct = 100 * max(0.0, min(1.0, float(share)))
        cells += (f'<div class="ring-card"><div class="ring-dial" style="--pct:{pct:.2f};--accent:{accent}"></div>'
                  f'<div class="ring-body"><div class="ring-label">{escape(label)}</div>'
                  f'<div class="ring-number">{escape(str(value))}</div>'
                  f'<div class="ring-note">{escape(note)}</div></div></div>')
    st.html(f'<div class="ring-row">{cells}</div>')


def insights(title, items):
    """Insight list: (lead, detail, accent). Both parts are plain text and escaped."""
    rows = "".join(f'<li><span class="insight-dot" style="--c:{accent}"></span>'
                   f'<div><b>{escape(lead)}</b> {escape(detail)}</div></li>'
                   for lead, detail, accent in items)
    st.html(f'<div class="insight-card"><div class="insight-title">{escape(title)}</div>'
            f'<ul class="insight-list">{rows}</ul></div>')


def hero(label, title, subtitle):
    st.html(f"""<div class="hero-hero">
      <div><div class="transit-label">{escape(label)}</div>
      <div class="hero-brand">{escape(title)}</div><p class="hero-sub">{escape(subtitle)}</p></div>
      <div class="hero-hero-side"><span class="hero-chip lavender">Data Wrangling · Project 5</span>
      <span class="hero-chip mint">Frozen source release</span></div></div>""")


def brand_hero():
    st.html(f"""<div class="hero-hero">
      <div><div class="transit-label">Cairo Transit · Data Wrangling Project 05</div>
      <div class="hero-brand">Cairo <em>Transit</em></div>
      <div class="hero-studio">Mobility Intelligence Studio</div>
      <p class="hero-tagline">Connecting Data. Mapping Cairo. Discovering Mobility.</p>
      <p class="hero-sub">Network coverage, source integration and data quality for Greater Cairo stations and lines</p></div>
      <div class="hero-hero-side"><span class="hero-chip cyan">GeoNames · OSM · Wikipedia</span>
      <span class="hero-chip mint">Transport for Cairo GTFS</span></div></div>""")
