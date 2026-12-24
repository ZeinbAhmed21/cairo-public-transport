"""Overview, network map and network analytics pages."""
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dashboard.components import bar, brand_hero, chart, donut, grid, hero, insights, kpi_cards, rings, section
from dashboard.data import (
    MATCH_DISTANCE,
    PUB,
    REPORTS,
    published,
    report,
    search_text,
    summary,
    table,
    truth,
)
from dashboard.theme import LINE_COLORS, MODES, TOKENS
from pathlib import Path
from src.common.conventions import PROJECT_ROOT as ROOT


def map_figure(stations, links, lines, color):
    names = lines.set_index("line_id").line_name.to_dict()
    all_lines = links.groupby("station_id").line_id.agg(lambda ids: " / ".join(names.get(i, i) for i in sorted(ids)))
    points = stations.assign(known_lines=stations.station_id.map(all_lines).fillna("Unknown"))
    if color == "Line":
        points = points.merge(links[["station_id", "line_id"]], on="station_id", how="left", validate="one_to_many")
        points["series"] = points.line_id.map(names).fillna("Unknown line")
        palette = {names.get(k, k): v for k, v in LINE_COLORS.items()} | {"Unknown line": TOKENS["neutral"]}
    else:
        points["series"] = points.transport_mode
        palette = MODES
    fig = px.scatter(points, x="longitude", y="latitude", color="series", color_discrete_map=palette,
                     render_mode="svg",
                     labels={"series": color, "longitude": "Longitude (°E)", "latitude": "Latitude (°N)"},
                     hover_name="name_en", hover_data={"name_ar": True, "station_id": True, "known_lines": True,
                                                       "sources": True, "operational_status": True,
                                                       "transport_mode": True})
    fig.update_traces(marker={"size": 6.5, "opacity": .95, "line": {"width": .6, "color": "rgba(255,255,255,.55)"}})
    cores = list(fig.data)
    glow = go.Figure()
    for trace in cores:
        glow.add_trace(go.Scatter(x=trace.x, y=trace.y, mode="markers", hoverinfo="skip", showlegend=False,
                                  marker={"size": 20, "color": trace.marker.color, "opacity": .13,
                                          "line": {"width": 0}}))
    for trace in cores:
        glow.add_trace(trace)
    glow.update_layout(dragmode="pan", showlegend=len(cores) <= 10)
    glow.update_yaxes(scaleanchor="x", scaleratio=1.15)
    return glow


