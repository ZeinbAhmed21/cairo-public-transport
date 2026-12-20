from pathlib import Path

import pandas as pd
import pytest
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]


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


def test_missingness_figure_plots_every_field_that_is_missing_somewhere():
    """The chart shows the fields with a missing value and the CSV keeps all of them.

    Plotting all 34 comparable fields made a 4,000-pixel chart in which the one
    field that changes could not be seen, so the figure now omits fields that
    are complete in every source and says how many it omitted.
    """
    profile = pd.read_csv(ROOT / "data/interim/transformation_input/missing_before_after.csv")
    comparable = profile.dropna(subset=["pct_missing_before", "pct_missing_after"])
    shown = comparable.loc[(comparable.pct_missing_before > 0) | (comparable.pct_missing_after > 0)]
    omitted = comparable.loc[~(comparable.pct_missing_before > 0) & ~(comparable.pct_missing_after > 0)]
    svg = (ROOT / "reports/figures/04_missingness.svg").read_text(encoding="utf-8")
    assert len(comparable) > 9 and len(shown) > 3 and len(omitted) > 0
    for row in shown.itertuples(index=False):
        assert f"{row.source} · {row.column} -->" in svg
    for row in omitted.itertuples(index=False):
        assert f"{row.source} · {row.column} -->" not in svg
    assert f"{len(omitted)} fields with no missing value" in svg


def test_csv_check_rejects_changed_values(tmp_path):
    from src.cairo_conventions import CSV_ENCODING
    from src.validation import matches_csv

    expected = pd.DataFrame({"station_id": ["CAI-1"], "latitude": [30.0]})
    path = tmp_path / "stations.csv"
    expected.to_csv(path, index=False, encoding=CSV_ENCODING)
    assert matches_csv(path, expected)

    expected.assign(latitude=31.0).to_csv(path, index=False, encoding=CSV_ENCODING)
    assert not matches_csv(path, expected)


def test_publication_restores_previous_release_after_failed_disk_check(tmp_path, monkeypatch):
    from src import publishing

    final = tmp_path / "final"
    figure_dir = tmp_path / "figures"
    notes = tmp_path / "visualization_notes.md"
    for folder in (final, figure_dir):
        folder.mkdir()
        (folder / "previous.txt").write_text("previous release", encoding="utf-8")
    notes.write_text("previous notes", encoding="utf-8")

    def generate_figures(tables, path, findings):
        path.mkdir()
        (path / "new.txt").write_text("new figure", encoding="utf-8")
        findings.write_text("new notes", encoding="utf-8")

    def inspect(tables, dictionary, invalid, output_dir, figures, findings):
        return pd.DataFrame({"status": ["FAIL" if output_dir == final else "PASS"]})

    monkeypatch.setattr(publishing, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(publishing, "REPORTS", tmp_path)
    monkeypatch.setattr(publishing, "FINAL", final)
    monkeypatch.setattr(publishing, "FIGURE_DIR", figure_dir)
    monkeypatch.setattr(publishing, "build", lambda: (
        {"stations.csv": pd.DataFrame({"station_id": ["CAI-1"]})}, None, None
    ))
    monkeypatch.setattr(publishing, "figures", generate_figures)
    monkeypatch.setattr(publishing, "inspect", inspect)
    monkeypatch.setattr(publishing, "write_reports", lambda results: {"FAIL": int(results.status.eq("FAIL").sum())})

    with pytest.raises(ValueError, match="Publication artifact verification failed"):
        publishing.run()

    assert [p.name for p in final.iterdir()] == ["previous.txt"]
    assert [p.name for p in figure_dir.iterdir()] == ["previous.txt"]
    assert notes.read_text(encoding="utf-8") == "previous notes"
