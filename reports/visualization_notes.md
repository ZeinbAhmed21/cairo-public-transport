# Visualization findings

## 1. Stations per eligible line

[PNG](figures/01_stations_per_line.png) · [SVG](figures/01_stations_per_line.svg)

Population and input: station_counts_by_line.csv; distinct station IDs per line across 5 eligible lines.

Largest eligible count: 36 (Metro Line 1 and Metro Line 3). The 111 links cover 106 distinct entities. CTA memberships are documented in the GTFS supplement.

## 2. Geographic distribution by line

[PNG](figures/02_geographic_scatter.png) · [SVG](figures/02_geographic_scatter.svg)

Population and input: station_line_analytics.csv; 106 eligible linked entities across 111 bridge keys.

The linked sample spans 29.849–30.163°N. 5 unique interchange locations are highlighted.

## 3. Distance between accepted name matches

[PNG](figures/03_match_distance.png) · [SVG](figures/03_match_distance.svg)

Population and input: accepted_match_distances.csv; 138 accepted audit pairs.

The median is 15.8 m and the observed maximum is 212.9 m. The dashed 300 m line is the rule boundary.

## 4. Missing values before and after cleaning

[PNG](figures/04_missingness.png) · [SVG](figures/04_missingness.svg)

Population and input: missing_before_after.csv; paired records, GeoNames: 69, OSM: 4075, Wikipedia: 89.

GeoNames line has 100% missing after cleaning. 1 of the 34 plotted source/field percentages change; integrated name recovery is measured separately.

## 5. OSM latitude before and after cleaning

[PNG](figures/05_numeric_distribution.png) · [SVG](figures/05_numeric_distribution.svg)

Population and input: osm_numeric_before_after.csv; 4,075 identical OSM feature IDs before and after.

106 feature latitudes differ from their selected entity anchor. The source and anchor medians are 30.0514 and 30.0514°N.

## 6. Wikipedia–OSM merge coverage

[PNG](figures/06_merge_coverage.png) · [SVG](figures/06_merge_coverage.svg)

Population and input: merge_counts.csv; 3,973 entities in the Wikipedia–OSM outer merge.

80 entities are supported by both, 4 only by Wikipedia and 3,889 only by OSM. The source-only counts include differently scoped data.
