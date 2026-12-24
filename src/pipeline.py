"""Orchestrate the offline rebuild from source preparation through publication."""
import json
import logging
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

from src.common.conventions import CONFIG, PROJECT_ROOT
from src.sources.audit import run as audit_sources
from src.sources.prepare import verify
from src.sources.tfc_gtfs import verify_feed
from src.stages.cleaning.run import run as run_cleaning
from src.stages.integration.handover import run as export_handover
from src.stages.integration.preflight import run as verify_handover
from src.stages.publication.export import FINAL, FIGURE_DIR, run as publish

LOGGER = logging.getLogger(__name__)


def raw_fingerprints():
    digests = {source: verify(source)["sha256"] for source in ("geonames", "osm", "wikipedia")}
    digests["TfC GTFS"] = verify_feed()[1]["sha256"]
    return digests


def run_module(module):
    """Isolate source preparation and integration in the same Python runtime."""
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    subprocess.run([sys.executable, "-m", module], cwd=PROJECT_ROOT, check=True, env=environment)


def main():
    log = PROJECT_ROOT / CONFIG["publication"]["log_file"]
    log.parent.mkdir(parents=True, exist_ok=True)
    logging.Formatter.converter = time.gmtime
    logging.basicConfig(filename=log, encoding="utf-8", level=logging.INFO,
                        format="%(asctime)s UTC | %(levelname)s | %(message)s")
    start = time.perf_counter()
    LOGGER.info("Starting final offline publication pipeline")
    try:
        original_hashes = raw_fingerprints()

        def check_raw(stage):
            if raw_fingerprints() != original_hashes:
                raise ValueError(f"Raw SHA-256 verification failed around {stage}.")
            LOGGER.info("Raw SHA-256 verified: %s", stage)

        LOGGER.info("Starting source preparation")
        run_module("src.sources.prepare")
        check_raw("source preparation / before source audit")
        audit_sources()
        check_raw("source audit / before cleaning")
        LOGGER.info("Starting cleaning and matching")
        result = run_cleaning()
        checks = result["checks"]
        count = int(checks["passed"].sum())
        print(f"Cleaning checks passed: {count}/{len(checks)}")
        if count != len(checks):
            raise ValueError("Cleaning checks failed.")
        check_raw("cleaning / before integration")
        LOGGER.info("Starting integration")
        run_module("src.stages.integration.network")
        check_raw("integration / before handover")
        scope_exclusions = export_handover()
        verify_handover()
        check_raw("handover / before final publication")
        tables, validation = publish(scope_exclusions)
        check_raw("final publication")
        LOGGER.info("Input records by source: %s", result["mapping"].source.value_counts().to_dict())
        LOGGER.info("Match decisions: %s", result["review"].match_status.value_counts().to_dict())
        LOGGER.info("Rejected/grouped source ledger rows: %s", len(result["rejected"]))
        LOGGER.info("Published row counts: %s", {name: len(table) for name, table in tables.items()})
        LOGGER.info("Validation: %s. Outputs: %s and %s", validation,
                     FINAL.relative_to(PROJECT_ROOT),FIGURE_DIR.relative_to(PROJECT_ROOT))
        if validation["WARNING"]:
            LOGGER.warning("%d documented source coverage warnings; see reports/evidence/publication/validation_results.csv",
                           validation["WARNING"])
        (log.parent / "last_success_utc.json").write_text(json.dumps({
            "completed_at_utc": datetime.now(timezone.utc).isoformat()
        }) + "\n", encoding="utf-8")
        print(f"Published {len(tables['stations.csv'])} station entities, {len(tables['lines.csv'])} lines "
              f"and {len(tables['station_lines.csv'])} links; validation {validation}.")
    except Exception:
        LOGGER.exception("Current-stage pipeline failed")
        raise
    LOGGER.info("Final pipeline completed in %.2f seconds", time.perf_counter() - start)


if __name__ == "__main__":
    main()