def overview(s, l, b):
    quality = summary("data_quality_summary").set_index("metric")["count"]
    val = json.loads((REPORTS / "evidence/publication/validation_summary.json").read_text(encoding="utf-8"))
    brand_hero()
    total = len(s)
    linked = int(truth(s.has_eligible_line).sum())
    interchanges = len(published("interchange_stations"))
    kpi_cards([
        ("train", "Station entities", f"{total:,}", "Publication-eligible station records", TOKENS["cyan"]),
        ("lines", "Eligible lines", f"{len(l):,}", "Snapshot-evidenced lines", TOKENS["violet"]),
        ("link", "Station–line links", f"{len(b):,}", f"{linked:,} entities carry a line", TOKENS["mint"]),
        ("swap", "Interchanges", f"{interchanges:,}", "Stations on two or more lines", TOKENS["amber"]),
    ])
    if val["FAIL"]:
        st.error(f"{val['FAIL']} blocking checks failed.")

    checks = pd.DataFrame({"status": ["Passed", "Warnings", "Blocking"],
                           "checks": [val["PASS"], val["WARNING"], val["FAIL"]]})
    modes = s.transport_mode.value_counts().rename_axis("mode").reset_index(name="stations")
    by_mode = {row.mode: int(row.stations) for row in modes.itertuples()}
    bus = by_mode.get("Bus", 0)
    metro, monorail, multimodal = by_mode.get("Metro", 0), by_mode.get("Monorail", 0), by_mode.get("Multimodal", 0)
    left, middle, right = st.columns([1.05, 1.18, 1.0], gap="medium")
    with left:
        section("Validation coverage")
        donut(checks, "status", "checks",
              {"Passed": TOKENS["success"], "Warnings": TOKENS["warning"], "Blocking": TOKENS["failure"]},
              center=f"{100 * val['PASS'] / val['total']:.0f}%", center_label="checks passed",
              height=292, key="overview-validation")
    with middle:
        section("Data quality")
        rings([
            ("Arabic names", f"{100 * (total - int(quality['missing_arabic_names'])) / total:.1f}%",
             (total - int(quality["missing_arabic_names"])) / total,
             f"{int(quality['missing_arabic_names']):,} stations without one", TOKENS["cyan"]),
            ("Line membership", f"{100 * (total - int(quality['unknown_line_membership'])) / total:.1f}%",
             (total - int(quality["unknown_line_membership"])) / total,
             f"{int(quality['unknown_line_membership']):,} with no known line", TOKENS["violet"]),
            ("Validation", f"{val['PASS']}/{val['total']}", val["PASS"] / val["total"],
             f"{val['WARNING']} warnings · {val['FAIL']} blocking", TOKENS["mint"]),
        ])
    with right:
        section("Mode categories")
        donut(modes, "mode", "stations", MODES, center=f"{total:,}", center_label="stations",
              height=292, key="overview-modes")

    left, right = st.columns([1.35, 1], gap="medium")
    with left:
        section("Top 15 lines by station count")
        top = summary("station_counts_by_line").nlargest(15, "station_count").sort_values("station_count")
        bar(top, "station_count", "line_name", by="line_id",
            colors=LINE_COLORS, horizontal=True, key="overview-lines", legend=False)
    with right:
        section("Key insights")
        insights("Read from the published tables", [
            ("Bus is the network.", f"{bus:,} of {total:,} stations ({100 * bus / total:.1f}%). Metro follows at "
                                    f"{metro:,}, Monorail {monorail:,} and Multimodal {multimodal:,}.", TOKENS["cyan"]),
            ("Interchanges are most of the map.", f"{interchanges:,} stations ({100 * interchanges / total:.1f}%) "
                                                  "sit on two or more lines.", TOKENS["amber"]),
            ("Coordinates are complete.", f"All {total:,} stations carry a point; "
                                          f"{int(quality['missing_arabic_names']):,} lack an Arabic name and "
                                          f"{int(quality['missing_latin_names']):,} lack a Latin one.", TOKENS["violet"]),
            ("Validation is clean.", f"{val['PASS']} of {val['total']} checks pass with {val['WARNING']} documented "
                                     f"warnings and {val['FAIL']} blocking failures.", TOKENS["mint"]),
            ("Matching is reviewed, not guessed.", f"{int(quality['accepted']):,} of "
                                                   f"{int(quality['accepted']) + int(quality['needs_review']) + int(quality['rejected']):,} "
                                                   f"candidate pairs are accepted; {int(quality['needs_review']):,} await review.",
             TOKENS["rose"]),
        ])

    left, right = st.columns([1.35, 1], gap="medium")
    with left:
        section("Station geography")
        chart(map_figure(s, b, l, "Mode"), key="overview-map")
    with right:
        section("Main merge coverage")
        merge = report("evidence/integration/pair_counts")
        pair = merge.loc[merge.left_source.eq("Wikipedia") & merge.right_source.eq("OSM")].iloc[0]
        bar(pd.DataFrame({"Population": ["Both", "Wikipedia only", "OSM only"],
                          "Entities": [pair.both, pair.left_only, pair.right_only]}),
            "Population", "Entities", by="Population", key="overview-coverage",
            colors={"Both": TOKENS["mint"], "Wikipedia only": TOKENS["butter"], "OSM only": TOKENS["cyan"]})

    section("Source reconciliation")
    kpi_cards([
        ("check", "Accepted matches", f"{int(quality['accepted']):,}", f"Cross-source pairs below {MATCH_DISTANCE:g} m",
         TOKENS["mint"]),
        ("rows", "Prepared source rows", f"{int(quality['source_records']):,}", "Raw records before matching",
         TOKENS["cyan"]),
        ("map", "Integrated entities", f"{int(quality['integrated_entities']):,}", "Audit inventory across three sources",
         TOKENS["violet"]),
        ("shield", "Validation", f"{val['PASS']}/{val['total']}", f"{val['WARNING']} warnings · {val['FAIL']} blocking",
         TOKENS["amber"]),
    ])

    gtfs_stops = published("bus_gtfs/gtfs_stops")
    gtfs_routes = published("bus_gtfs/gtfs_routes")
    gtfs_bridge = published("bus_gtfs/project_stop_routes")
    section("Dated TfC bus coverage")
    kpi_cards([
        ("bus", "GTFS stops", f"{len(gtfs_stops):,}", "Stops served by the selected bus routes", TOKENS["mint"]),
        ("lines", "Route variants", f"{len(gtfs_routes):,}", "Original route IDs in the frozen feed", TOKENS["cyan"]),
        ("link", "Stop–route links", f"{len(published('bus_gtfs/gtfs_stop_routes')):,}", "Dated memberships with trip witnesses",
         TOKENS["violet"]),
        ("check", "Bus entities linked", f"{gtfs_bridge.station_id.nunique():,}", "Project Bus stations with GTFS evidence",
         TOKENS["butter"]),
    ])
    st.caption("TfC stops, line variants and trip-backed memberships are included in the published network.")
    st.info(f"Three-source audit inventory: {int(quality['integrated_entities']):,} entities. "
            "The dated TfC feed supplies the published CTA 990 stop memberships. Current operation is generally unknown.")
    timestamp = ROOT / Path(PUB["log_file"]).parent / "last_success_utc.json"
    if timestamp.is_file():
        st.caption("Last successful offline build: " + json.loads(timestamp.read_text(encoding="utf-8"))["completed_at_utc"])


