from __future__ import annotations

from pathlib import Path

import pandas as pd

from OOS_2025.build_single_event_risk_evidence_v1 import build as build_gate3c_risk
from OOS_2025.execution_oos_adapter_v1 import build_execution_plan
from RUNTIME.RISK_ENGINE_INTEGRATION_V1.risk_engine_integration_v1 import evaluate_risk


def test_canonical_risk_engine_rejects_2r_and_accepts_3r():
    common = {
        "equity": 10_000.0,
        "entry": 100.0,
        "stop_loss": 98.5,
        "atr": 2.0,
        "prior_loss_streak": 0,
        "peak_equity": 10_000.0,
    }
    two_r = evaluate_risk(**common, take_profit=103.0)
    three_r = evaluate_risk(**common, take_profit=104.5)
    assert two_r.risk_pass is False
    assert two_r.reason == "RR_BELOW_CURRENT_CANONICAL_MINIMUM"
    assert three_r.risk_pass is True
    assert three_r.rr == 3.0


def test_gate3c_execution_adapter_uses_same_canonical_3r_geometry():
    plan = build_execution_plan({
        "final_action": "BUY",
        "entry_price": 100.0,
        "atr": 2.0,
        "risk_pass": True,
    })
    assert plan["status"] == "EXECUTABLE"
    assert plan["stop_loss"] == 98.5
    assert plan["take_profit"] == 104.5
    assert plan["tp_r"] == 3.0


def test_gate3c_risk_builder_uses_canonical_engine_and_records_3r(tmp_path: Path):
    timestamp = "2020-01-02T01:00:00Z"
    h1 = tmp_path / "h1.csv"
    market = tmp_path / "market.csv"
    murphy_root = tmp_path / "murphy"
    murphy_root.mkdir()

    pd.DataFrame([{"timestamp": timestamp, "close": 1.2}]).to_csv(h1, index=False)
    pd.DataFrame([{"timestamp": timestamp, "atr20": 0.002}]).to_csv(market, index=False)
    pd.DataFrame([{
        "timestamp": timestamp,
        "status": "PASS",
        "direction": "BULLISH",
        "source_rule_id": "MURPHY_0021|MURPHY_0022|MURPHY_0023",
        "pass_rule_id": "MURPHY_0021",
    }]).to_csv(murphy_root / "MURPHY_HISTORICAL_EVIDENCE.csv", index=False)

    output = tmp_path / "risk.csv"
    report = build_gate3c_risk(
        timestamp=timestamp,
        h1=h1,
        market_state=market,
        murphy_root=murphy_root,
        output=output,
        equity=10_000.0,
        peak_equity=10_000.0,
        prior_loss_streak=0,
    )

    row = pd.read_csv(output).iloc[0]
    assert report["status"] == "PASS"
    assert row["risk_pass"] == True
    assert abs(float(row["rr"]) - 3.0) <= 1e-12
    assert row["canonical_risk_engine_source"] == (
        "RUNTIME/RISK_ENGINE_INTEGRATION_V1/risk_engine_integration_v1.py"
    )
    assert abs(float(row["take_profit"]) - (float(row["entry_price"]) + 3.0 * abs(
        float(row["entry_price"]) - float(row["stop_loss"])
    ))) <= 1e-12
