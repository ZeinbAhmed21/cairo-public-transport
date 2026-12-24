"""Cleaning review, source provenance, validation and figure pages."""
import json
import pandas as pd
import plotly.express as px
import streamlit as st
from dashboard.components import bar, chart, grid, hero, kpi_cards, rings, section
from dashboard.data import (
    MATCH_DISTANCE,
    PUB,
    REPORTS,
    published,
    report,
    search_text,
    summary,
    table,
)
from dashboard.theme import TOKENS
from src.common.conventions import PROJECT_ROOT as ROOT


def cleaning():
    hero("DATA WRANGLING", "Cleaning & matching", "Compare source records, matching decisions and retained evidence")
    a = report("evidence/cleaning/station_match_review")
    b = report("history/before_after")
    decisions = a.match_status.value_counts()
    total = len(a)
    kpi_cards([
        ("check", "Candidate pairs", f"{total:,}", "Every name-and-distance comparison", TOKENS["cyan"]),
        ("link", "Accepted", f"{int(decisions.get('accepted', 0)):,}",
         f"{100 * int(decisions.get('accepted', 0)) / total:.1f}% of the pairs", TOKENS["mint"]),
        ("clock", "Awaiting review", f"{int(decisions.get('needs_review', 0)):,}",
         "Held for a human decision", TOKENS["amber"]),
        ("warn", "Rejected", f"{int(decisions.get('rejected', 0)):,}",
         f"{100 * int(decisions.get('rejected', 0)) / total:.1f}% with a recorded reason", TOKENS["rose"]),
    ])
    c, d = st.columns(2)
    with c:
        section("Prepared records and grouping")
        grid(report("evidence/integration/record_accounting"), "record-accounting", 210)
        grid(b, "before-after", 270)
    with d:
        section("Candidate outcomes")
        bar(a.match_status.value_counts().rename_axis("decision").reset_index(name="pairs"), "decision", "pairs",
            colors={"accepted": TOKENS["mint"], "needs_review": TOKENS["amber"], "rejected": TOKENS["rose"]},
            by="decision", key="clean-outcomes")
        section("Why matches await review")
        grid(a.loc[a.match_status.eq("needs_review"), "decision_reason"].value_counts().rename_axis("reason").reset_index(name="pairs"),
             "pending-reasons", 240)
    c, d = st.columns(2)
    with c:
        section("Accepted distance")
        fig = px.histogram(a.loc[a.match_status.eq("accepted")], x="distance_m", nbins=28, labels={"distance_m": "Distance (m)"})
        fig.add_vline(x=MATCH_DISTANCE, line_dash="dash", line_color=TOKENS["failure"],
                      annotation_text=f"{MATCH_DISTANCE:g} m boundary",
                      annotation_font={"color": TOKENS["failure"], "size": 11})
        fig.update_xaxes(range=[0, MATCH_DISTANCE * 313 / 300])
        chart(fig, key="clean-distance")
    with d:
        section("Name similarity")
        chart(px.histogram(a, x="name_similarity_score", color="match_status", nbins=24,
                           labels={"name_similarity_score": "RapidFuzz score"},
                           color_discrete_map={"accepted": TOKENS["mint"], "needs_review": TOKENS["amber"],
                                               "rejected": TOKENS["rose"]}), key="clean-similarity")
    c, d = st.columns(2)
    with c:
        section("Missing source fields")
        missing = report("evidence/cleaning/field_profile")
        relevant = missing.loc[missing.column.isin(["name_ar", "name_en", "line"])].copy()
        relevant["field"] = relevant.source + " / " + relevant.column
        for column in ("pct_missing_before", "pct_missing_after"):
            relevant[column] = pd.to_numeric(relevant[column], errors="coerce").astype(float)
        long = relevant.melt(id_vars="field", value_vars=["pct_missing_before", "pct_missing_after"],
                             var_name="Stage", value_name="pct")
        long["Stage"] = long.Stage.map({"pct_missing_before": "Before cleaning", "pct_missing_after": "After cleaning"})
        long["label"] = long.pct.map(lambda v: f"{v:.1f}%")
        fig = px.bar(long, x="pct", y="field", color="Stage", barmode="group", orientation="h", text="label",
                     labels={"pct": "Missing source records (%)", "field": "", "Stage": "Stage"},
                     color_discrete_map={"Before cleaning": "#334155", "After cleaning": TOKENS["mint"]})
        fig.update_traces(textposition="outside", cliponaxis=False, textfont={"size": 9, "color": TOKENS["muted"]})
        fig.update_xaxes(rangemode="tozero", range=[0, 124])
        chart(fig, height=430, key="clean-missing")
    with d:
        section("Scope exclusions")
        scope = report("evidence/integration/scope_review")
        exclusions = scope.loc[scope.eligibility_reason.ne(""), "eligibility_reason"].value_counts()
        grid(exclusions.rename_axis("reason").reset_index(name="entities"), "scope-exclusions", 210)
        grid(summary("data_quality_summary").loc[lambda f: f.metric.str.contains("missing")], "missing-data-counts", 210)
    section("Candidate review")
    a = a.assign(source_pair=a.source_a + " / " + a.source_b)
    c, d, e = st.columns(3)
    source = c.multiselect("Source pair", sorted(a.source_pair.unique()))
    status = d.multiselect("Match decision", sorted(a.match_status.unique()))
    reason = e.multiselect("Review reason", sorted(a.decision_reason.unique()))
    min_score, max_score = st.slider("Similarity score", 0., 1., (0., 1.), .01)
    low, high = st.slider("Distance (m)", 0, 450, (0, 450))
    distances = pd.to_numeric(a.distance_m, errors="coerce")
    scores = pd.to_numeric(a.name_similarity_score, errors="coerce")
    mask = (distances.between(low, high) | distances.isna()) & scores.between(min_score, max_score)
    if source: mask &= a.source_pair.isin(source)
    if status: mask &= a.match_status.isin(status)
    if reason: mask &= a.decision_reason.isin(reason)
    st.caption("Candidate rejections are match decisions. A rejected pair does not delete either source record.")
    grid(a.loc[mask, ["match_id", "source_pair", "station_name_a", "station_name_b", "name_similarity_score",
                      "distance_m", "match_status", "decision_reason", "decision_origin"]], "filtered-match-review")
    with st.expander("Cleaning decisions"):
        grid(report("cleaning_changelog"), "cleaning-changelog")


