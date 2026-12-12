from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[2] / "RUNTIME" / "DECISION_RUNTIME_V1" / "market_state_fixture_diagnostic_v1.py"
spec = importlib.util.spec_from_file_location("market_state_fixture_diagnostic_v1", MODULE_PATH)
diagnostic = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(diagnostic)


def test_fixture_is_read_as_five_timezone_aware_development_rows():
    rows = diagnostic.load_fixture()
    assert len(rows) == 5
    assert all(row["pair"] == "GBPUSD" for row in rows)


def test_each_fixture_row_reaches_existing_gate_and_stops_at_missing_mtf():
    calls = []
    def fake_gate(event):
        calls.append(event)
        return {"gate3c": "BLOCKED", "stage": "MTF", "reason": "MISSING_MTF_FIELDS"}
    report = diagnostic.run_fixture(gate_runner=fake_gate)
    assert len(calls) == 5
    assert report["status"] == "NOT_EVALUABLE"
    assert report["counts"]["NOT_EVALUABLE"] == 5
    assert report["governance"]["existing_gate3c_called_per_row"] is True
    assert report["governance"]["decision_brain_invoked"] is False
    assert all(row["decision_brain"] == "NOT_RUN_GATE_BLOCKED_BEFORE_BRAIN" for row in report["results"])
    assert all(row["final_trade_decision"] == "NO_TRADE" for row in report["results"])


def test_fixture_adapter_does_not_fabricate_mtf_or_book_evidence():
    seen = []
    def fake_gate(event):
        seen.append(event)
        return {"gate3c": "BLOCKED", "stage": "MTF", "reason": "MISSING_MTF_FIELDS"}
    diagnostic.run_fixture(gate_runner=fake_gate)
    assert all(event["mtf"] == {} and event["brain_row"] == {} for event in seen)
    assert all(event["murphy"] == {} and event["nison"] == {} and event["risk"] == {} for event in seen)


def test_2025_fixture_row_is_rejected(tmp_path):
    import json
    path = tmp_path / "oos.json"
    path.write_text(json.dumps([{
        "pair": "GBPUSD",
        "row": {"timestamp": "2025-01-02T00:00:00+00:00"}
    }]), encoding="utf-8")
    try:
        diagnostic.load_fixture(path)
    except ValueError as exc:
        assert "2025_LOCKED_OOS" in str(exc)
    else:
        raise AssertionError("2025 row must be rejected")
