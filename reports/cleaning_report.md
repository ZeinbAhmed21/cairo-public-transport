# Phase 4: data cleaning, deduplication and fuzzy matching

This phase prepares the three source handoffs for the integration phase. It cleans
and standardises names, reviews duplicates, matches stations across GeoNames,
OpenStreetMap and Wikipedia, and documents every decision. It does not do the final
integration, the visualisations or the publishing; those stay with the rest of the
team.

## Inputs

The run reads the Phase 1 shared views and verifies the three raw SHA-256 hashes
before and after, so no raw snapshot can change unnoticed:

| Source | File |
| --- | --- |
| GeoNames | `data/interim/geonames/geonames_shared_view.csv` |
| OpenStreetMap | `data/interim/osm/osm_shared_view.csv` |
| Wikipedia | `data/interim/wikipedia/wikipedia_shared_view.csv` |

OSM detail (`data/interim/osm/osm_stations.csv`) supplies the provisional physical
groups and the alternate names. GeoNames detail supplies the alternate names. The
shared conventions in `src/cairo_conventions.py` and `CONVENTIONS.md` are used as
they are: the same Arabic normalization, the same English normalization, the same
shared column names and order.

## Record accounting

| source | input records | excluded (invalid) | duplicate representations | station-line variants kept | rows in the cleaned file | match entities |
| --- | --- | --- | --- | --- | --- | --- |
| GeoNames | 69 | 0 | 0 | 0 | 69 | 69 |
| OSM | 4075 | 0 | 106 | 0 | 3969 | 3969 |
| Wikipedia | 89 | 0 | 0 | 5 | 89 | 84 |

Every original record has exactly one status in
`data/interim/cleaning/station_record_mapping.csv`: matched, kept as a valid
single-source station, a duplicate of a canonical record, a station-line variant of
an interchange, or excluded as invalid.

## Missing values

Share of rows with an empty value, after cleaning. `name_ar` and `name_en` are the
source columns and are never overwritten; `match_name_ar` and `match_name_en` are the
names used for matching, which is why OSM's Arabic coverage improves there.

| column | GeoNames | OSM | Wikipedia |
| --- | --- | --- | --- |
| lat | 0.0% | 0.0% | 0.0% |
| line | 100.0% | 94.3% | 0.0% |
| lon | 0.0% | 0.0% | 0.0% |
| match_key | 100.0% | 94.7% | 0.0% |
| match_name_ar | 31.9% | 84.1% | 0.0% |
| match_name_en | 0.0% | 10.3% | 0.0% |
| name_ar | 31.9% | 84.1% | 0.0% |
| name_ar_normalized | 31.9% | 84.1% | 0.0% |
| name_en | 0.0% | 10.4% | 0.0% |
| name_en_normalized | 0.0% | 10.3% | 0.0% |
| station_type | 0.0% | 0.0% | 0.0% |

Full per-column counts and percentages, before and after cleaning, are in
[cleaning_statistics.csv](cleaning_statistics.csv). The rules are in
[missing_value_policy.md](missing_value_policy.md). Nothing is filled from another
source in this phase: `station_matches.csv` records which fields an accepted pair
would allow the integration phase to fill, with the match that justifies it.

## Name standardisation

- Arabic names use the shared `normalize_arabic`: NFKC, invisible marks, tashkeel and
  tatweel removed, alef/yeh/waw-hamza/taa-marbuta unified, Arabic-Indic digits
  converted, punctuation dropped, a leading "محطة" or "مترو" removed.
- English names fold Latin diacritics and drop the transliterated "mahattat" before
  the shared `normalize_english`. Without this, GeoNames spellings such as
  "Maḩaţţat Wardān" never meet the Latin spelling used by the other two sources.
- The original `name_ar` and `name_en` columns are never overwritten. The cleaned
  file adds `match_name_ar`, `match_name_en` and the field each one came from.
- Phase 1 already fills the OSM Arabic name from the primary name tag when it is
  Arabic script; this phase keeps that name and records, per row, which field it came
  from (`match_name_ar_source`, `match_name_en_source`).
- Alternate names (GeoNames alternates, OSM `alt_name`, `name:*_list`, `old_name`)
  are used for name similarity only. They never replace the primary name.

## Geographic checks

