"""Publish supplemental TfC GTFS stop memberships (agency id CTA in the feed)."""
from collections import defaultdict
from zipfile import ZipFile

import pandas as pd

from .cairo_conventions import (CONFIG, PROJECT_ROOT, TEAM_BBOX, has_arabic_letter, normalize_arabic,
                                normalize_english)
from .matching import haversine_m
from .raw_integrity import read_manifest, verify_raw_file

GTFS = CONFIG.get("gtfs") or {}
MANIFEST = PROJECT_ROOT / GTFS.get("manifest", "data/raw/tfc_gtfs/MANIFEST.csv")
AGENCY_ID = str(GTFS.get("agency_id", "CTA"))
ROUTE_TYPE = str(GTFS.get("route_type", "3"))
MAX_DISTANCE_M = float(GTFS.get("max_link_distance_m", 60))


def load_cta():
    manifest = read_manifest(MANIFEST)
    if len(manifest) != 1:
        raise ValueError("Expected one frozen TfC GTFS input.")
    path = MANIFEST.parent / manifest[0]["file"]
    verify_raw_file(path, MANIFEST)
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
    if (len(events) != int(manifest[0]["rows"]) or events.duplicated(["trip_id", "stop_sequence"]).any()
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
    trips = trips.loc[trips.route_id.isin(routes.route_id), ["trip_id", "route_id"]]
    events = events.merge(trips, on="trip_id", how="inner", validate="many_to_one")
    events = events.loc[events.stop_id.isin(stops.gtfs_stop_id)].copy()
    events["stop_sequence"] = pd.to_numeric(events.stop_sequence, errors="raise")
    keys = ["route_id", "stop_id"]
    events = events.sort_values(keys + ["trip_id", "stop_sequence"])
    witnesses = events.groupby(keys, as_index=False).agg(
        gtfs_trip_id=("trip_id", "first"), stop_sequence=("stop_sequence", "first"),
        trip_count=("trip_id", "nunique"),
    )
    counts = witnesses.groupby("route_id").stop_id.nunique()
    retained = counts.index[counts.ge(2)]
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
    return stops.sort_values("gtfs_stop_id"), routes.sort_values("gtfs_route_id"), bridge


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
    stops, routes, bridge = load_cta()
    matches = compare_stops(project_stations, stops)
    linked = matches.loc[matches.link_status.eq("linked"), ["station_id", "gtfs_stop_id"]]
    project_bridge = linked.merge(bridge, on="gtfs_stop_id", validate="one_to_many")
    if project_bridge.duplicated(["station_id", "gtfs_route_id"]).any():
        raise ValueError("A project station has duplicate TfC route memberships.")
    return {
        "bus_gtfs/gtfs_stops.csv": stops,
        "bus_gtfs/gtfs_routes.csv": routes,
        "bus_gtfs/gtfs_stop_routes.csv": bridge,
        "bus_gtfs/project_stop_candidates.csv": matches,
        "bus_gtfs/project_stop_routes.csv": project_bridge,
    }
