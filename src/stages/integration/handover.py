"""Pre-transformation eligibility, audit evidence and reproducible handoff tables."""
import json

import pandas as pd

from src.stages.cleaning.records import SOURCES
from src.common.conventions import CONFIG, CSV_ENCODING, PROJECT_ROOT, match_distance_limit, reviewer_label
from src.common.tabular import markdown, read_csv
from src.stages.integration.network import OUTPUT, REPORTS

DEST = PROJECT_ROOT / "data/interim/transformation_input"
HISTORY = REPORTS / "history"
POLICY = CONFIG["eligibility"]
ID_KEYS = ["source", "source_record_id", "source_line"]
DATA = PROJECT_ROOT / "data/interim"


def csv_file(frame, name, folder=REPORTS):
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding=CSV_ENCODING)


def eligibility(stations):
    scope = stations.copy()
    target = set(POLICY["target_modes"])
    roles = set(POLICY["station_roles"])
    def reason(row):
        modes = set(row.mode_evidence.split("|"))
        physical = set(row.feature_roles.split("|"))
        if row.lifecycle_status in POLICY["excluded_lifecycle"]:
            return "lifecycle_" + row.lifecycle_status
        if not modes & target:
            return "mode_requires_review" if row.scope_status == "scope_review" else "outside_target_modes"
        if not physical & roles:
            return "platform_or_vehicle_position_requires_station_evidence"
        return ""
    scope["eligibility_reason"] = [reason(row) for row in scope.itertuples(index=False)]
    scope["transformation_eligible"] = scope.eligibility_reason.eq("")
    scope["operational_confirmed"] = scope.lifecycle_status.eq("operational")
    return scope


def line_coverage(lines, evidence, links, scope):
    valid_ids = set(scope.loc[scope.transformation_eligible, "station_id"])
    rows = []
    detailed = []
    for line in lines.itertuples(index=False):
        source_rows = evidence.loc[evidence.line_id.eq(line.line_id)]
        subsets = {source: set(source_rows.loc[source_rows.source.eq(source), "station_id"]) for source in ("OSM", "Wikipedia")}
        all_links = set(links.loc[links.line_id.eq(line.line_id), "station_id"])
        eligible = all_links & valid_ids
        if len(eligible) < POLICY["minimum_line_stations"]:
            reason = ("no_explicit_stop_or_platform_membership" if not all_links else
                      "fewer_than_minimum_eligible_stations")
        else:
            reason = ""
        rows.append({
            "line_id": line.line_id, "mode": line.mode, "osm_relations": line.osm_route_relation_count,
            "wikipedia_evidence_rows": int(source_rows.source.eq("Wikipedia").sum()),
            "osm_evidence_rows": int(source_rows.source.eq("OSM").sum()),
            "wikipedia_unique_entities": len(subsets["Wikipedia"]), "osm_unique_entities": len(subsets["OSM"]),
            "both": len(subsets["Wikipedia"] & subsets["OSM"]), "wikipedia_only": len(subsets["Wikipedia"]-subsets["OSM"]),
            "osm_only": len(subsets["OSM"]-subsets["Wikipedia"]), "integrated_unique_entities": len(all_links),
            "eligible_stations": len(eligible), "excluded_stations": len(all_links-eligible),
            "transformation_eligible": not reason, "exclusion_reason": reason,
        })
        for sid in sorted(all_links):
            flags = {source for source, ids in subsets.items() if sid in ids}
            explanation = ("both_sources_report_line" if len(flags) == 2 else
                           "one_source_reports_line_no_equivalent_membership_established")
            detailed.append({"line_id": line.line_id, "station_id": sid,
                             "line_evidence_sources": "|".join(sorted(flags)),
                             "coverage_explanation": explanation})
    details = pd.DataFrame(detailed).merge(scope[["station_id", "lifecycle_status", "feature_roles",
                                                 "transformation_eligible", "eligibility_reason",
                                                 "has_pending_review"]], on="station_id", how="left",
                                           validate="many_to_one")
    return pd.DataFrame(rows), details


