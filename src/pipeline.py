"""Rebuild the available project stages from the saved raw snapshots."""
import logging
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
import json

from .cairo_conventions import CONFIG, PROJECT_ROOT
from .bus_gtfs import verify_feed
from .cleaning_pipeline import run as run_cleaning
from .phase1 import verify
from .pre_transformation import run as export_handover
from .source_audit import run as audit_sources
from .handover_preflight import run as verify_handover
from .publishing import run as publish, FINAL, FIGURE_DIR

REPORTS = PROJECT_ROOT / "reports"


def main():
    log = PROJECT_ROOT / CONFIG["publication"]["log_file"]
    log.parent.mkdir(parents=True, exist_ok=True)
    logging.Formatter.converter = time.gmtime
    logging.basicConfig(filename=log, encoding="utf-8", level=logging.INFO,
                        format="%(asctime)s UTC | %(levelname)s | %(message)s")
    def hashes():
        source_hashes = {source: verify(source)["sha256"] for source in ("geonames", "osm", "wikipedia")}
        source_hashes["TfC GTFS"] = verify_feed()[1]["sha256"]
        return source_hashes

    start = time.perf_counter()
    logging.info("Starting final offline publication pipeline")
    try:
        original_hashes = hashes()

        def check_raw(stage):
            if hashes() != original_hashes:
                raise ValueError(f"Raw SHA-256 verification failed around {stage}.")
            logging.info("Raw SHA-256 verified: %s", stage)

        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        logging.info("Starting src.phase1")
        subprocess.run([sys.executable, "-m", "src.phase1"], cwd=PROJECT_ROOT, check=True, env=env)
        check_raw("source preparation / before source audit")
        audit_sources()
        check_raw("source audit / before cleaning")
        logging.info("Completed src.phase1")
        logging.info("Starting src.cleaning_pipeline")
        result = run_cleaning()
        checks = result["checks"]
        count = int(checks["passed"].sum())
        print(f"Cleaning checks passed: {count}/{len(checks)}")
        if count != len(checks):
            raise ValueError("Cleaning checks failed.")
        check_raw("cleaning / before integration")
        logging.info("Starting src.integration")
        subprocess.run([sys.executable, "-m", "src.integration"], cwd=PROJECT_ROOT, check=True, env=env)
        check_raw("integration / before handover")
        export_handover()
        verify_handover()
        check_raw("handover / before final publication")
        tables, validation = publish()
        check_raw("final publication")
        logging.info("Root input record counts and match decisions: %s",
                     result["mapping"].source.value_counts().to_dict())
        logging.info("Match decisions: %s",result["review"].match_status.value_counts().to_dict())
        logging.info("Rejected/grouped source ledger rows: %s",len(result["rejected"]))
        logging.info("Published row counts: %s",{name:len(table) for name,table in tables.items()})
        logging.info("Validation: %s. Outputs: %s and %s",validation,
                     FINAL.relative_to(PROJECT_ROOT),FIGURE_DIR.relative_to(PROJECT_ROOT))
        if validation["WARNING"]:
            logging.warning("%d documented source coverage warnings; see validation_results.csv",validation["WARNING"])
        (log.parent / "last_success_utc.json").write_text(json.dumps({
            "completed_at_utc":datetime.now(timezone.utc).isoformat()
        })+"\n",encoding="utf-8")
        print(f"Published {len(tables['stations.csv'])} station entities, {len(tables['lines.csv'])} lines "
              f"and {len(tables['station_lines.csv'])} links; validation {validation}.")
    except Exception:
        logging.exception("Current-stage pipeline failed")
        raise
    logging.info("Final pipeline completed in %.2f seconds",time.perf_counter()-start)


if __name__ == "__main__":
    main()
