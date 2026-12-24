"""Dashboard theme and Plotly defaults."""
import plotly.express as px
import streamlit as st
from pathlib import Path
from src.common.conventions import RAIL_LINE_IDS


TOKENS = {
    "label": "Warm paper", "scheme": "light", "template": "plotly_white", "serif": True,
    "bg": "#FBF7F0", "sidebar": "#F4EDE2", "surface": "#FFFFFF", "card": "#F4EDE2", "elevated": "#EADFCE",
    "lavender": "#7B5EA7", "blue": "#2F6C9E", "rose": "#B4552F", "mint": "#3F7D6B", "butter": "#8A6D2F",
    "text": "#2A2118", "muted": "#6B5B4A", "border": "#D8CBB8", "success": "#2F6B4F", "warning": "#8A6D2F",
    "failure": "#A33B2A", "neutral": "#6B5B4A",
    "lines": ["#B4552F", "#2F6C9E", "#3F7D6B", "#8A6D2F", "#7B5EA7"]}


SERIES = [TOKENS["blue"], TOKENS["rose"], TOKENS["mint"], TOKENS["butter"], TOKENS["lavender"], TOKENS["neutral"]]


MODES = {"Metro": TOKENS["blue"], "Bus": TOKENS["mint"], "Monorail": TOKENS["butter"],
         "Multimodal": TOKENS["rose"]}


LINE_COLORS = dict(zip(RAIL_LINE_IDS, TOKENS["lines"]))

px.defaults.color_discrete_sequence = SERIES
px.defaults.template = TOKENS["template"]


def apply_theme():
    css = (Path(__file__).parent / "assets" / "styles.css").read_text(encoding="utf-8-sig")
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
