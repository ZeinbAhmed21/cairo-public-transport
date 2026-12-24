"""Preserve dated TfC GTFS stop and route evidence for the published network."""
from collections import defaultdict
from zipfile import ZipFile

import pandas as pd

from src.common.conventions import (CONFIG, PROJECT_ROOT, TEAM_BBOX, has_arabic_letter, normalize_arabic,
                                normalize_english)
from src.common.geography import haversine_m
from src.common.integrity import read_manifest, verify_raw_file

GTFS = CONFIG.get("gtfs") or {}
MANIFEST = PROJECT_ROOT / GTFS.get("manifest", "data/raw/tfc_gtfs/MANIFEST.csv")
AGENCY_ID = str(GTFS.get("agency_id", "CTA"))
ROUTE_TYPE = str(GTFS.get("route_type", "3"))
MAX_DISTANCE_M = float(GTFS.get("max_link_distance_m", 60))
SOURCE = "TfC GTFS"
LINE_PREFIX = "gtfs:cta:"


def verify_feed():
    manifest = read_manifest(MANIFEST)
    if len(manifest) != 1:
        raise ValueError("Expected one frozen TfC GTFS input.")
    path = MANIFEST.parent / manifest[0]["file"]
    return path, verify_raw_file(path, MANIFEST)


def load_cta():
    path, manifest = verify_feed()
    with ZipFile(path) as archive:
        def read(table):
            with archive.open(f"{table}.txt") as handle:
                return pd.read_csv(handle, dtype=str, keep_default_na=False, encoding="utf-8-sig")

        stops, routes, trips, events = map(read, ("stops", "routes", "trips", "stop_times"))
        translations = read("translations")
        period = read("feed_info").iloc[0]

    for frame, key in ((stops, "stop_id"), (routes, "route_id"), (trips, "trip_id")):
        if frame[key].eq("").any() or frame[key].duplicated().any():
            raise ValueError(f"Invalid GTFS key: {key}")
    if (len(events) != int(manifest["rows"]) or events.duplicated(["trip_id", "stop_sequence"]).any()
            or not events.trip_id.isin(trips.trip_id).all() or not events.stop_id.isin(stops.stop_id).all()
            or not trips.route_id.isin(routes.route_id).all()):
        raise ValueError("GTFS stop-time rows or foreign keys do not reconcile.")

    aliases = translations.loc[
        translations.table_name.eq("stops") & translations.field_name.eq("stop_name")
        & translations.language.eq("ar"), ["field_value", "translation"],
    ]
    arabic = defaultdict(set)
    for original, translation in aliases.itertuples(index=False, name=None):
        if has_arabic_letter(translation):
            arabic[original].add(translation)
    stops["gtfs_stop_name_ar"] = stops.stop_name.map(lambda name: ";".join(sorted(arabic[name])))
    stops = stops.rename(columns={"stop_id": "gtfs_stop_id", "stop_name": "gtfs_stop_name",
                                  "stop_lat": "latitude", "stop_lon": "longitude"})
    stops = stops[["gtfs_stop_id", "gtfs_stop_name", "gtfs_stop_name_ar", "latitude", "longitude"]]
    stops[["latitude", "longitude"]] = stops[["latitude", "longitude"]].apply(pd.to_numeric)
    stops = stops.loc[
        stops.latitude.between(TEAM_BBOX["lat_min"], TEAM_BBOX["lat_max"])
        & stops.longitude.between(TEAM_BBOX["lon_min"], TEAM_BBOX["lon_max"])
    ]

    routes = routes.loc[routes.agency_id.eq(AGENCY_ID) & routes.route_type.eq(ROUTE_TYPE),
                        ["route_id", "agency_id", "route_short_name", "route_long_name"]]
    raw_events = events[["trip_id", "stop_id", "stop_sequence"]].merge(
        trips[["trip_id", "route_id"]], on="trip_id", validate="many_to_one")
    in_agency = raw_events.route_id.isin(routes.route_id)
    in_box = raw_events.stop_id.isin(stops.gtfs_stop_id)
    events = raw_events.loc[in_agency & in_box].copy()
    events["stop_sequence"] = pd.to_numeric(events.stop_sequence, errors="raise")
    keys = ["route_id", "stop_id"]
    events = events.sort_values(keys + ["trip_id", "stop_sequence"])
    witnesses = events.groupby(keys, as_index=False).agg(
        gtfs_trip_id=("trip_id", "first"), stop_sequence=("stop_sequence", "first"),
        trip_count=("trip_id", "nunique"), stop_time_count=("trip_id", "size"),
    )
    counts = witnesses.groupby("route_id").stop_id.nunique()
    retained = counts.index[counts.ge(2)]
    reasons = pd.Series("", index=raw_events.index)
    reasons.loc[in_agency & in_box & ~raw_events.route_id.isin(retained)] = "fewer than two eligible stops"
    reasons.loc[in_agency & ~in_box] = "stop outside the study bounds"
    reasons.loc[~in_agency] = "outside selected CTA bus agency and route type"
    exclusions = raw_events.assign(reject_reason=reasons).loc[reasons.ne("")].sort_values(
        ["route_id", "trip_id", "stop_sequence", "stop_id"])
    routes = routes.loc[routes.route_id.isin(retained)].assign(
        station_count=lambda rows: rows.route_id.map(counts),
        feed_start_date=period.feed_start_date, feed_end_date=period.feed_end_date,
    )
    bridge = witnesses.loc[witnesses.route_id.isin(retained)].rename(
        columns={"route_id": "gtfs_route_id", "stop_id": "gtfs_stop_id"},
    )
    stops = stops.loc[stops.gtfs_stop_id.isin(bridge.gtfs_stop_id)]
    routes = routes.rename(columns={"route_id": "gtfs_route_id"})
    if stops.empty or routes.empty or bridge.empty:
        raise ValueError("No Greater Cairo TfC stop memberships in the GTFS feed.")
    return stops.sort_values("gtfs_stop_id"), routes.sort_values("gtfs_route_id"), bridge, exclusions


