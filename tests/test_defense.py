import pytest

from src.defense import documented_counts, make_report, published


def test_readme_counts_are_required():
    with pytest.raises(ValueError, match="counts"):
        documented_counts("A memo without published row counts.")


def test_replay_can_trace_real_wikipedia_and_gtfs_station_rows():
    _, crosswalk = published("station_source_crosswalk")
    ids = [next(row["station_id"] for row in crosswalk if row["source"] == source)
           for source in ("Wikipedia", "TfC GTFS")]
    report = make_report(ids)
    assert "All four frozen payload digests verified" in report
    assert "station table" in report and "stops.txt data row" in report
    assert "Publication identity" in report and "route evidence" in report
    assert all(f"## {key}" in report for key in ids)
