# Submission and defense

## Submission checklist

| Requirement | Deliverable |
| --- | --- |
| Project question, setup, sources, figures and roles | [README](../README.md) and [submission PDF](submission_guide.pdf) |
| Frozen inputs and hashes | [Core manifest](../data/raw/MANIFEST.csv), [TfC manifest](../data/raw/tfc_gtfs/MANIFEST.csv) and [source evaluation](../reports/source_evaluation.md) |
| Cleaning, match review and rejected records | [Data quality](../reports/data_quality_report.md), [changelog](../reports/cleaning_changelog.csv), [match review](../reports/evidence/cleaning/station_match_review.csv) and [rejections](../data/rejected) |
| Station dataset, line bridge and dictionary | [Stations](../data/final/stations.csv), [station–line bridge](../data/final/station_lines.csv) and [data dictionary](../data/final/data_dictionary.csv) |
| Integration, publishing and six figures | [Integration](../reports/integration_report.md), [dates and publication](../reports/evidence/publication/date_processing_report.md), [validation](../reports/validation_report.md) and [figure findings](../reports/visualization_notes.md) |
| One-command replay and run plan | [Operating guide](operations.ar.md), [verification](../reports/evidence/publication/final_verification_summary.md) and [schedule](../schedule.md) |

The six roles are recorded in the README. The team number, instructor-assigned parameter and review sign-off still require confirmation. The repository history available here does not establish contributions by all six members throughout the term.

## Offline defense

```text
python -m src.phase1 --verify-only
python -m src.pipeline
python -m src.defense --seed 5
```

Run the last command without a seed to draw three random stations, or repeat `--station-id` for IDs the examiner selects. It compares published counts with the README and traces the selected station rows through source IDs, cleaning evidence and trip or relation witnesses. Demonstrate the same lookup in the dashboard's Provenance tab if needed.

| Question | What to show |
| --- | --- |
| How is GeoNames read without a header? | [The GeoNames reader](../src/sources/geonames.py) uses the official 19-column schema, then filters by feature code, governorate and coordinates. |
| What if names and distance disagree? | [Matching rules](../src/stages/cleaning/matching.py) require both name evidence and distance below 300 m. Mode, identity or ambiguity can still block a merge. |
| How are merged Wikipedia cells handled? | [The parser](../src/sources/wikipedia/scrape.py) expands table spans with pandas and keeps line membership per row. |
| Why is there a station–line bridge? | [Integration](../src/stages/integration/network.py) preserves many-to-many relationships with a composite `station_id, line_id` key. |
| How does Overpass handle timeouts? | [Acquisition](../src/sources/osm/acquisition.py) bounds requests and retries transient failures. The optional ten-record check is `python -m src.sources.osm.collect --sample-test`, with an authorized contact email. |
| What does the distance histogram show? | [Figure 3](../reports/figures/03_match_distance.png) summarizes accepted pairs at a median of 15.8 m and a maximum of 212.9 m, with the 300 m boundary marked. |

The sources are dated snapshots. Missing original retrieval times, unresolved match candidates and current service status remain documented in the [verification report](../reports/evidence/publication/final_verification_summary.md). See the [course brief](../reports/reference/Data_Wrangling_Projects.pdf).
