"""Build station and line tables from the cleaning-stage decisions."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
import hashlib
from math import isclose
import re

import pandas as pd

from .cairo_conventions import CONFIG, CSV_ENCODING, PROJECT_ROOT, in_team_bbox, shared_line_from_osm
from .phase1 import verify
from .cleaning import osm_feature, osm_lifecycle

SOURCES = tuple(CONFIG["publication"]["source_priority"])
DATA = PROJECT_ROOT / "data/interim"
OUTPUT = DATA / "integration"
CLEAN = DATA / "cleaning"
REPORTS = PROJECT_ROOT / "reports"
TARGET_MODES = set(CONFIG["eligibility"]["target_modes"])
PRIMARY_TAGS = {"station", "halt", "bus_station"}
RECORD_KEY = ["source", "source_record_id", "line"]


@dataclass
class Entity:
    source: str
    key: str
    rows: list
    representative: dict
    modes: set

    @property
    def point(self):
        return self.representative["lat"], self.representative["lon"]


def read_csv(path, ids=()):
    return pd.read_csv(path, encoding=CSV_ENCODING, keep_default_na=False,
                       dtype={key: str for key in ids})


def representative_rank(row):
    return (row["record_status"] != "kept", not row["station_feature"],
            not (row["name_ar"] and row["name_en"]), row["source_record_id"], row["line"])


def load_inputs():
    views = [read_csv(DATA / source.lower() / f"{source.lower()}_shared_view.csv",
                      ("source_record_id", "opening_date")) for source in SOURCES]
    originals = pd.concat(views, ignore_index=True).fillna("")
    mapping = read_csv(CLEAN / "station_record_mapping.csv",
                       ("source_record_id", "match_entity_id", "match_group_id"))
    joined = originals.merge(mapping, on=RECORD_KEY, how="outer", validate="one_to_one", indicator=True)
    if not joined["_merge"].eq("both").all():
        raise ValueError("Cleaning mapping does not cover the current prepared records. Rerun cleaning.")
    for source, mapped in (("lat", "latitude"), ("lon", "longitude")):
        original_values = pd.to_numeric(joined[source], errors="coerce")
        mapped_values = pd.to_numeric(joined[mapped], errors="coerce")
        same = original_values.sub(mapped_values).abs().le(1e-9) | (original_values.isna() & mapped_values.isna())
        if not same.all():
            raise ValueError("Cleaning coordinates do not match the current prepared records. Rerun cleaning.")
        joined[source] = original_values
    excluded = joined.record_status.eq("excluded_invalid")
    if not joined.loc[excluded, "match_group_id"].eq("").all():
        raise ValueError("A rejected source record should have no cleaning group.")
    used = joined.loc[~excluded].copy()
    if used[["match_entity_id", "match_group_id"]].eq("").any().any():
        raise ValueError("A retained cleaning record is missing its match group or entity ID.")
    dates = read_csv(DATA / "wikipedia/wikipedia_stations.csv", ("source_row_id", "opening_date_raw"))
    original_dates = dates.set_index("source_row_id", verify_integrity=True)["opening_date_raw"].to_dict()
    if set(original_dates) != set(used.loc[used.source.eq("Wikipedia"), "source_record_id"]) | set(
        joined.loc[excluded & joined.source.eq("Wikipedia"), "source_record_id"]
    ):
        raise ValueError("Original Wikipedia dates do not reconcile with the source rows.")
    osm = read_csv(DATA / "osm/osm_stations.csv", ("station_id",)).set_index("station_id")
    details = osm.to_dict("index")
    records = used.to_dict("records")
    for row in records:
        row.update(station_feature=True, construction=False, feature_role="station_record", lifecycle_status="unknown")
        row["opening_date_raw"] = original_dates[row["source_record_id"]] if row["source"] == "Wikipedia" else ""
        row["latin_name_evidence"] = (row.get("name_en_evidence", "") or
            ("source Latin-script label" if row["name_en"] else ""))
        row["modes"] = {mode for mode in re.split(r"[;|]", row["transport_mode"]) if mode} or {"unknown"}
        if row["source"] == "OSM":
            detail = details[row["source_record_id"]]
            row["group"] = detail["physical_station_group"]
            row["station_feature"] = any(detail[key] in PRIMARY_TAGS for key in ("public_transport", "railway", "amenity"))
            row["feature_role"] = osm_feature(detail)
            row["lifecycle_status"] = osm_lifecycle(detail)
            row["construction"] = row["lifecycle_status"] in {"under_construction", "conflicting"}
    return joined, records


def build_entities(records):
    rows_by_entity = defaultdict(list)
    groups = defaultdict(set)
    group_ids = {}
    pending = set()
    for row in records:
        key = (row["source"], row["match_entity_id"])
        group_id = row["match_group_id"]
        if group_ids.setdefault(key, group_id) != group_id:
            raise ValueError(f"One source entity points to several cleaning groups: {key}")
        groups[group_id].add(key)
        rows_by_entity[key].append(row)
        if str(row["needs_manual_review"]).casefold() == "true":
            pending.add(key)
    index = {}
    for (source, key), rows in rows_by_entity.items():
        rep = min(rows, key=representative_rank)
        index[(source, key)] = Entity(source, key, rows, rep, set().union(*(row["modes"] for row in rows)))
    if any(len(keys) != len({key[0] for key in keys}) for keys in groups.values()):
        raise ValueError("A cleaning group contains multiple entities from the same source.")
    components = {key: keys for keys in groups.values() for key in keys}
    return index, components, group_ids, pending


def load_match_review(components, group_ids):
    renames = {"source_a": "left_source", "source_b": "right_source",
               "entity_id_a": "left_entity_id", "entity_id_b": "right_entity_id",
               "station_name_a": "left_name", "station_name_b": "right_name",
               "name_similarity_score": "name_score", "match_status": "decision",
               "decision_reason": "reason"}
    review = read_csv(REPORTS / "station_match_review.csv", ("entity_id_a", "entity_id_b")).rename(columns=renames)
    review["decision"] = review["decision"].replace({"needs_review": "review"})
    accepted_file = read_csv(CLEAN / "station_matches.csv", ("entity_id_a", "entity_id_b")).rename(columns=renames)
    keys = ["left_source", "left_entity_id", "right_source", "right_entity_id"]
    accepted = review.loc[review.decision.eq("accepted")]
    expected = {frozenset(pair) for group in components.values() for pair in combinations(group, 2)}
    fields = keys + ["match_group_id", "name_score", "distance_m"]
    if (accepted.duplicated(keys).any() or accepted_file.duplicated(keys).any()
            or not accepted_file.decision.eq("accepted").all()):
        raise ValueError("Cleaning review and accepted pair file disagree.")
    compared = accepted[fields].merge(
        accepted_file[fields], on=keys + ["match_group_id"], how="outer",
        validate="one_to_one", indicator=True, suffixes=("_review", "_accepted"),
    )
    if not compared["_merge"].eq("both").all():
        raise ValueError("Cleaning review and accepted pair file disagree.")
    # Independently serialized CSV values can differ in their last decimal digits.
    max_distance = min(300, CONFIG["matching"]["max_distance_m"])
    min_score = CONFIG["matching"]["name_similarity_min"]
    for row in compared.itertuples(index=False):
        accepted_score, accepted_distance = float(row.name_score_accepted), float(row.distance_m_accepted)
        if (not min_score <= accepted_score <= 1 or not 0 <= accepted_distance < max_distance
                or not isclose(float(row.name_score_review), accepted_score, rel_tol=0, abs_tol=1e-12)
                or not isclose(float(row.distance_m_review), accepted_distance, rel_tol=0, abs_tol=1e-9)):
            raise ValueError("Cleaning review and accepted pair file disagree.")
    observed = set()
    for row in accepted.itertuples(index=False):
        a, b = (row.left_source, row.left_entity_id), (row.right_source, row.right_entity_id)
        if (group_ids.get(a) != row.match_group_id or group_ids.get(b) != row.match_group_id
                or not 0 <= float(row.distance_m) < max_distance
                or not min_score <= float(row.name_score) <= 1):
            raise ValueError(f"Accepted pair has inconsistent group, distance or name evidence: {a}, {b}")
        observed.add(frozenset((a, b)))
    if observed != expected or len(accepted) != len(observed):
        raise ValueError("Cleaning groups lack direct accepted evidence for every source pair.")
    return review


def build_tables(index, components, group_ids, review_entities):
    selected = set()
    station_rows, crosswalk, evidence = [], [], []
    for key in sorted(index, key=lambda k: (SOURCES.index(k[0]), k[1])):
        if key in selected:
            continue
        members = sorted(components[key], key=lambda k: (SOURCES.index(k[0]), k[1]))
        selected.update(members)
        ranked = [index[k] for k in members]
        preferred = ranked[0]
        station_id = "CAI-" + hashlib.sha256(f"{preferred.source}:{preferred.key}".encode()).hexdigest()[:16]
        modes = set().union(*(e.modes for e in ranked))
        if modes & TARGET_MODES:
            scope = "target_mode"
        elif modes & {"unknown", "terminal", "rail_stop", "rail_unspecified"}:
            scope = "scope_review"
        else:
            scope = "outside_target_modes"
        names = {}
        for lang in ("ar", "en"):
            col = f"name_{lang}"
            name = next(((r[col], e.source, r["source_record_id"]) for e in ranked
                         for r in sorted(e.rows, key=representative_rank) if r[col]), ("", "", ""))
            names.update({col: name[0], f"{col}_source": name[1], f"{col}_record_id": name[2]})
        member_rows = [(e.source, row) for e in ranked for row in e.rows]
        known_statuses = {row["lifecycle_status"] for _, row in member_rows} - {"unknown"}
        lifecycle = next(iter(known_statuses)) if len(known_statuses) == 1 else ("conflicting" if known_statuses else "unknown")
        features = {r["feature_role"] for _, r in member_rows}
        latin_evidence = next((r["latin_name_evidence"] for source, r in member_rows
                               if source == names["name_en_source"] and r["source_record_id"] == names["name_en_record_id"]), "")
        station_rows.append({
            "station_id": station_id, "cleaning_group_id": group_ids[key], **names, "lat": preferred.point[0], "lon": preferred.point[1],
            "coordinate_source": preferred.source,
            "coordinate_record_id": preferred.representative["source_record_id"],
            "mode_evidence": "|".join(sorted(modes)), "scope_status": scope,
            "feature_roles": "|".join(sorted(features)), "lifecycle_status": lifecycle,
            "lifecycle_source_records": ";".join(sorted({
                f"{source}:{r['source_record_id']}:{r['lifecycle_status']}" for source, r in member_rows
                if r["lifecycle_status"] != "unknown"})),
            "name_en_evidence": latin_evidence,
            "anchor_name_ar_present": bool(preferred.representative["name_ar"]),
            "anchor_name_en_present": bool(preferred.representative["name_en"]),
            "sources": "|".join(e.source for e in ranked), "source_count": len(ranked),
            "construction_evidence": any(r["construction"] for e in ranked for r in e.rows),
            "match_status": "cross_source" if len(ranked) > 1 else "single_source",
            "has_pending_review": any(k in review_entities for k in members),
        })
        for e in ranked:
            for row in e.rows:
                trace = {"station_id": station_id, "source": e.source, "source_entity_id": e.key,
                         "cleaning_group_id": group_ids[(e.source, e.key)],
                         "source_record_id": row["source_record_id"], "source_line": row["line"]}
                crosswalk.append({**trace, "source_name_ar": row["name_ar"], "source_name_en": row["name_en"],
                                  "source_lat": row["lat"], "source_lon": row["lon"],
                                  "source_mode": "|".join(sorted(row["modes"])),
                                  "source_feature_role": row["feature_role"],
                                  "source_lifecycle_status": row["lifecycle_status"],
                                  "source_opening_date_raw": row["opening_date_raw"],
                                  "source_opening_date_precision": row.get("opening_date_precision", ""),
                                  "osm_phase1_group": row.get("group", ""),
                                  "source_has_pending_review": (e.source, e.key) in review_entities})
                if row["line"]:
                    evidence.append({**trace, "line_id": row["line"], "source_line_id": row.get("line_id", "") or row["line"],
                                     "opening_date_raw": row["opening_date_raw"],
                                     "opening_date": row.get("opening_date", ""),
                                     "opening_date_precision": row.get("opening_date_precision", "")})
    stations = pd.DataFrame(station_rows)
    trace = pd.DataFrame(crosswalk)
    line_evidence = pd.DataFrame(evidence)
    bridge = line_evidence.groupby(["station_id", "line_id"], as_index=False).agg(
        source_count=("source", "nunique"),
        sources=("source", lambda values: "|".join(sorted(set(values)))),
        evidence_rows=("source_record_id", "size"),
    )
    routes = read_csv(DATA / "osm/osm_routes.csv", ("route_id",))
    routes["integration_line_id"] = routes["line_id"].map(shared_line_from_osm)
    route_counts = routes.groupby("integration_line_id")["route_id"].nunique()
    line_ids = sorted(set(bridge.line_id) | set(route_counts.index))
    station_counts = bridge.groupby("line_id")["station_id"].nunique()
    lines = pd.DataFrame({"line_id": line_ids})
    lines["mode"] = lines["line_id"].map(lambda line: "subway" if re.fullmatch(r"Line \d+", line) else line.split(":")[0])
    lines["station_count"] = lines["line_id"].map(station_counts).fillna(0).astype(int)
    lines["osm_route_relation_count"] = lines["line_id"].map(route_counts).fillna(0).astype(int)
    lines["coverage_status"] = lines["station_count"].map(lambda n: "linked" if n >= 2 else "insufficient_source_links")

    return {
        "stations": stations,
        "station_source_crosswalk": trace,
        "station_lines": bridge,
        "station_line_evidence": line_evidence,
        "lines": lines,
        "osm_route_line_crosswalk": routes[["route_id", "line_id", "integration_line_id", "route_type"]],
    }


def source_summary(groups, entities, tables):
    station_count = tables["stations"].set_index("station_id").source_count
    trace = tables["station_source_crosswalk"]
    result = []
    for source in SOURCES:
        ids = trace.loc[trace.source.eq(source), "station_id"].unique()
        matched = int(station_count.loc[ids].gt(1).sum())
        result.append({"source": source, "input_rows": len(groups[source]), "source_entities": len(entities[source]),
                       "crosswalk_rows": int(trace.source.eq(source).sum()), "matched_entities": matched,
                       "source_only_entities": len(ids)-matched})
    return pd.DataFrame(result)


def pair_summary(tables, candidates):
    index = tables["station_source_crosswalk"].groupby("source").station_id.agg(set).to_dict()
    rows = []
    for a, b in combinations(SOURCES, 2):
        subset = candidates.loc[
            (candidates.left_source.eq(a) & candidates.right_source.eq(b))
            | (candidates.left_source.eq(b) & candidates.right_source.eq(a))
        ]
        totals = subset.decision.value_counts()
        rows.append({"left_source": a, "right_source": b, "left_entities": len(index[a]), "right_entities": len(index[b]),
                     "both": len(index[a] & index[b]), "left_only": len(index[a]-index[b]), "right_only": len(index[b]-index[a]),
                     "outer_rows": len(index[a] | index[b]), "candidates": len(subset),
                     "accepted_pairs": int(totals.get("accepted", 0)), "review_pairs": int(totals.get("review", 0)),
                     "rejected_pairs": int(totals.get("rejected", 0))})
    return pd.DataFrame(rows)


def markdown(frame):
    return "\n".join([
        "| " + " | ".join(frame.columns) + " |",
        "| " + " | ".join(["---"] * len(frame.columns)) + " |",
        *["| " + " | ".join(str(value).replace("|", " / ") for value in row) + " |" for row in frame.itertuples(index=False, name=None)],
    ])


def validate(joined, records, tables, review, group_ids):
    stations = tables["stations"]
    trace = tables["station_source_crosswalk"]
    links = tables["station_lines"]
    evidence = tables["station_line_evidence"]
    lines = tables["lines"]
    input_keys = {(r["source"], r["source_record_id"], r["line"]) for r in records}
    output_keys = set(trace[["source", "source_record_id", "source_line"]].itertuples(index=False, name=None))
    expected_evidence = {key for key in input_keys if key[2]}
    observed_evidence = set(evidence[["source", "source_record_id", "line_id"]].itertuples(index=False, name=None))
    excluded = joined.record_status.eq("excluded_invalid")
    rejection_log = read_csv(PROJECT_ROOT / "data/rejected/rejected_records.csv", ("original_record_id",))
    excluded_ids = set(joined.loc[excluded, RECORD_KEY].itertuples(index=False, name=None))
    rejected_ids = set(rejection_log.loc[rejection_log.record_category.eq("invalid_record"), ["source", "original_record_id", "source_line"]].itertuples(index=False, name=None))
    checks = {
        "Every input row is retained or accounted for": len(joined) == len(records) + int(excluded.sum()) and excluded_ids == rejected_ids,
        "Every retained row is traceable exactly once": input_keys == output_keys and len(trace) == len(input_keys),
        "Station IDs are unique": stations.station_id.is_unique,
        "One station per cleaning group": stations.cleaning_group_id.is_unique
            and set(stations.cleaning_group_id) == set(group_ids.values()),
        "Trace station foreign keys exist": trace.station_id.isin(stations.station_id).all(),
        "Station source counts reconcile": trace.groupby("station_id").source.nunique().sort_index().equals(
            stations.set_index("station_id").source_count.sort_index()),
        "No station contains two entities from one source": trace.groupby(["station_id", "source"]).source_entity_id.nunique().le(1).all(),
        "Cross-source links use the cleaning review": int(review.decision.eq("accepted").sum())
            == int((stations.source_count * (stations.source_count - 1) // 2).sum()),
        "All reported line evidence is retained": expected_evidence == observed_evidence and len(evidence) == len(observed_evidence),
        "Line IDs are unique": lines.line_id.is_unique,
        "Station-line composite key is unique": not links.duplicated(["station_id", "line_id"]).any(),
        "Bridge foreign keys exist": links.station_id.isin(stations.station_id).all() and links.line_id.isin(lines.line_id).all(),
        "Bridge matches distinct evidence": set(links[["station_id", "line_id"]].itertuples(index=False, name=None))
            == set(evidence[["station_id", "line_id"]].itertuples(index=False, name=None)),
        "Representative coordinates are inside the team box": all(
            in_team_bbox(lat, lon) for lat, lon in stations[["lat", "lon"]].itertuples(index=False, name=None)),
    }
    frame = pd.DataFrame(checks.items(), columns=["check", "passed"])
    if not frame.passed.all():
        raise ValueError("Integration checks failed: " + ", ".join(frame.loc[~frame.passed, "check"]))
    return frame


def write_report(tables, source_counts, pair_counts, checks):
    stations, lines = tables["stations"], tables["lines"]
    text = f"""# Cairo public transport integration

