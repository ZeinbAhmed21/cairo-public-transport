from pathlib import Path

import pandas as pd
import pytest
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]


def read(name):
    return pd.read_csv(ROOT / "data" / "final" / name)


def test_published_network_reconciles():
    stations, lines = read("stations.csv"), read("lines.csv")
    bridge = read("station_lines.csv")
    analytics = read("station_line_analytics.csv")
    pairs = ["station_id", "line_id"]
    assert stations.station_id.is_unique and lines.line_id.is_unique
    assert not bridge.duplicated(pairs).any()
    assert set(bridge.station_id) <= set(stations.station_id)
    assert set(bridge.line_id) <= set(lines.line_id)
    assert set(map(tuple, bridge[pairs].values)) == set(map(tuple, analytics[pairs].values))
    assert set(read("interchange_stations.csv").station_id) == set(
        bridge.groupby("station_id").line_id.nunique().loc[lambda counts: counts > 1].index
    )
    assert read("analytical_tables/station_counts_by_mode.csv").station_count.sum() == len(stations)
    assert read("analytical_tables/station_counts_by_line.csv").station_count.sum() == len(bridge)


def test_vector_and_print_resolution_outputs():
    directory = ROOT / "reports" / "figures"
    pngs = sorted(directory.glob("*.png"))
    assert len(pngs) == 6
    for png in pngs:
        assert "<svg" in png.with_suffix(".svg").read_text(encoding="utf-8")
        with Image.open(png) as image:
            assert 299 <= image.info["dpi"][0] <= 301
            assert image.width >= 1800


def test_missingness_figure_includes_zero_missingness_fields():
    profile = pd.read_csv(ROOT / "reports/evidence/cleaning/field_profile.csv")
    comparable = profile.dropna(subset=["pct_missing_before", "pct_missing_after"])
    svg = (ROOT / "reports/figures/04_missingness.svg").read_text(encoding="utf-8")
    assert comparable.pct_missing_before.eq(0).any()
    for row in comparable.itertuples(index=False):
        assert f"{row.source} · {row.column} -->" in svg
    assert f"All {len(comparable)} comparable fields" in svg


def test_csv_check_rejects_changed_values(tmp_path):
    from src.common.conventions import CSV_ENCODING
    from src.stages.publication.validate import matches_csv

    expected = pd.DataFrame({"station_id": ["CAI-1"], "latitude": [30.0]})
    path = tmp_path / "stations.csv"
    expected.to_csv(path, index=False, encoding=CSV_ENCODING)
    assert matches_csv(path, expected)

    expected.assign(latitude=31.0).to_csv(path, index=False, encoding=CSV_ENCODING)
    assert not matches_csv(path, expected)


def test_raw_counts_and_cleaning_trace_reconcile_to_publication():
    from src.stages.publication.audit import SOURCE_KEYS

    counts = read("source_record_accounting.csv").set_index("source")
    dispositions = ["collection_scope_exclusions", "invalid_rows", "publication_scope_exclusions",
                    "route_metadata_rows", "retained_source_rows"]
    assert counts.raw_rows.eq(counts[dispositions].sum(axis=1)).all()
    raw_rejects = pd.read_csv(ROOT / "data/rejected/gtfs_excluded_stop_times.csv")
    assert raw_rejects.reject_reason.str.len().gt(0).all()
    assert len(raw_rejects) == counts.at["TfC GTFS", "collection_scope_exclusions"]
    assert not raw_rejects.duplicated(["trip_id", "stop_sequence"]).any()
    trace = read("station_cleaning_trace.csv").fillna("")
    original = read("station_source_crosswalk.csv").fillna("")
    assert set(trace[SOURCE_KEYS].itertuples(index=False, name=None)) == set(
        original[SOURCE_KEYS].itertuples(index=False, name=None))
    assert trace.evidence_file.map(lambda file: (ROOT / file).is_file()).all()


def test_publication_restores_previous_release_after_failed_disk_check(tmp_path, monkeypatch):
    from src.stages.publication import export as publishing

    final = tmp_path / "final"
    figure_dir = tmp_path / "figures"
    notes = tmp_path / "visualization_notes.md"
    for folder in (final, figure_dir):
        folder.mkdir()
        (folder / "previous.txt").write_text("previous release", encoding="utf-8")
    notes.write_text("previous notes", encoding="utf-8")
    rejected_dir = tmp_path / "data/rejected"
    rejected_dir.mkdir(parents=True)
    gtfs_rejections = rejected_dir / "gtfs_excluded_stop_times.csv"
    gtfs_rejections.write_text("previous rejections", encoding="utf-8")
    prior_scope = rejected_dir / "publication_scope_exclusions.csv"
    prior_scope.write_text("previous scope", encoding="utf-8")
    scope = pd.DataFrame({"source_record_id": ["excluded-id"], "reject_reason": ["outside area"]})

    def generate_figures(tables, path, findings):
        path.mkdir()
        (path / "new.txt").write_text("new figure", encoding="utf-8")
        findings.write_text("new notes", encoding="utf-8")

    def inspect(tables, dictionary, invalid, output_dir, figures, findings, scope_exclusions):
        pd.testing.assert_frame_equal(scope_exclusions, scope)
        return pd.DataFrame({"status": ["FAIL" if output_dir == final else "PASS"]})

    monkeypatch.setattr(publishing, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(publishing, "REPORTS", tmp_path)
    monkeypatch.setattr(publishing, "FINAL", final)
    monkeypatch.setattr(publishing, "FIGURE_DIR", figure_dir)
    monkeypatch.setattr(publishing, "build", lambda scope_exclusions: (
        {"stations.csv": pd.DataFrame({"station_id": ["CAI-1"]})}, None, None,
        pd.DataFrame({"reject_reason": ["outside area"]}),
    ))
    monkeypatch.setattr(publishing, "figures", generate_figures)
    monkeypatch.setattr(publishing, "inspect", inspect)
    monkeypatch.setattr(publishing, "write_reports", lambda results: {"FAIL": int(results.status.eq("FAIL").sum())})

    with pytest.raises(ValueError, match="Publication artifact verification failed"):
        publishing.run(scope)

    assert [p.name for p in final.iterdir()] == ["previous.txt"]
    assert [p.name for p in figure_dir.iterdir()] == ["previous.txt"]
    assert notes.read_text(encoding="utf-8") == "previous notes"
    assert gtfs_rejections.read_text(encoding="utf-8") == "previous rejections"
    assert prior_scope.read_text(encoding="utf-8") == "previous scope"
