"""Governed orchestration boundary for the existing full Decision Brain.

This module creates no new trading logic. It composes the recovered Decision
Brain assessment, governance handoff, Three-Book decision boundary, and frozen
execution adapter. TIZ is optional metadata only and cannot affect the decision.
"""
from __future__ import annotations

from importlib import import_module
import math
from typing import Any, Mapping

from compatibility.decision_brain_v1_handoff_adapter import assess_with_governance
from evaluation.three_book_decision_evaluator_v1 import evaluate_three_book_decision
from OOS_2025.execution_oos_compatibility_v1 import build_execution_plan


CANONICAL_MIN_RR = 3.0
RR_BOUNDARY_TOLERANCE = 1e-12


def _direction(value: Any) -> str | None:
    aliases = {
        "BUY": "BULLISH", "BULL": "BULLISH", "BULLISH": "BULLISH",
        "BUY_CANDIDATE": "BULLISH",
        "SELL": "BEARISH", "BEAR": "BEARISH", "BEARISH": "BEARISH",
        "SELL_CANDIDATE": "BEARISH",
    }
    return aliases.get(str(value or "").strip().upper())


def _nison_alignment_error(murphy_evidence: Mapping[str, Any],
                           nison_evidence: Mapping[str, Any]) -> str | None:
    """Require source-backed Nison PASS evidence aligned to Murphy direction."""
    if nison_evidence.get("authoritative") is not True:
        return "NISON_EVIDENCE_NOT_AUTHORITATIVE"
    murphy_direction = _direction(murphy_evidence.get("direction") or
                                   murphy_evidence.get("candidate_direction"))
    if murphy_direction is None:
        return "MURPHY_DIRECTION_UNAVAILABLE_FOR_NISON_ALIGNMENT"
    rows = nison_evidence.get("rows")
    if not isinstance(rows, (list, tuple)) or not rows:
        return "NISON_RULE_ROWS_MISSING"
    passed: set[str] = set()
    failed: set[str] = set()
    for row in rows:
        if not isinstance(row, Mapping):
            return "NISON_RULE_ROW_INVALID"
        status = str(row.get("status") or "").strip().upper()
        if status not in {"PASS", "FAIL", "NOT_EVALUABLE"}:
            return "NISON_RULE_STATUS_INVALID"
        rule_id = str(row.get("source_rule_id") or row.get("rule_id") or "").strip()
        if not rule_id:
            return "NISON_RULE_ID_MISSING"
        direction = _direction(row.get("direction") or row.get("directional_confirmation"))
        if status == "NOT_EVALUABLE" or direction is None:
            continue
        if status == "PASS":
            passed.add(direction)
        elif status == "FAIL":
            failed.add(direction)
    if murphy_direction in failed or any(item != murphy_direction for item in passed):
        return "NISON_CONTRADICTION"
    if murphy_direction not in passed:
        return "NISON_ALIGNED_PASS_NOT_FOUND"
    return None


