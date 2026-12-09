from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "gate3c_single_event_e2e",
    ROOT / "RUNTIME" / "DECISION_RUNTIME_V1" / "gate3c_single_event_e2e_v1.py",
)
assert SPEC and SPEC.loader
E2E = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(E2E)

FIELDS = (
    "mtf_trend_score", "M5_trend_regime", "M15_trend_regime",
    "M30_trend_regime", "H1_trend_regime", "H4_trend_regime", "D1_trend_regime",
)


def valid_event():
    values = {field: 0.25 for field in FIELDS}
    return {
        "query_as_of": "2020-01-02T01:00:00Z",
        "mtf": dict(values),
        "brain_row": dict(values),
    }


def test_valid_numeric_mtf_values_match_brain_row_and_advance_to_murphy_gate():
    result = E2E.run(valid_event())
    assert result["gate3c"] == "BLOCKED"
    assert result["stage"] == "DYNAMIC_MTF"
    assert result["reason"] == "DYNAMIC_MTF_RUNTIME_NOT_AUTHORIZED"


@pytest.mark.parametrize("bad_value", ["UNKNOWN", "BULL_TREND", float("nan"), float("inf"), True])
def test_gate3c_rejects_invalid_mtf_values_before_brain(bad_value):
    event = valid_event()
    event["mtf"]["H1_trend_regime"] = bad_value
    event["brain_row"]["H1_trend_regime"] = bad_value
    result = E2E.run(event)
    assert result["gate3c"] == "BLOCKED"
    assert result["stage"] == "MTF"
    assert result["reason"] == "INVALID_NON_FINITE_OR_NON_NUMERIC_MTF_FIELDS"


def test_gate3c_rejects_missing_mtf_field():
    event = valid_event()
    del event["mtf"]["H4_trend_regime"]
    result = E2E.run(event)
    assert result["stage"] == "MTF"
    assert result["reason"] == "MISSING_MTF_FIELDS"


def test_gate3c_rejects_mtf_brain_row_mismatch():
    event = valid_event()
    event["brain_row"]["D1_trend_regime"] = -0.25
    result = E2E.run(event)
    assert result["stage"] == "MTF"
    assert result["reason"] == "MTF_BRAIN_ROW_VALUE_MISMATCH"


def test_gate3c_rejects_missing_brain_row_mtf_value():
    event = valid_event()
    del event["brain_row"]["M15_trend_regime"]
    result = E2E.run(event)
    assert result["stage"] == "MTF"
    assert result["reason"] == "MISSING_BRAIN_ROW_MTF_FIELDS"


@pytest.mark.parametrize("missing_value", [None, ""])
def test_gate3c_rejects_null_or_blank_mtf_as_missing(missing_value):
    event = valid_event()
    event["mtf"]["M5_trend_regime"] = missing_value
    result = E2E.run(event)
    assert result["stage"] == "MTF"
    assert result["reason"] == "MISSING_MTF_FIELDS"



def test_gate3c_never_promotes_dynamic_mtf_before_authoritative_binding_recovery():
    result = E2E.run(valid_event())
    assert result["gate3c"] == "BLOCKED"
    assert result["stage"] == "DYNAMIC_MTF"
    assert E2E.DYNAMIC_MTF_RUNTIME_AUTHORIZED is False


def test_murphy_feature_replay_rules_remain_excluded_from_gate3c_direction():
    assert E2E._murphy_directionally_eligible("MURPHY_0021") is True
    assert E2E._murphy_directionally_eligible("MURPHY_0025") is False
    assert E2E._murphy_directionally_eligible("MURPHY_0026") is False
    assert E2E._murphy_directionally_eligible("MURPHY_0034") is False