def provenance(s, b):
    hero("INTEGRATION", "Provenance explorer", "Trace station names, coordinates and memberships to their source rows")
    st.html('<div class="trace-flow"><div><strong>Stations</strong>PK · station_id</div>'
            '<div><strong>Station–line bridge</strong>Composite key · station_id + line_id</div>'
            '<div><strong>Lines</strong>PK · line_id</div></div>')
    section("Source combination")
    data = summary("source_coverage_summary").loc[lambda f: f.dimension.eq("number_of_sources")]
    data = data.assign(sources=data.value.map(lambda v: f"{int(v)} source" if int(v) == 1 else f"{int(v)} sources"))
    bar(data, "sources", "station_count", key="provenance-counts")
    section("Pairwise merge coverage")
    grid(report("evidence/integration/pair_counts"), "merge-coverage", 200)
    with st.expander("Source record reconciliation"):
        grid(report("evidence/integration/record_accounting"), "provenance-accounting", 190)
    query = st.text_input("Find a station by name or ID", key="trace-query")
    options = s.loc[search_text(s.name_ar + " " + s.name_en + " " + s.station_id, query)]
    if options.empty:
        st.info("No station found. Try a different spelling or clear the search.")
        return
    labels = {r.station_id: " · ".join(filter(None, [r.name_en, r.name_ar, r.station_id])) for r in options.itertuples()}
    sid = st.selectbox("Station", list(labels), format_func=labels.get)
    row = s.loc[s.station_id.eq(sid)]
    t = published("station_source_crosswalk").loc[lambda f: f.station_id.eq(sid)]
    section("Selected names and coordinates")
    st.dataframe(row[["name_ar", "name_en", "latitude", "longitude", "coordinate_source", "coordinate_record_id",
                      "name_ar_source", "name_en_source", "opening_date", "date_precision", "opening_date_line_id"]],
                 hide_index=True, width="stretch")
    tabs = st.tabs(["Source records", "Associated lines", "Evidence and dates", "Accepted matches"])
    with tabs[0]:
        keys = ["source", "source_record_id", "source_line"]
        shared = []
        for source, folder in (("GeoNames", "geonames"), ("OSM", "osm"), ("Wikipedia", "wikipedia")):
            f = table(ROOT / "data/interim/sources" / folder / f"{folder}_shared_view.csv").rename(columns={"line": "source_line"})
            shared.append(f[keys + ["name_ar_normalized", "name_en_normalized"]])
        grid(t.merge(pd.concat(shared), on=keys, how="left", validate="one_to_one"), "trace-original-records",
             empty="This station has no source crosswalk row.")
    with tabs[1]: grid(b.loc[b.station_id.eq(sid)], "trace-lines", empty="This station has no line membership in the published bridge.")
    with tabs[2]: grid(published("station_line_evidence").loc[lambda f: f.station_id.eq(sid)], "trace-evidence",
                       empty="This station has no dated line evidence row.")
    with tabs[3]: grid(table(ROOT / PUB["handover_dir"] / "accepted_match_distances.csv").loc[lambda f: f.station_id.eq(sid)],
                       "trace-matches", empty="This station has no accepted cross-source match.")