def _finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _canonical_risk_contract_error(risk: Mapping[str, Any]) -> str | None:
    if risk.get("authoritative") is not True:
        return "RISK_NOT_AUTHORITATIVE"
    if risk.get("risk_pass") is not True:
        return "CANONICAL_RISK_GATE_NOT_PASS"
    numeric_fields = ("entry_price", "atr", "stop_loss", "take_profit", "rr", "position_size")
    invalid = [key for key in numeric_fields if not _finite_number(risk.get(key))]
    if invalid:
        return "CANONICAL_RISK_NUMERIC_FIELDS_INVALID:" + ",".join(invalid)
    if float(risk["entry_price"]) <= 0 or float(risk["atr"]) <= 0 or float(risk["position_size"]) <= 0:
        return "CANONICAL_RISK_NON_POSITIVE_INPUT"
    direction = str(risk.get("direction") or "").upper().strip()
    entry, stop, target = float(risk["entry_price"]), float(risk["stop_loss"]), float(risk["take_profit"])
    if direction == "BUY" and not stop < entry < target:
        return "CANONICAL_RISK_DIRECTIONAL_GEOMETRY_INVALID"
    if direction == "SELL" and not target < entry < stop:
        return "CANONICAL_RISK_DIRECTIONAL_GEOMETRY_INVALID"
    if direction not in {"BUY", "SELL"}:
        return "CANONICAL_RISK_DIRECTION_MISSING_OR_INVALID"
    stop_distance = abs(entry - stop)
    if stop_distance <= 0:
        return "CANONICAL_RISK_STOP_DISTANCE_INVALID"
    actual_rr = abs(target - entry) / stop_distance
    declared_rr = float(risk["rr"])
    if declared_rr < CANONICAL_MIN_RR - RR_BOUNDARY_TOLERANCE or actual_rr < CANONICAL_MIN_RR - RR_BOUNDARY_TOLERANCE:
        return "CANONICAL_RR_BELOW_3R"
    if not math.isclose(actual_rr, declared_rr, rel_tol=0.0, abs_tol=RR_BOUNDARY_TOLERANCE):
        return "CANONICAL_RR_GEOMETRY_MISMATCH"
    return None


