# Review against the course PDF

[Official course brief](reference/Data_Wrangling_Projects.pdf), pages 1-3 for the common submission rules and page 8 for Project 5.

| PDF requirement | Result | Evidence |
| --- | --- | --- |
| Common project skeleton and README section order | PASS | The ZIP opens to one project root. It contains the eight README sections, pinned requirements, configuration, raw/interim/rejected/final data, reports, code, exploration notebooks, UTC log and schedule. [Project README](../README.md) |
| Three heterogeneous input sources | PASS | Headerless GeoNames TSV, Overpass JSON and cached Wikipedia HTML. Source-specific acquisition and parsing code is present. [Evaluation](source_evaluation.md) |
| Raw hashes, dated filenames and frozen replay | PASS with provenance limitations | All three payload hashes match. GeoNames exact retrieval UTC is unavailable. OSM and Wikipedia retrieval times are estimates in the manifest. All three filenames use documented snapshot dates. The original payload hashes are unchanged. The saved OSM log contains a successful sample response but no full-fetch success entry. [Manifest](../data/raw/MANIFEST.csv) · [Source audit](source_audit.md) |
| Profiling, missing data, rejected rows and reconciliation | PASS | Quality reports, missing-value policy, changelog, fuzzy match decisions and reject_reason headers are present. [Accounting](record_accounting.csv) · [Rejected files](../data/rejected) |
| Project 5 text, dates and matching | PASS | GeoNames schema and Arabic alias processing, tested Wikipedia table spans, strict distance below 300 m and precision-preserving opening dates. Calendar dates have no time-of-day or zone. Actual execution timestamps are UTC. [Match review](station_match_review.csv) · [Dates](date_processing_report.md) · [Tests](../tests) |
| Project 5 bridge, coordinate bounds and valid lines | PASS with source limitations | 498 stations, 5 core lines and 111 unique station–line keys. The smallest published line has 4 stations. The saved OSM relation for 990 remains in the audit. The [dated CTA GTFS supplement](BUS_GTFS_AND_MATCH_REVIEW.md) publishes 244 route variants and 17,234 stop memberships, with 73 memberships linked to existing Bus entities. Both display names are evidenced for 235 core entities. [Published tables](../data/final) · [Validation](validation_report.md) · [Line coverage](line_coverage_reconciliation.md) |
| Six required pandas figures and findings | PASS | Six PNGs and their SVGs, including the distance histogram with the 300 m boundary and missing-value rates for all 34 comparable source fields. [Notes and figures](visualization_notes.md) |
| One-command offline publishing, dictionary and recurring-run plan | PASS | The release verification records the extracted-archive tests and the separate offline rebuild. [Verification](final_verification_summary.md) · [Dictionary](../data/final/data_dictionary.csv) · [Schedule](../schedule.md) |
| Six team members and PDF role allocation | DOCUMENTED; APPROVAL UNVERIFIED | Six named contribution folders are included. Afnan handles API work and Ahmed Diaa handles integration. Zeinab covers both final roles. [Team folders](../team_work/README.md) · [File ownership](../team_work/FILE_OWNERSHIP.csv) |
| Team number, personalized instructor parameter and distributed Git history | NOT VERIFIED | The package uses team_XX. The instructor parameter and original per-member Git history were not supplied. |
| Six Project 5 oral-defense questions | PASS | Answers and references to the corresponding code are included. [Defense guide](ORAL_DEFENSE_GUIDE.md) |

The dashboard is included as a project extension. [Dashboard guide](../dashboard/README.md)
