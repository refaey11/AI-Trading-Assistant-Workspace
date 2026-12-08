from __future__ import annotations

"""Fail-closed authorization gate for canonical 2016-2024 H1 backtests."""

import hashlib
import json
from pathlib import Path

REQUIRED_YEARS = list(range(2016, 2025))


def validate_official_h1_source(path: Path) -> dict:
    """Validate an adjacent manifest before the runner reads any H1 rows."""
    source = Path(path)
    manifest_path = source.with_suffix(source.suffix + ".manifest.json")
    if not source.is_file():
        raise ValueError("H1_SOURCE_FILE_MISSING")
    if not manifest_path.is_file():
        raise ValueError("H1_SOURCE_MANIFEST_MISSING")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("H1_SOURCE_MANIFEST_INVALID") from exc

    if manifest.get("official_backtest_eligible") is not True:
        raise ValueError("H1_SOURCE_NOT_OFFICIALLY_ELIGIBLE")
    if manifest.get("window") != "2016-2024":
        raise ValueError("H1_SOURCE_WINDOW_NOT_VERIFIED")
    if manifest.get("years_present") != REQUIRED_YEARS:
        raise ValueError("H1_SOURCE_YEAR_COVERAGE_INCOMPLETE")
    if manifest.get("missing_years") != []:
        raise ValueError("H1_SOURCE_MISSING_YEARS")
    expected = manifest.get("normalized_output_sha256")
    if not isinstance(expected, str) or len(expected) != 64:
        raise ValueError("H1_SOURCE_OUTPUT_HASH_MISSING")
    actual = hashlib.sha256(source.read_bytes()).hexdigest()
    if actual != expected.lower():
        raise ValueError("H1_SOURCE_OUTPUT_HASH_MISMATCH")
    return manifest
