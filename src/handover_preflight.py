"""Validate the delivered Transformation inputs without changing their grain."""
import re
from datetime import date

import pandas as pd

from .cairo_conventions import CONFIG, CSV_ENCODING, PROJECT_ROOT, in_team_bbox

ROOT = PROJECT_ROOT / "data/interim/transformation_input"
REPORTS = PROJECT_ROOT / "reports"


def read(path):
    return pd.read_csv(path, encoding=CSV_ENCODING, dtype=str, keep_default_na=False)


def valid_date_token(value, precision):
    if precision == "year":
        return bool(re.fullmatch(r"[0-9]{4}", value) and 1 <= int(value) <= 9999)
    if precision == "month":
        return bool(re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value) and int(value[:4]) > 0)
    if precision == "day" and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            date.fromisoformat(value)
        except ValueError:
            return False
        return True
    return value == precision == ""


def verify_folder(folder=ROOT, reports=REPORTS):
    tables = {path.name: read(path) for path in folder.glob("*.csv") if path.name != "data_dictionary.csv"}
    dictionary = read(folder / "data_dictionary.csv")
    missing, duplicate_keys = 0, 0
    for name, frame in tables.items():
        definitions = dictionary.loc[dictionary.file.eq(name)]
        missing += int(list(definitions.field) != list(frame.columns))
        for row in definitions.itertuples(index=False):
            if row.field not in frame:
                continue
            blanks = int(frame[row.field].eq("").sum())
            missing += int(blanks != int(row.observed_missing_count) or (blanks > 0 and row.nullable != "True"))
        keys = definitions.loc[definitions.key_component.eq("True"), "field"].tolist()
        duplicate_keys += int(frame.duplicated(keys).sum()) if keys else int(bool(len(frame)))
    missing += len(set(dictionary.file) ^ set(tables))
    stations, lines = tables["stations.csv"], tables["lines.csv"]
    links = tables["station_lines.csv"]
    evidence = tables["station_line_evidence.csv"]
    trace = tables["station_source_crosswalk.csv"]
    matches = tables["accepted_match_distances.csv"]
    evidence_keys = ["station_id", "source", "source_record_id", "source_line"]
    e = evidence.merge(trace[evidence_keys], on=evidence_keys, how="left",
                       validate="many_to_one", indicator=True)
    linked = stations.merge(links[["station_id", "line_id"]], on="station_id", how="left",
                            validate="one_to_many", indicator=True)
    flags = linked.has_eligible_line.eq("True")
    one = stations.merge(links[["station_id", "line_id"]], on="station_id",
                         how="inner", validate="one_to_many")
    line_join = one.merge(lines[["line_id", "station_count"]], on="line_id",
                          how="left", validate="many_to_one", indicator=True)
    num_by_line = links.groupby("line_id").station_id.nunique()
    wiki_home = PROJECT_ROOT / "data/interim/wikipedia/wikipedia_stations.csv"
    wiki = evidence.loc[evidence.source.eq("Wikipedia")]
    wiki_original = read(wiki_home)[["source_row_id", "line_name", "opening_date_raw"]].rename(columns={
        "source_row_id": "source_record_id", "line_name": "source_line", "opening_date_raw": "original_raw",
    })
    dates = wiki.merge(wiki_original, how="left", on=["source_record_id", "source_line"],
                       validate="one_to_one", indicator=True)
    osm = evidence.loc[evidence.source.eq("OSM")]
    osm_fk = read(PROJECT_ROOT / "data/interim/osm/osm_routes.csv").set_index("route_id")["line_id"].to_dict()
    osm_errors = 0
    for row in osm.itertuples(index=False):
        routes = [value.strip() for value in row.osm_route_ids.split(";") if value.strip()]
        osm_errors += int(not routes or not row.osm_member_roles or any(
            osm_fk.get(route) != row.source_line_id for route in routes))
    anchor = stations.merge(trace[["station_id", "source", "source_record_id", "source_lat", "source_lon"]].drop_duplicates(),
                            left_on=["station_id", "coordinate_source", "coordinate_record_id"],
                            right_on=["station_id", "source", "source_record_id"], how="left",
                            validate="one_to_one", indicator=True)
    coords_error = anchor._merge.ne("both") | ~pd.to_numeric(anchor.lat).sub(
        pd.to_numeric(anchor.source_lat, errors="coerce")).abs().le(1e-9) | ~pd.to_numeric(anchor.lon).sub(
        pd.to_numeric(anchor.source_lon, errors="coerce")).abs().le(1e-9)
    name_errors = 0
    for lang in ("ar", "en"):
        field = f"name_{lang}"
        selected = stations.loc[stations[field].ne("")]
        source = trace[["station_id", "source", "source_record_id", f"source_{field}"]].drop_duplicates()
        origin = selected.merge(source, on=["station_id"], how="inner", validate="one_to_many")
        matched = origin[field].eq(origin[f"source_{field}"]) & origin[f"{field}_source"].eq(
            origin.source) & origin[f"{field}_record_id"].eq(origin.source_record_id)
        name_errors += len(selected) - origin.loc[matched, "station_id"].nunique()
    accepted = read(reports / "station_match_review.csv")
    accepted_ids = set(accepted.loc[accepted.match_status.eq("accepted"), "match_id"])
    scope = read(reports / "scope_review.csv")
    match_scope = matches.merge(scope[["station_id", "cleaning_group_id", "transformation_eligible"]],
                               left_on=["station_id", "match_group_id"], right_on=["station_id", "cleaning_group_id"],
                               how="left", validate="many_to_one", indicator=True, suffixes=("", "_scope"))
    distances = pd.to_numeric(matches.distance_m, errors="coerce")
    scores = pd.to_numeric(matches.name_similarity_score, errors="coerce")
    match_config = CONFIG["matching"]
    rows = [
        ("Dictionary coverage, field order and nullability", missing),
        ("Every input file has a unique declared key", duplicate_keys),
        ("Eligible station–line join preserves one row per bridge link", abs(len(line_join) - len(links)) + int(line_join._merge.ne("both").sum())),
        ("Station line flags reconcile including unlinked stations", int(flags.ne(linked._merge.eq("both")).sum())),
        ("Line counts equal distinct bridge station IDs", int(sum(num_by_line.get(r.line_id, 0) != int(r.station_count)
                                                              for r in lines.itertuples(index=False)))),
        ("Every line-evidence row links to its original crosswalk record", int(e._merge.ne("both").sum())),
        ("Original Wikipedia date text and source row remain traceable", int((dates._merge.ne("both") |
                                                                              dates.opening_date_raw.ne(dates.original_raw)).sum())),
        ("Date tokens are valid at the supplied precision", sum(not valid_date_token(r.opening_date, r.opening_date_precision)
                                                               for r in wiki.itertuples(index=False))),
        ("OSM evidence retains original relation IDs and member roles", osm_errors + int(
            evidence.loc[evidence.source.ne("OSM"), "osm_route_ids"].ne("").sum())),
        ("Canonical coordinates are observed and in the project bounds", int(coords_error.sum()) + sum(
            not in_team_bbox(r.lat, r.lon) for r in stations.itertuples(index=False))),
        ("Canonical Arabic and Latin names match their source records", name_errors),
        ("Accepted matches have current scope and identity and stay under the distance limit",
         len(accepted_ids ^ set(matches.match_id)) + int((match_scope._merge.ne("both") |
           match_scope.transformation_eligible.ne(match_scope.transformation_eligible_scope)).sum()) +
         int((~distances.between(0, min(300, match_config["max_distance_m"]), inclusive="left") |
              ~scores.between(match_config["name_similarity_min"], 1)).sum())),
    ]
    checks = pd.DataFrame(rows, columns=["check", "failing_rows"])
    checks["passed"] = checks.failing_rows.eq(0)
    return checks


def run():
    checks = verify_folder()
    checks.to_csv(REPORTS / "transformation_preflight.csv", index=False, encoding=CSV_ENCODING)
    if not checks.passed.all():
        raise ValueError("Transformation preflight failed: " + " / ".join(checks.loc[~checks.passed, "check"]))
    print(f"Transformation preflight: {checks.passed.sum()}/{len(checks)} passed.")
    return checks


if __name__ == "__main__":
    run()
