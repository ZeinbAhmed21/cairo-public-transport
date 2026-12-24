"""Final blocking checks and transparent coverage warnings."""
import json

import pandas as pd

from src.common.conventions import CONFIG, CSV_ENCODING, PROJECT_ROOT, in_team_bbox, match_distance_limit
from src.sources.tfc_gtfs import LINE_PREFIX, MAX_DISTANCE_M, SOURCE
from src.stages.publication.dates import PAIR, date_row, station_openings
from src.stages.publication.audit import SOURCE_KEYS
from src.common.integrity import read_manifest, verify_raw_file
from src.stages.publication.transform import INPUT, REPORTS, csv
from src.stages.publication.figures import FIGURES


def matches_csv(path, frame):
    if not path.is_file():
        return False
    with path.open(encoding=CSV_ENCODING, newline="") as stored:
        return stored.read() == frame.to_csv(index=False)


def inspect(tables, dictionary, invalid, staged_final, figures, notes, scope_exclusions):
    rows = []

    def check(name, description, failure=0, ids=(), severity="blocking", handling="Correct the affected records and rerun."):
        rows.append({"check":name,"description":description,"severity":severity,
                     "status":"PASS" if failure==0 else ("WARNING" if severity=="warning" else "FAIL"),
                     "failing_rows":int(failure),"failing_record_ids":"|".join(map(str,ids)),
                     "explanation": "Condition satisfied" if failure==0 else description,"recommended_handling":handling})

    def violations(name,description,mask,ids):
        bad=list(ids[mask]);check(name,description,len(bad),bad)

    manifest=read_manifest()
    raw=PROJECT_ROOT/"data/raw"
    missing=[r["file"] for r in manifest if not (raw/r["file"]).is_file()]
    check("Raw snapshots exist","All manifest paths resolve inside the raw snapshot directory.",len(missing),missing)
    bad=[]
    for r in manifest:
        try:
            verify_raw_file(raw/r["file"])
        except (ValueError,OSError):
            bad.append(r["file"])
    check("Raw SHA-256","Raw bytes match every registered digest.",len(bad),bad)

    s,l,b,x,e,a=[tables[n+".csv"] for n in ("stations","lines","station_lines","station_source_crosswalk",
                                             "station_line_evidence","station_line_analytics")]
    sk,lk=set(s.station_id),set(l.line_id)
    pair=lambda f:set(f[PAIR].itertuples(index=False,name=None))
    violations("Station identifiers present","Station keys are nonblank.",s.station_id.eq(""),s.station_id)
    violations("Station identifiers unique","One row per station.",s.station_id.duplicated(),s.station_id)
    violations("Latitude range","Latitudes are numeric and in [-90,90].",~s.latitude.between(-90,90),s.station_id)
    violations("Longitude range","Longitudes are numeric and in [-180,180].",~s.longitude.between(-180,180),s.station_id)
    outside=~s.apply(lambda r:in_team_bbox(r.latitude,r.longitude),axis=1)
    violations("Greater Cairo bounds","Published points lie in the configured project box.",outside,s.station_id)
    bad_modes=~s.transport_mode.isin(["Metro","Monorail","Bus","Multimodal"])
    violations("Published modes","Only audited eligible station mode categories appear.",bad_modes,s.station_id)
    bad_status=s.operational_status.isin(CONFIG["eligibility"]["excluded_lifecycle"]) | (
        s.operational_confirmed != s.operational_status.eq("operational"))
    violations("Lifecycle policy","Nonoperational and conflicting lifecycles are held back; operation requires evidence.",bad_status,s.station_id)
    violations("Line identifiers present","Line keys are nonblank.",l.line_id.eq(""),l.line_id)
    violations("Line identifiers unique","One row per source-backed eligible line.",l.line_id.duplicated(),l.line_id)
    missing_key=b.station_id.eq("")|b.line_id.eq("")
    link_ids=b.station_id+" / "+b.line_id
    violations("Bridge identifiers present","Each link has both keys.",missing_key,link_ids)
    violations("Unique bridge key","The station–line pair is unique.",b.duplicated(PAIR),link_ids)
    violations("Station foreign key","Bridge station keys exist.",~b.station_id.isin(sk),link_ids)
    violations("Line foreign key","Bridge line keys exist.",~b.line_id.isin(lk),link_ids)
    counts=b.groupby("line_id").station_id.nunique()
    violations("Minimum evidenced stations","Each published line has two distinct linked stations.",
               l.line_id.map(counts).fillna(0).lt(CONFIG["eligibility"]["minimum_line_stations"]),l.line_id)
    check("Source-backed membership","Bridge and evidence project to the same station–line key set.",
          len(pair(b)^pair(e)),[" / ".join(k) for k in sorted(pair(b)^pair(e))])
    expected_interchanges=set(b.groupby("station_id").line_id.nunique().loc[lambda v:v.gt(1)].index)
    check("Interchanges preserved","Published interchange IDs equal the bridge's multi-line station IDs.",
          len(expected_interchanges^set(tables["interchange_stations.csv"].station_id)))
    key=["station_id","source","source_record_id","source_line"]
    available=set(x[key].itertuples(index=False,name=None))
    actual=set(e[key].itertuples(index=False,name=None))
    check("Original line evidence traceable","Every original line source row appears in the publication crosswalk.",len(actual-available))
    check("Published station provenance","Every station traces to an original coordinate-bearing source row.",
          len(sk-set(x.station_id)))
    trail = tables["station_cleaning_trace.csv"]
    traced = set(trail[SOURCE_KEYS].itertuples(index=False, name=None))
    check("Record-level cleaning trace", "Each published source row has keyed cleaning or identity evidence.",
          len(available ^ traced) + trail.evidence_file.eq("").sum())
    source_counts = tables["source_record_accounting.csv"]
    dispositions = ["collection_scope_exclusions", "invalid_rows", "publication_scope_exclusions",
                    "route_metadata_rows", "retained_source_rows"]
    violations("Raw source counts reconcile", "Every raw unit is retained, recorded as metadata, or accounted for by exclusions.",
               source_counts.raw_rows.ne(source_counts[dispositions].sum(axis=1)), source_counts.source)
    accounting=csv(REPORTS/"evidence/integration/record_accounting.csv",numeric=("input_records","retained_records","invalid_records","source_entities"))
    check("Prepared records reconcile","Prepared rows equal retained plus invalid by source.",
          int(accounting.input_records.ne(accounting.retained_records+accounting.invalid_records).sum()))
    rejects=csv(PROJECT_ROOT/"data/rejected/rejected_records.csv")
    check("Exclusion reasons retained","Invalid, grouped and scope-excluded rows have a reason.",
          int(rejects.reject_reason.eq("").sum() + scope_exclusions.reject_reason.fillna("").eq("").sum()))
    review=csv(REPORTS/"evidence/cleaning/station_match_review.csv")
    accepted=review.loc[review.match_status.eq("accepted")]
    dist=pd.to_numeric(accepted.distance_m,errors="coerce")
    score=pd.to_numeric(accepted.name_similarity_score,errors="coerce")
    match=CONFIG["matching"]
    violations("Accepted distance bound","Every accepted pair is strictly under 300 m.",
               ~dist.between(0,match_distance_limit(match["max_distance_m"]),inclusive="left"),accepted.match_id)
    violations("Name threshold","Accepted pairs meet the configured name score floor.",
               ~score.between(match["name_similarity_min"],1),accepted.match_id)
    violations("Mode and lifecycle conflicts blocked","Accepted pairs have no hard conflict.",
               accepted.hard_conflict.ne(""),accepted.match_id)
    pending=review.loc[review.match_status.eq("needs_review")]
    violations("Unresolved links remain unmerged","Pending candidates carry no accepted cluster key.",
               pending.match_group_id.ne(""),pending.match_id)
    mapping=csv(PROJECT_ROOT/"data/interim/cleaning/station_record_mapping.csv")
    kept=mapping.loc[mapping.match_group_id.ne("")]
    recorded={frozenset(p) for p in accepted[["entity_id_a","entity_id_b"]].itertuples(index=False,name=None)}
    from itertools import combinations
    clusters=kept.groupby("match_group_id").match_entity_id.agg(set)
    expected={frozenset(p) for ids in clusters for p in combinations(ids,2)}
    check("Complete-link clusters","Multi-source groups require every direct accepted pair.",len(expected^recorded))
    reduction=sum(len(ids)-1 for ids in clusters)
    check("Source entities reconcile","Source entity total minus cross-source reductions equals broad entities.",
          abs(int(accounting.source_entities.sum())-reduction-len(clusters)))
    parsed=e.loc[e.date_parse_status.eq("parsed")]
    bad_dates=sum(any(getattr(r, field) != expected[field] for field in ("opening_date", "date_precision"))
                  for r in parsed.itertuples()
                  for expected in [date_row(r.opening_date_raw, r.source, r.source_record_id)])
    check("Valid date formats","Known openings use ISO calendar dates and the required placeholders.",bad_dates)
    check("Precision vocabulary","Evidence distinguishes day, month, year, invalid and unknown.",
          sum((~frame.date_precision.isin(["year","month","day","invalid","unknown"])).sum()
              for frame in (e, a, s)))
    check("Partial date components","Placeholder components stay out of the observed month and day fields.",
          int(((e.date_precision.eq("year") & e.opening_month.notna()) |
               (e.date_precision.isin(["year","month"]) & e.opening_day.notna())).sum()))
    station_dates = station_openings(s[["station_id"]], a).set_index("station_id")
    reported = s.set_index("station_id")[station_dates.columns]
    differences = reported.astype(object).fillna("").ne(station_dates.astype(object).fillna("")).any(axis=1)
    violations("Station opening evidence", "Each station date selects the earliest evidenced line opening.",
               differences, reported.index.to_series())
    check("Missing and invalid dates distinguishable","Absent evidence is missing; invalid evidence is separately marked.",
          int(((e.opening_date_raw.eq("") & e.date_parse_status.ne("missing")) |
                (e.date_parse_status.eq("invalid") & e.date_precision.ne("invalid"))).sum()))
    check("Invalid dates logged","Every invalid source date appears once in the rejected-date output.",
          abs(len(invalid)-int(e.date_parse_status.eq("invalid").sum())))
    check("Analytical bridge reconciles","Detailed analytical table preserves linked key cardinality.",
          len(pair(a)^pair(b))+abs(len(a)-len(b)))
    by_line=tables["analytical_tables/station_counts_by_line.csv"]
    check("Line rollup reconciles","Analytical distinct counts agree with the bridge.",
          int(by_line.station_count.ne(by_line.line_id.map(counts)).sum()
              + l.station_count.ne(l.line_id.map(counts)).sum()))
    by_mode=tables["analytical_tables/station_counts_by_mode.csv"]
    check("Mode summary reconciles","Each station is counted in one exclusive mode category.",abs(int(by_mode.station_count.sum())-len(s)))
    cover=tables["analytical_tables/source_coverage_summary.csv"]
    check("Source-coverage denominator","Number-of-sources bins partition the published population.",
          abs(int(cover.loc[cover.dimension.eq("number_of_sources"),"station_count"].sum())-len(s)))
    expected_tables = {**tables, "data_dictionary.csv": dictionary}
    mismatched = [name for name, frame in expected_tables.items() if not matches_csv(staged_final / name, frame)]
    check("Final disk schemas and rows", "CSV schemas, row order and field values match the staged tables.",
          len(mismatched), mismatched)
    cols={(name,column) for name,table in tables.items() for column in table}
    cols.update(("data_dictionary.csv", column) for column in dictionary)
    dict_cols=set(dictionary[["table_name","column_name"]].itertuples(index=False,name=None))
    check("Dictionary covers every published column","Each exported field has exactly one dictionary row.",
          len(cols^dict_cols)+int(dictionary.duplicated(["table_name","column_name"]).sum()))
    absent=[f"{stem}.{suffix}" for stem in FIGURES for suffix in ("png", "svg")
            if not (figures/f"{stem}.{suffix}").is_file() or (figures/f"{stem}.{suffix}").stat().st_size<1000]
    check("Six required figures","All six figures have nonempty PNGs and SVGs.",len(absent),absent)
    check("Figure findings linked","The same generation pass produced six findings pointing to the figure set.",
          sum(f"{stem}.png" not in notes.read_text(encoding="utf-8") for stem in FIGURES))
    check("Dashboard data contract","Authoritative station, line, bridge, analytics and coverage inputs exist on disk.",
          sum(not (staged_final/name).is_file() for name in ("stations.csv","lines.csv","station_lines.csv",
                "station_line_analytics.csv","analytical_tables/source_coverage_summary.csv")))
    gtfs_stops = tables["bus_gtfs/gtfs_stops.csv"]
    gtfs_routes = tables["bus_gtfs/gtfs_routes.csv"]
    gtfs_bridge = tables["bus_gtfs/gtfs_stop_routes.csv"]
    gtfs_candidates = tables["bus_gtfs/project_stop_candidates.csv"]
    gtfs_project = tables["bus_gtfs/project_stop_routes.csv"]
    gtfs_keys = ["gtfs_stop_id", "gtfs_route_id"]
    route_counts = gtfs_bridge.groupby("gtfs_route_id").gtfs_stop_id.nunique()
    bad_bridge = (~gtfs_bridge.gtfs_stop_id.isin(gtfs_stops.gtfs_stop_id)
                  | ~gtfs_bridge.gtfs_route_id.isin(gtfs_routes.gtfs_route_id)
                  | gtfs_bridge.duplicated(gtfs_keys) | gtfs_bridge.gtfs_trip_id.eq(""))
    check("TfC GTFS membership", "TfC GTFS stops and routes have source trip witnesses and reconcile to route counts.",
          bad_bridge.sum() + gtfs_routes.gtfs_route_id.map(route_counts).ne(gtfs_routes.station_count).sum()
          + gtfs_routes.station_count.lt(2).sum())
    linked = gtfs_candidates.loc[gtfs_candidates.link_status.eq("linked")]
    bad_match = (~gtfs_candidates.station_id.isin(s.loc[s.transport_mode.eq("Bus"), "station_id"])
                 | ~gtfs_candidates.gtfs_stop_id.isin(gtfs_stops.gtfs_stop_id)
                 | ~gtfs_candidates.distance_m.between(0, MAX_DISTANCE_M)
                 | (gtfs_candidates.matched_name_ar.eq("") & gtfs_candidates.matched_name_en.eq("")))
    expected_link = ~(gtfs_candidates.station_id.duplicated(keep=False)
                      | gtfs_candidates.gtfs_stop_id.duplicated(keep=False))
    check("TfC project stop crosswalk", "Each linked Bus stop has one mutual exact-name candidate within 60 m.",
          bad_match.sum() + expected_link.ne(gtfs_candidates.link_status.eq("linked")).sum())
    expected_bus = linked[["station_id", "gtfs_stop_id"]].merge(gtfs_bridge, on="gtfs_stop_id", validate="one_to_many")
    expected_bus = expected_bus.reset_index(drop=True)
    check("TfC project route links", "Project Bus route memberships trace to linked TfC stops and trip witnesses.",
          int(not expected_bus.equals(gtfs_project.reset_index(drop=True))))
    identities = tables["bus_gtfs/network_stop_crosswalk.csv"]
    identity_errors = (
        len(set(identities.gtfs_stop_id) ^ set(gtfs_stops.gtfs_stop_id))
        + identities.gtfs_stop_id.duplicated().sum() + identities.station_id.duplicated().sum()
        + (~identities.station_id.isin(s.loc[s.transport_mode.eq("Bus"), "station_id"])).sum()
    )
    original_ids = set(linked[["station_id", "gtfs_stop_id"]].itertuples(index=False, name=None))
    current_ids = set(identities.loc[identities.identity_status.eq("matched_existing"),
                                    ["station_id", "gtfs_stop_id"]].itertuples(index=False, name=None))
    expected_stop_trace = set(identities[["station_id", "gtfs_stop_id"]].itertuples(index=False, name=None))
    actual_stop_trace = set(x.loc[x.source.eq(SOURCE), ["station_id", "source_record_id"]].itertuples(index=False, name=None))
    check("Published TfC stop identities", "One station per eligible feed stop, with reused IDs only for confirmed matches.",
          identity_errors + len(original_ids ^ current_ids) + len(expected_stop_trace ^ actual_stop_trace))
    witness_fields = ["station_id", "line_id", "gtfs_stop_id", "gtfs_route_id", "gtfs_trip_id",
                      "stop_sequence", "trip_count", "stop_time_count"]
    expected_gtfs = gtfs_bridge.merge(identities, on="gtfs_stop_id", validate="many_to_one")
    expected_gtfs["line_id"] = LINE_PREFIX + expected_gtfs.gtfs_route_id
    gtfs_evidence = e.loc[e.source.eq(SOURCE)]
    expected_witnesses = set(expected_gtfs[witness_fields].itertuples(index=False, name=None))
    published_witnesses = set(gtfs_evidence[witness_fields].itertuples(index=False, name=None))
    check("Published TfC bus memberships", "The main bridge preserves every eligible feed stop–route and trip witness.",
          len(expected_witnesses ^ published_witnesses)
          + len(set(l.loc[l.transport_mode.eq("Bus"), "gtfs_route_id"]) ^ set(gtfs_routes.gtfs_route_id)))
    check("OSM Bus 990 coverage","The saved OSM relation has no explicit stop members in the core snapshot.",
          int("bus:ref:990" not in lk), ["bus:ref:990"], "warning",
          "Use the published dated CTA 990 variants for their original TfC stop and trip evidence.")
    check("Pending matching evidence","Unresolved pairs remain isolated from accepted groups.",len(pending),
          pending.match_id,"warning","Review evidence if needed; leave unsupported pairs unresolved.")
    check("Operating status coverage","Saved evidence cannot confirm current operation for unknown statuses.",
          int(s.operational_status.eq("unknown").sum()), s.loc[s.operational_status.eq("unknown"),"station_id"],
          "warning","Use station counts as snapshot evidence, not live operation.")
    return pd.DataFrame(rows)


def write_reports(result, reports=REPORTS):
    evidence = reports / "evidence/publication"
    evidence.mkdir(parents=True, exist_ok=True)
    result.to_csv(evidence/"validation_results.csv",index=False,encoding=CSV_ENCODING)
    summary={k:int(result.status.eq(k).sum()) for k in ("PASS","FAIL","WARNING")}
    summary["total"]=len(result)
    (evidence/"validation_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    lines=["# Final validation","","| Check | Severity | Status | Failing or flagged rows |","| --- | --- | --- | ---: |"]
    lines += [f"| {r.check} | {r.severity} | {r.status} | {r.failing_rows} |" for r in result.itertuples()]
    lines += ["","See [validation_results.csv](evidence/publication/validation_results.csv) for evidence IDs and recommended handling. "
              "Warnings preserve source limitations. Blocking failures stop publication.",""]
    (reports/"validation_report.md").write_text("\n".join(lines),encoding="utf-8")
    return summary