def baseline_reassessment(review, trace):
    old = read_csv(HISTORY / "baseline_match_pairs.csv", ("record_id_a", "record_id_b"))
    keys = {(r.source, r.source_record_id): (r.station_id, r.source_entity_id)
            for r in trace.itertuples(index=False)}
    current = {frozenset((r.entity_id_a, r.entity_id_b)): r for r in review.itertuples(index=False)}
    rows = []
    for row in old.itertuples(index=False):
        a = keys.get((row.source_a, row.record_id_a))
        b = keys.get((row.source_b, row.record_id_b))
        candidate = current.get(frozenset((a[1], b[1]))) if a and b else None
        rows.append({
            "source_a": row.source_a, "record_id_a": row.record_id_a,
            "source_b": row.source_b, "record_id_b": row.record_id_b,
            "previous_status": row.match_status, "previous_reason": row.decision_reason,
            "previous_distance_m": row.distance_m, "previous_name_similarity": row.name_similarity_score,
            "current_entity_a": a[1] if a else "", "current_entity_b": b[1] if b else "",
            "current_pair_id": candidate.match_id if candidate else "",
            "current_status": candidate.match_status if candidate else "not_admitted",
            "current_reason": candidate.decision_reason if candidate else (
                "corrected_entity_pair_outside_candidate_rules" if a and b else "source_record_excluded"),
            "current_distance_m": candidate.distance_m if candidate else "",
            "current_name_similarity": candidate.name_similarity_score if candidate else "",
            "shared_current_station_id": a[0] if a and b and a[0] == b[0] else "",
            "review_method": "snapshot_audit_rule_reassessment" if not candidate else candidate.decision_origin,
        })
    return pd.DataFrame(rows)


def pending_review(review):
    pending = review.loc[review.match_status.eq("needs_review")].copy()
    methods = {
        "conflicting_station_type": "Explicit modes conflict. Source classification alone cannot prove the same facility.",
        "construction_or_inactive_evidence": "Saved lifecycle evidence prevents an automatic identity link.",
        "conflicting_line_evidence": "Both sides report different lines. Interchange evidence is needed.",
        "mode_needs_confirmation": "At least one source has no confirmed transport mode.",
        "osm_station_anchor_needs_confirmation": "The OSM point is a platform, vehicle position or unclassified feature without a station anchor.",
        "multiple_candidates_same_source": "The best candidate has competing spatial or name evidence under the configured margin.",
        "cluster_requires_direct_evidence": "At least one direct source pair is missing or unresolved.",
        "similar_name_requires_manual_review": "Name variation is plausible but insufficient for automatic acceptance.",
        "missing_coordinates_distance_not_assumed": "A verified observed point is required for the distance rule.",
    }
    pending["audit_resolution"] = pending.decision_reason.map(methods).fillna("Evidence is insufficient for an approved match.")
    pending["reviewed_by"] = reviewer_label()
    pending["review_method"] = "offline_field_and_decision_audit"
    pending["human_confirmation"] = "pending"
    return pending


def record_accounting(mapping, trace, scope):
    valid = set(scope.loc[scope.transformation_eligible, "station_id"])
    rows = []
    for source in SOURCES:
        m = mapping.loc[mapping.source.eq(source)]
        t = trace.loc[trace.source.eq(source)]
        excluded = int(m.record_status.eq("excluded_invalid").sum())
        rows.append({
            "source": source, "input_records": len(m), "invalid_records": excluded,
            "retained_records": len(t), "duplicate_representations": int(m.record_status.eq("duplicate_of_canonical").sum()),
            "interchange_variants": int(m.record_status.eq("station_line_variant").sum()),
            "source_entities": len({value for value in m.match_entity_id if value}),
            "integrated_entities": t.station_id.nunique(),
            "eligible_entities": t.loc[t.station_id.isin(valid), "station_id"].nunique(),
            "unmatched_valid_entities": int(m.match_status.eq("single_source").sum()),
            "unresolved_candidate_records": int(m.needs_manual_review.astype(str).str.casefold().eq("true").sum()),
        })
    frame = pd.DataFrame(rows)
    if not frame.input_records.eq(frame.retained_records + frame.invalid_records).all():
        raise ValueError("Prepared source records do not reconcile with retained and invalid counts.")
    return frame


