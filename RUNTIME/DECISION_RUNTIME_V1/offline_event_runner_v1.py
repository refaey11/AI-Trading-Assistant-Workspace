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
import sys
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


def load_research_assessor() -> Callable[[Mapping[str, Any]], dict[str, Any]]:
    """Load the recovered Brain V1 assessment without changing its semantics."""
    brain_path = ROOT / "RECOVERED_SOURCES" / "DECISION_BRAIN_V1" / "decision_brain.py"
    spec = importlib.util.spec_from_file_location("offline_recovered_decision_brain", brain_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load recovered Decision Brain: {brain_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)

    def assess(row: Mapping[str, Any]) -> dict[str, Any]:
        from dataclasses import asdict
        return asdict(module.assess(dict(row), similarity=None))
    return assess


def research_only_fallback(
    event: Mapping[str, Any],
    assessor: Callable[[Mapping[str, Any]], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Expose Brain V1 market-state diagnostics when Dynamic MTF is not authorized.

    This path cannot issue BUY/SELL, cannot create an execution plan, and is
    never represented as a successful Gate 3C event. It is a visibility path
    only while the canonical MTF authorization gate remains closed.
    """
    required_mtf = (
        "mtf_trend_score", "M5_trend_regime", "M15_trend_regime",
        "M30_trend_regime", "H1_trend_regime", "H4_trend_regime",
        "D1_trend_regime",
    )
    row = dict(event.get("brain_row") or {})
    missing = [key for key in required_mtf if key not in row or row[key] is None]
    if missing:
        return {"status": "BLOCKED", "reason": "RESEARCH_FALLBACK_MISSING_BRAIN_FIELDS", "missing": missing}
    import math
    invalid = [key for key in required_mtf
               if isinstance(row[key], bool) or not isinstance(row[key], (int, float))
               or not math.isfinite(float(row[key]))]
    if invalid:
        return {"status": "BLOCKED", "reason": "RESEARCH_FALLBACK_INVALID_BRAIN_FIELDS", "invalid": invalid}

    murphy = dict(event.get("murphy") or {})
    nison = dict(event.get("nison") or {})
    risk = dict(event.get("risk") or {})
    if murphy.get("authoritative") is not True or str(murphy.get("status", "")).upper() != "PASS":
        return {"status": "BLOCKED", "reason": "RESEARCH_FALLBACK_MURPHY_NOT_AUTHORITATIVE"}
    if str(murphy.get("direction", "")).upper() not in {"BUY", "SELL"} or not murphy.get("rows"):
        return {"status": "BLOCKED", "reason": "RESEARCH_FALLBACK_MURPHY_DIRECTION_OR_ROWS_MISSING"}
    if nison.get("authoritative") is not True or not nison.get("rows"):
        return {"status": "BLOCKED", "reason": "RESEARCH_FALLBACK_NISON_NOT_AUTHORITATIVE"}
    if risk.get("authoritative") is not True or risk.get("risk_pass") is not True:
        return {"status": "BLOCKED", "reason": "RESEARCH_FALLBACK_CANONICAL_RISK_NOT_PASS"}
    try:
        rr = float(risk.get("rr"))
    except (TypeError, ValueError):
        rr = float("nan")
    if not math.isfinite(rr) or rr < 3.0 - 1e-12:
        return {"status": "BLOCKED", "reason": "RESEARCH_FALLBACK_RR_BELOW_3R"}

    evaluate = assessor or load_research_assessor()
    assessment = evaluate(row)
    return {
        "status": "RESEARCH_ONLY",
        "final_trade_decision": "NO_TRADE",
        "trade_authorized": False,
        "market_assessment": assessment,
        "murphy_context": {"direction": murphy.get("direction"), "pass_rule_id": murphy.get("pass_rule_id")},
        "nison_confirmation": {"confirmation": nison.get("confirmation"), "contradiction": nison.get("contradiction", False)},
        "risk_gate": {"risk_pass": True, "rr": rr},
        "reason": "DYNAMIC_MTF_RUNTIME_NOT_AUTHORIZED_RESEARCH_DIAGNOSTIC_ONLY",
        "governance": {
            "canonical_gate3c_remains_blocked": True,
            "dynamic_mtf_authorization_bypassed": False,
            "research_assessment_only": True,
            "similarity_used_for_direction": False,
            "murphy_remains_primary_directional_context": True,
            "nison_confirmation_only": True,
            "risk_3r_required": True,
            "execution_plan_created": False,
            "broker_or_orders": False,
        },
    }


def run_events(
    events: Iterable[Mapping[str, Any]],
    gate_runner: Callable[[Mapping[str, Any]], dict[str, Any]] | None = None,
    research_assessor: Callable[[Mapping[str, Any]], dict[str, Any]] | None = None,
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
            if gate_status == "BLOCKED" and result.get("stage") == "DYNAMIC_MTF" and result.get("reason") == "DYNAMIC_MTF_RUNTIME_NOT_AUTHORIZED":
                diagnostic = research_only_fallback(event, assessor=research_assessor)
                if diagnostic.get("status") == "RESEARCH_ONLY":
                    results.append({
                        "event_index": index, "symbol": symbol, "query_as_of": as_of,
                        "status": "RESEARCH_ONLY", "result": {
                            "gate3c": "BLOCKED", "gate3c_block": result,
                            "research_diagnostic": diagnostic,
                        },
                    })
                    continue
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
              for key in ("PASS", "NO_TRADE", "BLOCKED", "RESEARCH_ONLY")}
    return {
        "runner": "decision_brain_offline_event_runner_v1",
        "status": ("BLOCKED" if not results or counts["BLOCKED"] else ("RESEARCH_ONLY" if counts["RESEARCH_ONLY"] else "PASS")),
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
