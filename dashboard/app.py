"""Local Cairene transit viewer. The batch pipeline does not import this app."""
from html import escape
import json
from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.cairo_conventions import CONFIG, match_distance_limit, normalize_arabic, normalize_english
from src.visualization import COLORS

PUB = CONFIG["publication"]
MATCH_DISTANCE = match_distance_limit(CONFIG["matching"]["max_distance_m"])
FINAL = ROOT / PUB["final_dir"]
REPORTS = ROOT / PUB["reports_dir"]
ANALYTICS = PUB["analytics_dir"]
# Design tokens. Every surface, chart and accent reads from this one dict, so the
# dashboard has a single look: warm paper, the light print palette chosen for the
# documentation. Change a value here and the whole app follows.
TOKENS = {
    "label": "Warm paper", "scheme": "light", "template": "plotly_white", "serif": True,
    "bg": "#FBF7F0", "sidebar": "#F4EDE2", "surface": "#FFFFFF", "card": "#F4EDE2", "elevated": "#EADFCE",
    "lavender": "#7B5EA7", "blue": "#2F6C9E", "rose": "#B4552F", "mint": "#3F7D6B", "butter": "#8A6D2F",
    "text": "#2A2118", "muted": "#6B5B4A", "border": "#D8CBB8", "success": "#2F6B4F", "warning": "#8A6D2F",
    "failure": "#A33B2A", "neutral": "#6B5B4A",
    "lines": ["#B4552F", "#2F6C9E", "#3F7D6B", "#8A6D2F", "#7B5EA7"]}
SERIES = [TOKENS["blue"], TOKENS["rose"], TOKENS["mint"], TOKENS["butter"], TOKENS["lavender"], TOKENS["neutral"]]
px.defaults.color_discrete_sequence = SERIES
px.defaults.template = TOKENS["template"]
MODES = {"Metro": TOKENS["blue"], "Bus": TOKENS["mint"], "Monorail": TOKENS["butter"],
         "Multimodal": TOKENS["rose"]}
# Fixed line identity: Line 1 rose, Line 2 blue, Line 3 mint, monorails butter and lavender.
LINE_COLORS = {key: colour for key, colour in zip(COLORS, TOKENS["lines"])}
PAGES = ["Overview","Network map","Network analytics","Cleaning & matching","Provenance","Validation","Figures","Data explorer"]


@st.cache_data(show_spinner=False)
def load(path, version):
    return pd.read_csv(path, encoding="utf-8-sig", keep_default_na=False,
                       dtype={key: str for key in ("station_id","source_record_id","record_id_a","record_id_b",
                                                   "opening_date","opening_date_raw","source_opening_date_raw")})


def table(path):
    return load(path, path.stat().st_mtime_ns)


def published(name):
    return table(FINAL / (name + ".csv"))


def summary(name):
    return published(f"{ANALYTICS}/{name}")


def report(name):
    return table(REPORTS / (name + ".csv"))


def chart(fig, *, height=340, key=None):
    fig.update_layout(template=TOKENS["template"],height=height,paper_bgcolor=TOKENS["surface"],plot_bgcolor=TOKENS["surface"],
                      colorway=SERIES,
                      font={"color":TOKENS["text"],"family":"Segoe UI, Arial, sans-serif","size":12},
                      margin={"l":16,"r":22,"t":36,"b":19},
                      legend={"orientation":"h","y":1.02,"yanchor":"bottom","itemsizing":"constant",
                              "font":{"color":TOKENS["text"],"size":12}},
                      hoverlabel={"bgcolor":TOKENS["elevated"],"font":{"color":TOKENS["text"]}})
    for axis in (fig.update_xaxes, fig.update_yaxes):
        axis(gridcolor=TOKENS["border"],zerolinecolor=TOKENS["border"],linecolor=TOKENS["border"],
             showline=True,mirror=False,tickfont={"color":TOKENS["muted"],"size":11},
             title_font={"color":TOKENS["muted"],"size":12})
    st.plotly_chart(fig,width="stretch",key=key,config={"displaylogo":False,"scrollZoom":True,"displayModeBar":False})


def section(title):
    st.subheader(title,anchor=False)


def grid(frame,key,height=320,empty="No records match these filters."):
    if frame.empty:
        st.info(empty)
    else:
        st.dataframe(frame,hide_index=True,width="stretch",height=height)
    st.download_button("Download CSV",frame.to_csv(index=False).encode("utf-8-sig"),f"{key}.csv","text/csv",key=f"dl-{key}")


