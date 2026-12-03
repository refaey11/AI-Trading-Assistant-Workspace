#!/usr/bin/env python3
"""Fail-closed structural intake audit for isolated GBPUSD M1 annual ZIPs.

This tool does NOT authenticate provider identity, timezone/UTC, availability,
native bar IDs, or the lineage of any previously built master archive.
It never accepts a mixed-year master and never converts timestamps to UTC.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path, PurePosixPath

YEARS = tuple(range(2016, 2025))
ARCHIVE_RE = re.compile(r"^HISTDATA_COM_MT_GBPUSD_M1(20(?:1[6-9]|2[0-4]))\.zip$")
DATE_FORMATS = ("%Y%m%d", "%Y-%m-%d")
TIME_FORMATS = ("%H%M%S", "%H:%M:%S")
EXPECTED_CSV_RE = re.compile(r"^DAT_MT_GBPUSD_M1_(20(?:1[6-9]|2[0-4]))\.csv$")


class IntakeError(ValueError):
    pass


def _parse_datetime(date_text: str, time_text: str, year: int) -> datetime:
    parsed = None
    for date_fmt in DATE_FORMATS:
        for time_fmt in TIME_FORMATS:
            try:
                parsed = datetime.strptime(date_text.strip() + " " + time_text.strip(),
                                           date_fmt + " " + time_fmt)
                break
            except ValueError:
                continue
        if parsed is not None:
            break
    if parsed is None:
        raise IntakeError("UNPARSEABLE_DATE_TIME")
    if parsed.year != year:
        raise IntakeError("ROW_YEAR_DOES_NOT_MATCH_ARCHIVE_YEAR")
    return parsed


def audit_archive(path: str | Path) -> dict:
    archive = Path(path)
    match = ARCHIVE_RE.fullmatch(archive.name)
    if not match:
        raise IntakeError("ARCHIVE_NAME_NOT_AN_ALLOWED_ISOLATED_DEVELOPMENT_YEAR")
    year = int(match.group(1))
    if year not in YEARS:
        raise IntakeError("YEAR_OUTSIDE_DEVELOPMENT_ALLOWLIST")
    if not archive.is_file():
        raise IntakeError("ARCHIVE_FILE_NOT_FOUND")

    digest = hashlib.sha256()
    with archive.open("rb") as raw:
        for chunk in iter(lambda: raw.read(1024 * 1024), b""):
            digest.update(chunk)

    with zipfile.ZipFile(archive) as zf:
        members = [i for i in zf.infolist() if not i.is_dir()]
        csv_members = []
        metadata_members = []
        for info in members:
            name = PurePosixPath(info.filename).name
            if ".." in PurePosixPath(info.filename).parts or PurePosixPath(info.filename).is_absolute():
                raise IntakeError("UNSAFE_ARCHIVE_MEMBER_PATH")
            if EXPECTED_CSV_RE.fullmatch(name):
                csv_members.append(info)
            elif name.lower().endswith(".txt"):
                metadata_members.append(info)
            else:
                raise IntakeError("UNEXPECTED_ARCHIVE_MEMBER")
        if len(csv_members) != 1:
            raise IntakeError("EXPECTED_EXACTLY_ONE_ANNUAL_CSV_MEMBER")
        if len(metadata_members) > 1:
            raise IntakeError("AMBIGUOUS_METADATA_MEMBERS")
        csv_name = PurePosixPath(csv_members[0].filename).name
        csv_year = int(EXPECTED_CSV_RE.fullmatch(csv_name).group(1))
        if csv_year != year:
            raise IntakeError("CSV_MEMBER_YEAR_MISMATCH")

        rows = 0
        duplicates = 0
        non_monotonic = 0
        invalid_ohlc = 0
        invalid_numeric = 0
        previous = None
        seen = set()
        first = last = None
        with zf.open(csv_members[0], "r") as binary:
            text_stream = io.TextIOWrapper(binary, encoding="utf-8-sig", newline="")
            reader = csv.reader(text_stream)
            for record in reader:
                if not record or all(not field.strip() for field in record):
                    continue
                if len(record) != 7:
                    raise IntakeError("CSV_ROW_MUST_HAVE_SEVEN_FIELDS")
                # HistData observed layout: date,time,open,high,low,close,volume.
                if rows == 0 and record[0].strip().lower() == "date":
                    continue
                stamp = _parse_datetime(record[0], record[1], year)
                try:
                    o, h, low, c, volume = (Decimal(v.strip()) for v in record[2:7])
                except (InvalidOperation, ValueError):
                    # A single conventional header is tolerated, but only first row.
                    if rows == 0 and record[0].strip().lower() in {"date", "datetime"}:
                        continue
                    invalid_numeric += 1
                    continue
                if not all(v.is_finite() for v in (o, h, low, c, volume)):
                    invalid_numeric += 1
                    continue
                rows += 1
                if h < max(o, c, low) or low > min(o, c, h):
                    invalid_ohlc += 1
                if volume < 0:
                    invalid_numeric += 1
                if stamp in seen:
                    duplicates += 1
                seen.add(stamp)
                if previous is not None and stamp <= previous:
                    non_monotonic += 1
                previous = stamp
                first = first or stamp.isoformat()
                last = stamp.isoformat()

    if rows == 0:
        raise IntakeError("NO_VALID_DATA_ROWS")
    structural_pass = not (duplicates or non_monotonic or invalid_ohlc or invalid_numeric)
    return {
        "archive": archive.name,
        "archive_sha256": digest.hexdigest(),
        "archive_year": year,
        "csv_member": csv_name,
        "rows": rows,
        "first_timestamp_as_written": first,
        "last_timestamp_as_written": last,
        "duplicate_timestamps": duplicates,
        "non_monotonic_rows": non_monotonic,
        "invalid_ohlc_rows": invalid_ohlc,
        "invalid_numeric_or_volume_rows": invalid_numeric,
        "structural_status": "STRUCTURAL_PASS" if structural_pass else "STRUCTURAL_FAIL",
        "provider_provenance": "ARCHIVE_LABEL_ONLY_NOT_AUTHENTICATED",
        "clock_status": "UNVERIFIED_NO_UTC_CONVERSION",
        "availability_semantics": "NOT_ESTABLISHED",
        "native_bar_id_status": "NOT_PRESENT_IN_OBSERVED_SEVEN_FIELD_SCHEMA",
        "gap_status": "NOT_CALCULATED_SESSION_CALENDAR_REQUIRED",
        "production_pivot_eligibility": "BLOCKED",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", help="isolated annual GBPUSD M1 ZIPs, 2016-2024 only")
    parser.add_argument("--output", help="optional JSON report path")
    args = parser.parse_args()
    results = []
    failed = False
    for item in args.archives:
        try:
            result = audit_archive(item)
        except (IntakeError, OSError, zipfile.BadZipFile) as exc:
            result = {"archive": Path(item).name, "structural_status": "REJECTED", "reason": str(exc)}
        failed |= result["structural_status"] != "STRUCTURAL_PASS"
        results.append(result)
    years = [r.get("archive_year") for r in results if r.get("archive_year")]
    missing_years = sorted(set(YEARS) - set(years))
    duplicate_years = sorted({year for year in years if years.count(year) > 1})
    report = {
        "contract": "MTF_M1_SOURCE_INTAKE_GATE_V1",
        "scope": "2016-2024_ONLY",
        "results": results,
        "missing_years": missing_years,
        "duplicate_years": duplicate_years,
        "overall_status": "STRUCTURAL_PASS_SOURCE_AUTHENTICATION_STILL_REQUIRED"
            if not failed and not missing_years and not duplicate_years else "INCOMPLETE_OR_REJECTED",
        "prohibited_claims": [
            "Do not claim UTC, broker timezone, provider identity, or availability semantics from this report.",
            "Do not generate source_bar_id, pivot_id, MTF features, or Decision Brain inputs from this report.",
            "Do not use mixed-year master archives or inspect 2025 data."
        ],
    }
    rendered = json.dumps(report, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report["overall_status"] == "STRUCTURAL_PASS_SOURCE_AUTHENTICATION_STILL_REQUIRED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