**Stage owner: Ahmed Diaa**

## Inputs and cardinality

The prepared views join one-to-one to Cleaning's station_record_mapping.csv on source, source_record_id and line. Each retained source row maps to one cleaning group. Every accepted pair comes from [Cleaning's review](station_match_review.csv) and is verified against its accepted pair file. The pipeline requires a direct accepted pair for every pair of sources in a group. Stations and lines connect through a many-to-many bridge with the unique key station_id and line_id.

{markdown(source_counts)}

## Match counts

{markdown(pair_counts)}

Left-only and right-only count groups by source presence. Accepted, rejected and review-pending counts are candidate-pair decisions from Cleaning. Canonical names and coordinates come from source rows. Opening dates stay in the line evidence at the precision provided by Wikipedia.

## Station and line output

The integration built {len(stations):,} station entities, including {stations.source_count.gt(1).sum()} supported by more than one source. {len(tables['station_line_evidence']):,} original line memberships produce {len(tables['station_lines']):,} distinct station-line links. Original source IDs and Cleaning group IDs remain traceable.

{markdown(lines)}

Bus route 990 is preserved. Its saved route lacks stops or platforms that can establish memberships. Lines with fewer than two evidenced stations are flagged for coverage review. Single-source rows may include stops, platforms or records outside target modes. Cleaning compares explicit modes directly and holds conflicts for review. Pending pairs remain visible. Source preference is Wikipedia for named metro station records, followed by observed OSM stations or stops, then GeoNames gazetteer points. Canonical rank preserves an observed source location and field-level provenance.

