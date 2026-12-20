"""Cleaning rules: names, missing values, duplicates and group review."""
import pandas as pd
import pytest

from src.cairo_conventions import CSV_ENCODING, PROJECT_ROOT, SHARED_COLUMNS
from src.cleaning import (
    SHARED_VIEW,
    clean_source,
    load_shared,
    mark_exact_duplicates,
    missing_statistics,
    normalize_arabic_name,
    normalize_english_name,
    review_osm_groups,
)


def group_frame(rows):
    """A minimal frame with the columns the OSM group review reads."""
    return pd.DataFrame(rows)


def osm_row(record_id, group, name_ar, name_en, lat, lon, station_type="bus", line=""):
    return {
        "source_record_id": record_id,
        "physical_station_group": group,
        "station_name": name_ar or name_en,
        "name_ar": name_ar,
        "name_en": name_en,
        "name_ar_normalized": normalize_arabic_name(name_ar) or "",
        "name_en_normalized": normalize_english_name(name_en) or "",
        "match_name_ar": name_ar,
        "match_name_en": name_en,
        "line": line,
        "lat": lat,
        "lon": lon,
        "has_coordinates": True,
        "station_type": station_type,
        "transport_mode": station_type,
        "record_status": "kept",
        "canonical_record_id": "",
        "duplicate_reason": "",
    }


def test_english_normalisation_folds_diacritics_and_drops_mahattat():
    assert normalize_english_name("Maḩaţţat Wardān") == "wardan"
    assert normalize_english_name("Mahattat Turah al Asmant") == "turah al asmant"
    assert normalize_english_name("Al-Shohadaa") == "al shohadaa"


def test_arabic_normalisation_uses_the_shared_rules():
    assert normalize_arabic_name("محطة ناصر") == "ناصر"
    assert normalize_arabic_name("الأوبرا") == "الاوبرا"
    assert normalize_arabic_name("") is None


def test_cleaning_keeps_every_record_and_the_original_columns():
    for source in ("GeoNames", "OSM", "Wikipedia"):
        raw = load_shared(source)
        item = clean_source(source)
        assert len(item.records) == len(raw)
        assert list(raw.columns)[: len(SHARED_COLUMNS)] == SHARED_COLUMNS
        merged = item.records.set_index("source_record_id")
        for _, row in raw.iterrows():
            cleaned = merged.loc[row["source_record_id"]]
            if isinstance(cleaned, pd.DataFrame):
                continue
            assert cleaned["name_ar"] == row["name_ar"]
            assert cleaned["name_en"] == row["name_en"]
            assert cleaned["line"] == row["line"]


def test_no_record_is_dropped_for_a_missing_value():
    item = clean_source("GeoNames")
    without_arabic = item.records.loc[item.records["name_ar"].eq("")]
    assert not without_arabic.empty
    assert without_arabic["record_status"].ne("excluded_invalid").all()
    assert without_arabic["match_entity_id"].ne("").all()


def test_same_name_and_point_do_not_merge_distinct_osm_ids():
    frame = pd.DataFrame([
        osm_row("node_1", "PHY_1", "ناصر", "Nasser", 30.05, 31.25),
        osm_row("node_2", "PHY_1", "ناصر", "Nasser", 30.05, 31.25),
    ])
    marked = mark_exact_duplicates(frame)
    assert marked["record_status"].tolist() == ["kept", "kept"]


def test_interchange_rows_on_different_lines_are_not_duplicates():
    frame = pd.DataFrame([
        osm_row("WIKI-T1-R019", "W1", "السادات", "Sadat", 30.0444, 31.2355, line="Line 1"),
        osm_row("WIKI-T2-R010", "W1", "السادات", "Sadat", 30.0444, 31.2355, line="Line 2"),
    ])
    marked = mark_exact_duplicates(frame)
    assert marked["record_status"].tolist() == ["kept", "kept"]


def test_a_group_with_one_name_stays_one_station():
    frame = group_frame([
        osm_row("node_1", "PHY_1", "ناصر", "Nasser", 30.05, 31.25),
        osm_row("node_2", "PHY_1", "ناصر", "Nasser", 30.0505, 31.25),
    ])
    frame["feature_role"] = ["station", "platform"]
    frame["transport_mode"] = "subway"
    reviewed, decisions = review_osm_groups(frame, 0.80)
    assert decisions.iloc[0]["decision"] == "group_confirmed"
    assert reviewed["match_entity_id"].nunique() == 1


def test_a_bilingual_group_is_not_split_by_its_second_language():
    frame = group_frame([
        osm_row("node_1", "PHY_1", "ناصر", "Nasser", 30.05, 31.25),
        osm_row("node_2", "PHY_1", "ناصر", "Nasser Station", 30.0502, 31.25),
    ])
    frame["feature_role"] = ["station", "platform"]
    frame["transport_mode"] = "subway"
    reviewed, decisions = review_osm_groups(frame, 0.80)
    assert decisions.iloc[0]["decision"] == "group_confirmed"
    assert reviewed["match_entity_id"].nunique() == 1


def test_a_group_with_two_different_names_is_split():
    frame = group_frame([
        osm_row("node_1", "PHY_1", "", "Hyper One", 30.05, 31.25),
        osm_row("node_2", "PHY_1", "موقف ميكروباص", "", 30.0509, 31.25),
    ])
    reviewed, decisions = review_osm_groups(frame, 0.80)
    assert decisions.iloc[0]["decision"] == "kept_separate"
    assert reviewed["match_entity_id"].nunique() == 2


def test_missing_statistics_cover_every_column_before_and_after():
    raw = load_shared("Wikipedia")
    item = clean_source("Wikipedia")
    statistics = missing_statistics("Wikipedia", raw, item.records, item.records.columns)
    assert set(statistics["column"]) == set(item.records.columns)
    assert (statistics["rows_before"] == len(raw)).all()
    assert (statistics["rows_after"] == len(item.records)).all()


def grouped(names, metres, mode="subway", same_id=True):
    rows = [osm_row(f"node_{i}", "PHY_1", "", name, 30.05 + distance / 111195, 31.25, mode)
            for i, (name, distance) in enumerate(zip(names, metres))]
    for r in rows:
        r["feature_role"] = "bus_stop" if mode == "bus" else "station"
        r["supporting_identity"] = "Q10" if same_id else ""
    return review_osm_groups(group_frame(rows), 0.80)


def test_transitive_name_bridge_cannot_merge_incompatible_members():
    rows, groups = grouped(["abcd", "abcde", "bcde"], [0, 20, 40])
    assert rows.match_entity_id.nunique() == 2
    assert groups.record_count.max() == 2


def test_pairwise_spatial_checks_apply_after_splitting():
    rows, groups = grouped(["Nasser"] * 4, [0, 70, 140, 260])
    assert rows.match_entity_id.nunique() > 1
    assert (groups.max_distance_m <= groups.radius_limit_m).all()
    assert groups.record_count.sum() == 4


@pytest.mark.parametrize("name", ["", "Same bus name"])
def test_unnamed_or_distinct_bus_stops_need_a_shared_identifier(name):
    rows, groups = grouped([name, name], [0, 15], "bus", same_id=False)
    assert rows.match_entity_id.nunique() == 2
    assert all(groups.record_count.eq(1))


def test_repeated_source_identity_is_flagged():
    row = osm_row("node_1", "P", "ناصر", "Nasser", 30.05, 31.25)
    assert mark_exact_duplicates(pd.DataFrame([row, row])).record_status.tolist() == [
        "kept", "duplicate_of_canonical"]