def reset_map_filters():
    st.session_state.update({
        "map-modes": [], "map-lines": [], "map-sources": [], "map-query": "",
        "map-membership": "Any", "map-inter": "Any", "map-status": [], "map-color": "Mode",
    })


def network_map(s, l, b):
    hero("NETWORK MAP", "Station geography", "Observed station points. Zoom, pan and inspect the source evidence.")
    w, x, y = st.columns(3)
    modes = w.multiselect("Transport modes", sorted(s.transport_mode.unique()), key="map-modes")
    chosen = x.multiselect("Visible line", l.line_id.tolist(), format_func=l.set_index("line_id").line_name.to_dict().get,
                           key="map-lines")
    sources = sorted({source for value in s.sources for source in value.split("|")})
    selected_sources = y.multiselect("Source", sources, key="map-sources")
    w, x, y = st.columns(3)
    query = w.text_input("Station name or ID", key="map-query")
    membership = x.selectbox("Line membership", ["Any", "Known", "Unknown"], key="map-membership")
    interchange = y.selectbox("Interchange", ["Any", "Only interchanges", "Exclude interchanges"], key="map-inter")
    w, x = st.columns(2)
    service = w.multiselect("Lifecycle evidence", sorted(s.operational_status.unique()), key="map-status")
    color = x.radio("Color by", ["Mode", "Line"], horizontal=True, key="map-color")
    st.button("Reset map filters", on_click=reset_map_filters)
    mask = search_text(s.name_ar + " " + s.name_en + " " + s.station_id, query)
    if modes: mask &= s.transport_mode.isin(modes)
    if chosen: mask &= s.station_id.isin(b.loc[b.line_id.isin(chosen), "station_id"])
    if selected_sources: mask &= s.sources.str.split("|").map(lambda names: bool(set(names).intersection(selected_sources)))
    if membership != "Any": mask &= truth(s.has_eligible_line).eq(membership == "Known")
    if interchange != "Any": mask &= truth(s.interchange_flag).eq(interchange == "Only interchanges")
    if service: mask &= s.operational_status.isin(service)
    subset = s.loc[mask]
    bridge = b.loc[b.station_id.isin(subset.station_id)]
    if chosen: bridge = bridge.loc[bridge.line_id.isin(chosen)]
    st.caption(f"{len(subset):,} of {len(s):,} eligible entities · WGS84 decimal degrees · offline coordinate view")
    if subset.empty:
        st.info("No stations match these map filters.")
    else:
        chart(map_figure(subset, bridge, l, color), height=630, key="map")
    grid(subset[["station_id", "name_ar", "name_en", "transport_mode", "sources", "operational_status", "has_eligible_line"]],
         "map-stations", height=215)