def prepare_comparisons(scope, trace, mapping):
    osm = trace.loc[trace.source.eq("OSM"), ["source_record_id", "source_entity_id", "source_lat", "source_lon"]]
    canonical = mapping.loc[mapping.source.eq("OSM") & mapping.record_status.eq("kept"),
                            ["match_entity_id", "source_record_id", "latitude", "longitude"]].rename(
        columns={"match_entity_id": "source_entity_id", "source_record_id": "anchor_record_id",
                 "latitude": "after_latitude_deg", "longitude": "after_longitude_deg"})
    numeric = osm.merge(canonical, on="source_entity_id", how="left", validate="many_to_one", indicator=True)
    if not numeric["_merge"].eq("both").all():
        raise ValueError("An OSM numeric comparison lacks a canonical source entity point.")
    numeric = numeric.drop(columns="_merge").rename(columns={
        "source_lat": "before_latitude_deg", "source_lon": "before_longitude_deg"})
    recovery = []
    for lang in ("ar", "en"):
        original = scope[f"anchor_name_{lang}_present"].map(lambda x: str(x).casefold() == "true")
        present = scope[f"name_{lang}"].ne("")
        recovery.append({"field": f"name_{lang}", "population": "all integrated entities",
                         "denominator": len(scope), "missing_on_anchor": int((~original).sum()),
                         "missing_after_assembly": int((~present).sum()),
                         "recovered_from_observed_member": int((~original & present).sum()),
                         "recovered_from_other_accepted_source": int((~original & present &
                             scope[f"name_{lang}_source"].ne(scope.coordinate_source)).sum())})
    return numeric, pd.DataFrame(recovery)


def dictionary(tables):
    """Document each exported column using its field semantics and measured nullability."""
    keys = {
        "stations.csv": {"station_id"}, "lines.csv": {"line_id"},
        "station_lines.csv": {"station_id", "line_id"},
        "station_source_crosswalk.csv": set(ID_KEYS),
        "station_line_evidence.csv": {"source", "source_record_id", "line_id"},
        "accepted_match_distances.csv": {"match_id"},
        "osm_numeric_before_after.csv": {"source_record_id"},
        "name_recovery.csv": {"field"},
        "match_review_counts.csv": {"source_a", "source_b", "match_status", "decision_reason"},
    }
    field_notes = {
        "station_id": "Stable integrated identifier for the current identity resolution",
        "line_id": "Source-backed normalized line identifier",
        "source_record_id": "Identifier from the original source record",
        "source_line": "Observed source line; empty text means the source supplies no line and remains part of the crosswalk key",
        "cleaning_group_id": "Identifier from cleaning group membership",
        "opening_date_raw": "Unmodified text from the extracted Wikipedia table",
        "opening_date": "Existing normalized date text preserving its precision",
        "opening_date_precision": "Year, month or day precision already supported by the source",
        "name_en": "Observed Latin-script label, language may be unverified",
        "lifecycle_status": "Explicit snapshot evidence or unknown",
        "scope_status": "Target, outside-target or unknown mode class",
        "distance_m": "Great-circle distance between observed match anchors",
        "name_similarity_score": "RapidFuzz ratio of the strongest same-script normalized names",
        "station_count": "Distinct eligible station IDs on this line",
        "has_eligible_line": "True when this station has at least one eligible station-line relationship",
        "osm_route_ids": "Original OSM relation identifiers joined by raw feature and source line; semicolon-separated",
        "osm_member_roles": "Original stop/platform roles from OSM; blank on Wikipedia memberships",
        "transformation_eligible": "Eligibility of the integrated station or line under the documented scope",
        "operational_confirmed": "True only when explicit operational tags support the station status",
        "match_group_id": "Cleaning group identifier linking accepted pairs to the integrated station",
        "left_only": "Entities evidenced only by the left source in the pair",
        "right_only": "Entities evidenced only by the right source in the pair",
        "both": "Entities evidenced by both sources in the pair",
    }
    items = []
    for file, (frame, provenance) in tables.items():
        for col in frame.columns:
            values = frame[col]
            empty = values.isna() | values.eq("")
            substantive = values.loc[~empty]
            numeric = not substantive.empty and pd.to_numeric(substantive, errors="coerce").notna().all()
            units = ("m" if col.endswith("_m") else "degrees WGS84" if col in {"lat", "lon", "source_lat", "source_lon"}
                     or col.endswith("_deg") else "percent" if col.startswith("pct_") else
                     "ratio 0–1" if col == "name_similarity_score" else "")
            kind = ("boolean" if pd.api.types.is_bool_dtype(values) or
                    set(substantive.astype(str)) in ({"True", "False"}, {"True"}, {"False"}) else
                    "string" if col.endswith("_id") or "date" in col else "number" if numeric else "string")
            is_key = col in keys.get(file, set())
            items.append({"file": file, "field": col, "data_type": kind,
                          "units": units, "nullable": col == "source_line" or (
                              not is_key and (bool(empty.any()) or col.startswith("opening_"))),
                          "observed_missing_count": int(empty.sum()), "key_component": is_key,
                          "provenance": provenance, "description": field_notes.get(col, col.replace("_", " ").capitalize())})
    return pd.DataFrame(items)


