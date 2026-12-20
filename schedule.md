# Schedule and operating plan

**Final pipeline and scheduling plan:** Zeinab.

The proposed cadence is weekly at 04:00 Cairo time on Monday. The job verifies and rebuilds frozen snapshots and refreshes analytical reports after reviewed changes. A new source acquisition is a separately reviewed update.

## Windows Task Scheduler

Use a weekly trigger at the proposed local time. Set **Program/script** to the project environment's python.exe, **Add arguments** to -m src.pipeline, and **Start in** to the extracted project root. Enable execution after missed starts, a 30-minute time limit and the no-overlap setting.

## Linux cron

Use a scheduler configured for Cairo time or a cron implementation that supports CRON_TZ. Replace both absolute paths.

    CRON_TZ=Africa/Cairo
    0 4 * * 1 cd /absolute/path/to/project && /absolute/path/to/.venv/bin/python -m src.pipeline

Keep one run active at a time through scheduler settings or a lock. The dashboard reads the current published CSVs on reload.

## Failure handling

The processing log is logs/pipeline.log, with UTC stage times and exceptions. The latest successful timestamp is logs/last_success_utc.json. Set scheduler log rotation to 30 days or 10 MB. Retry temporary environment failures once after 15 minutes. For hash mismatches or validation failures, inspect the manifest or check evidence before retrying. For an approved data refresh, respect each provider's retry and timeout limits, save dated snapshots and verify new hashes before publication.

This plan accompanies the local release. No recurring job has been activated.
