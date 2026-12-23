# Offline defense replay

All four frozen payload digests verified. Published row counts match the README and all required columns are present.

| File | Rows | Verified columns |
| --- | ---: | --- |
| `stations.csv` | 2,739 | `station_id`, `name_ar`, `name_en`, `latitude`, `longitude`, `opening_date`, `date_precision` |
| `lines.csv` | 249 | `line_id`, `line_name`, `transport_mode` |
| `station_lines.csv` | 17,345 | `station_id`, `line_id` |

Sampling seed: `5`.

## CAI-GTFS-977 · بشاير / Kawkab Al Sharq Cafe - Bashayer

- TfC GTFS `977` at stops.txt data row 843. [Raw file](../data/raw/tfc_gtfs/gtfs_gcr_bronze_20261220.zip)

- 977 · **Publication identity** · `station_id` · TfC GTFS:977 → CAI-GTFS-977. [Evidence](../data/final/station_source_crosswalk.csv)
- 977 · **TfC stop identity** · `identity_status` · 977 → feed_only. [Evidence](../data/final/bus_gtfs/network_stop_crosswalk.csv)

- Line `gtfs:cta:DafSYVkgsDYBZs729kZGD` · TfC GTFS `977` · route evidence `DafSYVkgsDYBZs729kZGD`, trip `2mVMurkCEL_lpYUvnDS0B`, sequence 44.
- Line `gtfs:cta:K9zBV4fj5NavAGCuGFD2i` · TfC GTFS `977` · route evidence `K9zBV4fj5NavAGCuGFD2i`, trip `oJV0VP9BbdlYP0FUTX3kL`, sequence 49.

## CAI-GTFS-1867 · محطة بنزين توتال (أوتوستراد زهراء المعادي) / Total Zahraa Al Maadi (Autostrad)

- TfC GTFS `1867` at stops.txt data row 1588. [Raw file](../data/raw/tfc_gtfs/gtfs_gcr_bronze_20261220.zip)

- 1867 · **Publication identity** · `station_id` · TfC GTFS:1867 → CAI-GTFS-1867. [Evidence](../data/final/station_source_crosswalk.csv)
- 1867 · **TfC stop identity** · `identity_status` · 1867 → feed_only. [Evidence](../data/final/bus_gtfs/network_stop_crosswalk.csv)

- Line `gtfs:cta:CTA_1088` · TfC GTFS `1867` · route evidence `CTA_1088`, trip `CTA_1088_R`, sequence 26.
- Line `gtfs:cta:CTA_1150` · TfC GTFS `1867` · route evidence `CTA_1150`, trip `CTA_1150_R`, sequence 34.

## CAI-GTFS-2303 · شارع المستشفى مع شارع احمد حلمي / Al Mostashfa St & Ahmed Helmy St

- TfC GTFS `2303` at stops.txt data row 2188. [Raw file](../data/raw/tfc_gtfs/gtfs_gcr_bronze_20261220.zip)

- 2303 · **Publication identity** · `station_id` · TfC GTFS:2303 → CAI-GTFS-2303. [Evidence](../data/final/station_source_crosswalk.csv)
- 2303 · **TfC stop identity** · `identity_status` · 2303 → feed_only. [Evidence](../data/final/bus_gtfs/network_stop_crosswalk.csv)

- Line `gtfs:cta:6snbHgT_od7Wcobjy2M68` · TfC GTFS `2303` · route evidence `6snbHgT_od7Wcobjy2M68`, trip `3yvTD4lqn_XxmPtScZ6tC`, sequence 29.
- Line `gtfs:cta:fPRBf1K3K_qq6lfyMtz0d` · TfC GTFS `2303` · route evidence `fPRBf1K3K_qq6lfyMtz0d`, trip `2QK3lPoKoxq-nN_7yRJp2`, sequence 27.

---

Manually selected example with the three original project sources.

## CAI-02bc13b97ca8f01d · الخلفاوي / Khalafawy

- GeoNames `8356814` at raw TSV line 26707. [Raw file](../data/raw/geonames/geonames_raw_20261203.txt)
- OSM `node_2181318225` at JSON elements[793]. [Raw file](../data/raw/osm/osm_raw_20261202.json)
- OSM `node_316634827` at JSON elements[125]. [Raw file](../data/raw/osm/osm_raw_20261202.json)
- Wikipedia `WIKI-T2-R017` at station table 2, data row 17. [Raw file](../data/raw/wikipedia/wikipedia_raw_20261204.html)

