# Scope and lifecycle policy

## Station eligibility

The scope covers source-evidenced metro, monorail and bus stops or stations. Eligible entities require an observed coordinate inside the project box, a target mode and an eligible boarding or station role. GeoNames MTRO and the article's metro station entries provide station evidence. The OSM policy admits mapped bus stops and standalone platforms with explicit bus boarding evidence. Generic platforms and vehicle-position-only entities stay in the audit inventory unless source evidence establishes a qualifying station or stop.

Explicit multimodal entities can be eligible when a target mode and station role are evidenced. All reported modes remain visible. Distinct train, light rail, tram, ferry and other out-of-scope modes stay traceable. Unknown-mode records and provisional terminal records await classification rather than inheriting a nearby mode. Pending cross-source links stay unmerged; individually eligible source stations can remain visible even when an unrelated or competing candidate needs review.

## Lifecycle

Construction, planning, inactivity and conflicting lifecycle evidence stay in the audit inventory and are excluded from transformation-eligible stations. Explicit recorded operational tags provide operational evidence. Lack of lifecycle evidence is unknown; eligible unknown-status entities are usable for snapshot coverage work, not confirmed operational statistics. Historical opening dates and station names never establish current service.

## Lines

A line needs at least two distinct eligible entities with directly supported station–line memberships. Bus 990 is preserved in the raw/route inventory, line coverage and exclusion tables. Its raw relation 214280 has eight member ways with empty roles and no stop/platform member, so no membership was inferred. The remaining line counts are counts in the saved-source inputs; remaining differences are listed by station in line_coverage_station_evidence.csv.

Source-specific figures in the README can vary with the scope policy. These operational and eligibility rules are project working policies. Any instructor-assigned geographic/date parameter and the names of the final two role owners still need team confirmation.

The [CTA GTFS supplement](BUS_GTFS_AND_MATCH_REVIEW.md) retains a separate feed scope and original GTFS variant identifiers. The GTFS-derived route context for selected project Bus entities is available through the published project-to-GTFS stop bridge.
