# Cairo Public Transport Stations & Lines

**Data Wrangling — Project 5 — full project report**

This report documents the delivered project end to end: the question it answers, the four frozen sources it uses and how they were obtained, the pipeline that turns them into a published dataset, every cleaning and matching decision with its reason, the validation evidence, the six required figures, the bus supplement, the dashboard, and what the team can and cannot defend. It is written to be read on its own, and every number in it is reproduced by one command from the committed snapshots.

---

## 1. Submission details still pending

Three items come from the course side, not from the data. They are left empty on purpose and are not guessed anywhere in this repository:

| Item | Where it lives | Status |
| --- | --- | --- |
| Team number | `config.yaml` → `submission.team_number` | Pending. The archive and the report refer to the project by name until the number is supplied. |
| Instructor-specific parameter | `config.yaml` → `submission.instructor_parameter` | Pending. No grading weight, page limit or parameter value has been assumed. |
| The member who signs the matching review | `config.yaml` → `review.reviewer_name` | Pending. One setting fills the reviewer on all 58 recorded decisions; until a member confirms them the pipeline writes `PENDING - reviewer not assigned`. The independent read of those 58 is [the sign-off sheet](reports/MATCHING_REVIEW_SIGNOFF.md). |

Nothing in the pipeline depends on the first two values, so the release runs and reproduces exactly as delivered.

---

## 2. The question

> Which station locations, line memberships and opening dates can be established from the saved Greater Cairo source records?

The answer the project publishes is deliberately narrower than the raw inventory. Three frozen sources are reconciled into **498 publication-eligible station entities**, **5 eligible lines**, **111 station–line relationships** and **5 interchange stations**, with an opening date at a stated precision for 89 of those relationships. Everything that did not qualify is retained with a reason, not deleted: the audit inventory holds **4,011 integrated entities**, of which 498 are published.

A fourth, dated source — a Transport for Cairo GTFS feed — is published as a **separate supplement** that adds evidenced bus stop–route memberships to 11 existing Bus entities without changing the three-source station and line tables.

---

## 3. What is published

| Table | Rows × columns | What it is |
| --- | ---: | --- |
| `data/final/stations.csv` | 498 × 33 | One row per publication-eligible station entity, with source provenance per field |
| `data/final/lines.csv` | 5 × 19 | One row per eligible line, with evidence counts and coverage status |
| `data/final/station_lines.csv` | 111 × 5 | The many-to-many bridge, one row per station and line |
| `data/final/station_line_evidence.csv` | 190 × 19 | The original source observations behind each membership |
| `data/final/station_line_analytics.csv` | 111 × 23 | The bridge joined to names, coordinates, mode and dates |
| `data/final/station_source_crosswalk.csv` | 712 × 20 | Every source record behind every published station |
| `data/final/interchange_stations.csv` | 5 × 8 | Stations with more than one line, with membership sources |
| `data/final/analytical_tables/` | 6 tables | Line counts, mode counts, opening-date summary, source coverage, geographic summary, data-quality summary |
| `data/final/data_dictionary.csv` | 197 × 12 | Column-level documentation for every published table, including the GTFS supplement |
| `data/final/bus_gtfs/` | 5 tables | The TfC GTFS supplement: stops, route variants, stop–route memberships, name candidates and links to project Bus stations |

The station table carries 33 columns because traceability is a column, not a footnote: for each of the Arabic name, Latin name and coordinate it records the value, the source that supplied it and the source record ID. `anchor_name_ar_present`, `anchor_name_en_present`, `sources`, `source_count`, `match_status`, `has_pending_review`, `eligibility_reason`, `transformation_eligible`, `operational_confirmed`, `has_eligible_line`, `transport_mode`, `named`, `eligible_line_count` and `interchange_flag` are computed, so an examiner can filter the published set without re-deriving any rule.

---

## 4. Sources, licences and provenance