AXIS_LABELS={"station_count":"Stations","transport_mode":"Mode","line_name":"Line","stations":"Stations",
             "pairs":"Pairs","relationships":"Relationships","entities":"Entities","year":"Year","decade":"Decade",
             "precision":"Precision","mode":"Mode","line":"Line","value":"Sources","sources":"Sources"}


def bar(frame,x,y,*,colors=None,by=None,horizontal=False,key=None,legend=True):
    if frame.empty:
        st.info("No data to chart for this selection.")
        return
    fig=px.bar(frame,x=x,y=y,color=by,color_discrete_map=colors or {},orientation="h" if horizontal else "v",
               text=x if horizontal else y,
               labels={k:v for k,v in AXIS_LABELS.items() if k in frame.columns})
    fig.update_traces(textposition="outside",cliponaxis=False,textfont={"size":11})
    values=pd.to_numeric(frame[x if horizontal else y],errors="coerce").fillna(0)
    top=float(values.max()) if len(values) else 0.0
    headroom=top*1.18 if top>0 else 1.0
    if horizontal:
        fig.update_xaxes(rangemode="tozero",range=[0,headroom])
    else:
        fig.update_yaxes(rangemode="tozero",range=[0,headroom])
    if not legend:
        fig.update_layout(showlegend=False)
    if by:
        fig.update_layout(legend_title_text="")
    chart(fig,key=key)


def truth(series):
    return series.astype(str).str.casefold().eq("true")


def search_text(series, text):
    if not text.strip():
        return pd.Series(True,index=series.index)
    needle=text.strip()
    latin=normalize_english(needle)
    arabic=normalize_arabic(needle)
    return series.astype(str).str.contains(needle,case=False,regex=False) | series.map(
        lambda s: bool((latin and latin in (normalize_english(s) or "")) or
                       (arabic and arabic in (normalize_arabic(s) or ""))))


ICON_NAMES = {"train", "lines", "link", "bus", "check", "rows", "swap", "shield", "warn", "dot"}


def kpi_cards(cards):
    cells="".join(
        f'<div class="kpi-card" style="--accent:{accent}">'
        f'<div class="kpi-icon icon-{icon if icon in ICON_NAMES else "dot"}"></div>'
        f'<div class="kpi-label">{escape(label)}</div><div class="kpi-value">{escape(str(value))}</div>'
        f'<div class="kpi-note">{escape(note)}</div></div>'
        for icon,label,value,note,accent in cards)
    st.html(f'<div class="kpi-grid">{cells}</div>')


def hero(label,title,subtitle):
    st.html(f"""<div class="hero-hero"><div class="hero-glow"></div>
      <div><div class="transit-label">{escape(label)}</div>
      <div class="hero-brand">{escape(title)}</div><p class="hero-sub">{escape(subtitle)}</p></div>
      <div class="hero-hero-side"><span class="hero-chip lavender">Data Wrangling · Project 5</span>
      <span class="hero-chip mint">Frozen source release</span></div></div>""")


def brand_hero():
    theme_label = TOKENS["label"].split(" (")[0]
    st.html(f"""<div class="hero-hero"><div class="hero-glow"></div>
      <div><div class="transit-label">CAIRO TRANSIT · DATA WRANGLING PROJECT 05</div>
      <div class="hero-brand">Cairo Transit</div>
      <div class="hero-studio">Mobility Intelligence Studio</div>
      <p class="hero-tagline">Connecting Data. Mapping Cairo. Discovering Mobility.</p>
      <p class="hero-sub">Network coverage, source integration and data quality for Greater Cairo stations and lines</p></div>
      <div class="hero-hero-side"><span class="hero-chip lavender">{theme_label}</span>
      <span class="hero-chip mint">Frozen source release</span></div></div>""")


