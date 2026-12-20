# Cairo public transport integration

**Stage owner: Ahmed Diaa**

## Inputs and cardinality

The prepared views join one-to-one to Cleaning's station_record_mapping.csv on source, source_record_id and line. Each retained source row maps to one cleaning group. Every accepted pair comes from [Cleaning's review](station_match_review.csv) and is verified against its accepted pair file. The pipeline requires a direct accepted pair for every pair of sources in a group. Stations and lines connect through a many-to-many bridge with the unique key station_id and line_id.

| source | input_rows | source_entities | crosswalk_rows | matched_entities | source_only_entities |
| --- | --- | --- | --- | --- | --- |
| Wikipedia | 89 | 84 | 89 | 80 | 4 |
| OSM | 4075 | 3969 | 4075 | 84 | 3885 |
| GeoNames | 69 | 69 | 69 | 31 | 38 |

## Match counts

| left_source | right_source | left_entities | right_entities | both | left_only | right_only | outer_rows | candidates | accepted_pairs | review_pairs | rejected_pairs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Wikipedia | OSM | 84 | 3969 | 80 | 4 | 3889 | 3973 | 553 | 80 | 102 | 371 |
| Wikipedia | GeoNames | 84 | 69 | 27 | 57 | 42 | 126 | 37 | 27 | 0 | 10 |
| OSM | GeoNames | 3969 | 69 | 31 | 3938 | 38 | 4007 | 344 | 31 | 41 | 272 |

Left-only and right-only count groups by source presence. Accepted, rejected and review-pending counts are candidate-pair decisions from Cleaning. Canonical names and coordinates come from source rows. Opening dates stay in the line evidence at the precision provided by Wikipedia.

## Station and line output

The integration built 4,011 station entities, including 84 supported by more than one source. 322 original line memberships produce 243 distinct station-line links. Original source IDs and Cleaning group IDs remain traceable.

| line_id | mode | station_count | osm_route_relation_count | coverage_status |
| --- | --- | --- | --- | --- |
| Line 1 | subway | 81 | 2 | linked |
| Line 2 | subway | 42 | 2 | linked |
| Line 3 | subway | 72 | 4 | linked |
| bus:ref:990 | bus | 0 | 1 | insufficient_source_links |
| monorail:name:minimetro | monorail | 4 | 2 | linked |
| monorail:name:خط مونوريل شرق النيل | monorail | 44 | 2 | linked |

Bus route 990 is preserved. Its saved route lacks stops or platforms that can establish memberships. Lines with fewer than two evidenced stations are flagged for coverage review. Single-source rows may include stops, platforms or records outside target modes. Cleaning compares explicit modes directly and holds conflicts for review. Pending pairs remain visible. Source preference is Wikipedia for named metro station records, followed by observed OSM stations or stops, then GeoNames gazetteer points. Canonical rank preserves an observed source location and field-level provenance.

## Integration checks

| check | passed |
| --- | --- |
| Every input row is retained or accounted for | True |
| Every retained row is traceable exactly once | True |
| Station IDs are unique | True |
| One station per cleaning group | True |
| Trace station foreign keys exist | True |
| Station source counts reconcile | True |
| No station contains two entities from one source | True |
| Cross-source links use the cleaning review | True |
| All reported line evidence is retained | True |
| Line IDs are unique | True |
| Station-line composite key is unique | True |
| Bridge foreign keys exist | True |
| Bridge matches distinct evidence | True |
| Representative coordinates are inside the team box | True |