| Source | Snapshot | Frozen input | Licence and use |
| --- | --- | ---: | --- |
| GeoNames | `data/raw/geonames/geonames_raw_20261203.txt` | 35,030 national rows | Public gazetteer, CC BY 4.0. Headerless 19-field dump; read with the archive's documented schema |
| OpenStreetMap / Overpass | `data/raw/osm/osm_raw_20261202.json` | 4,088 elements | ODbL 1.0. Overpass API response, saved unmodified |
| Wikipedia | `data/raw/wikipedia/wikipedia_raw_20261204.html` | 89 station–line rows | CC BY-SA 4.0. Scraped politely, one request per second, `robots.txt` checked, pages cached |
| Transport for Cairo GTFS | `data/raw/tfc_gtfs/gtfs_gcr_bronze_20261220.zip` | 44,743 `stop_times` rows | CC BY 4.0, fieldwork 2019–2023, feed validity 2025, provider attributed |

**Raw is sacred.** Every file is stored exactly as received, named with its collection date, and hashed in a manifest:

| Manifest field | GeoNames | OSM | Wikipedia | TfC GTFS |
| --- | --- | --- | --- | --- |
| `source_url` | ✔ | ✔ | ✔ | ✔ |
| `retrieved_at_utc` | **empty — only HTTP `Last-Modified` (2026-12-03T02:50:31Z) was available** | 2026-12-02T16:53:38Z (estimated from file mtime) | 2026-12-04T19:10:51Z (estimated from file mtime) | 2026-12-20T00:05:09Z |
| `sha256` | ✔ | ✔ | ✔ | ✔ |
| `rows` | ✔ | ✔ | ✔ | ✔ |

All four hashes verify against the committed bytes. The pipeline re-verifies every hash before and after each stage and aborts if a single raw byte changes. The one gap is honest and stated: the GeoNames download's exact retrieval time was never captured, and two of the four timestamps are estimates from the file's own modification time. Inventing a timestamp would be worse than recording the gap.

**Ethics and robustness.** The Wikipedia scraper sends a contact user agent (`CairoTransportAcademicProject/1.0`), reads `en.wikipedia.org/robots.txt` through `RobotFileParser`, checks `can_fetch`, waits at least one second between requests, and reuses a cached page instead of re-requesting it — `logs/scrape_log.csv` records the cache hits. Overpass calls carry a 210-second timeout, three attempts, and explicit handling for 408 and 429; the retry path is covered by a test that simulates a 429 followed by a timeout and then a success.

---

## 5. The pipeline

One command rebuilds everything offline:

```
python -m src.pipeline
```

| Stage | Module | What it does | Output |
| --- | --- | --- | --- |
| 1. Ingestion and profiling | `src/phase1.py`, `src/geonames`, `src/osm`, `src/wikipedia` | Reads the three frozen snapshots, verifies hashes, extracts stations, profiles each source | `data/interim/{geonames,osm,wikipedia}`, `reports/{geonames,osm,wikipedia}` |
| 2. Source audit | `src/source_audit.py` | Reconciles raw rows to retained rows and exclusions | `reports/source_audit.md`, `reports/source_audit_counts.csv` |
| 3. Cleaning and matching | `src/cleaning_pipeline.py`, `src/cleaning.py`, `src/matching.py` | Standardises fields, groups duplicate OSM representations, scores every cross-source candidate pair, applies the review decisions | `data/interim/cleaning/`, `data/rejected/`, `reports/station_match_review.csv` |
| 4. Integration | `src/integration.py` | Builds station entities from the cleaning groups, attaches lines and evidence, proves cardinality | `data/interim/integration/`, `reports/integration_*` |
| 5. Transformation | `src/pre_transformation.py`, `src/dates.py`, `src/transformation.py` | Applies eligibility, resolves partial dates, builds the bridge, publishes analytical tables and the GTFS supplement | `data/final/`, `reports/transformation_report.md`, `reports/date_processing_report.md` |
| 6. Validation | `src/validation.py` | Runs 48 row-level checks against the staged tables and the dictionary | `reports/validation_report.md`, `reports/validation_results.csv` |
| 7. Publication | `src/publishing.py`, `src/visualization.py` | Writes the six figures, the notes and the final tables, and rolls back on a failed disk check | `reports/figures/`, `reports/visualization_notes.md` |