def map_figure(stations, links, lines, color):
    names=lines.set_index("line_id").line_name.to_dict()
    all_lines=links.groupby("station_id").line_id.agg(lambda ids: " / ".join(names.get(i,i) for i in sorted(ids)))
    points=stations.assign(known_lines=stations.station_id.map(all_lines).fillna("Unknown"))
    if color=="Line":
        points=points.merge(links[["station_id","line_id"]],on="station_id",how="left",validate="one_to_many")
        points["series"]=points.line_id.map(names).fillna("Unknown line")
        palette={names.get(k,k):v for k,v in LINE_COLORS.items()}|{"Unknown line":TOKENS["neutral"]}
    else:
        points["series"]=points.transport_mode
        palette=MODES
    fig=px.scatter(points,x="longitude",y="latitude",color="series",color_discrete_map=palette,
                   labels={"series":color,"longitude":"Longitude (°E)","latitude":"Latitude (°N)"},
                   hover_name="name_en",hover_data={"name_ar":True,"station_id":True,"known_lines":True,
                                                 "sources":True,"operational_status":True,
                                                 "transport_mode":True})
    fig.update_traces(marker={"size":7,"opacity":.82})
    fig.update_yaxes(scaleanchor="x",scaleratio=1.15)
    return fig


def overview(s,l,b):
    quality=summary("data_quality_summary").set_index("metric")["count"]
    val=json.loads((REPORTS/"validation_summary.json").read_text(encoding="utf-8"))
    brand_hero()
    linked=int(truth(s.has_eligible_line).sum())
    kpi_cards([
        ("train","Station entities",f"{len(s):,}","Publication-eligible station records",TOKENS["rose"]),
        ("lines","Eligible lines",f"{len(l):,}","Snapshot-evidenced lines",TOKENS["blue"]),
        ("link","Station–line links",f"{len(b):,}",f"{linked:,} entities carry a line",TOKENS["mint"]),
        ("bus","Mode categories",f"{s.transport_mode.nunique():,}","Bus · Metro · Monorail · Multimodal",TOKENS["butter"]),
        ("check","Accepted matches",f"{quality['accepted']:,}",f"Cross-source pairs below {MATCH_DISTANCE:g} m",TOKENS["mint"]),
        ("rows","Prepared source rows",f"{quality['source_records']:,}","Raw records before matching",TOKENS["blue"]),
        ("swap","Interchanges",f"{len(published('interchange_stations')):,}","Stations on two or more lines",TOKENS["lavender"]),
        ("shield","Validation",f"{val['PASS']} passed",f"{val['WARNING']} warnings · {val['FAIL']} blocking",TOKENS["rose"]),
    ])
    if val["FAIL"]:
        st.error(f"{val['FAIL']} blocking checks failed.")
    gtfs_stops=published("bus_gtfs/gtfs_stops")
    gtfs_routes=published("bus_gtfs/gtfs_routes")
    gtfs_bridge=published("bus_gtfs/project_stop_routes")
    section("Dated TfC bus coverage")
    kpi_cards([
        ("bus","GTFS stops",f"{len(gtfs_stops):,}","Stops served by the selected bus routes",TOKENS["mint"]),
        ("lines","Route variants",f"{len(gtfs_routes):,}","Original route IDs in the frozen feed",TOKENS["blue"]),
        ("link","Stop–route links",f"{len(published('bus_gtfs/gtfs_stop_routes')):,}","Dated memberships with trip witnesses",TOKENS["lavender"]),
        ("check","Bus entities linked",f"{gtfs_bridge.station_id.nunique():,}","Project Bus stations with GTFS evidence",TOKENS["butter"]),
    ])
    st.caption("TfC stops, line variants and trip-backed memberships are included in the published network.")
    c,d=st.columns([1.35,1])
    with c:
        section("Top 15 lines by station count")
        top = summary("station_counts_by_line").nlargest(15, "station_count").sort_values("station_count")
        bar(top,"station_count","line_name",by="line_id",
            colors=LINE_COLORS,horizontal=True,key="overview-lines",legend=False)
    with d:
        section("Transport modes")
        bar(summary("station_counts_by_mode"),"transport_mode","station_count",by="transport_mode",colors=MODES,key="overview-modes")
    c,d=st.columns([1.35,1])
    with c:
        section("Station geography")
        chart(map_figure(s,b,l,"Mode"),key="overview-map")
    with d:
        section("Main merge coverage")
        merge=table(ROOT/PUB["handover_dir"]/"merge_counts.csv")
        pair=merge.loc[merge.left_source.eq("Wikipedia") & merge.right_source.eq("OSM")].iloc[0]
        bar(pd.DataFrame({"Population":["Both","Wikipedia only","OSM only"],"Entities":[pair.both,pair.left_only,pair.right_only]}),
            "Population","Entities",by="Population",key="overview-coverage",
            colors={"Both":TOKENS["mint"],"Wikipedia only":TOKENS["butter"],"OSM only":TOKENS["blue"]})
    st.info(f"Three-source audit inventory: {quality['integrated_entities']:,} entities. "
            "The dated TfC feed supplies the published CTA 990 stop memberships. Current operation is generally unknown.")
    timestamp=ROOT/Path(PUB["log_file"]).parent/"last_success_utc.json"
    if timestamp.is_file():
        st.caption("Last successful offline build: "+json.loads(timestamp.read_text(encoding="utf-8"))["completed_at_utc"])


