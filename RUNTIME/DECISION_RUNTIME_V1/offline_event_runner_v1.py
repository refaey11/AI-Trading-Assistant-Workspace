"""Offline event-stream runner for the existing Decision Brain Gate 3C.

This is orchestration only: it does not create market evidence, indicators,
Murphy/Nison rows, MTF values, historical matches, or risk inputs. Every event
is passed unchanged to the existing Gate 3C runtime. Missing evidence remains
BLOCKED/NO_TRADE. No broker or order interface is present.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
GATE_PATH = ROOT / "RUNTIME" / "DECISION_RUNTIME_V1" / "gate3c_single_event_e2e_v1.py"


def load_gate_runner() -> Callable[[Mapping[str, Any]], dict[str, Any]]:
    spec = importlib.util.spec_from_file_location("existing_gate3c_runtime", GATE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load existing Gate 3C runtime: {GATE_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.run


def read_events(path: Path) -> list[dict[str, Any]]:
    raw = path.read_text(encoding="utf-8")
    if not raw.strip():
        raise ValueError("EMPTY_EVENT_INPUT")
    if path.suffix.lower() in {".jsonl", ".ndjson"}:
        values = [json.loads(line) for line in raw.splitlines() if line.strip()]
    else:
        payload = json.loads(raw)
        values = payload if isinstance(payload, list) else [payload]
    if not values or any(not isinstance(item, dict) for item in values):
        raise ValueError("EVENT_INPUT_MUST_CONTAIN_JSON_OBJECTS")
    return values


def validate_event(event: Mapping[str, Any]) -> tuple[str, str]:
    value = event.get("query_as_of")
    if not isinstance(value, str) or not value.strip():
        raise ValueError("QUERY_AS_OF_REQUIRED")
    ts = pd.Timestamp(value)
    if ts.tzinfo is None:
        raise ValueError("QUERY_AS_OF_MUST_INCLUDE_TIMEZONE")
    ts = ts.tz_convert("UTC")
    if ts.year == 2025:
        raise ValueError("2025_LOCKED_OOS")
    if ts.year < 2016 or ts.year > 2024:
        raise ValueError("EVENT_OUTSIDE_DEVELOPMENT_WINDOW_2016_2024")
    symbol = str(event.get("symbol") or "").strip().upper()
    if not symbol:
        raise ValueError("SYMBOL_REQUIRED")
    return symbol, ts.isoformat()


def run_events(
    events: Iterable[Mapping[str, Any]],
    gate_runner: Callable[[Mapping[str, Any]], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    invoke = gate_runner or load_gate_runner()
    results: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for index, event in enumerate(events):
        try:
            symbol, as_of = validate_event(event)
            identity = (symbol, as_of)
            if identity in seen:
                raise ValueError("DUPLICATE_SYMBOL_AND_AS_OF_EVENT")
            seen.add(identity)
            # Pass the original evidence envelope through unchanged.
            result = invoke(event)
            if not isinstance(result, dict):
                raise TypeError("GATE3C_RETURNED_NON_OBJECT_RESULT")
            gate_status = str(result.get("gate3c") or result.get("status") or "BLOCKED").upper()
            if gate_status not in {"PASS", "NO_TRADE", "BLOCKED"}:
                gate_status = "BLOCKED"
            results.append({
                "event_index": index,
                "symbol": symbol,
                "query_as_of": as_of,
                "status": gate_status,
                "result": result,
            })
        except Exception as exc:
            results.append({
                "event_index": index,
                "symbol": str(event.get("symbol") or "").upper(),
                "query_as_of": event.get("query_as_of"),
                "status": "BLOCKED",
                "error": f"{type(exc).__name__}:{exc}",
            })

    counts = {key: sum(row["status"] == key for row in results)
              for key in ("PASS", "NO_TRADE", "BLOCKED")}
    return {
        "runner": "decision_brain_offline_event_runner_v1",
        "status": "PASS" if results and counts["BLOCKED"] == 0 else "BLOCKED",
        "event_count": len(results),
        "counts": counts,
        "results": results,
        "governance": {
            "development_window": "2016-2024",
            "2025_locked_oos": True,
            "existing_gate3c_runtime_called": True,
            "parallel_decision_engine_created": False,
            "murphy_directional_authority_preserved": True,
            "nison_confirmation_only": True,
            "similarity_historical_evidence_only": True,
            "tiz_metadata_only": True,
            "canonical_risk_gate_delegated_to_existing_runtime": True,
            "broker_connection": False,
            "order_submission": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", required=True, type=Path,
                        help="JSON object/list or JSONL containing existing source-backed Gate 3C event envelopes")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    results = run_events(read_events(args.events))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print(json.dumps(results, indent=2, default=str))
    return 0 if results["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