**Logging.** `logs/pipeline.log` uses one format — `%(asctime)s UTC | %(levelname)s | %(message)s` — and covers every stage, including the row counts published by the last one. `logs/last_success_utc.json` records the completion time, which the dashboard shows as its build stamp.

**Why integration reads the cleaning stage.** There is one matcher in this project. `src/integration.py` reads `data/interim/cleaning/station_record_mapping.csv` and `station_matches.csv`, and every cross-source group must be backed by a direct accepted pair from the cleaning review. A second matcher with its own thresholds would produce a second answer to the same question, which is the classic way a student project contradicts itself at the defence.

---

## 6. Cleaning: the decisions and their reasons

Seven decisions carry the cleaning stage. Each one exists because the data forced it, not because a tutorial said so.

1. **Filter GeoNames by documented station feature codes, governorate and the configured study box.** The national file holds 35,030 rows for the whole country; only 69 describe a transport facility inside Greater Cairo. 34,961 rows are excluded with the reason recorded in `data/rejected/geonames_filter_exclusions.csv`.
2. **Preserve original values and source IDs; standardise only what must be compared.** Every published field keeps the value it was observed with, and the comparison happens on normalised copies. This is what makes row-level traceability possible later.
3. **Compare Arabic with Arabic and Latin with Latin.** A cross-script comparison produces false similarity from transliteration noise, so names are compared inside their writing system and the language of the comparison is recorded per pair (`name_language`).
4. **Group OSM representations only on affirmative evidence.** 4,088 OSM elements contain 106 duplicate representations of the same physical station. A group is confirmed only when name or scope, role, mode, lifecycle and internal distance all agree; the maximum internal radius is 120 m for rail and 35 m for bus, from `config.yaml`.
5. **Accept a cross-source pair only under 300 m with compatible evidence.** The brief's rule is enforced strictly (`distance >= 300` is rejected, so a pair at exactly 300 m is not accepted), together with a name-similarity floor and no hard conflict on mode, line or station type.
6. **Admit standalone bus boarding platforms only with explicit evidence, and never invent a line.** 25 OSM features qualify with affirmative bus, platform and boarding tags. Bus entities without a line stay in the published table with `has_eligible_line = false` rather than being dropped, because the absence of a membership is itself a finding.
7. **Keep one record per station and line, and keep partial dates partial.** The bridge is keyed on `(station_id, line_id)`, and a year-only opening date is stored with `date_precision = year` rather than being completed to a false day.

**Missing values.** `reports/missing_value_policy.md` states five numbered rules and a per-column table. Nothing is imputed: a value is either observed, or empty with a reason. The consequence is visible and documented — 91 of the 366 Bus entities have neither an Arabic nor a Latin name, because the source records for those boarding platforms carry only tags, not names.

**Rejected rows are retained.** `data/rejected/` holds the GeoNames scope exclusions (34,961), the integrated rejects (106), one OSM reject and an empty-by-schema `invalid_opening_dates.csv` (no invalid dates occur in this snapshot). Every file carries a `reject_reason`.

**The change log reconciles.** `reports/cleaning_changelog.csv` has 28 rules with `rows_affected`, a before/after example and — this matters for the brief's traceability requirement — a `trace_file` column naming the per-record file that shows which rows each rule touched.

---

## 7. Matching: the method, the review and who signs it

Every pair of source records from different sources is scored on normalised name similarity and great-circle distance, then decided by rule:

| Threshold | Value | Source |
| --- | ---: | --- |
| Maximum accepted distance | strictly under 300 m | `config.yaml` → `matching.max_distance_m` |
| Candidate radius | 450 m | `matching.candidate_radius_m` |
| Name-similarity floor for a candidate | 0.80 | `matching.name_similarity_min` |
| Exact normalised name | accepted anywhere inside 300 m | `matching.exact_name_similarity` |
| Automatic fuzzy acceptance | ≥ 0.95 similarity **and** ≤ 150 m | `matching.auto_accept_*` |
| Ambiguity margin | 0.04 similarity or 60 m distance | `matching.ambiguity_*` |

The outcome of one run over 934 candidate pairs:

