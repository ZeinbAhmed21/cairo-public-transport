# Cairo Public Transport Stations & Lines

## Question

Which station locations, line memberships and opening dates can be established from the saved Greater Cairo source records?

## Sources

- **GeoNames** provides geographic IDs and WGS84 coordinates. The national tab-separated file has 19 documented fields and no header. Retained records supply no line identifiers.
- **OpenStreetMap / Overpass** provides mapped transport features and route relations. Feature role, transport mode, lifecycle and relation membership are audited separately.
- **Wikipedia** provides Cairo Metro Lines 1–3 station lists and opening dates at day, month or year precision.

[Source evaluation](reports/source_evaluation.md) · [Raw manifest](data/raw/MANIFEST.csv) · [Source audit](reports/source_audit.md)

The manifest's `retrieved_at_utc` field contains captured retrieval times only. The exact GeoNames retrieval time was not recorded; the OSM and Wikipedia timestamps previously estimated from file modification times are retained in the notes as estimates, not presented as retrieval times. The TfC feed has a separate manifest and captured retrieval time.

The [TfC GTFS bus supplement](reports/BUS_GTFS_AND_MATCH_REVIEW.md) uses a separate Transport for Cairo (TfC) feed for dated stop–route evidence and selected links to existing Bus entities. `CTA` is the Cairo Transport Authority agency id inside that feed, not its publisher.

## How to run

Extract the archive and open a terminal at the folder containing this README. The release was tested with Python 3.10.

On Windows, run `.\start.ps1` from PowerShell or double-click `start.cmd`. They create or reuse `.venv` and install pinned requirements there only when needed. First-time setup may use the Python package index; the data pipeline reads saved data offline. `-Offline` prevents installs and lists unmet pins. `-VerifyOnly` checks raw hashes only; for the defense after setup, use `.\start.ps1 -Offline -VerifyOnly` or `start.cmd -Offline -VerifyOnly`.

The [English submission guide (PDF)](Cairo_Public_Transport_Project_Documentation.pdf) is ready to share. The [Arabic project documentation](DOCUMENTATION.md) covers setup on Windows, macOS and Linux, dataset structure, row traceability, GTFS and defense preparation. Before submitting, read [TEAM_CONFIRMATION_REQUIRED.md](TEAM_CONFIRMATION_REQUIRED.md), which lists the details only the team can fill in.

    python -m pip install -r requirements.txt
    python -m src.pipeline
    python -m pytest -q
    python -m streamlit run dashboard/app.py

Install dependencies once. The pipeline then rebuilds offline from the three dated snapshots in [data/raw](data/raw), verifies their original SHA-256 values, and validates the staged outputs before publishing them. The offline run requires no API key. The published tables and column dictionary are in [data/final](data/final). Source-specific tables are in [data/interim](data/interim), exclusions are in [data/rejected](data/rejected), and generated evidence and figures are in [reports](reports). The [dashboard guide](dashboard/README.md) describes the local views. The [schedule plan](schedule.md) describes the proposed refresh and retry settings. On this branch, the offline pipeline completed with 45 PASS, 0 FAIL and 3 documented warnings across 48 checks; the full test suite passed 131 tests. The latest run is recorded in [pipeline.log](logs/pipeline.log) and [last_success_utc.json](logs/last_success_utc.json).

## Row counts

| Source | Frozen input | Prepared station records | Source entities | Published entities with this source |
| --- | ---: | ---: | ---: | ---: |
| GeoNames | 35,030 national rows | 69 | 69 | 28 |
| OpenStreetMap | 4,088 elements | 4,075 features plus 13 audited relations | 3,969 | 493 |
| Wikipedia | 89 station–line rows | 89 | 84 | 84 |

GeoNames excluded 34,961 rows by scope. Published source counts overlap because an entity can have several sources. The 4,233 prepared records map to 4,122 source entities and 4,011 integrated audit entities. OSM accounts for 106 duplicate representations. Wikipedia preserves five additional interchange memberships. Of 934 match candidates, 138 were accepted, 143 remain pending and 653 were rejected after the [199-pair review](reports/pending_199_reassessment.csv).

The publication has **498 station entities, 5 lines, 111 relationships and 5 interchanges**. The links cover 106 distinct entities. Exclusive mode counts are 366 Bus, 91 Metro, 40 Monorail and 1 Multimodal. There are 89 dated station–line relationships and 22 missing dates. [Record accounting](reports/record_accounting.csv) · [Date processing](reports/date_processing_report.md) · [Transformation](reports/transformation_report.md)

