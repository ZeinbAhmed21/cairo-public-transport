# Final submission checklist

PASS indicates a checked deliverable. PARTIAL indicates a known scope or evidence gap. NOT VERIFIED indicates a requirement whose confirmation depends on unavailable team or instructor information.

## A. Ingestion and Provenance

| Status | Requirement and evidence |
| --- | --- |
| PASS | GeoNames TSV, saved Overpass JSON and Wikipedia HTML are included and parsed by Python. |
| PASS | All three raw filenames carry a documented date, and the original payloads match their SHA-256 values. [Manifest](data/raw/MANIFEST.csv) |
| PARTIAL | Exact GeoNames retrieval UTC was unavailable. OSM and Wikipedia retrieval times are documented estimates. The saved OSM log records a successful sample but contains no full-fetch success event. [Source audit](reports/source_audit.md) |
| PASS | Overpass timeouts and retries, the GeoNames download timeout, and Wikipedia robots.txt, User-Agent, delay and cache handling are implemented. [Source evaluation](reports/source_evaluation.md) |
| PARTIAL | Saved OSM spatial and bus-route membership coverage. The south strip and bus 990 stop evidence are unavailable in this snapshot. [Coverage](reports/line_coverage_reconciliation.md) |

## B. Profiling and Cleaning

| Status | Requirement and evidence |
| --- | --- |
| PASS | Source profiling, statistics, missing-value policy and run-level changelog. [Quality](reports/data_quality_report.md) · [Policy](reports/missing_value_policy.md) · [Changelog](reports/cleaning_changelog.csv) |
| PASS | Duplicate review, candidate decisions, pending review and rejected-row capture. [Match review](reports/station_match_review.csv) · [Pending](reports/pending_match_audit.csv) · [Rejected](data/rejected) |
| PASS | Source records reconcile through cleaning, integration and scope filtering. [Accounting](reports/record_accounting.csv) · [Scope](reports/scope_exclusion_crosswalk.csv) |

## C. Dates, Transformation and Text

| Status | Requirement and evidence |
| --- | --- |
| PASS | Explicit date parsing, precision, raw evidence and invalid/conflict reporting. [Date report](reports/date_processing_report.md) · [Date tests](tests/test_final_dates.py) |
| PASS | Tidy bridge and analytical reshaping, interchange and mode derivation, rollups and WGS84 geography. [Transformation](reports/transformation_report.md) |
| PASS | Arabic and Latin text normalization tested. Bilingual originals remain traceable. [Conventions](CONVENTIONS.md) · [Tests](tests) |

## D. Integration and Validation

| Status | Requirement and evidence |
| --- | --- |
| PASS | Explicit joins, source IDs, entity reconciliation, cardinality and merge counts. [Integration](reports/integration_report.md) |
| PASS | Composite station–line key, station and line primary keys, foreign keys, unmerged candidates and provenance. [Final tables](data/final) |
| PASS | 45 passed, 0 failed and 3 warnings from 48 final checks. [Validation](reports/validation_report.md) |
| PARTIAL | The core OSM snapshot lacks bus memberships. The GTFS supplement covers 244 CTA route variants, with 73 route memberships across 11 existing Bus entities. Both display names are evidenced for 235 of 498 core entities. 143 match candidates remain pending. [Supplement and review](reports/BUS_GTFS_AND_MATCH_REVIEW.md) [Coverage](reports/line_coverage_reconciliation.md) |

## E. Visualization and Publishing

| Status | Requirement and evidence |
| --- | --- |
| PASS | Six required pandas/Matplotlib figures at 300 DPI, six SVGs, and findings from pipeline outputs. The missingness figure covers all 34 comparable source fields. [Figures and notes](reports/visualization_notes.md) |
| PASS | Final datasets, column-level data dictionary and one-command offline pipeline with UTC logs. [Published data](data/final) · [Pipeline](src/pipeline.py) |
| PASS | Final README, configuration, project structure and reproducibility test. [README](README.md) · [Verification](reports/final_verification_summary.md) |
| PASS | Schedule plan and technical defense guide. [Schedule](schedule.md) · [Defense](reports/ORAL_DEFENSE_GUIDE.md) |
| PASS | Team contribution for transformation through final submission is documented under Zeinab. [Contribution guide](team_work/Zeinab_Transformation_to_Submission/README.md) |
| NOT VERIFIED | Team number, instructor-specific parameter, approval of the documented role split and original per-member Git history. [Team roles](README.md#team-roles) |

## PDF review and ownership

[Course requirements cross-check](reports/PDF_REQUIREMENTS_REVIEW.md) · [Six member folders](team_work/README.md)

## Dashboard

| Status | Requirement and evidence |
| --- | --- |
| PASS | Seven Streamlit/Plotly views derived from final and audit datasets. |
| PASS | Offline coordinate map, bilingual station details, hover, pan, zoom, color controls and filter/reset paths. |
| PASS | Analytics, provenance, matching review, validation and data explorer. |
| PASS | CSV download in a real browser and actual desktop/mobile screenshots. [Screenshots](dashboard/screenshots) |
| NOT APPLICABLE | Public deployment and optional standalone HTML. The delivered dashboard launches locally. |
