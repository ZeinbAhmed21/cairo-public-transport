# Historical three-source audit and current publication

**Final audit from transformation through publication:** Zeinab.

This baseline table records the three-source release before TfC routes were added to the main network. See [current publication counts](transformation_report.md) and [source accounting](../data/final/source_record_accounting.csv) for the four-source deliverables.

The official Project 5 brief and reviewed pre-transformation archive were used as the baseline. An earlier handover draft stated 474 eligible entities; the reviewed baseline contained 499. The current release applies the full matching review: three pending pairs were approved on published or snapshot evidence and 55 were rejected, which is why accepted pairs move from 137 to 138, pending from 199 to 143 and rejected from 598 to 653. The Heliopolis approval is the one inside the 199-pair reassessment; the other two are the OSM–Wikipedia pairs whose station articles appear in both snapshots and whose Arabic spelling differs by a third-source variant, recorded in `matching_review_decisions.csv`.

| Measure | Reviewed baseline | Final |
| --- | ---: | ---: |
| Prepared station records | 4,233 | 4,233 |
| Within-source entities | 4,122 | 4,122 |
| Cross-source audit entities | 4,012 | 4,011 |
| Candidate pairs | 934 | 934 |
| Accepted / pending / rejected | 137 / 199 / 598 | 138 / 143 / 653 |
| Eligible station entities | 499 | 498 |
| Eligible lines / relationships | 5 / 112 | 5 / 111 |
| Final analytical date observations | Phase pending | 111 |

## Sources and cleaning

The 35,030 GeoNames rows reconcile to 69 retained and 34,961 scope exclusions. The OSM response contains 4,075 features and 13 relations. Its 106 duplicate representations yield 3,969 source entities. Wikipedia has 89 memberships for 84 station keys, including five interchanges. [Source audit](source_audit.md) · [Cleaning](cleaning_report.md) · [Record accounting](record_accounting.csv)

The eligible inventory includes 25 additional OSM features with affirmative bus, platform and boarding evidence. Vehicle stop positions without an eligible anchor remain excluded. No additional line memberships were established. The frozen sources and match outcomes were preserved. [Scope exclusions](scope_exclusion_crosswalk.csv) · [Coverage reconciliation](line_coverage_reconciliation.md)

## Dates, integration and publication

The final bridge preserves station–line relationships through a composite key. Source crosswalk and evidence tables preserve source IDs and raw values. Of 111 core bridge keys, 89 have a valid opening date with source precision and 22 lack date evidence. The date resolver logs invalid and conflicting observations. The six figures declare their observation levels. [Date report](date_processing_report.md) · [Transformation](transformation_report.md) · [Figure findings](visualization_notes.md)

## Validation and remaining gaps

The dated TfC GTFS feed now supplies bus memberships to the main network. The 143 match cases remain pending and live service status is unverified. [Bus evidence and reassessment](BUS_GTFS_AND_MATCH_REVIEW.md) The saved Overpass query omits the 29.70–29.75° N strip. [Validation](validation_report.md) · [Verification](final_verification_summary.md) · [Checklist](../FINAL_SUBMISSION_CHECKLIST.md)
