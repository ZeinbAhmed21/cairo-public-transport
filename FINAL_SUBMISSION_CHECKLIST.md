# Final submission checklist

PASS indicates a checked deliverable. PARTIAL indicates a known scope or evidence gap. NOT VERIFIED indicates a requirement whose confirmation depends on unavailable team or instructor information.

## A. Ingestion and Provenance

| Status | Requirement and evidence |
| --- | --- |
| PASS | GeoNames TSV, saved Overpass JSON and Wikipedia HTML are included and parsed by Python. |
| PASS | All three raw filenames carry a documented date, and the original payloads match their SHA-256 values. [Manifest](data/raw/MANIFEST.csv) |
| PARTIAL for historical snapshots | The original three retrieval timestamps remain unknown. A fresh official GeoNames fetch has exact UTC provenance and reproduced the same 69 in-scope records byte-for-byte. The saved OSM log contains a successful ten-record sample. [Source audit](reports/source_audit.md) · [GeoNames verification](reports/geonames/fresh_collection_check.md) |
| PASS | Overpass timeouts and retries, the GeoNames download timeout, and Wikipedia robots.txt, User-Agent, delay and cache handling are implemented. [Source evaluation](reports/source_evaluation.md) |
| PASS with scope limitations | Dated TfC memberships for both CTA 990 variants are in the main network. The original OSM relation has no stop members and the historical Overpass query leaves a southern strip unobserved. [TfC coverage](reports/BUS_GTFS_AND_MATCH_REVIEW.md) |

## B. Profiling and Cleaning

| Status | Requirement and evidence |
| --- | --- |
| PASS | The generated quality report includes missingness, duplicate counts, coordinate ranges and links to measured plots. [Quality](reports/data_quality_report.md) · [Policy](reports/missing_value_policy.md) · [Changelog](reports/cleaning_changelog.csv) |
| PASS | Duplicate review, candidate decisions, pending review and rejected-row capture. [Match review](reports/station_match_review.csv) · [Pending](reports/pending_match_audit.csv) · [Rejected](data/rejected) · [Sign-off sheet](reports/MATCHING_REVIEW_SIGNOFF.md) |
| PASS | Raw units reconcile across all four sources, with row-level reasons for rejected scope records and keyed trace evidence for published records. [Accounting](data/final/source_record_accounting.csv) · [Trace](data/final/station_cleaning_trace.csv) · [Rejected](data/rejected) |

## C. Dates, Transformation and Text

| Status | Requirement and evidence |
| --- | --- |
| PASS | Explicit ISO date parsing with project placeholders, station and station–line opening dates, precision, raw witnesses and invalid/conflict reporting. [Date report](reports/date_processing_report.md) · [Date tests](tests/test_final_dates.py) |
| PASS | Tidy bridge and analytical reshaping, interchange and mode derivation, rollups and WGS84 geography. [Transformation](reports/transformation_report.md) |
| PASS | Arabic and Latin text normalization tested. Bilingual originals remain traceable. [Conventions](CONVENTIONS.md) · [Tests](tests) |

## D. Integration and Validation

| Status | Requirement and evidence |
| --- | --- |
| PASS | Explicit joins, source IDs, entity reconciliation, cardinality and merge counts. [Integration](reports/integration_report.md) |
| PASS | Composite station–line key, station and line primary keys, foreign keys, unmerged candidates and provenance. [Final tables](data/final) |
| PASS | 50 passed, 0 failed and 3 warnings from 53 final checks. [Validation](reports/validation_report.md) |
| PASS with scope limitations | The main bridge includes 244 dated CTA variants and 17,234 GTFS route memberships. Legacy stops with no reliable match or route evidence retain unknown membership. 143 primary-source matches remain pending. [Memberships and review](reports/BUS_GTFS_AND_MATCH_REVIEW.md) |

## E. Visualization and Publishing

| Status | Requirement and evidence |
| --- | --- |
| PASS | Six required pandas/Matplotlib figures at 300 DPI, six SVGs, and findings from pipeline outputs. The missingness figure covers all 34 comparable source fields. [Figures and notes](reports/visualization_notes.md) |
| PASS | Final datasets, column-level data dictionary and one-command offline pipeline with UTC logs. [Published data](data/final) · [Pipeline](src/pipeline.py) |
| PASS | Final README, configuration, project structure and reproducibility test. [README](README.md) · [Verification](reports/final_verification_summary.md) |
| PASS | Schedule plan and an offline defense command that checks README row counts and required columns and traces three selected stations. [Schedule](schedule.md) · [Defense](reports/ORAL_DEFENSE_GUIDE.md) · [Replay](reports/defense_replay.md) |
| PASS | Team contribution for transformation through final submission is documented under Zeinab. [Contribution guide](team_work/Zeinab_Transformation_to_Submission/README.md) |
| NOT VERIFIED | Team number, instructor-specific parameter, approval of the documented role split and original per-member Git history. [Team roles](README.md#team-roles) |

## PDF review and ownership

[Course requirements cross-check](reports/PDF_REQUIREMENTS_REVIEW.md) · [Six member folders](team_work/README.md)

## Dashboard

| Status | Requirement and evidence |
| --- | --- |
| PASS | Eight Streamlit/Plotly views derived from final and audit datasets. |
| PASS | Offline coordinate map, bilingual station details, hover, pan, zoom, color controls and filter/reset paths. |
| PASS | Analytics, provenance, matching review, validation and data explorer. |
| PASS | Dashboard views, filters and CSV download controls are covered by AppTest. The bundled desktop and mobile screenshots show the earlier interface. [Screenshots](dashboard/screenshots) |
| NOT APPLICABLE | Public deployment and optional standalone HTML. The delivered dashboard launches locally. |
