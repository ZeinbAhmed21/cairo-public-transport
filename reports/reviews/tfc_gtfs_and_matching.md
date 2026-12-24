# CTA GTFS coverage and review of 199 candidate pairs

## Bus stop and route membership

Transport for Cairo published a downloadable GTFS feed under CC BY 4.0. Its Greater Cairo fieldwork was conducted from 2019 to 2023, and the packaged feed declares a service period from 2025-01-01 through 2025-12-31. The provider's archive was saved without byte changes and has its own retrieval manifest. [Provider and attribution](https://data.transportforcairo.com/data/cairo/gtfs-for-public-road-transport/) · [Licence](https://creativecommons.org/licenses/by/4.0/) · [Frozen manifest](../../data/raw/tfc_gtfs/MANIFEST.csv)

The offline pipeline uses the Cairo Transport Authority agency ID `CTA` and GTFS bus route type `3`. It joins `stop_times.txt` to `trips.txt` by trip ID and then to `routes.txt` by route ID. It keeps stops inside the project bounds and routes with at least two distinct stops in those bounds. Each unique stop–route row retains an original trip and stop sequence as a witness. [GTFS specification](https://gtfs.org/documentation/schedule/reference/) · [Pipeline stage](../../src/sources/tfc_gtfs.py)

| Published table | Grain and coverage |
| --- | --- |
| [CTA stops](../../data/final/bus_gtfs/gtfs_stops.csv) | 2,252 GTFS stops served by the selected routes |
| [CTA route variants](../../data/final/bus_gtfs/gtfs_routes.csv) | 244 original route IDs, including distinct variants with the same public route label |
| [CTA memberships](../../data/final/bus_gtfs/gtfs_stop_routes.csv) | 17,234 distinct GTFS stop–route relationships |
| [Project stop candidates](../../data/final/bus_gtfs/project_stop_candidates.csv) | 26 exact normalized Arabic or Latin name candidates within 60 metres. Eleven are mutually unique and 15 have a competing candidate. |
| [Project stops with GTFS route memberships](../../data/final/bus_gtfs/project_stop_routes.csv) | 73 memberships across 11 existing Bus entities and 60 GTFS route IDs |

**CTA 990** has two original feed IDs, `CTA_990` and `A45ex-5A-EQJSEd1EPD_K`. Together they have 114 stop–route rows covering 111 distinct feed stops. GTFS stop 780, Masaken Ain Shams Station, is a mutually unique match to project stop `CAI-e7a33bf943a747e8` and has direct trip evidence for `CTA_990`. The Motseian project stop has two equally plausible same-name feed candidates and remains unresolved. The frozen OSM relation 214280 has eight ways and no stop members. The GTFS memberships trace to TfC trip records. Current operation is outside the scope of the dated feed.

The main network now contains all 244 eligible variants (IDs prefixed `gtfs:cta:`) and their 17,234 memberships. All 2,252 eligible stops map one-to-one to a published station ID in [the network crosswalk](../../data/final/bus_gtfs/network_stop_crosswalk.csv). Eleven matched stops reuse existing IDs, while the other 2,241 feed stops receive source-scoped IDs. The 355 other legacy Bus entities have no accepted GTFS correspondence. The [line evidence](../../data/final/station_line_evidence.csv) preserves route, stop, trip and sequence IDs. [Excluded stop-time rows](../../data/rejected/gtfs_excluded_stop_times.csv) list the reason for every scoped-out event.

## Previously pending matches

All 199 prior candidates have an explicit disposition and evidence note. One was approved, 55 were rejected for merging, and 143 remain pending. The decisions and original record IDs are in the [199-row reassessment](pending_199_reassessment.csv). Decisions applied by the offline pipeline are in the [matching decision inputs](matching_review_decisions.csv).

- **1 approval.** OSM Heliopolis and Wikipedia Heliopolis Square are station observations on Line 3, 16.12 metres apart. The nearby alternative OSM point is a vehicle stop position. The operator's published page supports the naming equivalence. [Cairo Metro](https://cairometro.gov.eg/en/stations/55?information=1)
- **51 rejected merges.** The source observations describe disjoint modes, including nearby railway, metro, monorail or bus facilities. Their records and any interchange context remain traceable.
- **4 rejected merges.** The recorded OSM features are tagged as construction and are ineligible station anchors for this merge. The raw records remain available.
- **143 deferred cases.** The evidence still lacks a station-anchor relationship, a resolved mode, a unique candidate, a direct pair required for a complete cluster, or enough identity evidence to approve a name variant.
