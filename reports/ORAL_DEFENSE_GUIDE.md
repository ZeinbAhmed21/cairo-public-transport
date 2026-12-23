# Project 5 oral defense guide

**Transformation through final delivery:** Zeinab.

## Architecture and demonstration

Run `python -m src.phase1 --verify-only` and then `python -m src.pipeline` using the saved snapshots. After the replay, use `python -m src.defense` to check the published counts and required columns and trace three random station records. Use `--seed 5` for a repeatable draw, or repeat `--station-id` to trace IDs selected by the examiner. The trace reports raw file locators, record-level cleaning steps and membership witnesses. See the [recorded offline replay](defense_replay.md).

For the optional live Overpass demonstration, use `python -m src.osm.osm_collection --sample-test` with an authorized project contact email when prompted. The query requests ten records and leaves all frozen sources unchanged. For GeoNames, the [separate collection check](geonames/fresh_collection_check.md) records a real fetch and its exact UTC timestamp.

The frozen GeoNames TSV, Overpass JSON and Wikipedia HTML enter source-specific preparation through src/phase1.py. Verify original bytes in src/raw_integrity.py. Run src/cleaning_pipeline.py and src/cleaning.py for missingness, fields, record grouping and source audits. src/matching.py scores and resolves candidates. src/integration.py builds published-domain entities and audit links. src/pre_transformation.py applies supported-mode, lifecycle and role rules. src/dates.py and src/transformation.py shape the final bridge and summaries. src/publishing.py gates staged outputs using src/validation.py and includes the six figures from src/visualization.py. src/pipeline.py orchestrates the stages and records UTC runtime. dashboard/app.py consumes saved CSVs.

Start the dashboard and show the contrast in population sizes by navigating from Overview to Provenance. The release retains 4,233 prepared source records, 4,122 source entities and 4,011 integrated audit entities. After TfC integration it publishes 2,739 stations, 249 lines/variants and 17,345 relationships, with 89 dated relationships and 84 dated stations. Select Metro in Network map to demonstrate rail interchanges. Select a station in Provenance, inspect its original record IDs and download the filtered station table from Data explorer. Use Validation to show the current checks and three documented source warnings.

## Six official defense questions

1. **How do you read the GeoNames file without a header?** The 19 columns and order come from its documented schema. src/geonames/geonames_profiling.py read_egypt reads tab-separated rows with explicit names and checks their structure. filter_stations applies feature code, governorate and coordinate filters. Of 35,030 national rows, 69 were retained.
2. **What if the name match and distance disagree?** src/matching.py best_name_match compares normalized names only within their script. haversine_m measures anchor distance and decide applies the evidence gates. Exact-name matches at 300 m or farther cannot be accepted. For a nearby fuzzy match, automatic acceptance also requires at least 0.95 similarity and at most 150 m plus compatible evidence. Ties or incompatible evidence are reviewed or rejected.
3. **How do you handle merged Wikipedia cells?** In src/wikipedia/scraping.py, parse_station_tables passes the selected HTML table to pandas.read_html, which expands rowspan and colspan into a rectangular table. The scraper adds the line from the section heading to every station row. Fixtures cover both span types. The saved station tables contain no spans, and the bridge retains each evidenced interchange membership.
4. **Why use a many-to-many bridge?** A station can serve multiple lines and each line has multiple stations. src/integration.py build_tables preserves the relationships as station_id + line_id. src/transformation.py make_network enriches the bridge with validated joins. The 17,345 distinct keys cover 2,358 linked stations. Five interchanges occur in the rail portion of the bridge.
5. **How do you handle the Overpass query time limit?** src/osm/osm_collection.py fetch_new_snapshot uses bounded query and HTTP timeouts with retry handling. A wide collection can be partitioned by reviewed bounds before concatenation and deduplication. The official replay uses the frozen saved response. Query scope and missing role evidence remain visible.
6. **What does the accepted-distance histogram show and where is the threshold?** src/visualization.py figures plots 138 accepted source pairs with a boundary at 300 m. The median is 15.8 m and the maximum observed is 212.9 m. Accepted pairs are selected by rule, so this distribution describes the accepted set only.

## Follow-up questions

| Topic | Answer |
| --- | --- |
| Arabic normalization | src/cairo_conventions.py normalize_arabic handles spelling variants and strips formatting or diacritics for comparison. Source text is retained. normalize_english handles Latin comparison. |
| Fuzzy matching and distance | src/matching.py name_similarity_score uses RapidFuzz. haversine_m returns great-circle distance in metres from latitude and longitude. resolve_ambiguity and build_groups guard review and complete-link clusters. |
| Partial dates | src/dates.py parse_opening_date recognizes explicit formats. transform_dates resolves by station and line, retaining missing day/month components and putative conflicting dates in separate evidence. Sep 1998 becomes 1998-09-01 with month precision. Each station carries the earliest evidenced opening and its witness line. |
| Match candidate versus station | 934 candidate source pairs yielded 138 accepted, 143 pending and 653 rejected pairs. Source records are preserved independently of pair rejection. |
| Selecting a source anchor | src/integration.py representative_rank and build_tables use configured priority and raw record identifiers. Coordinates point to an original source row. |
| Cardinality and keys | Stations and lines have unique primary keys. src/validation.py inspect checks bridge uniqueness, both foreign keys and analytical rollups. The crosswalk maps original source rows to eligible station IDs. |
| Bus coverage | The frozen OSM relation has eight ways without stop members. CTA 990 has two GTFS variants with 111 distinct GTFS stops. Both variants are in the main bridge. TfC contributes 17,234 route memberships across 244 variants, including 73 memberships for 11 stations whose IDs were reused. |
| Figures | Lines 1 and 3 tie at 36, the matched-distance median is 15.8 m, the missingness figure covers all 34 comparable source fields, all 34 comparable fields are visible, 106 OSM feature latitudes differ from their canonical anchors, and the outer join has 80 shared Wikipedia–OSM entities. |
| Offline reproduction | Run python -m src.pipeline from the project root after installing pinned requirements. SHA-256 verification guards frozen inputs. Fresh-copy comparison verified generated fixtures and published artifacts at byte level. |
| Research limits | The archive is a sampled snapshot with incomplete bus and lifecycle evidence and a southern OSM coverage gap. Those facts restrict network and current-service claims. |
