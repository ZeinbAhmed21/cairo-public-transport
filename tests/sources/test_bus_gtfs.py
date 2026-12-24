import pandas as pd

from src.sources.tfc_gtfs import LINE_PREFIX, MANIFEST, SOURCE, compare_stops
from src.common.conventions import CSV_ENCODING, PROJECT_ROOT
from src.common.integrity import read_manifest, verify_raw_file


def test_route_990_keeps_both_feed_variants_and_original_witnesses():
    row, = read_manifest(MANIFEST)
    verify_raw_file(MANIFEST.parent / row["file"], MANIFEST)
    folder = PROJECT_ROOT / "data/final/bus_gtfs"
    routes = pd.read_csv(folder / "gtfs_routes.csv")
    bridge = pd.read_csv(folder / "gtfs_stop_routes.csv", dtype={"gtfs_stop_id": str})
    variants = routes.loc[routes.route_short_name.eq("CTA 990"), "gtfs_route_id"]
    assert set(variants) == {"CTA_990", "A45ex-5A-EQJSEd1EPD_K"}
    membership = bridge.loc[bridge.gtfs_route_id.isin(variants)]
    assert len(membership) == 114 and membership.gtfs_stop_id.nunique() == 111
    assert not membership.duplicated(["gtfs_route_id", "gtfs_stop_id"]).any()
    assert membership.gtfs_trip_id.notna().all()


def test_shared_name_does_not_link_when_either_side_has_multiple_candidates():
    stations = pd.DataFrame([
        ("s1", "Bus", "", "Example Stop", 30.01, 31.21),
        ("s2", "Bus", "", "Example Stop", 30.0101, 31.21),
        ("s3", "Bus", "", "Another Stop", 30.02, 31.21),
    ], columns=["station_id", "transport_mode", "name_ar", "name_en", "latitude", "longitude"])
    stops = pd.DataFrame([
        ("1", "Example Stop", "", 30.01, 31.21),
        ("2", "Another Stop", "", 30.02, 31.21),
    ], columns=["gtfs_stop_id", "gtfs_stop_name", "gtfs_stop_name_ar", "latitude", "longitude"])
    result = compare_stops(stations, stops).set_index("station_id")
    assert result.link_status.to_dict() == {"s1": "ambiguous", "s2": "ambiguous", "s3": "linked"}


def test_every_feed_membership_is_published_with_its_trip_witness():
    final = PROJECT_ROOT / "data/final"
    types = {"gtfs_stop_id": str, "gtfs_route_id": str}
    feed = pd.read_csv(final / "bus_gtfs/gtfs_stop_routes.csv", dtype=types)
    stops = pd.read_csv(final / "bus_gtfs/network_stop_crosswalk.csv", dtype=types)
    lines = pd.read_csv(final / "lines.csv", dtype=types)
    bridge = pd.read_csv(final / "station_lines.csv")
    evidence = pd.read_csv(final / "station_line_evidence.csv", dtype=types)
    actual = evidence.loc[evidence.source.eq(SOURCE)]
    expected = feed.merge(stops, on="gtfs_stop_id", validate="many_to_one")
    expected["line_id"] = LINE_PREFIX + expected.gtfs_route_id
    witness = ["station_id", "line_id", "gtfs_stop_id", "gtfs_route_id", "gtfs_trip_id"]
    assert set(actual[witness].itertuples(index=False, name=None)) == set(expected[witness].itertuples(index=False, name=None))
    pairs = ["station_id", "line_id"]
    public = bridge.loc[bridge.line_id.str.startswith(LINE_PREFIX)]
    assert len(public) == len(actual) == len(expected)
    assert set(public[pairs].itertuples(index=False, name=None)) == set(expected[pairs].itertuples(index=False, name=None))
    assert lines.loc[lines.transport_mode.eq("Bus"), "station_count"].min() >= 2
    assert actual.opening_date.isna().all()


def test_every_old_pending_pair_has_a_review_outcome():
    reports = PROJECT_ROOT / "reports"
    audited = pd.read_csv(reports / "reviews/pending_199_reassessment.csv", encoding=CSV_ENCODING)
    decisions = pd.read_csv(reports / "evidence/cleaning/station_match_review.csv", encoding=CSV_ENCODING)
    assert len(audited) == audited.match_id.nunique() == 199
    merged = audited.merge(decisions[["match_id", "match_status"]], on="match_id", validate="one_to_one")
    assert len(merged) == len(audited)
    expected = merged.review_disposition.map({"approve": "accepted", "reject": "rejected", "defer": "needs_review"})
    assert expected.eq(merged.match_status).all()