def aliases(text, normalizer):
    return {word for value in text.split(";") if (word := normalizer(value))}


def compare_stops(project_stations, stops):
    candidates = []
    for record in project_stations.loc[project_stations.transport_mode.eq("Bus")].itertuples(index=False):
        near = stops.loc[(stops.latitude.sub(record.latitude).abs() <= .001)
                         & (stops.longitude.sub(record.longitude).abs() <= .001)]
        english = aliases(record.name_en, normalize_english)
        arabic = aliases(record.name_ar, normalize_arabic)
        for gtfs in near.itertuples(index=False):
            exact_ar = arabic & aliases(gtfs.gtfs_stop_name_ar, normalize_arabic)
            exact_en = english & aliases(gtfs.gtfs_stop_name, normalize_english)
            dist = haversine_m(record.latitude, record.longitude, gtfs.latitude, gtfs.longitude)
            if dist <= MAX_DISTANCE_M and (exact_ar or exact_en):
                candidates.append((record.station_id, gtfs.gtfs_stop_id, round(dist, 3),
                                   "|".join(sorted(exact_ar)), "|".join(sorted(exact_en))))
    frame = pd.DataFrame(candidates, columns=["station_id", "gtfs_stop_id", "distance_m",
                                              "matched_name_ar", "matched_name_en"])
    unique = ~(frame.station_id.duplicated(keep=False) | frame.gtfs_stop_id.duplicated(keep=False))
    frame["link_status"] = "ambiguous"
    frame.loc[unique, "link_status"] = "linked"
    return frame.sort_values(["station_id", "gtfs_stop_id"])


def build(project_stations):
    stops, routes, bridge, exclusions = load_cta()
    matches = compare_stops(project_stations, stops)
    linked = matches.loc[matches.link_status.eq("linked"), ["station_id", "gtfs_stop_id"]]
    project_bridge = linked.merge(bridge, on="gtfs_stop_id", validate="one_to_many")
    if project_bridge.duplicated(["station_id", "gtfs_route_id"]).any():
        raise ValueError("A project station has duplicate TfC route memberships.")
    network_stops = stops[["gtfs_stop_id"]].merge(linked, on="gtfs_stop_id", how="left", validate="one_to_one")
    network_stops["identity_status"] = network_stops.station_id.notna().map(
        {True: "matched_existing", False: "feed_only"})
    network_stops["station_id"] = network_stops.station_id.fillna("CAI-GTFS-" + network_stops.gtfs_stop_id)
    tables = {
        "bus_gtfs/gtfs_stops.csv": stops,
        "bus_gtfs/gtfs_routes.csv": routes,
        "bus_gtfs/gtfs_stop_routes.csv": bridge,
        "bus_gtfs/project_stop_candidates.csv": matches,
        "bus_gtfs/project_stop_routes.csv": project_bridge,
        "bus_gtfs/network_stop_crosswalk.csv": network_stops,
    }
    return tables, exclusions


