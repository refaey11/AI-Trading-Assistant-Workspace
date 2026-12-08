from __future__ import annotations

import ast

import hashlib
import json
from pathlib import Path

import pytest

from market_pipeline.development_source_manifest_gate_v1 import validate_development_window_source
from market_pipeline.h1_backtest_manifest_gate_v1 import validate_official_h1_source
from market_pipeline.knowledge_alignment_gate_v1 import derive_knowledge_alignment, trade_permission_gate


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


@pytest.mark.parametrize(
    ("murphy", "nison", "expected"),
    [
        ("BULLISH", "BULLISH", "ALIGNED"),
        ("BEARISH", "BEARISH", "ALIGNED"),
        ("BULLISH", "ABSENT", "NEEDS_REVIEW"),
        ("BULLISH", None, "NEEDS_REVIEW"),
        ("BULLISH", "BEARISH", "NISON_CONTRADICTION"),
        ("BEARISH", "BULLISH", "NISON_CONTRADICTION"),
        ("BULLISH", "CONFLICTED", "NISON_CONTRADICTION"),
        ("ABSENT", "BULLISH", "NEEDS_REVIEW"),
    ],
)
def test_murphy_nison_alignment_fails_closed(murphy, nison, expected):
    assert derive_knowledge_alignment(murphy, nison) == expected


def test_trade_permission_requires_every_gate():
    assert trade_permission_gate(
        risk_pass=True, handoff_abstain=False, alignment_state="ALIGNED",
        no_trade_reasons=[],
    )
    assert not trade_permission_gate(
        risk_pass=True, handoff_abstain=False, alignment_state="NEEDS_REVIEW",
        no_trade_reasons=[],
    )
    assert not trade_permission_gate(
        risk_pass=True, handoff_abstain=False, alignment_state="NISON_CONTRADICTION",
        no_trade_reasons=[],
    )
    assert not trade_permission_gate(
        risk_pass=True, handoff_abstain=False, alignment_state="ALIGNED",
        no_trade_reasons=["Volume confirmation is unavailable."],
    )
    assert not trade_permission_gate(
        risk_pass=False, handoff_abstain=False, alignment_state="ALIGNED",
        no_trade_reasons=[],
    )
    assert not trade_permission_gate(
        risk_pass=True, handoff_abstain=True, alignment_state="ALIGNED",
        no_trade_reasons=[],
    )


from market_pipeline.knowledge_alignment_gate_v1 import (
    derive_knowledge_alignment_from_nison_evidence,
    summarize_nison_evidence,
)


def test_nison_summary_preserves_pass_fail_and_not_evaluable():
    summary = summarize_nison_evidence([
        {"status": "PASS", "rule_id": "NISON_0038", "direction": "BUY_CANDIDATE"},
        {"status": "FAIL", "rule_id": "NISON_0035", "direction": "SELL_CANDIDATE"},
        {"status": "NOT_EVALUABLE", "rule_id": "NISON_0037", "direction": "UNKNOWN"},
    ])
    assert summary["pass_directions"] == ["BULLISH"]
    assert summary["fail_directions"] == ["BEARISH"]
    assert summary["not_evaluable_count"] == 1
    assert summary["rule_count"] == 3
    assert summary["record_count"] == 3


def test_nison_fail_is_not_relabelled_as_opposite_confirmation():
    summary = summarize_nison_evidence([
        {"status": "FAIL", "rule_id": "NISON_0035", "direction": "BEARISH"},
    ])
    assert summary["pass_directions"] == []
    assert summary["fail_directions"] == ["BEARISH"]
    assert derive_knowledge_alignment_from_nison_evidence(
        "BULLISH", summary["pass_directions"], summary["fail_directions"]
    ) == "NEEDS_REVIEW"


def test_nison_pass_same_direction_aligns_murphy():
    assert derive_knowledge_alignment_from_nison_evidence("BULLISH", ["BULLISH"], []) == "ALIGNED"


def test_nison_fail_against_murphy_is_contradiction():
    assert derive_knowledge_alignment_from_nison_evidence("BEARISH", [], ["BEARISH"]) == "NISON_CONTRADICTION"


