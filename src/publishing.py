"""Validate staged outputs before publishing the deterministic snapshot."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from .cairo_conventions import CSV_ENCODING, PROJECT_ROOT
from .publication_audit import SOURCE_KEYS
from .transformation import REPORTS, SETTINGS, build, write_date_report
from .validation import inspect, write_reports
from .visualization import figures

FINAL = PROJECT_ROOT / SETTINGS["final_dir"]
FIGURE_DIR = PROJECT_ROOT / SETTINGS["figures_dir"]
KEYS = {
    "stations.csv": ("station_id",), "lines.csv": ("line_id",),
    "station_lines.csv": ("station_id", "line_id"),
    "station_line_analytics.csv": ("station_id", "line_id"),
    "station_source_crosswalk.csv": ("source", "source_record_id", "source_line"),
    "station_line_evidence.csv": ("source", "source_record_id", "line_id"),
    "interchange_stations.csv": ("station_id",),
    "station_counts_by_line.csv": ("line_id",),
    "station_counts_by_mode.csv": ("transport_mode",),
    "opening_date_summary.csv": ("dimension", "value"),
    "source_coverage_summary.csv": ("dimension", "value"),
    "data_quality_summary.csv": ("population", "metric"),
    "geographic_summary.csv": ("transport_mode",),
    "gtfs_stops.csv": ("gtfs_stop_id",),
    "gtfs_routes.csv": ("gtfs_route_id",),
    "gtfs_stop_routes.csv": ("gtfs_route_id", "gtfs_stop_id"),
    "project_stop_candidates.csv": ("station_id", "gtfs_stop_id"),
    "project_stop_routes.csv": ("station_id", "gtfs_route_id"),
    "network_stop_crosswalk.csv": ("gtfs_stop_id",),
    "station_cleaning_trace.csv": (*SOURCE_KEYS, "step", "field", "rule"),
    "source_record_accounting.csv": ("source",),
}
NOTES = {
    "station_id": "Stable integrated station identifier",
    "line_id": "Normalized source-supported line identifier",
    "source_record_id": "Original source's record identifier",
    "source_line": "Original normalized source membership; blank when no line evidence exists",
    "operational_status": "Explicit lifecycle evidence or unknown",
    "opening_date": "ISO calendar date with day/month placeholders when required by the precision",
    "opening_date_line_id": "Line supplying the earliest evidenced station opening",
    "opening_date_raw": "Opening date text preserved from the source",
    "date_precision": "Granularity actually supported by source evidence",
    "date_parse_status": "Parse or conflict decision at the table's grain",
    "opening_year": "Supported calendar year",
    "opening_month": "Supported calendar month; blank on year-only evidence",
    "opening_day": "Supported calendar day; blank on year/month-only evidence",
    "source_count": "Distinct source count at the table's grain",
    "evidence_rows": "Count of supporting original station-line evidence rows",
    "mode_evidence": "Observed source modes before exclusive analytical grouping",
    "has_eligible_line": "Whether at least one eligible station-line link is evidenced",
    "membership_evidence": "Pipe-separated source and original ID pairs supporting this membership",
    "osm_route_ids": "Original route relation IDs retained from the OSM data",
    "transport_mode": "Exclusive mode category with multimodal stations counted once",
    "named": "Whether an observed Arabic or Latin-script name exists",
    "scope_status": "Classification against the target transport modes and geographic scope",
    "construction_evidence": "Whether original source tags contain construction evidence",
    "operational_confirmed": "Whether source evidence affirms an operational lifecycle classification",
    "match_status": "Whether the canonical entity is source-only or supported by cross-source matching",
    "has_pending_review": "Whether an unresolved matching candidate touches the entity",
    "table_name": "Project-relative name of the published CSV within data/final",
    "column_name": "Exported field name",
    "data_type": "Logical field type before CSV serialization",
    "description": "Meaning of the field at the table's observation level",
    "unit": "Unit of measurement, where applicable",
    "nullable": "Whether an empty field occurs or the field is optional by design",
    "allowed_values": "Pipe-separated supported vocabulary where defined",
    "key_type": "Primary key, composite unique key or foreign key role",
    "references": "Referenced table and column for an internal foreign key",
    "source": "Stage or source evidence from which the column derives",
    "transformation_rule": "Conversion or derivation used in the published table",
    "example_value": "Example observed value from the release",
    "gtfs_stop_id": "Stop identifier in the frozen Transport for Cairo GTFS feed",
    "gtfs_route_id": "Route variant identifier in the frozen Transport for Cairo GTFS feed",
    "gtfs_trip_id": "Witness trip in the GTFS stop_times table for this stop and route",
    "stop_sequence": "Stop sequence on the witness trip in the GTFS feed",
    "trip_count": "Number of distinct GTFS trips supporting this stop and route",
    "stop_time_count": "Number of eligible raw GTFS stop-time rows grouped into this stop and route",
    "link_status": "An exact-name candidate is linked only when unique in both directions",
    "identity_status": "Whether a TfC stop kept a feed-only identity or reused an existing station ID",
}
DICTIONARY = ["table_name","column_name","data_type","description","unit","nullable","allowed_values",
              "key_type","references","source","transformation_rule","example_value"]


def make_dictionary(tables):
    result=[]
    for name,frame in tables.items():
        keys=KEYS[Path(name).name]
        for column in frame:
            values=frame[column]
            observed=values.loc[values.notna() & values.ne("")]
            is_text=not pd.api.types.is_numeric_dtype(values) and not pd.api.types.is_bool_dtype(values)
            kind="boolean" if pd.api.types.is_bool_dtype(values) else ("text" if is_text else
                 "integer" if pd.api.types.is_integer_dtype(values) else "number")
            unit=("decimal degrees WGS84" if column in {"latitude","longitude","source_lat","source_lon"}
                  or column.startswith(("latitude_","longitude_")) else "%" if column.endswith("_pct") else
                  "entities or rows (see grain)" if column.endswith("_count") or column=="evidence_rows" else "")
            ref={"station_id":"stations.csv.station_id","line_id":"lines.csv.line_id",
                 "opening_date_line_id":"lines.csv.line_id",
                 "gtfs_stop_id":"bus_gtfs/gtfs_stops.csv.gtfs_stop_id",
                 "gtfs_route_id":"bus_gtfs/gtfs_routes.csv.gtfs_route_id"}.get(column,"")
            if Path(name).name in ("stations.csv","lines.csv","gtfs_stops.csv","gtfs_routes.csv") and column==keys[0]:
                ref=""
            key=("PK" if len(keys)==1 else "composite PK") if column in keys else ""
            if key and name == "station_source_crosswalk.csv":
                key = "composite unique key"
            if ref:
                key=f"{key}, FK" if key else "FK"
            allowed={"date_precision": "year|month|day|unknown|invalid",
                     "date_parse_status": "parsed|missing|invalid|conflicting",
                     "operational_status": "operational|under_construction|planned|inactive|conflicting|unknown",
                     "transport_mode": "Metro|Monorail|Bus|Multimodal|Unknown"}.get(column,"")
            origin=("pandas aggregation of validated eligible tables and recorded audit inputs" if name.startswith(f"{SETTINGS['analytics_dir']}/")
                    else "eligible frozen source evidence via transformation_input")
            rule=("Parse explicit calendar format and preserve partial precision" if "date" in column or column in {"opening_year","opening_month","opening_day"}
                  else "Count or summarize at published table grain" if name.startswith(f"{SETTINGS['analytics_dir']}/") else
                  "Retain original observed value or derived key from verified coverage")
            if name.startswith("bus_gtfs/"):
                origin = "Transport for Cairo (TfC) GTFS feed, agency CTA, and existing Bus stations"
                rule = "Preserve feed IDs and stop-time evidence or compare exact names and observed coordinates"
                if column == "distance_m":
                    unit = "metres"
            result.append((name,column,kind,NOTES.get(column,column.replace("_"," ").capitalize()),unit,
                           bool(len(observed)<len(values) or column in {"opening_month","opening_day","opening_year"}),
                           allowed,key,ref,origin,rule,str(observed.iat[0]) if len(observed) else ""))
    sample = dict(zip(DICTIONARY, result[0]))
    for field in DICTIONARY:
        key = "composite PK" if field in {"table_name", "column_name"} else ""
        result.append((
            "data_dictionary.csv", field, "boolean" if field == "nullable" else "text",
            NOTES[field], "", field in {"unit", "allowed_values", "key_type", "references", "example_value"},
            "", key, "", "published CSV schemas and configured metadata",
            "Document one exported column per row", str(sample[field]),
        ))
    return pd.DataFrame(result,columns=DICTIONARY)


def move_outputs(source, dest, backup):
    """Replace generated tables together, with rollback when a move fails."""
    if dest.exists():
        dest.rename(backup)
    try:
        source.rename(dest)
    except BaseException:
        if backup.exists():
            backup.rename(dest)
        raise


def restore_output(source, dest, backup):
    dest.rename(source)
    if backup.exists():
        backup.rename(dest)


def run():
    tables, invalid, conflicts, gtfs_exclusions=build()
    if gtfs_exclusions.reject_reason.eq("").any():
        raise ValueError("A rejected TfC stop-time row has no reason.")
    scope_exclusions = pd.read_csv(REPORTS/"scope_exclusion_crosswalk.csv", encoding=CSV_ENCODING, dtype=str)
    scope_exclusions = scope_exclusions.rename(columns={"eligibility_reason": "reject_reason"})
    dictionary=make_dictionary(tables)
    final,figdir=FINAL,FIGURE_DIR
    final.parent.mkdir(parents=True,exist_ok=True)
    rejected_dir = PROJECT_ROOT / "data/rejected"
    rejected_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".publication-",dir=PROJECT_ROOT) as folder:
        stage=Path(folder)
        staged_data,staged_figs=stage/"final",stage/"figures"
        notes=stage/"visualization_notes.md"
        for name,table in tables.items():
            path=staged_data/name
            path.parent.mkdir(parents=True,exist_ok=True)
            table.to_csv(path,index=False,encoding=CSV_ENCODING)
        dictionary.to_csv(staged_data/"data_dictionary.csv",index=False,encoding=CSV_ENCODING)
        figures(tables,staged_figs,notes)
        result=inspect(tables,dictionary,invalid,staged_data,staged_figs,notes)
        summary=write_reports(result)
        if summary["FAIL"]:
            raise ValueError("Final validation failed. Inspect reports/validation_failures.csv.")
        outputs = [
            (staged_data, final, stage / "previous_data"),
            (staged_figs, figdir, stage / "previous_figures"),
            (notes, REPORTS / "visualization_notes.md", stage / "previous_notes.md"),
        ]
        for name, frame in (("gtfs_excluded_stop_times.csv", gtfs_exclusions),
                            ("publication_scope_exclusions.csv", scope_exclusions)):
            staged_rejections = stage / name
            frame.to_csv(staged_rejections, index=False, encoding=CSV_ENCODING)
            outputs.append((staged_rejections, rejected_dir / name, stage / f"previous_{name}"))
        with ExitStack() as rollback:
            for source, dest, backup in outputs:
                move_outputs(source, dest, backup)
                rollback.callback(restore_output, source, dest, backup)
            checked = inspect(tables, dictionary, invalid, final, figdir, REPORTS / "visualization_notes.md")
            if checked.status.eq("FAIL").any():
                write_reports(checked)
                raise ValueError("Publication artifact verification failed.")
            rollback.pop_all()
    invalid.to_csv(PROJECT_ROOT/"data/rejected/invalid_opening_dates.csv",index=False,encoding=CSV_ENCODING)
    conflicts.to_csv(REPORTS/"opening_date_conflicts.csv",index=False,encoding=CSV_ENCODING)
    write_date_report(tables,invalid,conflicts)
    a=tables["station_line_analytics.csv"]
    (REPORTS/"transformation_report.md").write_text(
        "# Dates, transformation and publication\n\n"
        f"The frozen-snapshot release contains {len(tables['stations.csv'])} eligible entities, "
        f"{len(tables['lines.csv'])} lines, {len(a)} station–line observations and "
        f"{len(tables['interchange_stations.csv'])} interchanges. "
        "The bridge has one row per station and line. The detailed table attaches names, coordinates and "
        "line-specific dates with validated cardinality. Stations expose the earliest evidenced opening with "
        "its precision and original witness. The evidence table keeps OSM relations, Wikipedia dates and "
        "original TfC stop, route and trip IDs. Independently observed bus stops without a route stay in the inventory.\n\n"
        "Exclusive mode counts assign explicit multimodal stations to one Multimodal bin. Line counts use unique "
        "station IDs. Opening-year and decade distributions use only dated station–line observations. "
        "The geographic summary uses observed WGS84 points. No districts or live operating status are inferred.\n",
        encoding="utf-8")
    return tables, summary


if __name__=="__main__":
    tables, summary=run()
    print(summary)
