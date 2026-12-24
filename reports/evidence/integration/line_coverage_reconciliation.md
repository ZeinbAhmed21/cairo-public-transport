# Line coverage reconciliation

| line_id | mode | osm_relations | wikipedia_evidence_rows | osm_evidence_rows | wikipedia_unique_entities | osm_unique_entities | both | wikipedia_only | osm_only | integrated_unique_entities | eligible_stations | excluded_stations | transformation_eligible | exclusion_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Line 1 | subway | 2 | 35 | 77 | 35 | 77 | 31 | 4 | 46 | 81 | 36 | 45 | True |  |
| Line 2 | subway | 2 | 20 | 40 | 20 | 40 | 18 | 2 | 22 | 42 | 20 | 22 | True |  |
| Line 3 | subway | 4 | 34 | 68 | 34 | 68 | 30 | 4 | 38 | 72 | 36 | 36 | True |  |
| bus:ref:990 | bus | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | False | no_explicit_stop_or_platform_membership |
| monorail:name:minimetro | monorail | 2 | 0 | 4 | 0 | 4 | 0 | 0 | 4 | 4 | 4 | 0 | True |  |
| monorail:name:خط مونوريل شرق النيل | monorail | 2 | 0 | 44 | 0 | 44 | 0 | 0 | 44 | 44 | 15 | 29 | True |  |

Line totals are distinct integrated entities. Source evidence rows can include several OSM representations. Members of one source only may reflect coverage gaps, unmatched labels or still-unresolved representations. See line_coverage_station_evidence.csv for station, lifecycle, features, pending review and eligibility.

The publication includes stations or boarding stops with an observed coordinate inside the project box, a supported mode and a qualifying source role. Planned, inactive, construction and conflicting lifecycle records remain traceable in the audit. Unknown lifecycle indicates unavailable evidence of current operation. A published line needs at least two distinct eligible stations backed by membership evidence.

 Raw relation 214280 for bus 990 has eight ways with empty roles. The saved response supplies no explicit stops or platforms for it. The route remains in the audit and stays out of the line input.