def network_inputs(stations, feed):
    """Build dated Bus entities and line evidence with the original feed keys."""
    stops, routes, members, identities, candidates = (feed[f"bus_gtfs/{name}.csv"] for name in (
        "gtfs_stops", "gtfs_routes", "gtfs_stop_routes", "network_stop_crosswalk", "project_stop_candidates",
    ))
    stop_rows = stops.merge(identities, on="gtfs_stop_id", validate="one_to_one")
    new = stop_rows.loc[stop_rows.identity_status.eq("feed_only")].copy()
    names_ar = new.gtfs_stop_name_ar.str.split(";").str[0]
    pending_ids = set(candidates.loc[candidates.link_status.eq("ambiguous"), "gtfs_stop_id"])
    new_stations = new.rename(columns={"gtfs_stop_name": "name_en"}).assign(
        name_ar=names_ar, name_ar_source=names_ar.ne("").map({True: SOURCE, False: ""}),
        name_ar_record_id=new.gtfs_stop_id.where(names_ar.ne(""), ""),
        name_en_source=new.gtfs_stop_name.ne("").map({True: SOURCE, False: ""}),
        name_en_record_id=new.gtfs_stop_id.where(new.gtfs_stop_name.ne(""), ""),
        coordinate_source=SOURCE, coordinate_record_id=new.gtfs_stop_id,
        mode_evidence="bus", scope_status="target_mode", feature_roles="bus_stop",
        operational_status="unknown", operational_confirmed=False,
        name_en_evidence="GTFS stop name", anchor_name_ar_present=names_ar.ne(""),
        anchor_name_en_present=new.gtfs_stop_name.ne(""),
        sources=SOURCE, source_count=1, construction_evidence=False, match_status="single_source",
        has_pending_review=new.gtfs_stop_id.isin(pending_ids), transformation_eligible=True,
        transport_mode="Bus", named=names_ar.ne("") | new.gtfs_stop_name.ne(""),
    )
    existing = stations.station_id.isin(identities.loc[identities.identity_status.eq("matched_existing"), "station_id"])
    stations = stations.copy()
    stations.loc[existing, "sources"] += "|" + SOURCE
    stations.loc[existing, "source_count"] += 1
    stations = pd.concat([stations, new_stations.reindex(columns=stations.columns, fill_value="")], ignore_index=True)

    routes = routes.sort_values(["route_short_name", "gtfs_route_id"]).copy()
    name = routes.route_short_name.where(routes.route_short_name.ne(""), routes.route_long_name)
    name = name.where(name.ne(""), routes.gtfs_route_id)
    number = routes.groupby(name).cumcount().add(1).astype(str)
    routes["line_name"] = name.where(~name.duplicated(keep=False), name + " (" + number + ")")
    routes["line_id"] = LINE_PREFIX + routes.gtfs_route_id
    routes["mode"] = "bus"
    routes["transport_mode"] = "Bus"
    routes["coverage_status"] = "dated_gtfs_membership"

    evidence = members.merge(identities[["gtfs_stop_id", "station_id"]], on="gtfs_stop_id", validate="many_to_one")
    evidence = evidence.assign(
        line_id=LINE_PREFIX + evidence.gtfs_route_id, source=SOURCE,
        source_record_id=evidence.gtfs_stop_id, source_entity_id=SOURCE + ":" + evidence.gtfs_stop_id,
        source_line="", source_line_id=evidence.gtfs_route_id, cleaning_group_id="",
        opening_date_raw="", osm_route_ids="", osm_member_roles="",
    )
    trace = stop_rows.assign(
        source=SOURCE, source_record_id=stop_rows.gtfs_stop_id,
        source_entity_id=SOURCE + ":" + stop_rows.gtfs_stop_id,
        source_line="", source_name_ar=stop_rows.gtfs_stop_name_ar, source_name_en=stop_rows.gtfs_stop_name,
        source_lat=stop_rows.latitude, source_lon=stop_rows.longitude,
        source_mode="bus", source_feature_role="bus_stop", source_lifecycle_status="unknown",
        source_has_pending_review=stop_rows.gtfs_stop_id.isin(pending_ids), transformation_eligible=True,
    )
    links = evidence[["station_id", "line_id"]].assign(source_count=1, sources=SOURCE, evidence_rows=1)
    return stations, routes, links, evidence, trace