Every record is checked against the team bounding box in `config.yaml`
(`validation.cairo_bbox`). No record in this dataset falls outside it and none is
missing a coordinate, so the missing-coordinate path is covered by the tests rather
than by data. Coordinates are never recomputed, re-projected or invented; an OSM
entity uses a canonical observed source point. The candidate review identifies the coordinate record on each side. Original member positions are preserved.

## Station types and modes

The source types are mapped to project modes: GeoNames MTRO to subway, RSTN and RSTP
to train, BUSTN and BUSTP to bus, TRANT to an unspecified transport terminal;
Wikipedia is subway; OSM keeps its own `station_type` values. Bus, monorail, metro,
train and ferry records are all kept. An unmapped type becomes `unknown` and stays
in the data, flagged rather than dropped.

## Duplicates

`reports/duplicate_review.csv` records every duplicate decision:

- repeated source identities on the same line are the only exact duplicates; distinct IDs require independent grouping evidence;
- the provisional OSM physical groups, each confirmed or split;
- the Wikipedia interchange rows, kept as station-line variants of one station.

Every resulting OSM cluster checks all pairs. Geometry and mode-specific limits still apply after any split. Shared identity or named rail anchor/line evidence is required, and conflicts in mode, line or lifecycle can prevent grouping. Unnamed records and distinct bus records stay separate unless a scoped source identifier independently supports the pair. Each resulting cluster's anchor, internal maximum and reason appear in duplicate_review.csv.

## Matching

Thresholds come from `config.yaml`, not from the code:

- acceptance distance `matching.max_distance_m` = 300 m,
  applied strictly (a pair at exactly 300 m is not accepted);
- candidate radius `matching.candidate_radius_m` = 450 m;
- name similarity floor `matching.name_similarity_min` = 0.8;
- automatic acceptance `matching.auto_accept_name_similarity` =
  0.95 within
  150 m;
- group radius `cleaning.osm_group_max_radius_m` = 120 m.

Distance is the Haversine distance in metres on a 6,371 km sphere. Name similarity
is the RapidFuzz ratio between normalised names, compared Arabic with Arabic and
Latin with Latin, and the best pair wins.

A pair is never accepted on one signal alone. Inside the 300 m window the pair is
recorded whatever the names say, so a close pair with different names appears in the
review file as rejected for low name similarity instead of disappearing. Beyond
300 m only name-similar pairs are kept, and they are rejected on distance. A pair
whose names match but whose distance is 300 m or more is rejected, exactly as the
brief requires.

Station type and line are used as evidence: a line conflict or a station-type
conflict sends the pair to manual review rather than accepting or rejecting it.
Rail modes remain distinct. GeoNames railroad station codes do not establish subway identity. Explicit construction, inactive, planned or conflicting lifecycle evidence, unanchored OSM representations and unknown mode are held for review.

Where a station has more than one plausible candidate, only the best-supported
mutual candidate stays accepted when it clears the configured similarity or distance margin. Evidence-based approvals are loaded from matching_review_decisions.csv and must meet the same hard name, distance and compatibility limits.

### Candidate results

| source_a | source_b | accepted | needs_review | rejected |
| --- | --- | --- | --- | --- |
| GeoNames | OSM | 31 | 41 | 272 |
| GeoNames | Wikipedia | 27 | 0 | 10 |
| OSM | Wikipedia | 80 | 102 | 371 |

Status totals: 138 accepted, 143 needs review, 653 rejected.

### Why pairs were not accepted

| decision reason | pairs |
| --- | --- |
| low_name_similarity | 588 |
| osm_station_anchor_needs_confirmation | 128 |
| distinct_mode_observations | 51 |
| distance_at_or_above_300m | 10 |
| mode_needs_confirmation | 7 |
| multiple_candidates_same_source | 4 |
| construction_record_differs_from_station_anchor | 4 |
| similar_name_requires_manual_review | 3 |
| cluster_requires_direct_evidence | 1 |

### Match groups

| sources in group | groups |
| --- | --- |
| 1 | 3927 |
| 2 | 57 |
| 3 | 27 |

| sources per matched group | groups |
| --- | --- |
| 2 | 57 |
| 3 | 27 |

A group is only formed when every pair of entities inside it has its own accepted
evidence, so a chain of weak links cannot merge two different stations.

