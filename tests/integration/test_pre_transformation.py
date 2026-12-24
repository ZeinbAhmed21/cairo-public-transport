from pathlib import Path

import pandas as pd

from src.common.conventions import PROJECT_ROOT
from src.stages.integration.handover import DEST, REPORTS, eligibility


def test_handoff_line_ids_and_bus_990_audit():
    lines = pd.read_csv(DEST / "lines.csv")
    coverage = pd.read_csv(REPORTS / "evidence/integration/line_coverage_review.csv").set_index("line_id")
    links = pd.read_csv(DEST / "station_lines.csv")
    stations = pd.read_csv(DEST / "stations.csv")
    trace = pd.read_csv(PROJECT_ROOT / "data/rejected/publication_scope_exclusions.csv")
    assert lines.line_id.is_unique and stations.station_id.is_unique
    assert not links.duplicated(["station_id", "line_id"]).any()
    assert set(links.station_id) <= set(stations.station_id)
    assert set(links.line_id) == set(lines.line_id)
    assert links.groupby("line_id").station_id.nunique().min() >= 2
    assert "bus:ref:990" not in set(lines.line_id)
    assert coverage.at["bus:ref:990", "exclusion_reason"] == "no_explicit_stop_or_platform_membership"
    assert "outside_target_modes" in set(trace.reject_reason)
    assert "under_construction" in set(trace.source_lifecycle_status)


def test_unresolved_candidate_pairs_do_not_delete_valid_source_records():
    trace = pd.read_csv(PROJECT_ROOT / "data/interim/integration/station_source_crosswalk.csv", dtype=str,
                        keep_default_na=False)
    review = pd.read_csv(REPORTS / "evidence/cleaning/station_match_review.csv", dtype=str, keep_default_na=False)
    rejected = review.loc[review.match_status.eq("rejected")]
    identifiers = set(zip(trace.source, trace.source_record_id))
    assert set(zip(rejected.source_a, rejected.record_id_a)) <= identifiers
    assert set(zip(rejected.source_b, rejected.record_id_b)) <= identifiers


def test_integration_preserves_opening_text_and_precision():
    evidence = pd.read_csv(PROJECT_ROOT / "data/interim/integration/station_line_evidence.csv",
                           dtype=str, keep_default_na=False)
    wiki = evidence.loc[evidence.source.eq("Wikipedia")].set_index("source_record_id")
    expected = pd.read_csv(PROJECT_ROOT / "data/interim/sources/wikipedia/wikipedia_stations.csv",
                           dtype=str, keep_default_na=False).set_index("source_row_id")
    assert wiki.opening_date_raw.sort_index().equals(expected.opening_date_raw.sort_index())
    assert (wiki.opening_date_precision != "").any()

def test_transformation_preflight_agrees_with_saved_handover():
    from src.stages.integration.preflight import verify_folder

    result = verify_folder()
    assert len(result) == 12
    assert result.passed.all()


def test_date_preflight_preserves_precision_and_rejects_impossible_dates():
    from src.stages.integration.preflight import valid_date_token

    assert valid_date_token("2012", "year")
    assert valid_date_token("2012-04", "month")
    assert valid_date_token("2012-02-29", "day")
    assert not valid_date_token("2011-02-29", "day")
    assert not valid_date_token("2012-13", "month")
    assert not valid_date_token("2012-01-01", "year")
    assert valid_date_token("", "")
