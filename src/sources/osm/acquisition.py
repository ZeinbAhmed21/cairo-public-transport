"""Online Overpass acquisition and request logging for optional fresh snapshots."""
import hashlib
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from src.common.conventions import CONFIG, PROJECT_ROOT

SOURCE = CONFIG["osm"]
API_URL = SOURCE["endpoint"]
QUERY_FILE = Path(__file__).with_name("overpass_query.txt")
RAW_FILE = PROJECT_ROOT / SOURCE["raw_file"]
LOG_FILE = PROJECT_ROOT / "logs/osm_api_log.txt"


def log_event(message):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(f"{datetime.now(timezone.utc).isoformat()} | {message}\n")


def fetch_new_snapshot(email, sample=False):
    """Optional separate collection; never replaces the reviewed snapshot."""
    if not email or "@" not in email or "\n" in email or "\r" in email:
        raise ValueError("Provide an authorized project contact email.")
    bounds = SOURCE["future_collection_bbox"]
    bbox = ",".join(str(bounds[k]) for k in ("lat_min", "lon_min", "lat_max", "lon_max"))
    query = (f'[out:json][timeout:30];node["highway"="bus_stop"]({bbox});out body 10;'
             if sample else re.sub(r"\[bbox:[^\]]+\]", f"[bbox:{bbox}]",
                                  QUERY_FILE.read_text(encoding="utf-8"), count=1))
    headers = {"User-Agent": f"CairoPublicTransportDataWrangling/1.0 (Academic Project; contact: {email})", "Accept": "application/json"}
    for attempt in range(1, SOURCE["max_attempts"] + 1):
        start = time.perf_counter()
        try:
            response = requests.post(API_URL, data={"data": query}, headers=headers, timeout=SOURCE["sample_timeout_seconds" if sample else "full_timeout_seconds"])
            response.raise_for_status()
            payload = response.json()
            if payload.get("remark") or not payload.get("elements"):
                raise ValueError("Incomplete or empty Overpass response")
            count = len(payload["elements"])
            if sample and count != 10:
                raise ValueError(f"Expected 10 elements; got {count}")
            now = datetime.now(timezone.utc)
            elapsed = time.perf_counter() - start
            if not sample:
                filename = RAW_FILE.parent / f"osm_raw_{now:%Y%m%dT%H%M%SZ}.json"
                with filename.open("xb") as file:
                    file.write(response.content)
                pd.DataFrame([{"file": filename.name, "source_url": API_URL,
                    "retrieved_at_utc": now.isoformat(), "sha256": hashlib.sha256(response.content).hexdigest(),
                    "rows": count, "notes": "Separate new extraction; not the reviewed snapshot."}]).to_csv(
                    filename.with_suffix(".manifest.csv"), index=False, encoding="utf-8-sig")
            log_event(f"{'SAMPLE TEST' if sample else 'NEW SNAPSHOT'} SUCCESS | HTTP {response.status_code} | Records: {count} | Duration: {elapsed:.2f}s | OSM timestamp: {payload.get('osm3s', {}).get('timestamp_osm_base')} | Original raw file untouched")
            print(f"Success: HTTP {response.status_code}, {count} records, {elapsed:.2f}s")
            return
        except (requests.RequestException, ValueError) as exc:
            log_event(f"API attempt {attempt} FAILED | {type(exc).__name__}: {exc}")
            status = exc.response.status_code if isinstance(exc, requests.HTTPError) and exc.response is not None else None
            permanent_client_error = status is not None and 400 <= status < 500 and status not in (408, 429)
            if attempt == SOURCE["max_attempts"] or permanent_client_error:
                raise
            delay = SOURCE["retry_delay_seconds"] * attempt
            if status == 429:
                retry_after = exc.response.headers.get("Retry-After", "")
                if retry_after.isdigit():
                    delay = max(delay, int(retry_after))
            time.sleep(delay)