def analytics(s, l, b):
    hero("TRANSFORMATION", "Network analytics", "Tidy station–line relationships and partial opening dates")
    a = published("station_line_analytics")
    options = st.multiselect("Line filter", l.line_id.tolist(), format_func=l.set_index("line_id").line_name.to_dict().get)
    mode = st.multiselect("Station mode", sorted(s.transport_mode.unique()), key="analytics-mode")
    selected = s if not mode else s.loc[s.transport_mode.isin(mode)]
    if options: selected = selected.loc[selected.station_id.isin(b.loc[b.line_id.isin(options), "station_id"])]
    if options: a = a.loc[a.line_id.isin(options)]
    a = a.loc[a.station_id.isin(selected.station_id)]
    c, d = st.columns(2)
    with c:
        section("Top 15 lines in this selection")
        counts = a.groupby(["line_id", "line_name"], as_index=False).station_id.nunique().rename(columns={"station_id": "stations"})
        bar(counts.nlargest(15, "stations").sort_values("stations"), "stations", "line_name",
            horizontal=True, by="line_id", colors=LINE_COLORS, key="analytics-lines", legend=False)
    with d:
        section("Modes in this selection")
        bar(selected.transport_mode.value_counts().rename_axis("mode").reset_index(name="stations"), "mode", "stations",
            by="mode", colors=MODES, key="analytics-modes")
    c, d = st.columns(2)
    with c:
        section("Known line membership")
        cover = truth(selected.has_eligible_line).map({True: "Known", False: "Unknown"}).value_counts().rename_axis("line").reset_index(name="stations")
        bar(cover, "line", "stations", key="analytics-coverage")
    with d:
        section("Opening date precision")
        bar(a.date_precision.value_counts().rename_axis("precision").reset_index(name="relationships"),
            "precision", "relationships", key="analytics-precision")
    y = pd.to_numeric(a.opening_year, errors="coerce").dropna().astype(int)
    c, d = st.columns(2)
    with c:
        section("Supported opening years")
        bar(y.value_counts().sort_index().rename_axis("year").reset_index(name="relationships"), "year", "relationships",
            key="analytics-year")
    with d:
        section("Supported opening decades")
        bar((y // 10 * 10).value_counts().sort_index().rename_axis("decade").reset_index(name="relationships"),
            "decade", "relationships", key="analytics-decade")
    st.caption(f"{len(a) - len(y)} of {len(a)} relationships lack a selected opening year. Year and month precision are retained.")
    section("Interchanges")
    grid(published("interchange_stations").loc[lambda f: f.station_id.isin(selected.station_id)], "interchanges", 225)
    section("Line coverage")
    grid(report("evidence/integration/line_coverage_review").loc[lambda f: f.line_id.isin(options) if options else f.line_id.notna()],
         "line-coverage", 245)
    section("Spatial coverage")
    chart(map_figure(selected, a[["station_id", "line_id"]], l, "Line"), key="analytics-map")