def validation():
    hero("QUALITY GATES", "Validation results", "Blocking checks, source limitations and raw-data provenance")
    v = report("evidence/publication/validation_results")
    statuses = v.status.value_counts()
    checks = len(v)
    kpi_cards([
        ("rows", "Checks", f"{checks:,}", "Blocking and warning checks", TOKENS["violet"]),
        ("check", "Passed", f"{statuses.get('PASS', 0):,}", "Conditions satisfied", TOKENS["success"]),
        ("warn", "Failed", f"{statuses.get('FAIL', 0):,}", "Blocking failures", TOKENS["failure"]),
        ("warn", "Warnings", f"{statuses.get('WARNING', 0):,}", "Documented source limitations", TOKENS["warning"]),
    ])
    rings([
        ("Passed", f"{statuses.get('PASS', 0)}", statuses.get("PASS", 0) / checks, f"of {checks} checks", TOKENS["success"]),
        ("Warnings", f"{statuses.get('WARNING', 0)}", statuses.get("WARNING", 0) / checks,
         f"of {checks} checks", TOKENS["warning"]),
        ("Blocking", f"{statuses.get('FAIL', 0)}", statuses.get("FAIL", 0) / checks, f"of {checks} checks", TOKENS["failure"]),
    ])
    if statuses.get("FAIL", 0): st.error("Blocking failures are present.")
    flagged = v.loc[v.status.ne("PASS")]
    if len(flagged):
        section("Warnings and failures")
        grid(flagged[["check", "severity", "status", "failing_rows", "explanation"]], "validation-flagged", 190)
    test_path = REPORTS / "evidence/publication/test_execution.json"
    if test_path.is_file():
        tests = json.loads(test_path.read_text(encoding="utf-8"))
        st.caption(f"Recorded suite: {tests['passed']} passed, {tests['failed']} failed, {tests['skipped']} skipped.")
    else: st.caption("Automated test execution has not been recorded in this copy.")
    status = st.multiselect("Validation status", ["PASS", "FAIL", "WARNING"])
    grid(v.loc[v.status.isin(status)] if status else v, "validation-results", 395)
    with st.expander("Raw SHA-256 and provenance"):
        grid(table(ROOT / "data/raw/MANIFEST.csv"), "raw-manifest", 220)
    with st.expander("Line coverage and excluded routes"):
        grid(report("evidence/integration/line_coverage_review"), "coverage-verification", 240)


def figures():
    hero("EVIDENCE", "Six figures", "Every chart is generated by the pipeline from the published tables and the match review")
    notes = (REPORTS / "visualization_notes.md").read_text(encoding="utf-8")
    sections = {}
    for block in notes.split("\n## ")[1:]:
        title, _, body = block.partition("\n")
        sections[title.split(". ", 1)[-1].strip()] = body.strip()
    stems = [("01_stations_per_line", "Stations per eligible line"),
             ("02_geographic_scatter", "Geographic distribution by line"),
             ("03_match_distance", "Distance between accepted name matches"),
             ("04_missingness", "Missing values before and after cleaning"),
             ("05_numeric_distribution", "OSM latitude before and after cleaning"),
             ("06_merge_coverage", "Wikipedia–OSM merge coverage")]
    for stem, title in stems:
        section(title)
        left, right = st.columns([1.5, 1])
        png = REPORTS / "figures" / f"{stem}.png"
        with left:
            st.image(str(png), width="stretch")
        with right:
            body = sections.get(title, "")
            lines = [line for line in body.splitlines() if line.strip() and not line.startswith("[")]
            st.markdown("\n\n".join(lines) if lines else "See the visualization notes.")
            st.download_button("Download this figure", png.read_bytes(), file_name=png.name,
                               mime="image/png", key=f"dl-{stem}")