def reset_map_filters():
    st.session_state.update({
        "map-modes": [], "map-lines": [], "map-sources": [], "map-query": "",
        "map-membership": "Any", "map-inter": "Any", "map-status": [], "map-color": "Mode",
    })


def network_map(s,l,b):
    hero("NETWORK MAP","Station geography","Observed station points. Zoom, pan and inspect the source evidence.")
    w,x,y=st.columns(3)
    modes=w.multiselect("Transport modes",sorted(s.transport_mode.unique()),key="map-modes")
    chosen=x.multiselect("Visible line",l.line_id.tolist(),format_func=l.set_index("line_id").line_name.to_dict().get,key="map-lines")
    sources = sorted({source for value in s.sources for source in value.split("|")})
    selected_sources=y.multiselect("Source",sources,key="map-sources")
    w,x,y=st.columns(3)
    query=w.text_input("Station name or ID",key="map-query")
    membership=x.selectbox("Line membership",["Any","Known","Unknown"],key="map-membership")
    interchange=y.selectbox("Interchange",["Any","Only interchanges","Exclude interchanges"],key="map-inter")
    w,x=st.columns(2)
    service=w.multiselect("Lifecycle evidence",sorted(s.operational_status.unique()),key="map-status")
    color=x.radio("Color by",["Mode","Line"],horizontal=True,key="map-color")
    st.button("Reset map filters", on_click=reset_map_filters)
    mask=search_text(s.name_ar+" "+s.name_en+" "+s.station_id,query)
    if modes: mask &= s.transport_mode.isin(modes)
    if chosen: mask &= s.station_id.isin(b.loc[b.line_id.isin(chosen),"station_id"])
    if selected_sources: mask &= s.sources.str.split("|").map(lambda names:bool(set(names).intersection(selected_sources)))
    if membership!="Any": mask &= truth(s.has_eligible_line).eq(membership=="Known")
    if interchange!="Any": mask &= truth(s.interchange_flag).eq(interchange=="Only interchanges")
    if service: mask &= s.operational_status.isin(service)
    subset=s.loc[mask]
    bridge=b.loc[b.station_id.isin(subset.station_id)]
    if chosen: bridge=bridge.loc[bridge.line_id.isin(chosen)]
    st.caption(f"{len(subset):,} of {len(s):,} eligible entities · WGS84 decimal degrees · offline coordinate view")
    if subset.empty:
        st.info("No stations match these map filters.")
    else:
        chart(map_figure(subset,bridge,l,color),height=630,key="map")
    grid(subset[["station_id","name_ar","name_en","transport_mode","sources","operational_status","has_eligible_line"]],
         "map-stations",height=215)


