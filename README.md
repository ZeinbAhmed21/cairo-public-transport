# Cairo Public Transport Stations & Lines

## Question

Which locations, line memberships and opening dates can the saved records substantiate for Greater Cairo metro, monorail and bus stations? Which parts of the network lack source evidence?

## Sources

- **GeoNames** provides geographic IDs and WGS84 coordinates. The national tab-separated file has 19 documented fields and no header. Retained records supply no line identifiers.
- **OpenStreetMap / Overpass** provides mapped transport features and route relations. Feature role, transport mode, lifecycle and relation membership are audited separately.
- **Wikipedia** provides Cairo Metro Lines 1–3 station lists and opening dates at day, month or year precision.

[Source evaluation](reports/source_evaluation.md) · [Raw manifest](data/raw/MANIFEST.csv) · [Source audit](reports/evidence/sources/source_audit.md)

The manifest's `retrieved_at_utc` field contains captured retrieval times only. The exact GeoNames retrieval time was not recorded; the OSM and Wikipedia timestamps previously estimated from file modification times are retained in the notes as estimates, not presented as retrieval times. The TfC feed has a separate manifest and captured retrieval time.

- **Transport for Cairo GTFS** adds dated bus stop–route memberships. Agency `CTA` denotes Cairo Transport Authority in the feed. Its service period is historical, and the feed supplies no station opening dates. [Feed scope and matching](reports/reviews/tfc_gtfs_and_matching.md)

## How to run

Extract the archive and open a terminal at the folder containing this README. The release was tested with Python 3.10.

On Windows, use `start.cmd` or `.\start.ps1` to set up the environment and run the pipeline. After installing the pinned requirements, use `start.cmd -Offline -VerifyOnly` to check the saved inputs or `start.cmd -Offline -Dashboard` to launch the dashboard.

See the [Arabic operating guide](docs/operations.ar.md), [submission and defense checklist](docs/submission_checklist.md), and [English submission PDF](docs/submission_guide.pdf).

    python -m pip install -r requirements.txt
    python -m src.pipeline
    python -m pytest -q
    python -m streamlit run dashboard/app.py

Install dependencies once. The pipeline rebuilds offline using all four saved snapshots and verifies their SHA-256 values. The offline run requires no API key. New Overpass and Wikipedia collection requires a contact email as described in the [source evaluation](reports/source_evaluation.md). Published tables and the field dictionary are in [data/final](data/final), prepared data are in [data/interim](data/interim), and rejected records are in [data/rejected](data/rejected). See the [schedule](schedule.md), [latest execution log](logs/pipeline.log) and [verification results](reports/evidence/publication/final_verification_summary.md).

## Row counts

See [publication source accounting](data/final/source_record_accounting.csv) for raw, retained and excluded records and published station counts by source. For each source, the raw count equals retained records plus initial exclusions, invalid records, publication exclusions and separately audited metadata. Multiple source rows can describe one station, so published station counts by source can overlap.

| Source | Raw rows | Excluded | Route metadata | Retained rows | Published stations |
| --- | ---: | ---: | ---: | ---: | ---: |
| GeoNames | 35,030 | 35,002 | 0 | 28 | 28 |
| OSM | 4,088 | 3,480 | 13 | 595 | 493 |
| Wikipedia | 89 | 0 | 0 | 89 | 84 |
| TfC stop times | 44,743 | 27,204 | 0 | 17,539 | 2,252 |

OSM route metadata includes the separately logged rejected 990 relation. The 17,539 TfC events aggregate to 17,234 route memberships. Eleven feed stops reuse existing station IDs. [Prepared source counts](reports/evidence/integration/record_accounting.csv) · [Rejected rows](data/rejected)

The publication has **2,739 stations, 249 lines/variants and 17,345 relationships** covering 2,358 stations. There are 84 station opening dates and 89 dated station–line rows. The [stations table](data/final/stations.csv) includes bilingual name fields, coordinates, opening date, precision and the line/source witness. The [link table](data/final/station_lines.csv) uses `station_id` and `line_id` as a composite key. [Date processing](reports/evidence/publication/date_processing_report.md) · [Data dictionary](data/final/data_dictionary.csv)

