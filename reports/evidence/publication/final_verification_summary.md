# Final verification summary

| Area | Observed result |
| --- | --- |
| Published network | 2,739 stations, 249 lines or variants and 17,345 station–line links covering 2,358 stations |
| Opening evidence | 84 station dates and 89 station–line dates with source precision retained |
| Source evidence | Four raw payloads passed SHA-256 verification. The 2,964 source crosswalk rows and 17,234 TfC membership witnesses trace to the original snapshots. |
| Reproduction | An isolated offline run rebuilt 22 data tables and 6 figures in PNG and SVG. The figures and all published values matched the baseline, with updated evidence paths in the station cleaning trace. The defense command checked the required columns and README counts and preserved Arabic text when redirected to a file on Windows. |
| Validation | 50 passing publication checks, zero failures and three source warnings. See the [validation report](../../validation_report.md) for every check and its status. |
| Automated tests | 138 passed. See the [recorded test run](test_execution.json). |

The reports use three-source benchmarks for OSM, GeoNames and Wikipedia before dated TfC routes are added. The [baseline inputs](../../history/README.md) and [before/after counts](../../history/before_after.csv) document those comparisons. Final published and excluded counts are in [source accounting](../../../data/final/source_record_accounting.csv).

The source warnings cover the old OSM 990 relation without stop members, 143 unresolved matches and unavailable current operating status. CTA 990's dated stop memberships are published from TfC trip records. Retrieval UTC for the original three snapshots remains unavailable. [Evaluation and fresh GeoNames check](../../source_evaluation.md)

Use `python -m src.defense --seed 5` to reproduce a three-station trace. See the [submission and defense guide](../../../docs/submission_checklist.md) and [pipeline log](../../../logs/pipeline.log).