def test_nison_pass_opposite_murphy_is_contradiction():
    assert derive_knowledge_alignment_from_nison_evidence("BULLISH", ["BEARISH"], []) == "NISON_CONTRADICTION"


def test_nison_conflicting_pass_directions_fail_closed():
    assert derive_knowledge_alignment_from_nison_evidence("BULLISH", ["BULLISH", "BEARISH"], []) == "NISON_CONTRADICTION"


def test_nison_unknown_status_is_rejected():
    with pytest.raises(ValueError, match="Unsupported Nison evaluator status"):
        summarize_nison_evidence([{"status": "PASS_CANDIDATE", "rule_id": "NISON_0038"}])


def test_runner_preserves_multiple_rule_rows_per_timestamp():
    runner = Path(__file__).resolve().parents[2] / "BACKTEST" / "GOVERNED_CANONICAL_RUNNER_V3.py"
    source = runner.read_text(encoding="utf-8")
    assert "deduplicate_timestamp: bool = True" in source
    assert 'read_csv(args.murphy, {"timestamp", "status", "direction", "source_rule_id"}, deduplicate_timestamp=False)' in source
    assert 'read_csv(args.nison, {"timestamp", "status", "direction", "rule_id"}, chunksize=400000, deduplicate_timestamp=False)' in source


def test_canonical_runner_is_valid_python_and_keeps_legacy_nison_output_alias():
    runner = Path(__file__).resolve().parents[2] / "BACKTEST" / "GOVERNED_CANONICAL_RUNNER_V3.py"
    source = runner.read_text(encoding="utf-8")
    ast.parse(source)
    assert '"nison_confirmation": nison_pass_directions' in source


def test_canonical_runner_requires_source_backed_numeric_mtf_contract():
    runner = Path(__file__).resolve().parents[2] / "BACKTEST" / "GOVERNED_CANONICAL_RUNNER_V3.py"
    source = runner.read_text(encoding="utf-8")
    for field in (
        "mtf_trend_score", "M5_trend_regime", "M15_trend_regime",
        "M30_trend_regime", "H1_trend_regime", "H4_trend_regime",
        "D1_trend_regime",
    ):
        assert field in source
    assert "MTF_SOURCE_NOT_CANONICAL_NUMERIC" in source
    assert "trend_map" not in source
    assert "resolve_mtf_event(" in source
    assert "normalize_dynamic_mtf_records(" in source
    assert "evidence_for_event(dynamic_mtf_index, ts)" in source
    assert 'permission_reasons.append("Dynamic MTF event-level evidence is not evaluable.")' in source
    assert 'permission_reasons.append("Dynamic MTF alignment is not explicitly ALIGNED.")' in source
    assert 'p.add_argument("--dynamic-mtf", required=False, type=Path)' in source


def test_canonical_runner_validates_market_state_contract_before_marking_connected():
    runner = Path(__file__).resolve().parents[2] / "BACKTEST" / "GOVERNED_CANONICAL_RUNNER_V3.py"
    source = runner.read_text(encoding="utf-8")
    assert "MARKET_STATE_REQUIRED_FIELDS" in source
    assert "normalize_market_state(record)" in source
    assert '"status": "CONNECTED" if row.get("market_state_status") == "PASS" else "NOT_EVALUABLE"' in source


def test_mtf_missing_asof_rows_remain_not_evaluable_and_block_permission():
    runner = Path(__file__).resolve().parents[2] / "BACKTEST" / "GOVERNED_CANONICAL_RUNNER_V3.py"
    source = runner.read_text(encoding="utf-8")
    assert 'joined["mtf_input_status"]' in source
    assert '{True: "PASS", False: "NOT_EVALUABLE"}' in source
    assert 'permission_reasons.append("Source-backed MTF features are unavailable for this event.")' in source
    assert 'out = {"volume_available": False}' in source
    assert "out[field] = float(value)" in source


