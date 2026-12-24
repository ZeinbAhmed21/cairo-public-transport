"""Check the published contract and trace selected stations to their frozen sources."""
import argparse
import csv
from contextlib import redirect_stdout
import io
import json
import random
import re
import sys
from zipfile import ZipFile

from src.sources.tfc_gtfs import SOURCE, verify_feed
from src.common.conventions import CSV_ENCODING, PROJECT_ROOT
from src.sources.prepare import verify
from src.sources.wikipedia.scrape import parse_station_tables

SCHEMAS = {
    "stations": ("station_id", "name_ar", "name_en", "latitude", "longitude", "opening_date", "date_precision"),
    "lines": ("line_id", "line_name", "transport_mode"),
    "station_lines": ("station_id", "line_id"),
}


def published(name):
    path = PROJECT_ROOT / "data/final" / f"{name}.csv"
    with path.open(encoding=CSV_ENCODING, newline="") as handle:
        reader = csv.DictReader(handle)
        return reader.fieldnames, list(reader)


def raw_locations():
    root = PROJECT_ROOT / "data/raw"
    paths = {name: root / verify(key)["file"] for name, key in (
        ("GeoNames", "geonames"), ("OSM", "osm"), ("Wikipedia", "wikipedia"),
    )}
    with paths["GeoNames"].open(encoding=CSV_ENCODING) as handle:
        geo = {line.split("\t", 1)[0]: f"raw TSV line {number}" for number, line in enumerate(handle, 1)}
    elements = json.loads(paths["OSM"].read_bytes())["elements"]
    osm = {f"{item['type']}_{item['id']}": f"JSON elements[{index}]" for index, item in enumerate(elements)}
    with redirect_stdout(io.StringIO()):
        tables = parse_station_tables(paths["Wikipedia"].read_bytes())
    wiki = {row.source_row_id: f"station table {row.source_table}, data row {row.station_order}"
            for row in tables.itertuples(index=False)}
    paths[SOURCE], _ = verify_feed()
    with ZipFile(paths[SOURCE]) as archive, archive.open("stops.txt") as handle:
        feed = csv.DictReader(io.TextIOWrapper(handle, encoding=CSV_ENCODING, newline=""))
        gtfs = {row["stop_id"]: f"stops.txt data row {index}" for index, row in enumerate(feed, 1)}
    return paths, {"GeoNames": geo, "OSM": osm, "Wikipedia": wiki, SOURCE: gtfs}


def documented_counts(text):
    statement = re.search(
        r"\*\*([\d,]+) stations, ([\d,]+) lines/variants and ([\d,]+) relationships\*\*", text,
    )
    if not statement:
        raise ValueError("The README's published record counts are missing or malformed.")
    return {name: int(value.replace(",", "")) for name, value in zip(SCHEMAS, statement.groups())}


def make_report(station_ids=(), seed=None):
    expected = documented_counts((PROJECT_ROOT / "README.md").read_text(encoding="utf-8"))
    artifact_lines = []
    for name, required in SCHEMAS.items():
        header, records = published(name)
        absent = set(required) - set(header)
        if absent or len(records) != expected[name]:
            raise ValueError(f"{name}.csv disagrees with the README or required schema: {len(records)} rows, {absent=}.")
        artifact_lines.append(f"| `{name}.csv` | {len(records):,} | " + ", ".join(f"`{key}`" for key in required) + " |")
        if name == "stations":
            stations = {row["station_id"]: row for row in records}
    if not station_ids:
        picker = random.Random(seed) if seed is not None else random.SystemRandom()
        station_ids = picker.sample(sorted(stations), 3)
    if missing := set(station_ids) - stations.keys():
        raise ValueError(f"Unknown station ID(s): {', '.join(sorted(missing))}")
    paths, locations = raw_locations()
    _, crosswalk = published("station_source_crosswalk")
    _, cleaning = published("station_cleaning_trace")
    _, evidence = published("station_line_evidence")
    out = ["# Offline defense replay", "", "All four frozen payload digests verified. "
           "Published row counts match the README and all required columns are present.", "",
           "| File | Rows | Verified columns |", "| --- | ---: | --- |", *artifact_lines, ""]
    out += [f"Sampling seed: `{seed}`." if seed is not None else "Station rows selected for this trace.", ""]
    for station_id in dict.fromkeys(station_ids):
        station = stations[station_id]
        names = " / ".join(filter(None, (station["name_ar"], station["name_en"])))
        sources = [row for row in crosswalk if row["station_id"] == station_id]
        steps = [row for row in cleaning if row["station_id"] == station_id]
        witnesses = [row for row in evidence if row["station_id"] == station_id]
        if not sources or not steps:
            raise ValueError(f"Missing source records or cleaning evidence for {station_id}.")
        out += [f"## {station_id}" + (f" · {names}" if names else ""), ""]
        for source in sources:
            label, key = source["source"], source["source_record_id"]
            raw = paths[label].relative_to(PROJECT_ROOT).as_posix()
            out.append(f"- {label} `{key}` at {locations[label][key]}. [Raw file](../{raw})")
        out.append("")
        for row in steps:
            out.append(f"- {row['source_record_id']} · **{row['step']}** · `{row['field']}` · "
                       f"{row['before'] or '(empty)'} → {row['after'] or '(empty)'}. "
                       f"[Evidence](../{row['evidence_file']})")
        out.append("")
        for row in witnesses:
            route = row["osm_route_ids"] or row["gtfs_route_id"] or row["source_line"]
            trip = f", trip `{row['gtfs_trip_id']}`, sequence {row['stop_sequence']}" if row["gtfs_trip_id"] else ""
            out.append(f"- Line `{row['line_id']}` · {row['source']} `{row['source_record_id']}` · "
                       f"route evidence `{route}`{trip}.")
        out.append("")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--station-id", action="append", help="Trace a specific station. Can be repeated.")
    selection.add_argument("--seed", type=int, help="Repeatable sampling seed for three station rows.")
    args = parser.parse_args()
    print(make_report(args.station_id or (), args.seed))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
