# Final verification summary

| Area | Observed result |
| --- | --- |
| Frozen inputs | 35,030 national GeoNames rows, 4,088 OSM elements and 89 Wikipedia station–line rows |
| Prepared inputs | 69 GeoNames rows, 4,075 OSM features and 89 Wikipedia rows. The 13 OSM route relations were audited separately. |
| Record accounting | 4,233 prepared station records, 4,122 source entities, 4,011 integrated audit entities, 106 OSM duplicate representations and 0 invalid prepared records |
| Exclusions | 34,961 GeoNames scope exclusions and 3,513 integrated audit entities outside publication scope |
| Eligible publication | 498 station entities, 5 core lines, 111 core station–line links covering 106 entities, 5 interchanges, 712 source crosswalk rows and 190 original relation evidence rows |
| Matching | 934 candidates, 138 accepted, 143 pending and 653 rejected. Every previously pending pair has a disposition in the [reassessment](pending_199_reassessment.csv). |
| Opening dates | 89 parsed bridge keys and 22 missing. Evidence includes 38 day, 2 month and 49 year observations. Zero invalid or conflicting date evidence in the snapshot. |
| Published missing fields | 181 Arabic names, 173 Latin names, 91 both names, 0 coordinates and 392 line memberships |
| Validation | Integration 14/14, cleaning 13/13, handover preflight 12/12 and final publication 45 passed, 0 failed, 3 warnings |
| Automated suite | Earlier fresh-archive run: 130 passed, with external socket connections blocked and local loopback allowed for Streamlit. The current PR branch run: 131 passed. |
| Raw integrity | All three dated core snapshots match their original hashes. The pipeline verifies the unchanged GTFS archive against its own retrieval manifest. |
| Offline replay | A separate archive extraction rebuilt the generated data and figures with external Python socket connections blocked. All 78 data and figure files and four core evidence reports matched byte-for-byte. |
| Dashboard | All seven views exercised by Streamlit AppTest, including filter, empty-result and reset checks. The CTA tables opened in Data explorer and searching CTA 990 returned both variants. The package includes nine screenshots from the earlier browser verification. |
| Figures | Six pandas/Matplotlib PNGs at 300 DPI and their SVGs. The missingness figure includes all 34 comparable source fields. |

## Current PR-branch verification

On 20 December 2026, the full test suite passed 131 tests. The offline pipeline then completed in 15.59 seconds with 45 PASS, 0 FAIL and 3 documented WARNING across 48 checks. `python -m src.phase1 --verify-only` passed for all three core snapshots. A SHA-256 comparison before and after the run found every file under `data/raw/` unchanged. [Project documentation](../DOCUMENTATION.md)

The dated CTA supplement publishes 244 route variants and 17,234 GTFS stop memberships, including 73 route memberships for 11 existing project Bus entities. The 143 unresolved candidates remain unmerged. The historical Overpass query omits the 29.70–29.75° N strip. Current service status remains unverifiable from these snapshots. [Bus supplement and review](BUS_GTFS_AND_MATCH_REVIEW.md)

[Validation details](validation_results.csv) · [Date processing](date_processing_report.md) · [Scope and line coverage](line_coverage_reconciliation.md) · [Final audit](final_audit_report.md) · [Checklist](../FINAL_SUBMISSION_CHECKLIST.md)


**Final validation and delivery:** Zeinab.

