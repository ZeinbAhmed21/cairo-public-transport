"""Streamlit entry point for the Cairo transport dashboard."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
from dashboard.data import published
from dashboard.theme import TOKENS, apply_theme
from dashboard.views.explorer import explorer
from dashboard.views.network import analytics, network_map, overview
from dashboard.views.quality import cleaning, figures, provenance, validation
PAGES = ("Overview", "Network map", "Network analytics", "Cleaning & matching",
         "Provenance", "Validation", "Figures", "Data explorer")


def main():
    st.set_page_config(page_title="CAIRO TRANSIT · Mobility Intelligence Studio",page_icon="🚇",
                       layout="wide",initial_sidebar_state="expanded")
    apply_theme()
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
        views={"Overview":lambda:overview(s,l,b),"Network map":lambda:network_map(s,l,b),
               "Network analytics":lambda:analytics(s,l,b),"Cleaning & matching":cleaning,
               "Provenance":lambda:provenance(s,b),"Validation":validation,"Figures":figures,
               "Data explorer":explorer}
        views[page]()
    except FileNotFoundError as exc:
        st.error(f"Dataset missing: {Path(exc.filename or 'final output').name}. Run python -m src.pipeline from the project root.")


main()
