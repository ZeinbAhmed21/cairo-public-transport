# Final validation

| Check | Severity | Status | Failing or flagged rows |
| --- | --- | --- | ---: |
| Raw snapshots exist | blocking | PASS | 0 |
| Raw SHA-256 | blocking | PASS | 0 |
| Station identifiers present | blocking | PASS | 0 |
| Station identifiers unique | blocking | PASS | 0 |
| Latitude range | blocking | PASS | 0 |
| Longitude range | blocking | PASS | 0 |
| Greater Cairo bounds | blocking | PASS | 0 |
| Published modes | blocking | PASS | 0 |
| Lifecycle policy | blocking | PASS | 0 |
| Line identifiers present | blocking | PASS | 0 |
| Line identifiers unique | blocking | PASS | 0 |
| Bridge identifiers present | blocking | PASS | 0 |
| Unique bridge key | blocking | PASS | 0 |
| Station foreign key | blocking | PASS | 0 |
| Line foreign key | blocking | PASS | 0 |
| Minimum evidenced stations | blocking | PASS | 0 |
| Source-backed membership | blocking | PASS | 0 |
| Interchanges preserved | blocking | PASS | 0 |
| Original line evidence traceable | blocking | PASS | 0 |
| Published station provenance | blocking | PASS | 0 |
| Record-level cleaning trace | blocking | PASS | 0 |
| Raw source counts reconcile | blocking | PASS | 0 |
| Prepared records reconcile | blocking | PASS | 0 |
| Exclusion reasons retained | blocking | PASS | 0 |
| Accepted distance bound | blocking | PASS | 0 |
| Name threshold | blocking | PASS | 0 |
| Mode and lifecycle conflicts blocked | blocking | PASS | 0 |
| Unresolved links remain unmerged | blocking | PASS | 0 |
| Complete-link clusters | blocking | PASS | 0 |
| Source entities reconcile | blocking | PASS | 0 |
| Valid date formats | blocking | PASS | 0 |
| Precision vocabulary | blocking | PASS | 0 |
| Partial date components | blocking | PASS | 0 |
| Station opening evidence | blocking | PASS | 0 |
| Missing and invalid dates distinguishable | blocking | PASS | 0 |
| Invalid dates logged | blocking | PASS | 0 |
| Analytical bridge reconciles | blocking | PASS | 0 |
| Line rollup reconciles | blocking | PASS | 0 |
| Mode summary reconciles | blocking | PASS | 0 |
| Source-coverage denominator | blocking | PASS | 0 |
| Final disk schemas and rows | blocking | PASS | 0 |
| Dictionary covers every published column | blocking | PASS | 0 |
| Six required figures | blocking | PASS | 0 |
| Figure findings linked | blocking | PASS | 0 |
| Dashboard data contract | blocking | PASS | 0 |
| TfC GTFS membership | blocking | PASS | 0 |
| TfC project stop crosswalk | blocking | PASS | 0 |
| TfC project route links | blocking | PASS | 0 |
| Published TfC stop identities | blocking | PASS | 0 |
| Published TfC bus memberships | blocking | PASS | 0 |
| OSM Bus 990 coverage | warning | WARNING | 1 |
| Pending matching evidence | warning | WARNING | 143 |
| Operating status coverage | warning | WARNING | 2739 |

See [validation_results.csv](evidence/publication/validation_results.csv) for evidence IDs and recommended handling. Warnings preserve source limitations. Blocking failures stop publication.
