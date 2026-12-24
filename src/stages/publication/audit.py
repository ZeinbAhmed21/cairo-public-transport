"""Record-level cleaning evidence and source-to-publication row accounting."""
import pandas as pd

from src.sources.tfc_gtfs import MANIFEST as GTFS_MANIFEST, SOURCE
from src.common.conventions import CSV_ENCODING, PROJECT_ROOT
from src.common.integrity import read_manifest

SOURCE_KEYS = ["station_id", "source", "source_record_id", "source_line"]
TRACE_FIELDS = [*SOURCE_KEYS, "step", "field", "rule", "before", "after", "evidence_file"]


def read(path):
    return pd.read_csv(PROJECT_ROOT / path, encoding=CSV_ENCODING, dtype=str, keep_default_na=False)


def cleaning_trace(tables):
    crosswalk = tables["station_source_crosswalk.csv"]
    source_ids = crosswalk[SOURCE_KEYS]
    trace = []

    def record(frame, step, field, rule, before, after, evidence_file):
        trace.append(frame[SOURCE_KEYS].assign(
            step=step, field=field, rule=rule, before=frame[before], after=frame[after],
            evidence_file=evidence_file,
        ))

    for source, folder in (("GeoNames", "geonames"), ("OSM", "osm"), ("Wikipedia", "wikipedia")):
        path = f"data/interim/cleaning/{folder}_cleaned_for_matching.csv"
        prepared = read(path).rename(columns={"line": "source_line"})
        keys = ["source", "source_record_id", "source_line"]
        matches = source_ids.loc[source_ids.source.eq(source)].merge(
            prepared, on=keys, validate="one_to_one",
        )
        for lang in ("ar", "en"):
            normalized = f"name_{lang}_normalized"
            record(matches, "Name normalization", normalized, "Normalize source and alias spelling for comparison",
                   f"name_{lang}", normalized, path)
        record(matches, "Mode standardization", "transport_mode", "Map the observed transport type to a project mode",
               "station_type", "transport_mode", path)
        record(matches, "Source identity", "match_entity_id", "Apply the source grouping and preserve the canonical ID",
               "source_record_id", "match_entity_id", "data/interim/cleaning/station_record_mapping.csv")
        record(matches, "Record disposition", "record_status", "Retain the source disposition and canonical witness",
               "canonical_record_id", "record_status", "data/interim/cleaning/station_record_mapping.csv")

    path = "reports/evidence/sources/wikipedia/wikipedia_cleaning_changelog.csv"
    wiki = read(path).rename(columns={"source_row_id": "source_record_id", "column": "field"})
    wiki_trace = source_ids.loc[source_ids.source.eq("Wikipedia")].merge(wiki, on="source_record_id", validate="one_to_many")
    trace.append(wiki_trace.assign(step="Wikipedia preparation", evidence_file=path)[TRACE_FIELDS])

    path = "data/final/bus_gtfs/network_stop_crosswalk.csv"
    identities = tables["bus_gtfs/network_stop_crosswalk.csv"].rename(columns={"gtfs_stop_id": "source_record_id"})
    feed_trace = source_ids.loc[source_ids.source.eq(SOURCE)].merge(
        identities, on=["station_id", "source_record_id"], validate="one_to_one",
    )
    record(feed_trace, "TfC stop identity", "identity_status", "Reuse a station only after a mutual exact-name match",
           "source_record_id", "identity_status", path)

    record(crosswalk, "Publication identity", "station_id", "Retain source evidence under its published station ID",
           "source_entity_id", "station_id", "data/final/station_source_crosswalk.csv")
    dates = tables["station_line_evidence.csv"]
    dated = dates.loc[dates.date_parse_status.eq("parsed")]
    record(dated, "Opening date", "opening_date", "Serialize with ISO placeholders and retain source precision",
           "opening_date_raw", "opening_date", "data/final/station_line_evidence.csv")
    result = pd.concat(trace, ignore_index=True).drop_duplicates()
    return result.sort_values([*SOURCE_KEYS, "step", "field", "rule"], ignore_index=True)


def source_accounting(tables, gtfs_exclusions, scope_exclusions):
    snapshots = {entry["file"].split("/", 1)[0]: int(entry["rows"]) for entry in read_manifest()}
    published = tables["station_source_crosswalk.csv"]
    source_eligible = published.groupby("source").station_id.nunique()
    prepared = read("reports/evidence/integration/record_accounting.csv").set_index("source")
    filtered = read("data/rejected/geonames_filter_exclusions.csv")
    ignored_features = {"GeoNames": len(filtered), "OSM": 0, "Wikipedia": 0}
    metadata_counts = {"OSM": snapshots["osm"] - int(prepared.at["OSM", "input_records"])}
    raw_units = {"GeoNames": "gazetteer rows", "OSM": "features and route relations", "Wikipedia": "station–line rows"}
    rows = []
    for source, unit in raw_units.items():
        raw = snapshots[source.casefold()]
        invalid = int(prepared.at[source, "invalid_records"])
        metadata = metadata_counts.get(source, 0)
        initial = ignored_features[source]
        final_ids = published.loc[published.source.eq(source), "source_record_id"]
        excluded_ids = scope_exclusions.loc[scope_exclusions.source.eq(source), "source_record_id"]
        outside = len(set(excluded_ids) - set(final_ids))
        retained = final_ids.nunique()
        rows.append((source, unit, raw, initial, invalid, outside, metadata, retained, source_eligible[source]))
    gtfs, = read_manifest(GTFS_MANIFEST)
    events = tables["bus_gtfs/gtfs_stop_routes.csv"]
    rows.append((SOURCE, "stop-time rows", int(gtfs["rows"]), len(gtfs_exclusions), 0, 0, 0,
                 int(events.stop_time_count.sum()), source_eligible[SOURCE]))
    return pd.DataFrame(rows, columns=[
        "source", "raw_unit", "raw_rows", "collection_scope_exclusions", "invalid_rows",
        "publication_scope_exclusions", "route_metadata_rows", "retained_source_rows", "published_stations",
    ])
