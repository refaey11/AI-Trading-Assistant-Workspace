from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

MODULE_PATH = Path(__file__).resolve().parents[2] / "RUNTIME" / "DECISION_RUNTIME_V1" / "offline_event_runner_v1.py"
spec = importlib.util.spec_from_file_location("offline_event_runner_v1", MODULE_PATH)
runner = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(runner)


def test_2025_is_rejected_before_gate_invocation():
    called = []
    result = runner.run_events(
        [{"symbol": "GBPUSD", "query_as_of": "2025-01-02T10:00:00Z"}],
        gate_runner=lambda event: called.append(event) or {"gate3c": "PASS"},
    )
    assert called == []
    assert result["counts"]["BLOCKED"] == 1
    assert "2025_LOCKED_OOS" in result["results"][0]["error"]


def test_timezone_is_required():
    with pytest.raises(ValueError, match="TIMEZONE"):
        runner.validate_event({"symbol": "GBPUSD", "query_as_of": "2024-06-01 10:00:00"})


def test_original_event_is_passed_without_mutation():
    event = {"symbol": "GBPUSD", "query_as_of": "2024-06-01T10:00:00Z", "evidence": {"x": 1}}
    seen = []
    result = runner.run_events([event], gate_runner=lambda value: seen.append(value) or {"gate3c": "NO_TRADE"})
    assert seen[0] is event
    assert event["evidence"] == {"x": 1}
    assert result["counts"]["NO_TRADE"] == 1


def test_duplicate_event_is_blocked():
    event = {"symbol": "GBPUSD", "query_as_of": "2024-06-01T10:00:00Z"}
    result = runner.run_events([event, event], gate_runner=lambda _: {"gate3c": "NO_TRADE"})
    assert result["counts"]["NO_TRADE"] == 1
    assert result["counts"]["BLOCKED"] == 1
    assert "DUPLICATE_SYMBOL_AND_AS_OF_EVENT" in result["results"][1]["error"]


def test_missing_source_evidence_stays_blocked_by_existing_gate():
    result = runner.run_events([{
        "symbol": "GBPUSD",
        "query_as_of": "2024-06-01T10:00:00Z",
        "mtf": {},
        "brain_row": {},
    }])
    assert result["counts"]["BLOCKED"] == 1
    assert result["results"][0]["result"]["stage"] == "MTF"


def complete_diagnostic_event():
    fields = {
        "mtf_trend_score": 0.4,
        "M5_trend_regime": 0.3,
        "M15_trend_regime": 0.3,
        "M30_trend_regime": 0.2,
        "H1_trend_regime": 0.4,
        "H4_trend_regime": 0.5,
        "D1_trend_regime": 0.6,
    }
    return {
        "symbol": "GBPUSD",
        "query_as_of": "2024-06-01T10:00:00Z",
        "brain_row": fields,
        "murphy": {"authoritative": True, "status": "PASS", "direction": "BUY",
                   "pass_rule_id": "MURPHY_0003", "rows": [{"source_rule_id": "MURPHY_0003"}]},
        "nison": {"authoritative": True, "confirmation": "PASS", "rows": [{"source_rule_id": "NISON_0001"}]},
        "risk": {"authoritative": True, "risk_pass": True, "rr": 3.0},
    }


def test_dynamic_mtf_block_uses_non_executable_research_diagnostic():
    event = complete_diagnostic_event()
    result = runner.run_events(
        [event],
        gate_runner=lambda _: {"gate3c": "BLOCKED", "stage": "DYNAMIC_MTF",
                               "reason": "DYNAMIC_MTF_RUNTIME_NOT_AUTHORIZED"},
        research_assessor=lambda row: {"directional_bias": "bullish", "no_trade_reasons": []},
    )
    assert result["status"] == "RESEARCH_ONLY"
    assert result["counts"]["RESEARCH_ONLY"] == 1
    row = result["results"][0]["result"]
    assert row["gate3c"] == "BLOCKED"
    assert row["research_diagnostic"]["final_trade_decision"] == "NO_TRADE"
    assert row["research_diagnostic"]["trade_authorized"] is False
    assert row["research_diagnostic"]["market_assessment"]["directional_bias"] == "bullish"


def test_research_diagnostic_never_runs_without_authoritative_risk():
    event = complete_diagnostic_event()
    event["risk"]["authoritative"] = False
    result = runner.run_events(
        [event],
        gate_runner=lambda _: {"gate3c": "BLOCKED", "stage": "DYNAMIC_MTF",
                               "reason": "DYNAMIC_MTF_RUNTIME_NOT_AUTHORIZED"},
        research_assessor=lambda row: {"directional_bias": "bullish"},
    )
    assert result["counts"]["BLOCKED"] == 1
    assert result["results"][0]["result"]["reason"] == "DYNAMIC_MTF_RUNTIME_NOT_AUTHORIZED"


def test_research_diagnostic_requires_canonical_three_r():
    event = complete_diagnostic_event()
    event["risk"]["rr"] = 2.0
    result = runner.run_events(
        [event],
        gate_runner=lambda _: {"gate3c": "BLOCKED", "stage": "DYNAMIC_MTF",
                               "reason": "DYNAMIC_MTF_RUNTIME_NOT_AUTHORIZED"},
        research_assessor=lambda row: {"directional_bias": "bullish"},
    )
    assert result["counts"]["BLOCKED"] == 1


def test_recovered_brain_assessor_loads_and_returns_market_assessment():
    assess = runner.load_research_assessor()
    result = assess({
        "mtf_trend_score": 0.4,
        "M5_trend_regime": 0.3,
        "M15_trend_regime": 0.3,
        "M30_trend_regime": 0.2,
        "H1_trend_regime": 0.4,
        "H4_trend_regime": 0.5,
        "D1_trend_regime": 0.6,
        "volume_available": False,
    })
    assert result["directional_bias"] == "bullish"
    assert "Volume confirmation is unavailable for this historical regime." in result["no_trade_reasons"]
