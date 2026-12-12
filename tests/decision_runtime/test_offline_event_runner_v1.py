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