The matching review covers 934 candidates: 138 accepted, 143 pending and 653 rejected. The maximum accepted distance is strictly under 300 m; candidate radius, name-similarity and automatic-review thresholds are in [config.yaml](config.yaml). The 58 recorded review decisions are listed in [the sign-off sheet](reports/MATCHING_REVIEW_SIGNOFF.md); no reviewer is named until a team member confirms them.

## Key cleaning decisions

1. Filter GeoNames by documented station feature codes, governorates and the configured study bounds.
2. Preserve original values and source IDs. Standardize nullable fields and publish WGS84 decimal degrees.
3. Compare Arabic and Latin names within the same writing system. Retain source spellings for display and traceability.
4. Group OSM representations only when pairwise named or scoped identity, role, mode, lifecycle and distance evidence allow. Coordinates come from a source anchor.
5. Require distance strictly below 300 metres for cross-source acceptance, alongside compatible evidence and sufficient name similarity. Keep ambiguous or incomplete match triangles in review.
6. Admit standalone bus boarding platforms with explicit bus, platform and boarding evidence. Keep line memberships unknown when the snapshot lacks them.
7. Preserve one record per station and line in the bridge. Keep source observations and partial date components in separate evidence fields.

## Figures

| Figure | Finding |
| --- | --- |
| [1 · Stations per line](reports/figures/01_stations_per_line.png) | Metro Lines 1 and 3 tie at 36 evidenced stations each. |
| [2 · Geographic distribution](reports/figures/02_geographic_scatter.png) | Five interchange locations appear among eligible line-linked points. |
| [3 · Accepted match distances](reports/figures/03_match_distance.png) | Median 15.8 m and observed maximum 212.9 m. |
| [4 · Missingness](reports/figures/04_missingness.png) | 12 of 34 comparable source fields carry a missing value; exactly one percentage changes with cleaning (OSM `name_en_normalized`, 10.3 → 10.4). GeoNames line identifiers remain 100% missing. |
| [5 · OSM latitude](reports/figures/05_numeric_distribution.png) | 106 source latitudes differ from their selected anchor. |
| [6 · Wikipedia–OSM merge](reports/figures/06_merge_coverage.png) | 80 shared entities, 4 Wikipedia-only and 3,889 OSM-only. |

[Figure findings and populations](reports/visualization_notes.md)

## Limitations

The core snapshot has 366 Bus entities and the saved OSM relation for 990 contains eight route ways without stop members. The dated TfC supplement links 11 existing Bus entities to 73 route memberships. The historical Overpass query omits the 29.70–29.75° N strip. Both display names are available for 235 of 498 core entities, and 91 Bus entities have neither name. The 143 pending pairs remain unmerged. The source evidence does not establish live service status. [Final audit](reports/final_audit_report.md) · [Validation](reports/validation_report.md)

## Team roles

| Member or role | Documented work |
| --- | --- |
| [Farah](team_work/Farah_GeoNames/README.md) | GeoNames collection and profiling |
| [Afnan](team_work/Afnan_OpenStreetMap/README.md) | Overpass collection, OSM routes and source notebook |
| [Ahmed](team_work/Ahmed_Wikipedia/README.md) | Wikipedia extraction, text and date preparation |
| [Ahmed Diaa](team_work/Ahmed_Diaa_Integration/README.md) | Integration, station and line tables, provenance and integration notebook |
| [Ibrahim](team_work/Ibrahim_Cleaning/README.md) | Cleaning, missing values, duplicates and fuzzy matching |
| [Zeinab](team_work/Zeinab_Transformation_to_Submission/README.md) | Date processing, transformation, analytics, figures, dashboard, validation, offline pipeline, the TfC GTFS bus supplement and final submission |

Afnan and Ahmed Diaa share the PDF's API/integration role by task. Zeinab covers dates/transformation, validation/publishing and the fourth-source bus supplement. Three values remain blank and are not guessed: the team number and instructor parameter under `submission`, and the matching-review signer under `review.reviewer_name`. The [file ownership register](team_work/FILE_OWNERSHIP.csv) assigns 59 files with SHA-256 values; it records intended ownership, not proof of six-person Git history.

This README is the project's only written report. The PDF linked above is a print rendering of this README. The [Arabic operating guide](DOCUMENTATION.md) covers setup, dataset structure, traceability, GTFS and defense preparation. [Team folders](team_work/README.md) · [PDF requirements review](reports/PDF_REQUIREMENTS_REVIEW.md) · [Final checklist](FINAL_SUBMISSION_CHECKLIST.md) · [Verification results](reports/final_verification_summary.md) · [Oral defense guide](reports/ORAL_DEFENSE_GUIDE.md)
