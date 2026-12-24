"""Cached access to published datasets and shared filter logic."""
import pandas as pd
import streamlit as st
from src.common.conventions import (
    CONFIG,
    PROJECT_ROOT as ROOT,
    match_distance_limit,
    normalize_arabic,
    normalize_english,
)


PUB = CONFIG["publication"]


MATCH_DISTANCE = match_distance_limit(CONFIG["matching"]["max_distance_m"])


FINAL = ROOT / PUB["final_dir"]


REPORTS = ROOT / PUB["reports_dir"]


ANALYTICS = PUB["analytics_dir"]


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