## Integration checks

{markdown(checks)}
"""
    (REPORTS / "integration_report.md").write_text(text, encoding="utf-8")


def run():
    for source in SOURCES:
        verify(source.lower())
    joined, records = load_inputs()
    index, components, group_ids, pending = build_entities(records)
    review = load_match_review(components, group_ids)
    tables = build_tables(index, components, group_ids, pending)
    checks = validate(joined, records, tables, review, group_ids)
    groups = {s: joined.loc[joined.source.eq(s)].index for s in SOURCES}
    entities = {s: [key for key in index if key[0] == s] for s in SOURCES}
    source_counts = source_summary(groups, entities, tables)
    pair_counts = pair_summary(tables, review)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.to_csv(OUTPUT / f"{name}.csv", index=False, encoding=CSV_ENCODING)
    for name, frame in (("source_counts", source_counts), ("pair_counts", pair_counts), ("checks", checks)):
        frame.to_csv(REPORTS / f"integration_{name}.csv", index=False, encoding=CSV_ENCODING)
    write_report(tables, source_counts, pair_counts, checks)
    return tables, review, source_counts, pair_counts, checks


if __name__ == "__main__":
    _, _, sources, pairs, checks = run()
    print(sources.to_string(index=False))
    print(pairs.to_string(index=False))
    print(f"Integration checks passed: {checks.passed.sum()}/{len(checks)}")
