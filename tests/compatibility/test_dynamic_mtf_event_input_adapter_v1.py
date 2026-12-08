from datetime import datetime, timezone

import pytest

from compatibility.dynamic_mtf_event_input_adapter_v1 import (
    evidence_for_event,
    normalize_dynamic_mtf_records,
)


def row(**overrides):
    base = {
        "event_timestamp": datetime(2022, 1, 3, 10, tzinfo=timezone.utc),
        "available_at": datetime(2022, 1, 3, 10, tzinfo=timezone.utc),
        "timeframe": "H1",
        "context_complete": "true",
        "structure_complete": "true",
        "setup_complete": "true",
        "confirmation_complete": "true",
        "contradicted": "false",
        "risk_feasible": "true",
        "alignment_state": "ALIGNED",
    }
    base.update(overrides)
    return base


def test_normalizes_explicit_producer_facts_without_deriving_them():
    indexed = normalize_dynamic_mtf_records([row()])
    evidence = evidence_for_event(indexed, row()["event_timestamp"])
    assert evidence["H1"] == {
        "context_complete": True,
        "structure_complete": True,
        "setup_complete": True,
        "confirmation_complete": True,
        "contradicted": False,
        "risk_feasible": True,
        "alignment_state": "ALIGNED",
    }


def test_missing_timeframe_event_is_not_filled_from_another_event():
    indexed = normalize_dynamic_mtf_records([row()])
    later = datetime(2022, 1, 3, 11, tzinfo=timezone.utc)
    assert evidence_for_event(indexed, later) == {}


def test_future_available_evidence_is_rejected():
    with pytest.raises(ValueError, match="DYNAMIC_MTF_FUTURE_EVIDENCE"):
        normalize_dynamic_mtf_records([
            row(available_at=datetime(2022, 1, 3, 10, 1, tzinfo=timezone.utc))
        ])


def test_duplicate_event_timeframe_is_rejected():
    with pytest.raises(ValueError, match="DYNAMIC_MTF_DUPLICATE_EVENT_TIMEFRAME"):
        normalize_dynamic_mtf_records([row(), row()])


def test_unsupported_timeframe_is_rejected():
    with pytest.raises(ValueError, match="DYNAMIC_MTF_TIMEFRAME_UNSUPPORTED"):
        normalize_dynamic_mtf_records([row(timeframe="H2")])


def test_unknown_boolean_is_rejected_instead_of_coerced():
    with pytest.raises(ValueError, match="DYNAMIC_MTF_BOOLEAN_INVALID"):
        normalize_dynamic_mtf_records([row(risk_feasible="maybe")])


def test_alignment_state_is_not_inferred():
    with pytest.raises(ValueError, match="DYNAMIC_MTF_ALIGNMENT_STATE_INVALID"):
        normalize_dynamic_mtf_records([row(alignment_state="BULLISH")])
