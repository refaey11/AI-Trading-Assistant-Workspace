"""Strict adapter for producer-supplied, event-level Dynamic MTF evidence.

This adapter performs schema/type/time checks only. It does not derive
structure, setup, confirmation, contradiction, risk feasibility, direction,
timeframe weights, or trading decisions.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable, Mapping

SUPPORTED_TIMEFRAMES = {"M5", "M15", "M30", "H1", "H4", "D1"}
REQUIRED_FIELDS = {
    "event_timestamp",
    "available_at",
    "timeframe",
    "context_complete",
    "structure_complete",
    "setup_complete",
    "confirmation_complete",
    "contradicted",
    "risk_feasible",
    "alignment_state",
}
BOOL_FIELDS = (
    "context_complete",
    "structure_complete",
    "setup_complete",
    "confirmation_complete",
    "contradicted",
    "risk_feasible",
)
VALID_ALIGNMENT_STATES = {"ALIGNED", "CONFLICTED", "MIXED", "NOT_EVALUABLE"}


def _timestamp_key(value: Any) -> str:
    if value is None:
        raise ValueError("DYNAMIC_MTF_TIMESTAMP_MISSING")
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _parse_bool(value: Any, field: str) -> bool:
    if isinstance(value, bool):
        return value
    if value in (0, 1):
        return bool(value)
    normalized = str(value).strip().lower()
    if normalized in {"true", "1"}:
        return True
    if normalized in {"false", "0"}:
        return False
    raise ValueError(f"DYNAMIC_MTF_BOOLEAN_INVALID:{field}")


def normalize_dynamic_mtf_records(
    records: Iterable[Mapping[str, Any]],
) -> dict[str, dict[str, dict[str, Any]]]:
    """Validate producer facts and index them by exact canonical event time."""
    indexed: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in records:
        missing = sorted(REQUIRED_FIELDS - set(row))
        if missing:
            raise ValueError(f"DYNAMIC_MTF_REQUIRED_FIELDS_MISSING:{','.join(missing)}")

        event_key = _timestamp_key(row["event_timestamp"])
        available_at = row["available_at"]
        event_timestamp = row["event_timestamp"]
        try:
            is_future = available_at > event_timestamp
        except TypeError as exc:
            raise ValueError("DYNAMIC_MTF_TIMESTAMP_TYPE_MISMATCH") from exc
        if is_future:
            raise ValueError("DYNAMIC_MTF_FUTURE_EVIDENCE")

        timeframe = str(row["timeframe"]).strip().upper()
        if timeframe not in SUPPORTED_TIMEFRAMES:
            raise ValueError(f"DYNAMIC_MTF_TIMEFRAME_UNSUPPORTED:{timeframe}")
        if timeframe in indexed[event_key]:
            raise ValueError(f"DYNAMIC_MTF_DUPLICATE_EVENT_TIMEFRAME:{timeframe}")

        alignment = str(row["alignment_state"]).strip().upper()
        if alignment not in VALID_ALIGNMENT_STATES:
            raise ValueError(f"DYNAMIC_MTF_ALIGNMENT_STATE_INVALID:{alignment}")

        evidence = {field: _parse_bool(row[field], field) for field in BOOL_FIELDS}
        evidence["alignment_state"] = alignment
        indexed[event_key][timeframe] = evidence

    return dict(indexed)


def evidence_for_event(
    indexed: Mapping[str, Mapping[str, Mapping[str, Any]]],
    event_timestamp: Any,
) -> dict[str, dict[str, Any]]:
    """Return only exact-event evidence; no forward/backward fill is allowed."""
    return {
        str(timeframe): dict(evidence)
        for timeframe, evidence in indexed.get(_timestamp_key(event_timestamp), {}).items()
    }
