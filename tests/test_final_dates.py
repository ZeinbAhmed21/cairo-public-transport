import pandas as pd
import pytest

from src.dates import parse_opening_date, transform_dates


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
    assert rows.loc[("s1", "a"), "opening_date"] == "2012-02"
    assert pd.isna(rows.loc[("s1", "a"), "opening_day"])
    assert rows.loc[("s1", "b"), "date_parse_status"] == "conflicting"
    assert rows.loc[("s1", "b"), "opening_date"] == ""
    assert set(conflicts.date_source_record_id) == {"3", "4"}
    assert rejected.date_source_record_id.tolist() == ["5"]