## Coverage

- 279 of 4,233 source records sit in a cross-source match group.
- 138 accepted source pairs across 84 matched groups.
- 3,927 valid records have no cross-source match. An unmatched station is
  not an error: it is kept, and the reason is recorded.

| why unmatched | records |
| --- | --- |
| no_candidate_within_radius_or_similarity | 3498 |
| no_name_to_match | 319 |
| candidate_pending_manual_review | 110 |

## Rejected records

`data/rejected/rejected_records.csv` holds records that were excluded or collapsed,
each with a `reject_reason` and the original source id:

- `duplicate_record`: 106 records. Another representation of a station
  that another record of the same source already carries: an exact duplicate, or a
  stop position and platform inside one reviewed OSM group. The record is not
  deleted: its source id, line and coordinates stay in the ledger, and its
  `canonical_record_id` points at the record that carries the station.
- `invalid_record`: 0 records. Failed coordinate or station-type
  validation. None in this dataset, because Phase 1 already removed out-of-scope
  records; the rule is implemented and tested.

Rejected matches are not rejected records. A pair that failed a matching rule is in
`reports/station_match_review.csv`, and both records stay in the data.

## Checks

The run refuses to write anything if a check fails:

| check | passed |
| --- | --- |
| Every source record has exactly one status in the mapping | True |
| No record is dropped between input and mapping | True |
| Every accepted pair is closer than the 300 m limit | True |
| Every accepted pair meets the name similarity threshold | True |
| No accepted pair conflicts on line evidence | True |
| No accepted pair conflicts on station type | True |
| Each match group holds at most one entity per source | True |
| Every record keeps its source id and line | True |
| Accepted matches equal the rows of station_matches.csv | True |
| The match review keeps every candidate | True |
| Missing value statistics cover every source | True |
| Accepted pairs contain no hard source conflict | True |
| Every OSM group meets its maximum internal distance | True |

## Limitations and open questions

1. Name matching cannot join two sources that use genuinely different names for the
   same place. 4 Wikipedia stations have no accepted match, for
   example "Rod al-Farag Corridor" against OSM's "El-Dabaa Axis Metro Station (Rod
   El-Farag Axis)"; each is in the review file or the unmatched list with its reason.
2. 319 records
   carry no name at all, so they cannot be matched by name. They are kept and listed.
   Several are stop positions whose station sits in the same OSM group, so the group
   name still carries them.
3. The OSM physical groups are provisional Phase 1 output. This phase confirms or
   splits them on name and distance only; it cannot see platform-level topology.
4. The 300 m rule is a project convention, not a measured property of Cairo stations.
   Interchanges with long walking connections can exceed it, which is why pairs beyond
   300 m stay visible in the review file up to the candidate radius.
5. Cross-source filling is proposed, not applied. The integration owner should
   confirm each fill against the accepted match before it is written.

## How to run

```text
python -m pip install -r requirements.txt
python -m src.cleaning_pipeline
python -m pytest -q
```

The run is offline. It reads the committed snapshots, verifies their SHA-256 hashes,
and writes the files below.

## Files

| File | Content |
| --- | --- |
| `data/interim/cleaning/geonames_cleaned_for_matching.csv` | GeoNames records ready for matching |
| `data/interim/cleaning/osm_cleaned_for_matching.csv` | OSM records ready for matching, one row per record, with its reviewed group |
| `data/interim/cleaning/wikipedia_cleaned_for_matching.csv` | Wikipedia records ready for matching |
| `data/interim/cleaning/station_matches.csv` | accepted matches only, with the fields each side could fill |
| `data/interim/cleaning/station_record_mapping.csv` | every original record, its status and its match group |
| `data/interim/cleaning/unmatched_stations.csv` | valid records with no cross-source match and why |
| `data/rejected/rejected_records.csv` | excluded and duplicate records with a reason |
| `reports/station_match_review.csv` | every candidate pair with its status and reason |
| `reports/duplicate_review.csv` | every duplicate and provisional-group decision |
| `reports/cleaning_changelog.csv` | Phase 1 rows plus this phase's steps |
| `reports/cleaning_statistics.csv` | missing values per column, before and after |
| `reports/missing_value_policy.md` | the missing value policy |
| `reports/cleaning_report.md` | this report |
