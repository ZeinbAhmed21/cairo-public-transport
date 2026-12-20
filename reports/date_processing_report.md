# Opening-date processing

Calendar dates are preserved as YYYY, YYYY-MM or YYYY-MM-DD. Missing components are null. The original text and source IDs remain in the evidence table. UTC is used for actual runtime and retrieval timestamps, not for calendar dates.

- Source membership evidence: 190 rows (missing 101, parsed 89).
- Evidence precision: day 38, month 2, unknown 101, year 49.
- Station–line date outputs: 111 (missing 22, parsed 89).
- Invalid evidence rows: 0. Conflicting evidence rows: 0 across 0 station–line keys.

Compatible evidence uses the most precise observation, then configured source priority. Contradictory year, month or day components are held at the station–line key. A station can have independent dates on different lines.

## Parsed examples

| Raw | Normalized | Precision | Record |
| --- | --- | --- | --- |
| 2012 | 2012 | year | WIKI-T3-R017 |
| 1 Jan 2024 | 2024-01-01 | day | WIKI-T3-R025 |
| Sep 1998 | 1998-09 | month | WIKI-T2-R011 |