def attach_osm_route_evidence(evidence, route_crosswalk):
    """Attach original relation IDs and member roles to the grouped source evidence."""
    memberships = read_csv(DATA / "sources/osm/osm_station_routes.csv", ("station_id", "line_id"))
    memberships = memberships[["station_id", "line_id", "route_ids", "member_roles"]].rename(columns={
        "station_id": "source_record_id", "line_id": "source_line_id",
        "route_ids": "osm_route_ids", "member_roles": "osm_member_roles",
    })
    memberships["source"] = "OSM"
    keys = ["source", "source_record_id", "source_line_id"]
    annotated = evidence.merge(memberships, on=keys, how="left", validate="one_to_one", indicator=True)
    is_osm = annotated.source.eq("OSM")
    if not annotated["_merge"].eq("both").equals(is_osm):
        raise ValueError("OSM station-line evidence does not reconcile with original route memberships.")
    routes_by_line = route_crosswalk.groupby("line_id").route_id.agg(set).to_dict()
    for row in annotated.loc[is_osm].itertuples(index=False):
        ids = {value.strip() for value in row.osm_route_ids.split(";") if value.strip()}
        if not ids or not ids <= routes_by_line.get(row.source_line_id, set()) or not row.osm_member_roles:
            raise ValueError(f"Invalid OSM route evidence for {row.source_record_id} / {row.source_line_id}")
    return annotated.drop(columns="_merge").fillna({"osm_route_ids": "", "osm_member_roles": ""})


def source_scope(trace, scope):
    reason = scope[["station_id", "transformation_eligible", "eligibility_reason"]]
    scoped = trace.merge(reason, on="station_id", how="left", validate="many_to_one", indicator=True)
    if not scoped._merge.eq("both").all():
        raise ValueError("Scope accounting lost source traceability.")
    return scoped.drop(columns="_merge")


def rejected_scope(scoped):
    rejected = scoped.loc[scoped.transformation_eligible.astype(str).str.casefold().eq("false")]
    return rejected.rename(columns={"eligibility_reason": "reject_reason"})


def load_scope_exclusions(reports=REPORTS):
    """Reconstruct the exclusions for standalone publication from its stage inputs."""
    trace = read_csv(OUTPUT / "station_source_crosswalk.csv", ("source_record_id", "source_opening_date_raw"))
    scope = read_csv(reports / "evidence/integration/scope_review.csv")
    return rejected_scope(source_scope(trace, scope))


