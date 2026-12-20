"""Reconcile the source snapshots and exported source-level counts."""
import json

import pandas as pd
from bs4 import BeautifulSoup

from .cairo_conventions import CSV_ENCODING, PROJECT_ROOT
from .geonames.geonames_profiling import read_egypt, filter_stations
from .phase1 import verify
from .integration import markdown, read_csv


def run():
    data = PROJECT_ROOT / "data"
    raw = data / "raw"
    items = {name: verify(name) for name in ("geonames", "osm", "wikipedia")}
    records = read_egypt((raw / items["geonames"]["file"]).read_bytes())
    station_codes, governors, selected = filter_stations(records)
    geo = read_csv(data / "interim/geonames/geonames_shared_view.csv", ("source_record_id",))
    geo_exclusions = read_csv(data / "rejected/geonames_filter_exclusions.csv", ("geonameid",))
    assert len(geo_exclusions) + len(selected) == len(records)
    assert geo.source_record_id.is_unique and geo_exclusions.geonameid.is_unique
    assert set(geo.source_record_id).isdisjoint(geo_exclusions.geonameid)
    assert set(geo.source_record_id) == set(selected.geonameid)
    assert set(geo.source_record_id) | set(geo_exclusions.geonameid) == set(records.geonameid)
    payload = json.loads((raw / items["osm"]["file"]).read_bytes())
    osm = read_csv(data / "interim/osm/osm_stations.csv")
    routes = read_csv(data / "interim/osm/osm_routes.csv")
    ids = {(r["type"], str(r["id"])) for r in payload["elements"]}
    assert len(ids) == len(payload["elements"])
    assert {f"{kind}_{key}" for kind, key in ids} == set(osm.station_id) | set(routes.route_id)
    assert not set(osm.station_id).intersection(routes.route_id)
    route_990 = [r for r in payload["elements"] if r["type"] == "relation" and r.get("tags", {}).get("ref") == "990"]
    assert len(route_990) == 1
    bus = route_990[0]
    members = pd.DataFrame(bus["members"])
    members.insert(0, "route_id", f"relation_{bus['id']}")
    members["role_supports_station_membership"] = members.role.str.startswith(("stop", "platform"))
    assert not members.role_supports_station_membership.any()
    members.to_csv(PROJECT_ROOT / "reports/bus_990_source_members.csv", index=False, encoding=CSV_ENCODING)
    wiki = read_csv(data / "interim/wikipedia/wikipedia_cleaned.csv")
    html = BeautifulSoup((raw / items["wikipedia"]["file"]).read_bytes(), "html.parser")
    relevant = [t for t in html.select("table.wikitable") if "Arabic name" in t.get_text(" ")]
    spans = sum(int(cell.get(key, 1)) > 1 for table in relevant for cell in table.select("[rowspan], [colspan]")
                for key in ("rowspan", "colspan"))
    line_counts = wiki.line_name.value_counts().sort_index()
    assert len(wiki) == int(items["wikipedia"]["rows"])
    assert len(relevant) == len(line_counts)
    metrics = pd.DataFrame([
        ("GeoNames raw rows", len(records)), ("GeoNames 19-column records", len(records)),
        ("GeoNames station feature codes nationwide", len(station_codes)),
        ("GeoNames station codes in configured governorates", len(governors)),
        ("GeoNames retained within team box", len(selected)), ("GeoNames exclusions", len(geo_exclusions)),
        ("GeoNames retained missing Arabic name", geo.name_ar.eq("").sum()),
        ("OSM raw elements", len(ids)), ("OSM original features", len(osm)), ("OSM original route relations", len(routes)),
        ("Bus 990 raw way members", len(members)), ("Bus 990 station-member roles", members.role_supports_station_membership.sum()),
        ("Wikipedia extracted rows", len(wiki)), ("Wikipedia station keys", wiki.station_key.nunique()),
        ("Wikipedia interchange station keys", wiki.groupby("station_key").line_name.nunique().gt(1).sum()),
        ("Wikipedia real row and column spans in saved station tables", spans),
        *[(f"Wikipedia {line}", count) for line, count in line_counts.items()],
    ],columns=["metric","observed"])
    metrics.to_csv(PROJECT_ROOT / "reports/source_audit_counts.csv", index=False, encoding=CSV_ENCODING)
    out = ["# Frozen source integrity and accounting", "", markdown(metrics), "",
           "GeoNames official references: [19-field export](https://download.geonames.org/export/dump/readme.txt) and "
           "[feature codes](https://www.geonames.org/export/codes.html). RSTN and RSTP describe railroad records.",
           "The selection intersects administrative codes and the team box. The exclusion CSV accounts for every non-retained raw GeoNames ID.",
           "The stored OSM query begins at 29.75 N and the team box begins at 29.70 N. The southern strip is unobserved by that query.",
           "New OSM requests would use the configured future box. No new requests were sent.",
           "The frozen Wikipedia parser and coordinate/date checks ran offline. Scraper behavior and real merged-cell handling are exercised with tests.",
           "", "## SHA-256 and retrieval provenance", ""]
    for source,row in items.items():
        out.append(f"- {source}: `{row['sha256']}`. Retrieval field: {row['retrieved_at_utc'] or 'unknown'}. {row['notes']}")
    (PROJECT_ROOT / "reports/source_audit.md").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run()