- 8356814 · **Mode standardization** · `transport_mode` · MTRO → subway. [Evidence](../data/interim/cleaning/geonames_cleaned_for_matching.csv)
- 8356814 · **Name normalization** · `name_ar_normalized` · الخلفاوي → الخلفاوي. [Evidence](../data/interim/cleaning/geonames_cleaned_for_matching.csv)
- 8356814 · **Name normalization** · `name_en_normalized` · Al Khalafāwī → al khalafawi. [Evidence](../data/interim/cleaning/geonames_cleaned_for_matching.csv)
- 8356814 · **Publication identity** · `station_id` · GeoNames:8356814 → CAI-02bc13b97ca8f01d. [Evidence](../data/final/station_source_crosswalk.csv)
- 8356814 · **Record disposition** · `record_status` · (empty) → kept. [Evidence](../data/interim/cleaning/station_record_mapping.csv)
- 8356814 · **Source identity** · `match_entity_id` · 8356814 → GeoNames:8356814. [Evidence](../data/interim/cleaning/station_record_mapping.csv)
- node_2181318225 · **Mode standardization** · `transport_mode` · subway → subway. [Evidence](../data/interim/cleaning/osm_cleaned_for_matching.csv)
- node_2181318225 · **Name normalization** · `name_ar_normalized` · الخلفاوي → الخلفاوي. [Evidence](../data/interim/cleaning/osm_cleaned_for_matching.csv)
- node_2181318225 · **Name normalization** · `name_en_normalized` · Al-Khalafawy → al khalafawy. [Evidence](../data/interim/cleaning/osm_cleaned_for_matching.csv)
- node_2181318225 · **Publication identity** · `station_id` · OSM:node_2181318225 → CAI-02bc13b97ca8f01d. [Evidence](../data/final/station_source_crosswalk.csv)
- node_2181318225 · **Record disposition** · `record_status` · (empty) → kept. [Evidence](../data/interim/cleaning/station_record_mapping.csv)
- node_2181318225 · **Source identity** · `match_entity_id` · node_2181318225 → OSM:node_2181318225. [Evidence](../data/interim/cleaning/station_record_mapping.csv)
- node_316634827 · **Publication identity** · `station_id` · OSM:node_2181318225 → CAI-02bc13b97ca8f01d. [Evidence](../data/final/station_source_crosswalk.csv)
- WIKI-T2-R017 · **Mode standardization** · `transport_mode` · subway → subway. [Evidence](../data/interim/cleaning/wikipedia_cleaned_for_matching.csv)
- WIKI-T2-R017 · **Name normalization** · `name_ar_normalized` · الخلفاوي → الخلفاوي. [Evidence](../data/interim/cleaning/wikipedia_cleaned_for_matching.csv)
- WIKI-T2-R017 · **Name normalization** · `name_en_normalized` · Khalafawy → khalafawy. [Evidence](../data/interim/cleaning/wikipedia_cleaned_for_matching.csv)
- WIKI-T2-R017 · **Opening date** · `opening_date` · 1 Oct 1996 → 1996-10-01. [Evidence](../data/final/station_line_evidence.csv)
- WIKI-T2-R017 · **Publication identity** · `station_id` · Wikipedia:WIKI-ST-da1f91898a165161 → CAI-02bc13b97ca8f01d. [Evidence](../data/final/station_source_crosswalk.csv)
- WIKI-T2-R017 · **Record disposition** · `record_status` · (empty) → kept. [Evidence](../data/interim/cleaning/station_record_mapping.csv)
- WIKI-T2-R017 · **Source identity** · `match_entity_id` · WIKI-T2-R017 → Wikipedia:WIKI-ST-da1f91898a165161. [Evidence](../data/interim/cleaning/station_record_mapping.csv)
- WIKI-T2-R017 · **Wikipedia preparation** · `latitude,longitude` · 30°5′53″N 31°14′43″E → 30.09805556, 31.24527778. [Evidence](../reports/wikipedia/wikipedia_cleaning_changelog.csv)
- WIKI-T2-R017 · **Wikipedia preparation** · `opening_date,opening_date_precision` · 1 Oct 1996 → 1996-10-01 (day). [Evidence](../reports/wikipedia/wikipedia_cleaning_changelog.csv)
- WIKI-T2-R017 · **Wikipedia preparation** · `station_key` · (empty) → WIKI-ST-da1f91898a165161. [Evidence](../reports/wikipedia/wikipedia_cleaning_changelog.csv)
- WIKI-T2-R017 · **Wikipedia preparation** · `station_name_en_normalized` · Khalafawy → khalafawy. [Evidence](../reports/wikipedia/wikipedia_cleaning_changelog.csv)

- Line `Line 2` · OSM `node_316634827` · route evidence `relation_421706`.
- Line `Line 2` · Wikipedia `WIKI-T2-R017` · route evidence `Line 2`.
