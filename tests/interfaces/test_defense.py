import os
import subprocess
import sys

import pytest

from src.defense import PROJECT_ROOT, documented_counts, published


def test_readme_counts_are_required():
    with pytest.raises(ValueError, match="counts"):
        documented_counts("A memo without published row counts.")


def test_replay_can_trace_real_wikipedia_and_gtfs_station_rows():
    _, crosswalk = published("station_source_crosswalk")
    ids = [next(row["station_id"] for row in crosswalk if row["source"] == source)
           for source in ("Wikipedia", "TfC GTFS")]
    command = [sys.executable, "-m", "src.defense"]
    for station_id in ids:
        command.extend(["--station-id", station_id])
    result = subprocess.run(command, cwd=PROJECT_ROOT, check=True, capture_output=True,
                            encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "cp1252"})
    report = result.stdout
    assert any("\u0600" <= character <= "\u06ff" for character in report)
    assert "All four frozen payload digests verified" in report
    assert "station table" in report and "stops.txt data row" in report
    assert "Publication identity" in report and "route evidence" in report
    assert all(f"## {key}" in report for key in ids)
