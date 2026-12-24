# Publication and opening dates

The release contains 2,739 stations, 249 lines or variants, and 17,345 distinct station–line links. The bridge keeps one row per station and line. The supporting evidence preserves original OSM relation IDs, Wikipedia opening records and TfC trip witnesses. Stops with insufficient route evidence remain in the station inventory.

## Opening-date processing

All known opening dates use YYYY-MM-DD. The first day or month is a placeholder when only a month or year is known. Precision and separate nullable components describe the original granularity. Opening dates are calendar values. Execution and known retrieval timestamps use UTC.

- Source membership evidence: 17424 rows (missing 17335, parsed 89).
- Evidence precision: day 38, month 2, unknown 17335, year 49.
- Station–line date outputs: 17345 (missing 17256, parsed 89).
- Station date outputs: 2739 (missing 2655, parsed 84).
- Invalid evidence rows: 0. Conflicting evidence rows: 0 across 0 station–line keys.

Compatible evidence uses the most precise observation, then configured source priority. Contradictory year, month or day components are held at the station–line key. The station table selects the earliest supported station–line opening and retains the line and source record. Feed validity dates describe the GTFS snapshot and do not provide station opening evidence.

## Parsed examples

| Raw | Normalized | Precision | Record |
| --- | --- | --- | --- |
| 2012 | 2012-01-01 | year | WIKI-T3-R017 |
| 1 Jan 2024 | 2024-01-01 | day | WIKI-T3-R025 |
| Sep 1998 | 1998-09-01 | month | WIKI-T2-R011 |
