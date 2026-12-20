"""Tidy frozen-snapshot publication tables and reproducible analytical summaries."""
from collections import Counter

import pandas as pd

from .bus_gtfs import build as build_bus_gtfs
from .cairo_conventions import CONFIG, CSV_ENCODING, PROJECT_ROOT
from .dates import PAIR, transform_dates

SETTINGS = CONFIG["publication"]
INPUT = PROJECT_ROOT / SETTINGS["handover_dir"]
REPORTS = PROJECT_ROOT / SETTINGS["reports_dir"]
ANALYTICS = SETTINGS["analytics_dir"]
MODE_NAMES = {"subway": "Metro", "monorail": "Monorail", "bus": "Bus"}
LINE_NAMES = {"Line 1": "Metro Line 1", "Line 2": "Metro Line 2", "Line 3": "Metro Line 3",
              "monorail:name:minimetro": "MiniMetro", "monorail:name:خط مونوريل شرق النيل": "East Nile Monorail"}


def csv(path, *, numeric=()):
    data = pd.read_csv(path, encoding=CSV_ENCODING, keep_default_na=False, dtype=str)
    for column in numeric:
        data[column] = pd.to_numeric(data[column], errors="raise")
    return data


def joined_text(values):
    return "|".join(sorted({item for value in values for item in str(value).split("|") if item}))


def station_mode(value):
    modes = set(value.split("|")) - {"unknown", ""}
    if len(modes) > 1:
        return "Multimodal"
    return MODE_NAMES.get(next(iter(modes), ""), "Unknown")


def make_network(folder=INPUT):
    stations = csv(folder / "stations.csv", numeric=("lat", "lon", "source_count")).rename(columns={
        "lat": "latitude", "lon": "longitude", "lifecycle_status": "operational_status"})
    stations["transport_mode"] = stations.mode_evidence.map(station_mode)
    stations["named"] = stations.name_ar.ne("") | stations.name_en.ne("")
    stations["operational_confirmed"] = stations.operational_confirmed.eq("True")
    lines = csv(folder / "lines.csv", numeric=("station_count", "osm_relations"))
    lines["line_name"] = lines.line_id.map(LINE_NAMES).fillna(lines.line_id)
    lines["transport_mode"] = lines["mode"].map(MODE_NAMES).fillna(lines["mode"])
    lines["coverage_status"] = "eligible_snapshot_membership"
    links = csv(folder / "station_lines.csv", numeric=("source_count", "evidence_rows"))
    evidence, dates, rejected, conflicts = transform_dates(csv(folder / "station_line_evidence.csv"))
    line_counts = links.groupby("station_id").line_id.nunique()
    stations["eligible_line_count"] = stations.station_id.map(line_counts).fillna(0).astype(int)
    stations["interchange_flag"] = stations.eligible_line_count.gt(1)
    stations["has_eligible_line"] = stations.eligible_line_count.gt(0)
    analytics = links.merge(lines[["line_id", "line_name", "transport_mode"]], on="line_id",
                            validate="many_to_one", how="left").merge(
        stations[["station_id", "name_ar", "name_en", "latitude", "longitude", "operational_status", "interchange_flag"]],
        on="station_id", validate="many_to_one", how="left").merge(dates, on=PAIR, how="left", validate="one_to_one")
    evidence_ids = evidence.assign(_evidence=evidence["source"] + ":" + evidence.source_record_id).groupby(
        PAIR)["_evidence"].agg(joined_text)
    analytics = analytics.join(evidence_ids.rename("membership_evidence"), on=PAIR, validate="one_to_one")
    interchanges = (analytics.loc[analytics.interchange_flag].groupby("station_id", as_index=False)
                    .agg(line_count=("line_id", "nunique"), line_ids=("line_id", joined_text),
                         line_names=("line_name", joined_text), membership_sources=("sources", joined_text))
                    .merge(stations[["station_id", "name_ar", "name_en", "sources"]], on="station_id",
                           validate="one_to_one"))
    trace = csv(folder / "station_source_crosswalk.csv").merge(
        stations[["station_id", "transport_mode"]], on="station_id", how="left", validate="many_to_one")
    tables = {
        "stations.csv": stations.sort_values("station_id").reset_index(drop=True),
        "lines.csv": lines.sort_values("line_id").reset_index(drop=True),
        "station_lines.csv": links.sort_values(PAIR).reset_index(drop=True),
        "station_source_crosswalk.csv": trace.sort_values(["station_id", "source", "source_record_id", "source_line"]).reset_index(drop=True),
        "station_line_evidence.csv": evidence.sort_values(PAIR + ["source", "source_record_id"]).reset_index(drop=True),
        "interchange_stations.csv": interchanges.sort_values("station_id").reset_index(drop=True),
        "station_line_analytics.csv": analytics.sort_values(PAIR).reset_index(drop=True),
    }
    return tables, rejected, conflicts


