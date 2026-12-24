# Source evaluation

| Source | What it supplies | Quality and coverage |
| --- | --- | --- |
| GeoNames | Public place IDs, typed locations and aliases | Egypt export is a headerless 19-column UTF-8 TSV. Country-wide coverage varies by feature code, and names can mix scripts without language tags. [Specification](https://download.geonames.org/export/dump/readme.txt) · [Profile](evidence/sources/geonames/geonames_profiling_report.md) |
| OpenStreetMap / Overpass | Mapped transport features, coordinates and route relations | Community data varies by place and mode. Nested tags and relation members can represent multiple records for a station. [Source notes](evidence/sources/osm/osm_source_notes.md) |
| Wikipedia | Lists on three metro lines and opening dates | The cached HTML may include footnotes, DMS coordinates, and dates at mixed precision. The parser checks table spans and the scraper respects robots.txt, a descriptive contact user agent and a delay. [Source notes](evidence/sources/wikipedia/wikipedia_source_notes.md) |
| Transport for Cairo GTFS | Dated CTA bus stops, routes and trip memberships | Agency and route-type filters define scope. Trip IDs support memberships during the saved feed period. [Feed coverage and licence](reviews/tfc_gtfs_and_matching.md) |

The [raw audit](evidence/sources/source_audit.md) documents frozen source coverage and retrieval evidence. Manifests store exact retrieval timestamps when available. A provider's last-modified time records its file version separately.

## Optional GeoNames collection

Run `python -m src.sources.geonames --download --folder fresh_snapshot` to download and profile a new release. Use `--archive EG.zip` to profile an existing archive or only `--folder fresh_snapshot` to reopen a verified extract. A fresh collection stores a dated byte-for-byte `EG.txt` and a manifest with its URL, SHA-256 and row count. Retrieval UTC is recorded for a live download. The exact timestamp remains unknown for a local archive.

The official [Egypt ZIP](https://download.geonames.org/export/dump/EG.zip) was retrieved separately at `2026-12-23T20:04:58.632850+00:00`. Its Last-Modified header was `Wed, 23 Dec 2026 02:52:15 GMT`. The 35,031-row extract `geonames_raw_20261223T200458Z.txt` had SHA-256 `7f9074c708ef1bfc0127755052d5722bf623c464c667666e093a5387e3eb708a`. Both snapshots produced the same 69 Cairo rows byte-for-byte, with output SHA-256 `ceea494ac37e9bc8f0d726e4990f507e01683b55b25891c2e54b8e5b26c7cc43`. The current release still uses the original frozen extract. [GeoNames attribution](https://www.geonames.org/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

For the optional Overpass ten-record demonstration, run `python -m src.sources.osm.collect --sample-test` and provide an authorized contact email. Wikipedia collection is separate from the normal cached run and requires `SCRAPER_EMAIL`.