| Decision | Pairs | Meaning |
| --- | ---: | --- |
| Accepted | 138 | Merged into one entity |
| Pending | 143 | Retained as separate entities, with the reason and the evidence gap recorded |
| Rejected | 653 | Not the same facility, with the rule that rejected them |

`reports/station_match_review.csv` holds all 934 with the name score, the distance, both normalised names, the language of comparison, the mode and line evidence on each side, the decision and the reason. `reports/pending_match_audit.csv` lists the 143 pending pairs with what would be needed to resolve each one.

**The 199-pair reassessment.** The 199 candidates left pending by the previous release were each given an explicit disposition: 1 approved, 55 rejected, 143 deferred, with the evidence for each in `reports/pending_199_reassessment.csv` and the narrative in `reports/BUS_GTFS_AND_MATCH_REVIEW.md`. That is where the accepted count moves from 137 to 138 and the rejected count from 598 to 653.

**Who signs the review.** The decisions are inputs, not outputs: `reports/matching_review_decisions.csv` holds 58 rows (55 reject, 3 approve) with the decision reason, the evidence and the review method. The author is a single setting — `config.yaml` → `review.reviewer_name`. While it is empty, every decision and every pending audit row carries `PENDING - reviewer not assigned`, and the report says so. When a member confirms the decisions, one line in `config.yaml` signs all of them and the pipeline reproduces the same tables with that name attached. No individual decision carries its own author, and no member's name has been attached to work they have not confirmed.

**What the signer is signing.** `reports/MATCHING_REVIEW_SIGNOFF.md` is an independent read of all 58 decisions, so nobody signs blind. 43 rest on evidence that holds up: 3 approvals and 40 rejections of names shared by two different facilities. 15 are called out as unsettled and listed first: 11 pairs 9 to 43 m apart where one side is labelled a railway station, because GeoNames has no metro category for Egypt and files Line 1 and Line 2 stations under its railway-station code, and 4 where the OSM node is a construction record at Giza and El-Malek El-Saleh. Accepting the 11 was tried and measured: the pipeline takes 4 of them and the published counts do not move, but the merged station's mode evidence then picks up the railway label on those two stations and the running group id renumbers 287 rows, so they are held until the reviewer rules and those two behaviours are fixed.

---

## 8. Dates, transformation and the bridge

Opening dates arrive at three precisions and are published as they arrive:

| Precision | Relationships | Example |
| --- | ---: | --- |
| Day | 38 | a full date as published |
| Month | 2 | month and year |
| Year | 49 | year only |
| No date | 22 | the source does not state one |

`date_precision` and `date_parse_status` sit next to `opening_date`, so a reader can never mistake a year for a day. The data holds calendar dates only — there is no time of day and therefore no UTC conversion to perform; the invalid-date path is logged to `data/rejected/invalid_opening_dates.csv`, which is empty in this snapshot and carries the right schema for when it is not.

Station counts per line, from the published bridge: Metro Line 1 = 36, Metro Line 3 = 36, Metro Line 2 = 20, East Nile Monorail = 15, MiniMetro = 4. The 111 links cover 106 distinct station entities, and 5 stations sit on two lines. Bus entities carry no line membership, which is a property of the frozen snapshot and is flagged rather than filled.

---

## 9. The TfC GTFS bus supplement

This is the fourth source, and it exists because the three core sources cannot answer a question the project asks: which bus stops are served by which route. OSM's saved relation for route 990 has eight ways and no stop members.

- **Provenance.** The provider ZIP is stored unmodified with its own manifest — URL, retrieval time, SHA-256, row count and licence — and `src/bus_gtfs.py` verifies that hash on every run before opening the archive.
- **Method.** The stage reads `stops`, `routes`, `trips`, `stop_times`, `translations` and `feed_info`; keeps agency `CTA` (the Cairo Transport Authority id inside the TfC feed) and route type 3 (bus); joins `stop_times` → `trips` → `routes`; keeps stops inside the project bounds and routes with at least two distinct stops there; and retains an original trip and stop sequence as a witness for every stop–route row. A project Bus stop is linked only to a GTFS stop within 60 m whose normalised Arabic or Latin name matches exactly, and only when that pairing is mutually unique.
- **Output.** 2,252 stops, 244 route variants (distinct route IDs, including variants that share a public label), 17,234 stop–route memberships, 26 name candidates of which 11 are mutually unique and 15 have a competing candidate, and 73 memberships across 11 existing Bus entities.
- **Scope discipline.** The supplement is published in its own folder, joins back to `stations.csv` by `station_id`, and does not alter the three-source station or line tables. It states plainly that current operation is outside what a 2025-validity feed can prove. Two blocking validation checks cover it: the memberships must have trip witnesses and reconcile to route counts, and every project link must trace to a linked stop and its trip evidence.