def analytics(s,l,b):
    hero("TRANSFORMATION","Network analytics","Tidy station–line relationships and partial opening dates")
    a=published("station_line_analytics")
    options=st.multiselect("Line filter",l.line_id.tolist(),format_func=l.set_index("line_id").line_name.to_dict().get)
    mode=st.multiselect("Station mode",sorted(s.transport_mode.unique()),key="analytics-mode")
    selected=s if not mode else s.loc[s.transport_mode.isin(mode)]
    if options: selected=selected.loc[selected.station_id.isin(b.loc[b.line_id.isin(options),"station_id"])]
    if options: a=a.loc[a.line_id.isin(options)]
    a=a.loc[a.station_id.isin(selected.station_id)]
    c,d=st.columns(2)
    with c:
        section("Top 15 lines in this selection")
        counts=a.groupby(["line_id","line_name"],as_index=False).station_id.nunique().rename(columns={"station_id":"stations"})
        bar(counts.nlargest(15, "stations").sort_values("stations"),"stations","line_name",
            horizontal=True,by="line_id",colors=LINE_COLORS,key="analytics-lines",legend=False)
    with d:
        section("Modes in this selection")
        bar(selected.transport_mode.value_counts().rename_axis("mode").reset_index(name="stations"),"mode","stations",by="mode",colors=MODES,key="analytics-modes")
    c,d=st.columns(2)
    with c:
        section("Known line membership")
        cover=truth(selected.has_eligible_line).map({True:"Known",False:"Unknown"}).value_counts().rename_axis("line").reset_index(name="stations")
        bar(cover,"line","stations",key="analytics-coverage")
    with d:
        section("Opening date precision")
        bar(a.date_precision.value_counts().rename_axis("precision").reset_index(name="relationships"),"precision","relationships",key="analytics-precision")
    y=pd.to_numeric(a.opening_year,errors="coerce").dropna().astype(int)
    c,d=st.columns(2)
    with c:
        section("Supported opening years")
        bar(y.value_counts().sort_index().rename_axis("year").reset_index(name="relationships"),"year","relationships",key="analytics-year")
    with d:
        section("Supported opening decades")
        bar((y//10*10).value_counts().sort_index().rename_axis("decade").reset_index(name="relationships"),"decade","relationships",key="analytics-decade")
    st.caption(f"{len(a)-len(y)} of {len(a)} relationships lack a selected opening year. Year and month precision are retained.")
    section("Interchanges")
    grid(published("interchange_stations").loc[lambda f:f.station_id.isin(selected.station_id)],"interchanges",225)
    section("Line coverage")
    grid(report("line_coverage_review").loc[lambda f:f.line_id.isin(options) if options else f.line_id.notna()],"line-coverage",245)
    section("Spatial coverage")
    chart(map_figure(selected,a[["station_id","line_id"]],l,"Line"),key="analytics-map")


def cleaning():
    hero("DATA WRANGLING","Cleaning & matching","Compare source records, matching decisions and retained evidence")
    a=report("station_match_review")
    b=report("before_after")
    c,d=st.columns(2)
    with c:
        section("Prepared records and grouping")
        grid(report("record_accounting"),"record-accounting",210)
        grid(b,"before-after",270)
    with d:
        section("Candidate outcomes")
        bar(a.match_status.value_counts().rename_axis("decision").reset_index(name="pairs"),"decision","pairs",key="clean-outcomes")
        section("Why matches await review")
        grid(a.loc[a.match_status.eq("needs_review"),"decision_reason"].value_counts().rename_axis("reason").reset_index(name="pairs"),
             "pending-reasons",240)
    c,d=st.columns(2)
    with c:
        section("Accepted distance")
        fig=px.histogram(a.loc[a.match_status.eq("accepted")],x="distance_m",nbins=28,labels={"distance_m":"Distance (m)"})
        fig.add_vline(x=MATCH_DISTANCE,line_dash="dash",line_color=TOKENS["failure"],
                      annotation_text=f"{MATCH_DISTANCE:g} m boundary")
        fig.update_xaxes(range=[0,MATCH_DISTANCE * 313 / 300])
        chart(fig,key="clean-distance")
    with d:
        section("Name similarity")
        chart(px.histogram(a,x="name_similarity_score",color="match_status",nbins=24,
                           labels={"name_similarity_score":"RapidFuzz score"}),key="clean-similarity")
    c,d=st.columns(2)
    with c:
        section("Missing source fields")
        missing=table(ROOT/PUB["handover_dir"]/"missing_before_after.csv")
        relevant=missing.loc[missing.column.isin(["name_ar","name_en","line"])].copy()
        relevant["field"]=relevant.source+" / "+relevant.column
        for column in ("pct_missing_before", "pct_missing_after"):
            relevant[column] = pd.to_numeric(relevant[column], errors="coerce").astype(float)
        long=relevant.melt(id_vars="field",value_vars=["pct_missing_before","pct_missing_after"],
                           var_name="Stage",value_name="pct")
        long["Stage"]=long.Stage.map({"pct_missing_before":"Before cleaning","pct_missing_after":"After cleaning"})
        long["label"]=long.pct.map(lambda v: f"{v:.1f}%")
        fig=px.bar(long,x="pct",y="field",color="Stage",barmode="group",orientation="h",text="label",
                   labels={"pct":"Missing source records (%)","field":"","Stage":"Stage"},
                   color_discrete_map={"Before cleaning":TOKENS["elevated"],"After cleaning":TOKENS["mint"]})
        fig.update_traces(textposition="outside",cliponaxis=False,textfont={"size":9})
        fig.update_xaxes(rangemode="tozero",range=[0,124])
        chart(fig,height=430,key="clean-missing")
    with d:
        section("Scope exclusions")
        scope=report("scope_review")
        exclusions=scope.loc[scope.eligibility_reason.ne(""),"eligibility_reason"].value_counts()
        grid(exclusions.rename_axis("reason").reset_index(name="entities"),"scope-exclusions",210)
        grid(summary("data_quality_summary").loc[lambda f:f.metric.str.contains("missing")],"missing-data-counts",210)
    section("Candidate review")
    a=a.assign(source_pair=a.source_a+" / "+a.source_b)
    c,d,e=st.columns(3)
    source=c.multiselect("Source pair",sorted(a.source_pair.unique()))
    status=d.multiselect("Match decision",sorted(a.match_status.unique()))
    reason=e.multiselect("Review reason",sorted(a.decision_reason.unique()))
    min_score,max_score=st.slider("Similarity score",0.,1.,(0.,1.),.01)
    low,high=st.slider("Distance (m)",0,450,(0,450))
    distances=pd.to_numeric(a.distance_m,errors="coerce")
    scores=pd.to_numeric(a.name_similarity_score,errors="coerce")
    mask=(distances.between(low,high)|distances.isna()) & scores.between(min_score,max_score)
    if source: mask &= a.source_pair.isin(source)
    if status: mask &= a.match_status.isin(status)
    if reason: mask &= a.decision_reason.isin(reason)
    st.caption("Candidate rejections are match decisions. A rejected pair does not delete either source record.")
    grid(a.loc[mask,["match_id","source_pair","station_name_a","station_name_b","name_similarity_score",
                     "distance_m","match_status","decision_reason","decision_origin"]],"filtered-match-review")
    with st.expander("Cleaning decisions"):
        grid(report("cleaning_changelog"),"cleaning-changelog")


def provenance(s,b):
    hero("INTEGRATION","Provenance explorer","Trace station names, coordinates and memberships to their source rows")
    st.html('<div class="trace-flow"><div><strong>Stations</strong>PK · station_id</div><div><strong>Station–line bridge</strong>Composite key · station_id + line_id</div><div><strong>Lines</strong>PK · line_id</div></div>')
    c,d=st.columns(2)
    with c:
        section("Source combination")
        data=summary("source_coverage_summary").loc[lambda f:f.dimension.eq("number_of_sources")]
        data=data.assign(sources=data.value.map(lambda v: f"{int(v)} source" if int(v)==1 else f"{int(v)} sources"))
        bar(data,"sources","station_count",key="provenance-counts")
    with d:
        section("Pairwise merge coverage")
        grid(table(ROOT/PUB["handover_dir"]/"merge_counts.csv"),"merge-coverage",195)
    with st.expander("Source record reconciliation"):
        grid(report("record_accounting"),"provenance-accounting",190)
    query=st.text_input("Find a station by name or ID",key="trace-query")
    options=s.loc[search_text(s.name_ar+" "+s.name_en+" "+s.station_id,query)]
    if options.empty:
        st.info("No station found. Try a different spelling or clear the search.")
        return
    labels={r.station_id:" · ".join(filter(None,[r.name_en,r.name_ar,r.station_id])) for r in options.itertuples()}
    sid=st.selectbox("Station",list(labels),format_func=labels.get)
    row=s.loc[s.station_id.eq(sid)]
    t=published("station_source_crosswalk").loc[lambda f:f.station_id.eq(sid)]
    section("Selected names and coordinates")
    st.dataframe(row[["name_ar","name_en","latitude","longitude","coordinate_source","coordinate_record_id",
                      "name_ar_source","name_en_source","opening_date","date_precision","opening_date_line_id"]],
                 hide_index=True,width="stretch")
    tabs=st.tabs(["Source records","Associated lines","Evidence and dates","Accepted matches"])
    with tabs[0]:
        keys=["source","source_record_id","source_line"]
        shared=[]
        for source,folder in (("GeoNames","geonames"),("OSM","osm"),("Wikipedia","wikipedia")):
            f=table(ROOT/"data/interim"/folder/f"{folder}_shared_view.csv").rename(columns={"line":"source_line"})
            shared.append(f[keys+["name_ar_normalized","name_en_normalized"]])
        grid(t.merge(pd.concat(shared),on=keys,how="left",validate="one_to_one"),"trace-original-records",empty="This station has no source crosswalk row.")
    with tabs[1]: grid(b.loc[b.station_id.eq(sid)],"trace-lines",empty="This station has no line membership in the published bridge.")
    with tabs[2]: grid(published("station_line_evidence").loc[lambda f:f.station_id.eq(sid)],"trace-evidence",empty="This station has no dated line evidence row.")
    with tabs[3]: grid(table(ROOT/PUB["handover_dir"]/"accepted_match_distances.csv").loc[lambda f:f.station_id.eq(sid)],"trace-matches",empty="This station has no accepted cross-source match.")


def validation():
    hero("QUALITY GATES","Validation results","Blocking checks, source limitations and raw-data provenance")
    v=report("validation_results")
    statuses=v.status.value_counts()
    kpi_cards([
        ("rows","Checks",f"{len(v):,}","Blocking and warning checks",TOKENS["lavender"]),
        ("check","Passed",f"{statuses.get('PASS',0):,}","Conditions satisfied",TOKENS["success"]),
        ("warn","Failed",f"{statuses.get('FAIL',0):,}","Blocking failures",TOKENS["failure"]),
        ("warn","Warnings",f"{statuses.get('WARNING',0):,}","Documented source limitations",TOKENS["warning"]),
    ])
    if statuses.get("FAIL",0): st.error("Blocking failures are present.")
    flagged=v.loc[v.status.ne("PASS")]
    if len(flagged):
        section("Warnings and failures")
        grid(flagged[["check","severity","status","failing_rows","explanation"]],"validation-flagged",190)
    test_path=REPORTS/"test_execution.json"
    if test_path.is_file():
        tests=json.loads(test_path.read_text(encoding="utf-8"))
        st.caption(f"Recorded suite: {tests['passed']} passed, {tests['failed']} failed, {tests['skipped']} skipped.")
    else: st.caption("Automated test execution has not been recorded in this copy.")
    status=st.multiselect("Validation status",["PASS","FAIL","WARNING"])
    grid(v.loc[v.status.isin(status)] if status else v,"validation-results",395)
    with st.expander("Raw SHA-256 and provenance"):
        grid(table(ROOT/"data/raw/MANIFEST.csv"),"raw-manifest",220)
    with st.expander("Line coverage and excluded routes"):
        grid(report("line_coverage_review"),"coverage-verification",240)


def figures():
    hero("EVIDENCE","Six figures","Every chart is generated by the pipeline from the published tables and the match review")
    notes=(REPORTS/"visualization_notes.md").read_text(encoding="utf-8")
    sections={}
    for block in notes.split("\n## ")[1:]:
        title,_,body=block.partition("\n")
        sections[title.split(". ",1)[-1].strip()]=body.strip()
    stems=[("01_stations_per_line","Stations per eligible line"),
           ("02_geographic_scatter","Geographic distribution by line"),
           ("03_match_distance","Distance between accepted name matches"),
           ("04_missingness","Missing values before and after cleaning"),
           ("05_numeric_distribution","OSM latitude before and after cleaning"),
           ("06_merge_coverage","Wikipedia–OSM merge coverage")]
    for stem,title in stems:
        section(title)
        left,right=st.columns([1.5,1])
        png=REPORTS/"figures"/f"{stem}.png"
        with left:
            st.image(str(png),width="stretch")
        with right:
            body=sections.get(title,"")
            lines=[line for line in body.splitlines() if line.strip() and not line.startswith("[")]
            st.markdown("\n\n".join(lines) if lines else "See the visualization notes.")
            st.download_button("Download this figure",png.read_bytes(),file_name=png.name,
                               mime="image/png",key=f"dl-{stem}")


def reset_explorer_filters():
    st.session_state.update({"explorer-query": "", "explorer-field": "Any", "explorer-values": []})


def explorer():
    hero("DOWNLOADS","Data explorer","Browse and export the currently displayed snapshot records")
    available={
        "Final stations":("final","stations"),"Final lines":("final","lines"),
        "Station–line links":("final","station_lines"),"Interchanges":("final","interchange_stations"),
        "Source crosswalk":("final","station_source_crosswalk"),"Cleaning statistics":("reports","cleaning_statistics"),
        "Match review":("reports","station_match_review"),"Validation results":("reports","validation_results"),
        "TfC GTFS route variants":("final","bus_gtfs/gtfs_routes"),
        "TfC GTFS stop–route links":("final","bus_gtfs/gtfs_stop_routes"),
        "TfC GTFS links to project stops":("final","bus_gtfs/project_stop_routes"),
        "Data dictionary":("final","data_dictionary"),
    }
    selected=st.selectbox("Dataset",list(available),key="explorer-table")
    typ,name=available[selected]
    a=published(name) if typ=="final" else report(name)
    fields=[col for col in ("transport_mode","source","line_id","operational_status","match_status","status") if col in a]
    c,d=st.columns((2,1))
    query=c.text_input("Search records",key="explorer-query")
    field=d.selectbox("Filter field",["Any"]+fields,key="explorer-field")
    values=st.multiselect("Filter values",sorted(a[field].astype(str).unique()) if field!="Any" else [],key="explorer-values")
    st.button("Reset explorer filters", on_click=reset_explorer_filters)
    mask=search_text(a.astype(str).agg(" ".join,axis=1),query)
    if field!="Any" and values: mask &= a[field].astype(str).isin(values)
    st.caption(f"{int(mask.sum()):,} of {len(a):,} rows")
    grid(a.loc[mask],f"explorer-{Path(name).name}",height=520)


def main():
    st.set_page_config(page_title="CAIRO TRANSIT · Mobility Intelligence Studio",page_icon="🚇",
                       layout="wide",initial_sidebar_state="expanded")
    css = Path(__file__).with_name("styles.css").read_text(encoding="utf-8-sig")
    tokens = "".join(f"--{key.replace('_','-')}: {value};" for key, value in TOKENS.items()
                     if isinstance(value, str) and value.startswith("#"))
    head = (f":root{{{tokens}color-scheme:{TOKENS['scheme']};}}"
            + ("h1,h2,h3,.hero-brand,.transit-label{font-family:'DejaVu Serif',Georgia,serif;}"
               ".hero-brand{letter-spacing:.01em;}"
               if TOKENS["serif"] else "")
            + ("[data-testid=\"stHeader\"]{background:var(--surface);}"
               ".stApp{background:var(--bg);}"
               ".hero-hero{background:linear-gradient(135deg,rgba(180,85,47,.06) 0%,rgba(47,108,158,.05) 50%,rgba(63,125,107,.05) 100%),var(--surface);"
               "box-shadow:0 10px 26px rgba(42,33,24,.10);}"
               ".hero-glow{opacity:.40;}"
               ".hero-chip{background:var(--elevated);color:var(--text);border:1px solid var(--border);}"
               ".kpi-card{box-shadow:0 6px 18px rgba(42,33,24,.10);}"
               ".trace-flow div{box-shadow:0 4px 12px rgba(42,33,24,.07);}"
               if TOKENS["scheme"]=="light" else "")
            + "[data-testid=\"stSidebar\"] [role=\"radiogroup\"] label{white-space:nowrap;font-size:.86rem;}")
    st.html("<style>"+css+"</style><style>"+head+"</style>")
    with st.sidebar:
        st.html('<div class="side-brand">CAIRO TRANSIT</div><div class="side-sub">Mobility Intelligence Studio</div>'
                '<hr class="side-rule">')
        requested=st.query_params.get("page")
        if requested in PAGES and st.session_state.get("navigation") in (None,""):
            st.session_state["navigation"]=requested
        page=st.radio("Section",PAGES,index=0,label_visibility="collapsed",key="navigation")
        st.divider()
        st.caption("Data Wrangling · Project 5")
        st.caption("GeoNames · OpenStreetMap · Wikipedia")
        st.caption("Transport for Cairo GTFS")
        st.caption(f"{TOKENS['label']} palette")
    try:
        s,l,b=(published(name) for name in ("stations","lines","station_lines"))
        pages={"Overview":lambda:overview(s,l,b),"Network map":lambda:network_map(s,l,b),
               "Network analytics":lambda:analytics(s,l,b),"Cleaning & matching":cleaning,
               "Provenance":lambda:provenance(s,b),"Validation":validation,"Figures":figures,
               "Data explorer":explorer}
        pages[page]()
    except FileNotFoundError as exc:
        st.error(f"Dataset missing: {Path(exc.filename or 'final output').name}. Run python -m src.pipeline from the project root.")


main()
