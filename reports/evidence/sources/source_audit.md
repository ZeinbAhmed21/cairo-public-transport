# Frozen source integrity and accounting

| metric | observed |
| --- | --- |
| GeoNames raw rows | 35030 |
| GeoNames 19-column records | 35030 |
| GeoNames station feature codes nationwide | 280 |
| GeoNames station codes in configured governorates | 73 |
| GeoNames retained within team box | 69 |
| GeoNames exclusions | 34961 |
| GeoNames retained missing Arabic name | 22 |
| OSM raw elements | 4088 |
| OSM original features | 4075 |
| OSM original route relations | 13 |
| Bus 990 raw way members | 8 |
| Bus 990 station-member roles | 0 |
| Wikipedia extracted rows | 89 |
| Wikipedia station keys | 84 |
| Wikipedia interchange station keys | 5 |
| Wikipedia real row and column spans in saved station tables | 0 |
| Wikipedia Line 1 | 35 |
| Wikipedia Line 2 | 20 |
| Wikipedia Line 3 | 34 |

GeoNames official references: [19-field export](https://download.geonames.org/export/dump/readme.txt) and [feature codes](https://www.geonames.org/export/codes.html). RSTN and RSTP describe railroad records.
The selection intersects administrative codes and the team box. The exclusion CSV accounts for every non-retained raw GeoNames ID.
The stored OSM query begins at 29.75 N and the team box begins at 29.70 N. The southern strip is unobserved by that query.
New OSM requests would use the configured future box. No new requests were sent.
The frozen Wikipedia parser and coordinate/date checks ran offline. Scraper behavior and real merged-cell handling are exercised with tests.

## SHA-256 and retrieval provenance

- geonames: `0b4c57e4ed8cbd372b5b6763265b34aab854ddd05ae5ed46ba3df2efd727c4b0`. Retrieval field: unknown. EG.txt archive member. Collection date reported as 2026-12-03; exact UTC retrieval time unavailable. HTTP Last-Modified reported as 2026-12-03T02:50:31Z.
- osm: `0ee4e4b3a747812ecf8cd376af571613cfbdfc45b9b3059ea54bd2d55e0ba2b6`. Retrieval field: unknown. Unmodified API response; retrieval time estimated from original file modification time. OSM database timestamp: 2026-12-02T16:52:01Z Former file-mtime estimate, not a recorded retrieval time: 2026-12-02T16:53:38Z. Exact retrieval time unavailable.
- wikipedia: `a54e781c8e81bac1558fe236bbedd8bbbfbd419eb2284b9f4805dae45982941f`. Retrieval field: unknown. Original HTML snapshot. Retrieval time estimated from file modification time. Former file-mtime estimate, not a recorded retrieval time: 2026-12-04T19:10:51.832126+00:00. Exact retrieval time unavailable.