---

## 10. Validation

`reports/validation_report.md` is one document, not three scattered CSVs. It holds **48 checks**: 45 pass, 0 block, 3 are documented warnings. Each row carries severity, status, a failing-row count, the failing record IDs where relevant, an explanation and a recommended handling.

The three warnings are limitations of the frozen sources, not defects, and each is stated in the README as well:

| Warning | Rows | What it means |
| --- | ---: | --- |
| OSM Bus 990 coverage | 1 | The saved OSM relation has no explicit stop members; the TfC supplement supplies the dated alternative |
| Pending matching evidence | 143 | Candidate pairs whose evidence is insufficient to merge; they stay separate and visible |
| Operating status coverage | 498 | The snapshots cannot establish current service status for any published entity |

Behind the report sit the stage check files — 21 phase-1 checks, 13 cleaning checks, 14 integration checks, 12 pre-transformation checks — and `reports/validation_failures.csv`, which is empty in this release.

---

## 11. The six figures

Every figure is generated by the pipeline at 300 dpi in PNG and SVG, and each carries its population, its denominator and a one-sentence finding in `reports/visualization_notes.md`.

| # | Figure | Finding |
| --- | --- | --- |
| 1 | Stations per eligible line | Metro Line 1 and Metro Line 3 tie at 36 evidenced stations; the 111 links cover 106 entities |
| 2 | Geographic distribution by line | 106 linked entities span 29.849–30.163 °N, with 5 interchange locations highlighted |
| 3 | Distance between accepted matches | Median 15.8 m, observed maximum 212.9 m, against the 300 m acceptance boundary |
| 4 | Missing values before and after cleaning | 12 of 34 comparable fields carry a missing value; exactly one percentage changes with cleaning (OSM `name_en_normalized`, 10.3 → 10.4) |
| 5 | OSM latitude before and after cleaning | 4,075 paired features, 106 latitudes differ from their selected anchor; this is anchor selection, not movement |
| 6 | Wikipedia–OSM merge coverage | 80 shared entities, 4 Wikipedia-only, 3,889 OSM-only |

Figure 4 is worth a note on design. All 34 comparable fields were plotted at first, which produced a 4,000-pixel chart in which the single field that changes was invisible; the figure now plots the 12 fields with any missing value, draws the before/after pair side by side, and states how many complete fields it omits. The full 34-field audit remains in `data/interim/transformation_input/missing_before_after.csv`, and a test enforces that the chart and the file agree.

---

## 12. The dashboard

`dashboard/app.py` is a local Streamlit application with eight pages: Overview, Network map, Network analytics, Cleaning & matching, Provenance, Validation, Figures and Data explorer. It reads the published CSVs directly — no tile provider, no API key, no network — and every number in it comes from the current build, including a build stamp read from `logs/last_success_utc.json`.

The pages answer the questions a reader actually has: the Overview reconciles the published set (498) with the audit inventory (4,011) and shows the GTFS supplement separately; the Network map filters by mode, line, source, name, interchange, lifecycle and membership and colours by line or mode; Provenance traces a single station back to its source records, lines, evidence and accepted matches; Validation lists all 48 checks and surfaces the three warnings with their explanations; Figures shows each chart next to its finding and offers the PNG for download. Any page can be opened directly with `?page=`, which is how the ten screenshots in `dashboard/screenshots/` were captured from this build.

---

## 13. Reproducibility

