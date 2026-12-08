from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from market_pipeline.h1_backtest_manifest_gate_v1 import validate_official_h1_source


def make_source(tmp_path: Path, **overrides):
    source = tmp_path / "GBPUSD_H1.csv"
    source.write_text("timestamp,open,high,low,close\\n", encoding="utf-8")
    manifest = {
        "official_backtest_eligible": True,
        "window": "2016-2024",
        "years_present": list(range(2016, 2025)),
        "missing_years": [],
        "normalized_output_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
    }
    manifest.update(overrides)
    source.with_suffix(source.suffix + ".manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return source


def test_accepts_complete_verified_manifest_and_matching_hash(tmp_path: Path):
    source = make_source(tmp_path)
    result = validate_official_h1_source(source)
    assert result["official_backtest_eligible"] is True


def test_rejects_adapter_source_qa_only(tmp_path: Path):
    source = make_source(tmp_path, official_backtest_eligible=False)
    with pytest.raises(ValueError, match="H1_SOURCE_NOT_OFFICIALLY_ELIGIBLE"):
        validate_official_h1_source(source)


def test_rejects_missing_manifest(tmp_path: Path):
    source = tmp_path / "GBPUSD_H1.csv"
    source.write_text("timestamp,open,high,low,close\\n", encoding="utf-8")
    with pytest.raises(ValueError, match="H1_SOURCE_MANIFEST_MISSING"):
        validate_official_h1_source(source)


def test_rejects_incomplete_year_coverage(tmp_path: Path):
    source = make_source(tmp_path, years_present=list(range(2017, 2025)), missing_years=[2016])
    with pytest.raises(ValueError, match="H1_SOURCE_YEAR_COVERAGE_INCOMPLETE"):
        validate_official_h1_source(source)


def test_rejects_output_hash_mismatch(tmp_path: Path):
    source = make_source(tmp_path)
    source.write_text(source.read_text(encoding="utf-8") + "tampered", encoding="utf-8")
    with pytest.raises(ValueError, match="H1_SOURCE_OUTPUT_HASH_MISMATCH"):
        validate_official_h1_source(source)


def test_canonical_runner_checks_manifest_before_reading_h1():
    runner = Path(__file__).resolve().parents[2] / "BACKTEST" / "GOVERNED_CANONICAL_RUNNER_V3.py"
    source = runner.read_text(encoding="utf-8")
    run_body = source.split("def run(args)", 1)[1]
    assert run_body.index("validate_official_h1_source(args.h1)") < run_body.index('read_csv(args.h1')
