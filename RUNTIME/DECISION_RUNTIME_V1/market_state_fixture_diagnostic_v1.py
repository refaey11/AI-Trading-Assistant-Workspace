"""Honest diagnostic run for the existing Market State contract fixture.

The fixture has no authoritative MTF, Murphy, Nison, or canonical risk inputs.
Each row is therefore sent to the existing Gate 3C runtime with those groups
absent. The report records the real first blocking gate and never fabricates
missing evidence or labels the row as a trade/Brain decision.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "market_state_contract_fixture_2016_2024.json"
GATE = ROOT / "RUNTIME" / "DECISION_RUNTIME_V1" / "gate3c_single_event_e2e_v1.py"


def _load_gate():
    spec = importlib.util.spec_from_file_location("fixture_gate3c_runtime", GATE)
    if spec is None or spec.loader is None:
        raise RuntimeError("EXISTING_GATE3C_RUNTIME_UNAVAILABLE")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.run


def load_fixture(path: Path = FIXTURE) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list) or not payload:
        raise ValueError("FIXTURE_MUST_BE_NONEMPTY_LIST")
    for index, item in enumerate(payload):
        if not isinstance(item, dict) or not isinstance(item.get("row"), dict):
            raise ValueError(f"INVALID_FIXTURE_ROW:{index}")
        pair = str(item.get("pair") or "").strip().upper()
        if not pair:
            raise ValueError(f"MISSING_SYMBOL:{index}")
        stamp = item["row"].get("timestamp")
        if not isinstance(stamp, str) or not stamp.strip():
            raise ValueError(f"MISSING_TIMESTAMP:{index}")
        from pandas import Timestamp
        ts = Timestamp(stamp)
        if ts.tzinfo is None:
            raise ValueError(f"TIMEZONE_REQUIRED:{index}")
        year = ts.tz_convert("UTC").year
        if year == 2025:
            raise ValueError("2025_LOCKED_OOS")
        if not 2016 <= year <= 2024:
            raise ValueError(f"OUTSIDE_DEVELOPMENT_WINDOW:{index}")
    return payload


def run_fixture(path: Path = FIXTURE, gate_runner=None) -> dict[str, Any]:
    rows = load_fixture(path)
    invoke = gate_runner or _load_gate()
    results = []
    for index, item in enumerate(rows):
        market_row = dict(item["row"])
        event = {
            "symbol": str(item["pair"]).upper(),
            "query_as_of": market_row["timestamp"],
            # Deliberately empty: this fixture does not contain these sources.
            "mtf": {},
            "brain_row": {},
            "murphy": {},
            "nison": {},
            "risk": {},
        }
        gate_result = invoke(event)
        gate_blocked = str(gate_result.get("gate3c", "")).upper() == "BLOCKED"
        results.append({
            "fixture_index": index,
            "symbol": event["symbol"],
            "query_as_of": event["query_as_of"],
            "market_state_observation": market_row,
            "gate3c": gate_result,
            "decision_brain": "NOT_RUN_GATE_BLOCKED_BEFORE_BRAIN",
            "final_trade_decision": "NO_TRADE",
            "trade_authorized": False,
            "status": "NOT_EVALUABLE" if gate_blocked else "REVIEW_REQUIRED",
            "missing_evidence_groups": ["MTF", "Murphy", "Nison", "canonical Risk"],
        })
    return {
        "runner": "market_state_fixture_gate_diagnostic_v1",
        "status": "NOT_EVALUABLE",
        "fixture": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name,
        "event_count": len(results),
        "counts": {
            "NOT_EVALUABLE": sum(x["status"] == "NOT_EVALUABLE" for x in results),
            "NO_TRADE": sum(x["final_trade_decision"] == "NO_TRADE" for x in results),
        },
        "results": results,
        "governance": {
            "development_window": "2016-2024",
            "2025_locked_oos": True,
            "existing_gate3c_called_per_row": True,
            "decision_brain_invoked": False,
            "reason_brain_not_invoked": "Gate 3C rejects missing authoritative MTF before Brain execution.",
            "missing_values_fabricated": False,
            "murphy_or_nison_inferred_from_market_state": False,
            "risk_or_execution_plan_created": False,
            "broker_or_orders": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run_fixture()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "NOT_EVALUABLE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