def make_summaries(tables, folder=INPUT, reports=REPORTS):
    stations, lines = tables["stations.csv"], tables["lines.csv"]
    analytics, evidence, trace = (tables[k] for k in (
        "station_line_analytics.csv", "station_line_evidence.csv", "station_source_crosswalk.csv"))
    by_line = (analytics.groupby("line_id", as_index=False)
               .agg(station_count=("station_id", "nunique"), sources=("sources", joined_text))
               .merge(lines[["line_id", "line_name", "transport_mode", "coverage_status"]], on="line_id",
                      how="right", validate="one_to_one"))
    by_line["source_count"] = by_line.sources.map(lambda x: len(x.split("|")) if x else 0)
    by_line = by_line.sort_values(["station_count", "line_id"], ascending=[False, True])
    by_mode = stations.groupby("transport_mode", as_index=False).agg(
        station_count=("station_id", "nunique"), named_count=("named", "sum"),
        known_line_count=("has_eligible_line", "sum"))
    by_mode["share_pct"] = by_mode.station_count.div(len(stations)).mul(100)
    by_mode["unnamed_count"] = by_mode.station_count - by_mode.named_count
    by_mode["unknown_line_count"] = by_mode.station_count - by_mode.known_line_count
    by_mode = by_mode.sort_values(["station_count", "transport_mode"], ascending=[False, True])
    years = analytics.opening_year.dropna().astype(int)
    date_rows = []
    for label, values in (("year", years), ("decade", years // 10 * 10),
                          ("precision", analytics.date_precision), ("parse_status", analytics.date_parse_status)):
        date_rows.extend((label, str(key), int(count)) for key,count in values.value_counts().sort_index().items())
    date_rows.extend([("range", "earliest_year", int(years.min()) if not years.empty else None),
                      ("range", "latest_year", int(years.max()) if not years.empty else None)])
    coverage = [("number_of_sources", str(i), int(stations.source_count.eq(i).sum())) for i in (1, 2, 3)]
    coverage += [("source", key, int(value)) for key,value in trace.groupby("source").station_id.nunique().items()]
    coverage += [("match_coverage", "multi_source", int(stations.source_count.gt(1).sum())),
                 ("match_coverage", "single_source", int(stations.source_count.eq(1).sum()))]
    review = csv(reports / "station_match_review.csv")
    scope = csv(reports / "scope_review.csv")
    accounting = csv(reports / "record_accounting.csv", numeric=("input_records", "invalid_records", "duplicate_representations"))
    quality = [
        ("published", "missing_arabic_names", int(stations.name_ar.eq("").sum())),
        ("published", "missing_latin_names", int(stations.name_en.eq("").sum())),
        ("published", "missing_both_names", int((stations.name_ar.eq("") & stations.name_en.eq("")).sum())),
        ("published", "missing_coordinates", int(stations[["latitude", "longitude"]].isna().any(axis=1).sum())),
        ("published", "unknown_line_membership", int((~stations.has_eligible_line).sum())),
        ("published", "interchanges", len(tables["interchange_stations.csv"])),
        ("published", "unknown_operational_status", int(stations.operational_status.eq("unknown").sum())),
        ("audit", "source_records", int(accounting.input_records.sum())),
        ("audit", "invalid_source_records", int(accounting.invalid_records.sum())),
        ("audit", "duplicate_representations", int(accounting.duplicate_representations.sum())),
        ("audit", "integrated_entities", len(scope)),
        ("audit", "excluded_entities", int(scope.transformation_eligible.eq("False").sum())),
    ] + [("candidate_pairs", status, int(review.match_status.eq(status).sum()))
         for status in ("accepted", "needs_review", "rejected")]
    geography = stations.groupby("transport_mode", as_index=False).agg(
        station_count=("station_id", "nunique"), latitude_min=("latitude", "min"),
        latitude_max=("latitude", "max"), longitude_min=("longitude", "min"),
        longitude_max=("longitude", "max"))
    analytical = {
        "station_counts_by_line.csv": by_line,
        "station_counts_by_mode.csv": by_mode,
        "opening_date_summary.csv": pd.DataFrame(date_rows, columns=["dimension", "value", "count"]),
        "source_coverage_summary.csv": pd.DataFrame(coverage, columns=["dimension", "value", "station_count"]),
        "data_quality_summary.csv": pd.DataFrame(quality, columns=["population", "metric", "count"]),
        "geographic_summary.csv": geography,
    }
    return {f"{ANALYTICS}/{name}": table for name,table in analytical.items()}


def build(folder=INPUT, reports=REPORTS):
    tables, invalid, conflicts = make_network(folder)
    return tables | make_summaries(tables, folder, reports) | build_bus_gtfs(tables["stations.csv"]), invalid, conflicts


def write_date_report(tables, rejected, conflicts, reports=REPORTS):
    evidence = tables["station_line_evidence.csv"]
    resolved = tables["station_line_analytics.csv"]
    def counts(rows):
        return ", ".join(f"{k} {v}" for k,v in sorted(Counter(rows).items()))
    examples = (evidence.loc[evidence.date_parse_status.eq("parsed")].drop_duplicates("date_precision")
                [["opening_date_raw", "opening_date", "date_precision", "date_source_record_id"]])
    text = (
        "# Opening-date processing\n\n"
        "Calendar dates are preserved as YYYY, YYYY-MM or YYYY-MM-DD. Missing components are null. "
        "The original text and source IDs remain in the evidence table. UTC is used for actual runtime and retrieval "
        "timestamps, not for calendar dates.\n\n"
        f"- Source membership evidence: {len(evidence)} rows ({counts(evidence.date_parse_status)}).\n"
        f"- Evidence precision: {counts(evidence.date_precision)}.\n"
        f"- Station–line date outputs: {len(resolved)} ({counts(resolved.date_parse_status)}).\n"
        f"- Invalid evidence rows: {len(rejected)}. Conflicting evidence rows: {len(conflicts)} "
        f"across {len(conflicts[PAIR].drop_duplicates())} station–line keys.\n\n"
        "Compatible evidence uses the most precise observation, then configured source priority. Contradictory "
        "year, month or day components are held at the station–line key. A station can have independent dates on different lines.\n\n"
        "## Parsed examples\n\n| Raw | Normalized | Precision | Record |\n| --- | --- | --- | --- |\n"
    )
    text += "".join("| " + " | ".join(map(str, row)) + " |\n" for row in examples.itertuples(index=False, name=None))
    (reports / "date_processing_report.md").write_text(text, encoding="utf-8")
