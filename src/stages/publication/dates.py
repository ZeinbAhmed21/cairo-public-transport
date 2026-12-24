"""Interpret opening calendar dates with explicit source precision."""
from calendar import month_abbr, month_name
from datetime import date, datetime
import re

import pandas as pd

from src.common.conventions import CONFIG

DATE_FIELDS = [
    "opening_date_raw", "opening_date", "opening_year", "opening_month", "opening_day",
    "date_precision", "date_parse_status", "date_source", "date_source_record_id",
]
PAIR = ["station_id", "line_id"]
SETTINGS = CONFIG["publication"]
MONTHS = {
    text.casefold(): number
    for names in (month_name, month_abbr)
    for number, text in enumerate(names)
    if number
}


def parse_opening_date(value):
    """Return (year, month, day), preserving unsupported components as None."""
    text = " ".join(str(value or "").split())
    if not text:
        return None, "missing"
    for fmt in SETTINGS["accepted_iso_date_formats"]:
        patterns = {"%Y": r"[0-9]{4}", "%Y-%m": r"[0-9]{4}-[0-9]{2}",
                    "%Y-%m-%d": r"[0-9]{4}-[0-9]{2}-[0-9]{2}"}
        if not re.fullmatch(patterns[fmt], text):
            continue
        try:
            d = datetime.strptime(text, fmt)
        except ValueError:
            return None, "invalid"
        return (d.year, d.month if "%m" in fmt else None, d.day if "%d" in fmt else None), "parsed"
    words = text.split()
    for fmt in SETTINGS["accepted_named_date_formats"]:
        with_day = fmt.startswith("%d")
        if len(words) != (3 if with_day else 2):
            continue
        month_word = words[-2].casefold()
        month = MONTHS.get(month_word)
        expected = month_name if "%B" in fmt else month_abbr
        if not month or month_word != expected[month].casefold() or not re.fullmatch(r"[0-9]{4}", words[-1]):
            continue
        if with_day and not re.fullmatch(r"[0-9]{1,2}", words[0]):
            continue
        day = int(words[0]) if with_day else None
        year = int(words[-1])
        try:
            date(year, month, day if day is not None else 1)
        except ValueError:
            return None, "invalid"
        return (year, month, day), "parsed"
    return None, "invalid"


def date_row(raw, source, record_id):
    parts, status = parse_opening_date(raw)
    precision = "unknown" if status == "missing" else "invalid"
    formatted = ""
    if parts:
        year, month, day = parts
        precision = "day" if day is not None else "month" if month is not None else "year"
        formatted = date(year, month or 1, day or 1).isoformat()
    else:
        year = month = day = None
    return dict(zip(DATE_FIELDS, (raw, formatted, year, month, day, precision, status,
                                 source if raw else "", record_id if raw else "")))


def station_openings(station_ids, line_dates):
    """Select the earliest supported station–line opening and retain its witness."""
    precision_rank = {"day": 0, "month": 1, "year": 2}
    priority = {source: index for index, source in enumerate(SETTINGS["source_priority"])}
    ordered = line_dates.assign(
        _precision=line_dates.date_precision.map(precision_rank),
        _priority=line_dates.date_source.map(priority),
        _status=line_dates.date_parse_status.map({"parsed": 0, "conflicting": 1, "invalid": 2, "missing": 3}),
    ).sort_values(["_status", "opening_date", "_precision", "_priority", "line_id", "date_source_record_id"])
    selected = ordered.drop_duplicates("station_id")[["station_id", "line_id", *DATE_FIELDS]]
    selected = selected.rename(columns={"line_id": "opening_date_line_id"})
    selected.loc[selected.date_parse_status.ne("parsed"), "opening_date_line_id"] = ""
    openings = station_ids.merge(selected, on="station_id", how="left", validate="one_to_one")
    defaults = {
        field: value for field, value in date_row("", "", "").items() if value is not None
    } | {"opening_date_line_id": ""}
    return openings.fillna(defaults)


def transform_dates(evidence):
    evidence = evidence.reset_index(drop=True)
    prior = [c for c in ("opening_date_raw", "opening_date", "opening_date_precision") if c in evidence]
    rows = [date_row(r.opening_date_raw, r.source, r.source_record_id) for r in evidence.itertuples(index=False)]
    evidence = pd.concat([evidence.drop(columns=prior), pd.DataFrame(rows, columns=DATE_FIELDS)], axis=1)
    for field in ("opening_year", "opening_month", "opening_day"):
        evidence[field] = evidence[field].astype("Int64")

    resolved, conflicts = [], []
    for station_line, group in evidence.groupby(PAIR, sort=True):
        valid = group.loc[group.date_parse_status.eq("parsed")]
        record = dict(zip(PAIR, station_line))
        if valid.empty:
            invalid = group.loc[group.date_parse_status.eq("invalid")].sort_values(["source", "source_record_id"])
            fields = invalid.iloc[0][DATE_FIELDS].to_dict() if not invalid.empty else date_row("", "", "")
        elif any(valid[field].dropna().nunique() > 1 for field in ("opening_year", "opening_month", "opening_day")):
            fields = date_row("", "", "")
            fields["date_parse_status"] = "conflicting"
            for row in valid.to_dict("records"):
                conflicts.append({key: row[key] for key in PAIR + DATE_FIELDS})
        else:
            valid = valid.assign(
                _precision=valid.date_precision.map({"year": 1, "month": 2, "day": 3}),
                _priority=valid.source.map(SETTINGS["source_priority"].index),
            ).sort_values(["_precision", "_priority", "source_record_id"], ascending=[False, True, True])
            fields = valid.iloc[0][DATE_FIELDS].to_dict()
        resolved.append({**record, **fields})
    dates = pd.DataFrame(resolved, columns=PAIR + DATE_FIELDS)
    for field in ("opening_year", "opening_month", "opening_day"):
        dates[field] = dates[field].astype("Int64")
    rejected = evidence.loc[evidence.date_parse_status.eq("invalid"), PAIR + DATE_FIELDS].assign(
        reject_reason="unsupported format or invalid calendar value")
    return evidence, dates, rejected, pd.DataFrame(conflicts, columns=PAIR + DATE_FIELDS)