def run():
    DEST.mkdir(parents=True, exist_ok=True)
    def integrated(file, ids=()):
        return read_csv(OUTPUT / (file + ".csv"), ids)
    stations = integrated("stations")
    scope = eligibility(stations)
    trace = integrated("station_source_crosswalk", ("source_record_id", "source_opening_date_raw"))
    evidence = integrated("station_line_evidence", ("source_record_id", "opening_date_raw", "opening_date"))
    links = integrated("station_lines")
    lines = integrated("lines")
    routes = integrated("osm_route_line_crosswalk", ("route_id",))
    review = read_csv(REPORTS / "evidence/cleaning/station_match_review.csv", ("record_id_a", "record_id_b"))
    mapping = read_csv(DATA / "cleaning/station_record_mapping.csv", ("source_record_id",))
    accepted = review.loc[review.match_status.eq("accepted")].copy()
    pending = pending_review(review)
    coverage, details = line_coverage(lines, evidence, links, scope)
    numeric, recovery = prepare_comparisons(scope, trace, mapping)
    accounting = record_accounting(mapping, trace, scope)
    active_stations = scope.loc[scope.transformation_eligible].copy()
    active_lines = coverage.loc[coverage.transformation_eligible].copy()
    active_lines["station_count"] = active_lines["eligible_stations"]
    station_ids = set(active_stations.station_id)
    line_ids = set(active_lines.line_id)
    active_links = links.loc[links.station_id.isin(station_ids) & links.line_id.isin(line_ids)]
    active_stations["has_eligible_line"] = active_stations.station_id.isin(active_links.station_id)
    accepted_distances = accepted[["match_id", "match_group_id", "source_a", "source_b", "record_id_a", "record_id_b",
                                   "name_similarity_score", "distance_m", "decision_origin"]].merge(
        scope[["cleaning_group_id", "station_id", "transformation_eligible"]],
        left_on="match_group_id", right_on="cleaning_group_id", how="left", validate="many_to_one", indicator=True
    )
    if not accepted_distances["_merge"].eq("both").all():
        raise ValueError("An accepted match has no integrated station and eligibility decision.")
    accepted_distances = accepted_distances.drop(columns=["_merge", "cleaning_group_id"])
    accepted_n = pd.to_numeric(accepted.distance_m)
    if not accepted_n.lt(match_distance_limit(CONFIG["matching"]["max_distance_m"])).all():
        raise ValueError("A transformation match distance exceeds the limit.")
    if not active_links.groupby("line_id").station_id.nunique().reindex(
        active_lines.line_id, fill_value=0).ge(POLICY["minimum_line_stations"]).all():
        raise ValueError("An eligible line has insufficient evidenced stations.")
    link_keys = set(active_links[["station_id", "line_id"]].itertuples(index=False, name=None))
    active_evidence = evidence.loc[[key in link_keys for key in evidence[["station_id", "line_id"]].itertuples(index=False, name=None)]]
    active_evidence = attach_osm_route_evidence(active_evidence, routes)
    valid = {
        "Eligible station and line IDs are unique": active_stations.station_id.is_unique and active_lines.line_id.is_unique,
        "Every eligible link references eligible station and line IDs": active_links.station_id.isin(station_ids).all()
            and active_links.line_id.isin(line_ids).all(),
        "Eligible link keys are unique": not active_links.duplicated(["station_id", "line_id"]).any(),
        "Eligible lines have two or more evidenced stations": active_lines.station_count.ge(POLICY["minimum_line_stations"]).all(),
        "Every eligible link has original evidence": link_keys == set(
            active_evidence[["station_id", "line_id"]].itertuples(index=False, name=None)),
        "Latest scope retains target roles with admissible lifecycle": not active_stations.lifecycle_status.isin(
            POLICY["excluded_lifecycle"]).any() and active_stations.eligibility_reason.eq("").all(),
        "Incomplete bus line kept outside eligible input": "bus:ref:990" in set(coverage.line_id) - line_ids,
        "Every pending candidate has documented disposition": len(pending) == int(review.match_status.eq("needs_review").sum())
            and pending.audit_resolution.ne("").all(),
        "Every accepted match is below the hard geographic limit": accepted_n.lt(match_distance_limit(CONFIG["matching"]["max_distance_m"])).all(),
        "Paired numeric input keeps every OSM source row": len(numeric) == int(trace.source.eq("OSM").sum()),
    }
    quality = pd.DataFrame(valid.items(), columns=["check", "passed"])
    csv_file(quality, "evidence/integration/handover_checks.csv")
    if not quality.passed.all():
        raise ValueError("Pre-transformation input checks failed.")
    trace_scope = source_scope(trace, scope)
    review_counts = review.groupby(["source_a", "source_b", "match_status", "decision_reason"],
                                  as_index=False).size().rename(columns={"size": "candidate_pairs"})
    tables = {
        "stations.csv": (active_stations, "integration station records plus scope policy"),
        "lines.csv": (active_lines, "source relation and eligible station-line evidence"),
        "station_lines.csv": (active_links, "integration station-line bridge filtered by eligibility"),
        "station_source_crosswalk.csv": (trace_scope.loc[trace_scope.transformation_eligible], "raw source identifiers via integration"),
        "station_line_evidence.csv": (active_evidence, "Wikipedia table and OSM explicit member evidence"),
        "accepted_match_distances.csv": (accepted_distances, "Cleaning decisions and observed coordinates across all accepted source pairs"),
        "name_recovery.csv": (recovery, "same integrated station population before and after canonical name assembly"),
        "osm_numeric_before_after.csv": (numeric, "same OSM source feature before cleaning and its observed canonical source entity after"),
        "match_review_counts.csv": (review_counts, "candidate pair counts by reason and status"),
    }
    for name, (table, _) in tables.items():
        csv_file(table, name, DEST)
    csv_file(dictionary(tables), "data_dictionary.csv", DEST)
    csv_file(scope, "evidence/integration/scope_review.csv")
    osm_source = read_csv(DATA / "sources/osm/osm_stations.csv", ("station_id",))[["station_id", "osm_type", "tags"]]
    lifecycle = trace_scope.loc[trace_scope.source_lifecycle_status.ne("unknown")]
    lifecycle = lifecycle.merge(osm_source, left_on="source_record_id", right_on="station_id",
                                suffixes=("", "_osm"), how="left", validate="many_to_one")
    csv_file(lifecycle, "evidence/integration/construction_status_review.csv")
    csv_file(coverage, "evidence/integration/line_coverage_review.csv")
    csv_file(details, "evidence/integration/line_coverage_station_evidence.csv")
    csv_file(coverage.loc[~coverage.transformation_eligible].merge(
        routes.groupby("integration_line_id").route_id.agg(";".join).rename("osm_route_ids"),
        left_on="line_id", right_index=True, how="left", validate="one_to_one"), "evidence/integration/excluded_lines.csv")
    csv_file(accounting, "evidence/integration/record_accounting.csv")
    csv_file(pending, "evidence/cleaning/pending_match_audit.csv")
    comparison = baseline_reassessment(review, trace)
    csv_file(comparison, "history/baseline_pair_reassessment.csv")
    previous = read_csv(HISTORY / "baseline_station_crosswalk.csv", ("source_record_id",))
    migration = previous[ID_KEYS + ["station_id"]].merge(
        trace[ID_KEYS + ["station_id"]], on=ID_KEYS, how="left", validate="one_to_one",
        suffixes=("_before", "_after"), indicator=True)
    csv_file(migration, "history/station_id_migration.csv")
    write_comparison(scope, lines, accounting, accepted_n, review, mapping, links, evidence, active_stations, active_lines, active_links)
    (REPORTS / "evidence/integration/line_coverage_reconciliation.md").write_text(
        "# Line coverage reconciliation\n\n" + markdown(coverage) +
        "\n\nLine totals are distinct integrated entities. Source evidence rows can include several OSM representations."
        " Members of one source only may reflect coverage gaps, unmatched labels or still-unresolved representations."
        " See line_coverage_station_evidence.csv for station, lifecycle, features, pending review and eligibility."
        "\n\nThe publication includes stations or boarding stops with an observed coordinate inside the project box,"
        " a supported mode and a qualifying source role. Planned, inactive, construction and conflicting lifecycle"
        " records remain traceable in the audit. Unknown lifecycle indicates unavailable evidence of current operation."
        " A published line needs at least two distinct eligible stations backed by membership evidence."
        "\n\n"
        " Raw relation 214280 for bus 990 has eight ways with empty roles. The saved response"
        " supplies no explicit stops or platforms for it. The route remains in the audit and stays out of the line input.\n",
        encoding="utf-8")
    print(f"Handover: {len(active_stations)} eligible entities, {len(active_lines)} eligible lines and {len(active_links)} links.")
    return rejected_scope(trace_scope)


