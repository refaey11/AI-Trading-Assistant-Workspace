from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "governed_runner_v3",
    ROOT / "BACKTEST" / "GOVERNED_CANONICAL_RUNNER_V3.py",
)
assert SPEC and SPEC.loader
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)


def valid_row() -> pd.Series:
    return pd.Series({
        "mtf_trend_score": 0.25,
        "M5_trend_regime": 1,
        "M15_trend_regime": 1,
        "M30_trend_regime": 0,
        "H1_trend_regime": 1,
        "H4_trend_regime": -1,
        "D1_trend_regime": 0,
    })


def test_brain_row_preserves_all_source_backed_numeric_mtf_values():
    result = RUNNER.brain_row(valid_row())
    assert result["mtf_trend_score"] == 0.25
    assert result["M5_trend_regime"] == 1.0
    assert result["H4_trend_regime"] == -1.0
    assert result["volume_available"] is False


@pytest.mark.parametrize("field", RUNNER.REQUIRED_BRAIN_MTF_FIELDS)
def test_brain_row_rejects_each_missing_mtf_field(field):
    row = valid_row().drop(labels=[field])
    with pytest.raises(ValueError, match=f"MISSING_SOURCE_BACKED_MTF_INPUT:{field}"):
        RUNNER.brain_row(row)


@pytest.mark.parametrize("bad_value", [None, float("nan"), float("inf"), "UNKNOWN", "BULL_TREND"])
def test_brain_row_rejects_non_numeric_or_non_finite_values(bad_value):
    values = valid_row().to_dict()
    values["H1_trend_regime"] = bad_value
    row = pd.Series(values, dtype=object)
    with pytest.raises(ValueError):
        RUNNER.brain_row(row)