def make_development_source(tmp_path: Path, **overrides):
    source = tmp_path / "market.csv"
    source.write_text("timestamp,value\\n2020-01-01T00:00:00Z,1\\n", encoding="utf-8")
    manifest = {
        "window": "2016-2024",
        "oos_2025_excluded": True,
        "timestamp_window_verified": True,
        "years_present": [2020],
        "source_lineage": "source-reviewed-development-export",
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
    }
    manifest.update(overrides)
    source.with_suffix(source.suffix + ".manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return source


def test_development_source_manifest_accepts_verified_2020_2024_subset(tmp_path: Path):
    source = make_development_source(tmp_path)
    result = validate_development_window_source(source, "market")
    assert result["years_present"] == [2020]


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"oos_2025_excluded": False}, "DEVELOPMENT_SOURCE_OOS_EXCLUSION_NOT_VERIFIED"),
        ({"timestamp_window_verified": False}, "DEVELOPMENT_SOURCE_TIMESTAMP_WINDOW_NOT_VERIFIED"),
        ({"years_present": [2020, 2025]}, "DEVELOPMENT_SOURCE_YEAR_DECLARATION_INVALID"),
        ({"years_present": [2021, 2020]}, "DEVELOPMENT_SOURCE_YEAR_DECLARATION_INVALID"),
        ({"source_lineage": ""}, "DEVELOPMENT_SOURCE_LINEAGE_MISSING"),
        ({"source_sha256": "0" * 64}, "DEVELOPMENT_SOURCE_HASH_MISMATCH"),
    ],
)
def test_development_source_manifest_rejects_unverified_or_oos_inputs(tmp_path: Path, overrides, message):
    source = make_development_source(tmp_path, **overrides)
    with pytest.raises(ValueError, match=message):
        validate_development_window_source(source, "market")


def test_canonical_runner_validates_all_development_manifests_before_any_csv_read():
    runner = Path(__file__).resolve().parents[2] / "BACKTEST" / "GOVERNED_CANONICAL_RUNNER_V3.py"
    source = runner.read_text(encoding="utf-8")
    run_body = source.split("def run(args)", 1)[1]
    assert run_body.index("validate_official_h1_source(args.h1)") < run_body.index("validate_development_window_source")
    assert run_body.index("validate_development_window_source") < run_body.index('read_csv(args.h1')



def test_dynamic_mtf_resolver_is_wired_but_optional_source_fails_closed():
    runner = Path(__file__).resolve().parents[2] / "BACKTEST" / "GOVERNED_CANONICAL_RUNNER_V3.py"
    source = runner.read_text(encoding="utf-8")
    assert "dynamic_mtf_path = getattr(args, \"dynamic_mtf\", None)" in source
    assert '"status": "CONNECTED" if dynamic_mtf_path is not None else "NOT_SUPPLIED"' in source
    assert 'if dynamic_mtf_result.status != "PASS":' in source
    assert 'if dynamic_mtf_result.alignment_state != "ALIGNED":' in source


def test_dynamic_mtf_source_manifest_is_checked_before_h1_rows_are_read():
    runner = Path(__file__).resolve().parents[2] / "BACKTEST" / "GOVERNED_CANONICAL_RUNNER_V3.py"
    source = runner.read_text(encoding="utf-8")
    run_body = source.split("def run(args)", 1)[1]
    assert run_body.index('validate_development_window_source(dynamic_mtf_path, "dynamic_mtf")') < run_body.index('read_csv(args.h1')



def test_dynamic_mtf_resolution_is_observation_only_until_contract_review():
    runner = Path(__file__).resolve().parents[2] / "BACKTEST" / "GOVERNED_CANONICAL_RUNNER_V3.py"
    source = runner.read_text(encoding="utf-8")
    assert "DYNAMIC_MTF_RUNTIME_AUTHORIZED = False" in source
    assert "RESOLVED_NOT_AUTHORIZED" in source
    assert "BLOCKED_CONTRACT_REVIEW" in source
    assert "Dynamic MTF runtime is blocked pending authoritative binding-contract recovery and compatibility approval." in source