def write_comparison(scope, lines, accounting, distance, review, mapping, links, evidence,
                     active_stations, active_lines, active_links):
    baseline = json.loads((HISTORY / "baseline_metrics.json").read_text(encoding="utf-8"))
    current = {
        "prepared_records": len(mapping),
        **{f"{r.source.lower()}_records": r.input_records for r in accounting.itertuples()},
        "source_entities": int(accounting.source_entities.sum()),
        "integrated_entities": len(scope), "candidate_pairs": len(review),
        "accepted_pairs": len(distance), "review_pairs": int(review.match_status.eq("needs_review").sum()),
        "rejected_pairs": int(review.match_status.eq("rejected").sum()),
        "duplicate_representations": int(accounting.duplicate_representations.sum()),
        "invalid_source_records": int(accounting.invalid_records.sum()),
        "station_line_links": len(links), "line_evidence_rows": len(evidence), "all_lines": len(lines),
        "missing_arabic": int(scope.name_ar.eq("").sum()), "missing_latin": int(scope.name_en.eq("").sum()),
        "missing_both": int((scope.name_ar.eq("") & scope.name_en.eq("")).sum()),
        "missing_coordinates": int((scope.lat.eq("") | scope.lon.eq("")).sum()),
        "out_of_scope": int(scope.scope_status.eq("outside_target_modes").sum()),
        "scope_review": int(scope.scope_status.eq("scope_review").sum()),
        "construction_evidence": int(scope.construction_evidence.astype(str).str.casefold().eq("true").sum()),
        "accepted_distance_max_m": round(distance.max(), 3), "accepted_distance_mean_m": round(distance.mean(), 3),
        "accepted_distance_median_m": round(distance.median(), 3),
        "eligible_entities": len(active_stations), "eligible_lines": len(active_lines),
        "eligible_links": len(active_links), "excluded_entities": len(scope) - len(active_stations),
    }
    checks = pd.DataFrame([{"metric": key, "baseline": baseline.get(key, "not produced"), "corrected": value}
                           for key, value in current.items()])
    csv_file(checks, "history/before_after.csv")


if __name__ == "__main__":
    run()
