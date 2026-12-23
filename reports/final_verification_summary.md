# Final verification summary

The Windows Python 3.10 build completed on 23 December 2026 with external Python socket connections blocked. The original four snapshots and their manifests were unchanged. The standalone integrity command also checked all four payloads.

| Area | Observed result |
| --- | --- |
| Published network | 2,739 stations, 249 lines or variants, 17,345 station–line relationships and 2,358 linked stations |
| TfC coverage | 2,252 stops, 244 dated CTA variants and 17,234 memberships. Eleven stops reuse a confirmed station ID. Both CTA 990 variants are in the main bridge. |
| Opening evidence | 84 station dates and 89 station–line dates, with year/month placeholders and precision retained. The published station dates preserve their witness line and original record. |
| Raw accounting | 35,030 GeoNames rows, 4,088 OSM elements, 89 Wikipedia rows and 44,743 TfC events reconcile to retained records, metadata and exclusions. 27,204 TfC events have a recorded exclusion reason. |
| Provenance | All 2,964 source crosswalk rows were checked against original source IDs. All 17,234 published TfC stop, route, trip and sequence witnesses were checked against the raw feed. There are 8,756 keyed cleaning and identity trace rows. |
| Validation | 14/14 integration checks, 13/13 cleaning checks, 12/12 preflight checks and 50 passing publication checks, 0 failures and 3 documented warnings. |
| Tests | 137 passed, including app pages and filters, the complete TfC bridge, station date selection, source accounting, chart labels, publication rollback, archive provenance and the defense command. |
| Fresh replay | Rebuilt after removing the packaged final and figure directories in a separate copy. All 22 final tables and all 12 PNG/SVG artifacts matched the saved build before repository line-ending normalization. |
| Presentation | Visually inspected all six generated figures and all three pages of the updated English PDF. |

Warnings concern the original OSM 990 relation without stop members, 143 unresolved three-source match candidates, and unavailable current operating status. Historical retrieval times for the original three snapshots are unavailable. The precise TfC retrieval time is registered in its own manifest.

The [defense replay](defense_replay.md) checks all four raw digests, the required CSV columns and the README row counts, and traces three randomly sampled stations plus a selected three-source example. The original OSM source stage was replayed with explicit cardinality on every merge and all nine derived file hashes matched the delivered files. The [fresh GeoNames collection](geonames/fresh_collection_check.md) captured the exact retrieval UTC and reproduced the original 69 shared Cairo rows byte-for-byte. It used a separate folder and left the frozen inputs unchanged.

[Validation report](validation_report.md) · [Source accounting](../data/final/source_record_accounting.csv) · [Cleaning trace](../data/final/station_cleaning_trace.csv) · [Date processing](date_processing_report.md) · [Test result](test_execution.json) · [Latest pipeline log](../logs/pipeline.log)

