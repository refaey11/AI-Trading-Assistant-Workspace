from __future__ import annotations

"""Fail-closed window/integrity gate for non-H1 development evidence inputs."""

import hashlib
import json
from pathlib import Path

ALLOWED_YEARS = set(range(2016, 2025))


def validate_development_window_source(path: Path, source_label: str) -> dict:
    """Validate a sidecar before any source rows are loaded by the canonical runner.

    The manifest is an authorization/integrity assertion, not independent proof
    of source provenance. Human/source review is still required.
    """
    source = Path(path)
    if not source_label or not str(source_label).strip():
        raise ValueError("DEVELOPMENT_SOURCE_LABEL_MISSING")
    if not source.is_file():
        raise ValueError(f"DEVELOPMENT_SOURCE_FILE_MISSING:{source_label}")
    manifest_path = source.with_suffix(source.suffix + ".manifest.json")
    if not manifest_path.is_file():
        raise ValueError(f"DEVELOPMENT_SOURCE_MANIFEST_MISSING:{source_label}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"DEVELOPMENT_SOURCE_MANIFEST_INVALID:{source_label}") from exc

    if manifest.get("window") != "2016-2024":
        raise ValueError(f"DEVELOPMENT_SOURCE_WINDOW_NOT_VERIFIED:{source_label}")
    if manifest.get("oos_2025_excluded") is not True:
        raise ValueError(f"DEVELOPMENT_SOURCE_OOS_EXCLUSION_NOT_VERIFIED:{source_label}")
    if manifest.get("timestamp_window_verified") is not True:
        raise ValueError(f"DEVELOPMENT_SOURCE_TIMESTAMP_WINDOW_NOT_VERIFIED:{source_label}")

    years = manifest.get("years_present")
    if (
        not isinstance(years, list)
        or not years
        or any(type(year) is not int or year not in ALLOWED_YEARS for year in years)
        or years != sorted(set(years))
    ):
        raise ValueError(f"DEVELOPMENT_SOURCE_YEAR_DECLARATION_INVALID:{source_label}")

    lineage = manifest.get("source_lineage")
    if not isinstance(lineage, str) or not lineage.strip():
        raise ValueError(f"DEVELOPMENT_SOURCE_LINEAGE_MISSING:{source_label}")
    expected = manifest.get("source_sha256")
    if not isinstance(expected, str) or len(expected) != 64:
        raise ValueError(f"DEVELOPMENT_SOURCE_HASH_MISSING:{source_label}")
    actual = hashlib.sha256(source.read_bytes()).hexdigest()
    if actual != expected.lower():
        raise ValueError(f"DEVELOPMENT_SOURCE_HASH_MISMATCH:{source_label}")
    return manifest
