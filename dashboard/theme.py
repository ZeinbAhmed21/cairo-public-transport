"""Dashboard theme and Plotly defaults.

One palette lives here. Every page, chart and widget reads it from TOKENS or
from the CSS custom properties that apply_theme() derives from it, so the whole
dashboard can be re-skinned from this single dict.
"""
import plotly.express as px
import streamlit as st
from pathlib import Path
from src.common.conventions import RAIL_LINE_IDS


TOKENS = {
    "label": "Neon glass", "scheme": "dark", "template": "plotly_dark", "serif": False,
    # Ground, surfaces and glass
    "bg": "#060A12", "sidebar": "#080D16", "surface": "#0C131F", "card": "#0E1725", "elevated": "#16212F",
    # Accents. The five legacy names (blue, lavender, mint, butter, rose) are the
    # ones the views use; cyan/violet/amber are their plain-language aliases.
    "cyan": "#22D3EE", "violet": "#A78BFA", "amber": "#FBBF24", "sky": "#38BDF8",
    "blue": "#38BDF8", "lavender": "#A78BFA", "mint": "#34D399", "butter": "#FBBF24", "rose": "#FB7185",
    # Text and lines
    "text": "#E6EDF7", "muted": "#93A4BC", "border": "rgba(148,163,184,.16)",
    "success": "#34D399", "warning": "#FBBF24", "failure": "#F87171", "neutral": "#7C8DA6",
    "lines": ["#22D3EE", "#A78BFA", "#34D399", "#FBBF24", "#FB7185"],
}


SERIES = [TOKENS["cyan"], TOKENS["violet"], TOKENS["mint"], TOKENS["amber"], TOKENS["rose"], TOKENS["neutral"]]


# Bus carries 95% of the stations, so it takes a calm steel blue and the neon
# accents are left to the small modes that need to stand out.
MODES = {"Bus": "#4C6E93", "Metro": TOKENS["cyan"], "Monorail": TOKENS["violet"],
         "Multimodal": TOKENS["amber"], "Unknown": TOKENS["neutral"]}


LINE_COLORS = dict(zip(RAIL_LINE_IDS, TOKENS["lines"]))


FONT_STACK = "Cairo, 'Segoe UI', Arial, sans-serif"


px.defaults.color_discrete_sequence = SERIES
px.defaults.template = TOKENS["template"]


def color(value):
    """A palette colour with an alpha channel, for translucent glows."""
    value = value.lstrip("#")
    red, green, blue = (int(value[index:index + 2], 16) for index in (0, 2, 4))
    return f"rgba({red},{green},{blue},{{alpha}})"


def rgba(value, alpha):
    return color(value).format(alpha=alpha)


def apply_theme():
    css = (Path(__file__).parent / "assets" / "styles.css").read_text(encoding="utf-8-sig")
    tokens = "".join(f"--{key.replace('_','-')}: {value};" for key, value in TOKENS.items()
                     if isinstance(value, str) and value.startswith(("#", "rgb")))
    head = (f":root{{{tokens}color-scheme:{TOKENS['scheme']};}}"
            + "[data-testid=\"stSidebar\"] [role=\"radiogroup\"] label{white-space:nowrap;font-size:.9rem;}")
    st.html("<style>" + css + "</style><style>" + head + "</style>")