The [matching review](reports/evidence/cleaning/station_match_review.csv) covers 934 candidates, with 138 accepted, 143 pending and 653 rejected. Trace a station in [the source crosswalk](data/final/station_source_crosswalk.csv), [record-level cleaning evidence](data/final/station_cleaning_trace.csv) and [line evidence](data/final/station_line_evidence.csv) using its station ID.

## Key cleaning decisions

1. Filter GeoNames by documented station feature codes, governorates and the configured study bounds.
2. Preserve original values and source IDs. Standardize nullable fields and publish WGS84 decimal degrees.
3. Compare Arabic and Latin names within the same writing system. Retain source spellings for display and traceability.
4. Group OSM representations only when pairwise named or scoped identity, role, mode, lifecycle and distance evidence allow. Coordinates come from a source anchor.
5. Require distance strictly below 300 metres for cross-source acceptance, alongside compatible evidence and sufficient name similarity. Keep ambiguous or incomplete match triangles in review.
6. Admit standalone boarding platforms when bus, platform and boarding evidence agree. Reuse existing IDs for mutually unique TfC name matches within 60 metres. Preserve other eligible feed stops under their own IDs.
7. Use the earliest evidenced line opening for a station and preserve openings separately across lines. Serialize partial values as the first day of the month or year, while retaining the source precision and leaving unobserved components blank.

## Figures

| Figure | Finding |
| --- | --- |
| [1 · Stations per line](reports/figures/01_stations_per_line.png) | CTA 1078 has the most evidenced stops, at 144. |
| [2 · Geographic distribution](reports/figures/02_geographic_scatter.png) | The 2,358 linked stations span 29.782–30.273°N. |
| [3 · Accepted match distances](reports/figures/03_match_distance.png) | Median 15.8 m and observed maximum 212.9 m. |
| [4 · Missingness](reports/figures/04_missingness.png) | All 34 comparable fields are shown. GeoNames line IDs remain 100% missing and one comparison changes after cleaning. |
| [5 · OSM latitude](reports/figures/05_numeric_distribution.png) | 106 source latitudes differ from their selected anchor. |
| [6 · Wikipedia–OSM merge](reports/figures/06_merge_coverage.png) | 80 shared entities, 4 Wikipedia-only and 3,889 OSM-only. |

[Figure findings and populations](reports/visualization_notes.md)

## Limitations

The saved OSM relation for 990 contains only route ways. The two published CTA 990 variants come from TfC trip records. Many original bus stops still lack a documented route, and unsupported dates and names remain blank. The historical Overpass query omits 29.70–29.75°N. Ambiguous identities stay separate, so station counts describe published source-backed entities. The dated snapshots cannot establish current service status. [Validation](reports/validation_report.md)

## Team roles

| Member or role | Documented work |
| --- | --- |
| Farah | [GeoNames collection and profiling](src/sources/geonames.py) |
| Afnan | [Overpass collection and OSM routes](src/sources/osm) · [Source notebook](notebooks/osm_collection.ipynb) |
| Ahmed | [Wikipedia extraction, text and date preparation](src/sources/wikipedia) |
| Ahmed Diaa | [Integration and provenance](src/stages/integration) · [Integration notebook](notebooks/Cairo_Transport_Integration.ipynb) |
| Ibrahim | [Cleaning, missing values, duplicates and fuzzy matching](src/stages/cleaning) |
| Zeinab | [Transformation, figures and validation](src/stages/publication) · [Dashboard](dashboard) · [Offline pipeline](src/pipeline.py) · [TfC GTFS](src/sources/tfc_gtfs.py) |

Afnan and Ahmed Diaa share the API and integration role by task. The team number, instructor parameter and matching-review signer remain unconfirmed. [Submission checklist](docs/submission_checklist.md)