def assemble_decision_event(
    *,
    decision_brain_module: Any,
    row: Mapping[str, Any],
    query_as_of: Any,
    murphy_evidence: Mapping[str, Any],
    nison_evidence: Mapping[str, Any],
    tiz_evidence: Mapping[str, Any] | None = None,
    risk_evidence: Mapping[str, Any],
    historical_evidence: Mapping[str, Any] | None,
    source_rule_ids: list[str],
    entry_price: float | None,
    atr: float | None,
    mode: str = "oos_evaluation",
    provenance: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    # TIZ may be absent, unavailable, or report any process state. Preserve it
    # as metadata, but never use it as a gate or decision input.
    tiz_metadata = dict(tiz_evidence or {})
    tiz_state = str(
        tiz_metadata.get("process_state")
        or tiz_metadata.get("process_gate")
        or tiz_metadata.get("status")
        or "NOT_EVALUABLE"
    ).upper().strip()

    governance = assess_with_governance(
        decision_brain_module,
        row=row,
        query_as_of=query_as_of,
        mode=mode,
        murphy_evidence=murphy_evidence,
        nison_evidence=nison_evidence,
        tiz_evidence=tiz_metadata,
        risk_evidence=risk_evidence,
        historical_evidence=historical_evidence,
        provenance=provenance,
    )

    if governance.get("status") != "PASS":
        return {"status": "NOT_EVALUABLE", "reason": governance.get("reason", "GOVERNANCE_GATE_NOT_PASS"), "governance": governance}

    assessment = governance.get("assessment")
    if not isinstance(assessment, Mapping) or not isinstance(assessment.get("no_trade_reasons"), list):
        return {"status": "NO_TRADE", "reason": "BRAIN_NO_TRADE_REASONS_UNAVAILABLE",
                "governance": governance, "execution_plan": {"status": "NOT_EXECUTABLE", "reason": "BRAIN_NO_TRADE_REASONS_UNAVAILABLE"}}
    brain_no_trade_reasons = [str(reason) for reason in assessment["no_trade_reasons"] if str(reason).strip()]
    if brain_no_trade_reasons:
        return {"status": "NO_TRADE", "reason": "DECISION_BRAIN_NO_TRADE_REASONS",
                "no_trade_reasons": brain_no_trade_reasons, "governance": governance,
                "execution_plan": {"status": "NOT_EXECUTABLE", "reason": "DECISION_BRAIN_NO_TRADE_REASONS"}}

    risk_contract_error = _canonical_risk_contract_error(risk_evidence)
    if risk_contract_error:
        return {"status": "NO_TRADE", "reason": risk_contract_error, "governance": governance,
                "execution_plan": {"status": "NOT_EXECUTABLE", "reason": risk_contract_error}}
    risk_pass = True

    nison_error = _nison_alignment_error(murphy_evidence, nison_evidence)
    if nison_error:
        return {"status": "NO_TRADE", "reason": nison_error, "governance": governance,
                "execution_plan": {"status": "NOT_EXECUTABLE", "reason": nison_error}}

    decision = evaluate_three_book_decision(
        brain_assessment=governance["assessment"],
        murphy_evidence=murphy_evidence,
        nison_evidence=nison_evidence,
        tiz_evidence=tiz_metadata,
        risk_evidence={
            "risk_pass": risk_pass,
            "stop_loss": risk_evidence.get("stop_loss"),
            "take_profit": risk_evidence.get("take_profit"),
            "rr": risk_evidence.get("rr"),
        },
        source_rule_ids=source_rule_ids,
        timestamp=str(query_as_of),
    )
    if decision["decision"]["final"] not in {"BUY", "SELL"}:
        return {"status": "NO_TRADE", "decision": decision, "governance": governance, "execution_plan": {"status": "NOT_EXECUTABLE", "reason": "decision_not_approved"}}

    execution_plan = build_execution_plan({
        "timestamp": query_as_of,
        "final_action": decision["decision"]["final"],
        "entry_price": entry_price,
        "atr": atr,
        "risk_pass": risk_pass,
        "tiz_process_state": tiz_state,
        "mode": mode,
    })
    if execution_plan.get("status") != "EXECUTABLE":
        return {"status": "NOT_EXECUTABLE", "decision": decision, "governance": governance, "execution_plan": execution_plan}
    if str(risk_evidence.get("direction") or "").upper().strip() != decision["decision"]["final"]:
        return {"status": "NO_TRADE", "reason": "RISK_DECISION_DIRECTION_MISMATCH", "decision": decision,
                "governance": governance, "execution_plan": {"status": "NOT_EXECUTABLE", "reason": "RISK_DECISION_DIRECTION_MISMATCH"}}
    for field in ("entry_price", "stop_loss", "take_profit", "atr"):
        if not math.isclose(float(execution_plan[field if field != "entry_price" else "entry_price"]),
                            float(risk_evidence["entry_price" if field == "entry_price" else field]),
                            rel_tol=0.0, abs_tol=RR_BOUNDARY_TOLERANCE):
            return {"status": "NOT_EXECUTABLE", "reason": "RISK_EXECUTION_GEOMETRY_MISMATCH",
                    "decision": decision, "governance": governance,
                    "execution_plan": {"status": "NOT_EXECUTABLE", "reason": "RISK_EXECUTION_GEOMETRY_MISMATCH"}}

    return {
        "status": "EXECUTABLE",
        "decision": decision,
        "governance": governance,
        "execution_plan": execution_plan,
        "audit": {
            "source_rule_ids": list(source_rule_ids),
            "query_as_of": query_as_of,
            "historical_memory_used_for_direction": False,
            "nison_generated_direction": False,
            "tiz_generated_direction": False,
            "tiz_decision_authority": False,
            "tiz_effect_on_eligibility": False,
            "tiz_metadata_state": tiz_state,
            "risk_overridden": False,
            "oos_tuning": False,
        },
    }


def assemble_from_dict(event: Mapping[str, Any]) -> dict[str, Any]:
    module = import_module("RECOVERED_SOURCES.DECISION_BRAIN_V1.decision_brain")
    return assemble_decision_event(
        decision_brain_module=module,
        row=event["row"],
        query_as_of=event["query_as_of"],
        murphy_evidence=event.get("murphy_evidence", {}),
        nison_evidence=event.get("nison_evidence", {}),
        tiz_evidence=event.get("tiz_evidence"),
        risk_evidence=event.get("risk_evidence", {}),
        historical_evidence=event.get("historical_evidence"),
        source_rule_ids=list(event.get("source_rule_ids", [])),
        entry_price=event.get("entry_price"),
        atr=event.get("atr"),
        mode=event.get("mode", "oos_evaluation"),
        provenance=event.get("provenance"),
    )
