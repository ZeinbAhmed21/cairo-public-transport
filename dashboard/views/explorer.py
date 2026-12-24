"""Dataset browser with search and CSV export."""
import streamlit as st
from dashboard.components import grid, hero, kpi_cards, section
from dashboard.data import published, report, search_text
from dashboard.theme import TOKENS
from pathlib import Path


def reset_explorer_filters():
    st.session_state.update({"explorer-query": "", "explorer-field": "Any", "explorer-values": []})


def explorer():
    hero("DOWNLOADS", "Data explorer", "Browse and export the currently displayed snapshot records")
    available = {
        "Final stations": ("final", "stations"), "Final lines": ("final", "lines"),
        "Station–line links": ("final", "station_lines"), "Interchanges": ("final", "interchange_stations"),
        "Source crosswalk": ("final", "station_source_crosswalk"),
        "Cleaning statistics": ("reports", "evidence/cleaning/field_profile"),
        "Match review": ("reports", "evidence/cleaning/station_match_review"),
        "Validation results": ("reports", "evidence/publication/validation_results"),
        "TfC GTFS route variants": ("final", "bus_gtfs/gtfs_routes"),
        "TfC GTFS stop–route links": ("final", "bus_gtfs/gtfs_stop_routes"),
        "TfC GTFS links to project stops": ("final", "bus_gtfs/project_stop_routes"),
        "Data dictionary": ("final", "data_dictionary"),
    }
    selected = st.selectbox("Dataset", list(available), key="explorer-table")
    typ, name = available[selected]
    a = published(name) if typ == "final" else report(name)
    kpi_cards([
        ("rows", "Rows in this dataset", f"{len(a):,}", f"Exported as {Path(name).name}.csv", TOKENS["cyan"]),
        ("lines", "Columns", f"{a.shape[1]:,}", "Every column is kept on export", TOKENS["violet"]),
        ("search", "Numeric fields", f"{len(a.select_dtypes('number').columns):,}", "Chartable without parsing", TOKENS["mint"]),
        ("map", "Datasets available", f"{len(available):,}", "Published tables and run reports", TOKENS["amber"]),
    ])
    fields = [col for col in ("transport_mode", "source", "line_id", "operational_status", "match_status", "status") if col in a]
    section("Filter and export")
    c, d = st.columns((2, 1))
    query = c.text_input("Search records", key="explorer-query")
    field = d.selectbox("Filter field", ["Any"] + fields, key="explorer-field")
    values = st.multiselect("Filter values", sorted(a[field].astype(str).unique()) if field != "Any" else [], key="explorer-values")
    st.button("Reset explorer filters", on_click=reset_explorer_filters)
    mask = search_text(a.astype(str).agg(" ".join, axis=1), query)
    if field != "Any" and values: mask &= a[field].astype(str).isin(values)
    st.caption(f"{int(mask.sum()):,} of {len(a):,} rows")
    grid(a.loc[mask], f"explorer-{Path(name).name}", height=520)