| Test | Result |
| --- | --- |
| One command from a fresh clone | `python -m src.pipeline` → 21/21, 13/13, 14/14, 12/12, 45 PASS / 0 FAIL / 3 WARNING, 498 stations / 5 lines / 111 links |
| Test suite | `python -m pytest -q` → 130 passed |
| Raw data | all four SHA-256 match their manifests before and after every run |
| Published tables after a re-run | identical: row counts, decisions and every `data/final` table |
| Logs after a re-run | the four log files change, as they must; nothing else does |
| Line endings | `.gitattributes` pins `* text=auto eol=lf`, so a Windows or Linux checkout produces the same bytes |
| Distances | rounded to six decimals in every published and review file, so a different `libm` cannot change the last digit |

The last two exist because they were real problems: before this release, a Linux re-run rewrote 122 files that had been committed with CRLF endings, and six review files differed in the sixteenth significant digit of a distance value (`6.871478023994738` against `6.8714780239947375`). Neither changed a decision, and both made a re-run look broken in `git status`. Rounding and a line-ending policy remove the whole class of problem.

---

## 14. Roles, and what each member can defend

`team_work/FILE_OWNERSHIP.csv` assigns 59 files with a SHA-256 each, and every hash verifies against the committed file. The split follows the brief's six roles; the fourth source is assigned with the publishing role.

| Member | Role | Files they own | What they should be able to defend |
| --- | --- | ---: | --- |
| Farah | Files and profiling | 4 | The GeoNames archive schema, the feature-code filter, the 34,961 scope exclusions, the source profile |
| Afnan | API and integration | 7 | The Overpass query and its bounds, retries and timeouts, OSM route relations, the OSM notebook |
| Ahmed | Scraping and text | 7 | The polite scraper and its cache, table extraction, Arabic/Latin normalisation, date parsing |
| Ahmed Diaa | Integration | 7 | Entity construction from cleaning groups, the bridge and its cardinality, the integration checks |
| Ibrahim | Cleaning | 9 | Field standardisation, duplicate grouping, the missing-value policy, fuzzy matching and its thresholds |
| Zeinab | Dates, transformation, publishing, GTFS supplement | 25 | Eligibility, partial dates, the analytical tables, the six figures, validation, the one-command pipeline, the dashboard, the TfC GTFS stage |

Two honest notes for the defence. First, the commit history in this repository is from one author and one day; the file ownership table says who owns what, but only each member committing their own part turns that into evidence. Second, the matching review is recorded but not yet signed: until a member confirms the 58 decisions and sets `review.reviewer_name`, the review is evidence-based but not personally attested.

---

## 15. Limitations

The project states what it cannot do:

- **Coverage, not service.** The snapshots establish which stations exist and which lines they belong to. They cannot establish whether a station is open today.
- **Bus lines are mostly unknown.** 366 Bus entities are published, 91 without any name and none with a line membership in the three core sources; the TfC supplement supplies dated memberships for 11 of them.
- **One route has no stop evidence.** Bus 990's saved OSM relation has eight ways and no stop members; it stays in the audit with the reason recorded.
- **A missing strip.** The historical Overpass query omits the 29.70–29.75 °N band, so stations in that strip are absent by construction rather than by decision.
- **143 pairs unresolved.** They stay separate and visible; forcing them would trade a documented gap for an undocumented error.
- **Merged cells are fixture-tested only.** The Wikipedia snapshot contains no real rowspans, so the merged-cell code path is proven by a fixture, not by this data.
- **Provenance timestamps.** One retrieval time is unknown and two are estimates; the manifests say so.

---

## 16. How to verify this report

```
python -m pip install -r requirements.txt
python -m src.phase1 --verify-only      # four raw hashes against the manifests
python -m src.pipeline                  # all stages, one command, offline
python -m pytest -q                     # 130 tests
python -m streamlit run dashboard/app.py
```

Expected output of the pipeline, in this release: 21/21 phase-1 checks, 13/13 cleaning checks, 14/14 integration checks, 12/12 pre-transformation checks, 45 passing validation checks with 0 failures and 3 documented warnings, and a published set of 498 station entities, 5 lines and 111 station–line links.

---

*Every figure, table and count in this report is generated from the committed snapshots by `python -m src.pipeline`; nothing here is transcribed by hand from a different run.*
