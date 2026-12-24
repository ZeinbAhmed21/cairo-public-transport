import pandas as pd
import pytest

from src.stages.publication.dates import parse_opening_date, station_openings, transform_dates


@pytest.mark.parametrize(("raw", "result"), [
    ("1987", ((1987, None, None), "parsed")),
    ("Sep 1998", ((1998, 9, None), "parsed")),
    ("29 February 2024", ((2024, 2, 29), "parsed")),
    ("2024-04-01", ((2024, 4, 1), "parsed")),
    ("2024-04", ((2024, 4, None), "parsed")),
    ("2023-02-29", (None, "invalid")),
    ("31 Apr 2020", (None, "invalid")),
    ("03/04/2000", (None, "invalid")),
    ("", (None, "missing")),
])
def test_supported_date_precision(raw, result):
    assert parse_opening_date(raw) == result


def test_dates_resolve_by_station_line_and_keep_conflicts():
    evidence = pd.DataFrame([
        ("s1", "a", "OSM", "1", "2012"),
        ("s1", "a", "Wikipedia", "2", "February 2012"),
        ("s1", "b", "OSM", "3", "2020-01"),
        ("s1", "b", "Wikipedia", "4", "2020-02"),
        ("s2", "a", "OSM", "5", "unknown"),
    ], columns=["station_id", "line_id", "source", "source_record_id", "opening_date_raw"],
       index=[10, 11, 12, 13, 14])
    normalized, resolved, rejected, conflicts = transform_dates(evidence)
    rows = resolved.set_index(["station_id", "line_id"])
    assert len(normalized) == 5
    assert rows.loc[("s1", "a"), "opening_date"] == "2012-02-01"
    assert pd.isna(rows.loc[("s1", "a"), "opening_day"])
    assert rows.loc[("s1", "b"), "date_parse_status"] == "conflicting"
    assert rows.loc[("s1", "b"), "opening_date"] == ""
    assert set(conflicts.date_source_record_id) == {"3", "4"}
    assert rejected.date_source_record_id.tolist() == ["5"]


def test_station_openings_keep_earliest_line_and_partial_evidence():
    evidence = pd.DataFrame([
        ("transfer", "later", "Wikipedia", "1", "Jul 2002"),
        ("transfer", "first", "Wikipedia", "2", "1987"),
        ("stop", "bus", "TfC GTFS", "3", ""),
    ], columns=["station_id", "line_id", "source", "source_record_id", "opening_date_raw"])
    _, line_dates, _, _ = transform_dates(evidence)
    stations = pd.DataFrame({"station_id": ["transfer", "stop", "unlinked"]})
    result = station_openings(stations, line_dates).set_index("station_id")
    transfer = result.loc["transfer"]
    assert (transfer.opening_date, transfer.date_precision, transfer.opening_date_line_id) == ("1987-01-01", "year", "first")
    assert transfer.date_source_record_id == "2"
    assert pd.isna(transfer.opening_month) and pd.isna(transfer.opening_day)
    assert result.loc["stop", "date_parse_status"] == result.loc["unlinked", "date_parse_status"] == "missing"
