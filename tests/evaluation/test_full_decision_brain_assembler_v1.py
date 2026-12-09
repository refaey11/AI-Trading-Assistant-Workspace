from __future__ import annotations
from RECOVERED_SOURCES.DECISION_BRAIN_V1 import decision_brain
from OOS_2025.full_decision_brain_assembler_v1 import assemble_decision_event

RULES=["MURPHY_0003","NISON_0001"]
def row():
    return {"mtf_trend_score":0.7,"M5_trend_regime":0.4,"M15_trend_regime":0.5,"M30_trend_regime":0.3,"H1_trend_regime":0.4,"H4_trend_regime":0.2,"D1_trend_regime":0.1,"volume_available":True,"M5_volume_regime":0.2,"M15_volume_regime":0.1}
def base():
    return dict(decision_brain_module=decision_brain,row=row(),query_as_of="2024-12-31T23:00:00Z",murphy_evidence={"status":"PASS","direction":"BULLISH"},nison_evidence={"authoritative":True,"confirmation":"CONFIRMED","contradiction":False,"rows":[{"rule_id":"NISON_0001","status":"PASS","direction":"BULLISH"}]},tiz_evidence={"process_gate":"PASS"},risk_evidence={"authoritative":True,"risk_pass":True,"direction":"BUY","entry_price":1.275,"atr":0.002,"stop_loss":1.2735,"take_profit":1.2795,"position_size":100.0,"risk_status":"PASS","rr":3.0},historical_evidence={"predicted_return":0.004,"retrieval_status":"OK"},source_rule_ids=RULES,entry_price=1.275,atr=0.002)

def test_executes_with_valid_market_confirmation_and_risk():
    result=assemble_decision_event(**base())
    assert result["status"]=="EXECUTABLE"
    assert result["decision"]["decision"]["final"]=="BUY"
    assert result["execution_plan"]["direction"]=="BUY"
    assert result["execution_plan"]["sl_atr"]==0.75
    assert result["execution_plan"]["tp_r"]==3.0
    assert result["audit"]["historical_memory_used_for_direction"] is False
    assert result["audit"]["nison_generated_direction"] is False
    assert result["audit"]["tiz_decision_authority"] is False

def test_volume_unavailable_brain_no_trade_reason_blocks_execution():
    event = base()
    event["row"] = {**event["row"], "volume_available": False}
    result = assemble_decision_event(**event)
    assert result["status"] == "NO_TRADE"
    assert result["reason"] == "DECISION_BRAIN_NO_TRADE_REASONS"
    assert any("Volume confirmation is unavailable" in item for item in result["no_trade_reasons"])


def test_nison_must_have_authoritative_aligned_pass():
    event = base()
    event["nison_evidence"] = {"authoritative": True, "confirmation": "ABSENT", "contradiction": False,
                               "rows": [{"rule_id": "NISON_0001", "status": "NOT_EVALUABLE", "direction": "UNKNOWN"}]}
    result = assemble_decision_event(**event)
    assert result["status"] == "NO_TRADE"
    assert result["reason"] == "NISON_ALIGNED_PASS_NOT_FOUND"


def test_nison_opposite_pass_or_same_direction_fail_blocks():
    opposite = base()
    opposite["nison_evidence"]["rows"] = [{"rule_id": "NISON_0001", "status": "PASS", "direction": "BEARISH"}]
    assert assemble_decision_event(**opposite)["reason"] == "NISON_CONTRADICTION"

    failed = base()
    failed["nison_evidence"]["rows"] = [{"rule_id": "NISON_0001", "status": "FAIL", "direction": "BULLISH"}]
    assert assemble_decision_event(**failed)["reason"] == "NISON_CONTRADICTION"


def test_nison_missing_or_non_authoritative_evidence_blocks():
    missing = base()
    missing["nison_evidence"] = {"confirmation": "CONFIRMED", "contradiction": False}
    assert assemble_decision_event(**missing)["reason"] == "NISON_EVIDENCE_NOT_AUTHORITATIVE"

    no_rows = base()
    no_rows["nison_evidence"] = {"authoritative": True, "confirmation": "CONFIRMED", "contradiction": False}
    assert assemble_decision_event(**no_rows)["reason"] == "NISON_RULE_ROWS_MISSING"


def test_risk_and_nison_failures_still_block_execution():
    a=base(); a["risk_evidence"]={"risk_status":"FAIL","stop_loss":"1.2700"}
    assert assemble_decision_event(**a)["status"]=="NO_TRADE"
    b=base(); b["nison_evidence"]={"confirmation":"CONTRADICTION","contradiction":True}
    assert assemble_decision_event(**b)["status"]=="NO_TRADE"

def test_tiz_absent_failed_or_not_evaluable_has_no_decision_effect():
    for evidence in (None, {}, {"process_gate":"FAIL"}, {"process_gate":"NOT_EVALUABLE"}, {"process_gate":"READY"}):
        event=base()
        event["tiz_evidence"]=evidence
        result=assemble_decision_event(**event)
        assert result["status"]=="EXECUTABLE"
        assert result["decision"]["decision"]["final"]=="BUY"
        assert result["audit"]["tiz_effect_on_eligibility"] is False

def test_missing_execution_inputs_fail_closed_and_2025_never_tunes():
    a=base(); a["entry_price"]=None
    r=assemble_decision_event(**a)
    assert r["status"]=="NOT_EXECUTABLE" and r["execution_plan"]["reason"]=="missing_entry_or_atr"
    b=base(); b["query_as_of"]="2025-12-31T23:00:00Z"
    assert assemble_decision_event(**b)["audit"]["oos_tuning"] is False


def test_assembler_rejects_2r_even_if_upstream_status_claims_pass():
    event = base()
    event["risk_evidence"] = {**event["risk_evidence"], "take_profit": 1.2780, "rr": 2.0}
    result = assemble_decision_event(**event)
    assert result["status"] == "NO_TRADE"
    assert result["reason"] == "CANONICAL_RR_BELOW_3R"


def test_assembler_rejects_risk_geometry_mismatch():
    event = base()
    event["risk_evidence"] = {**event["risk_evidence"], "rr": 4.0}
    result = assemble_decision_event(**event)
    assert result["status"] == "NO_TRADE"
    assert result["reason"] == "CANONICAL_RR_GEOMETRY_MISMATCH"


def test_assembler_rejects_risk_direction_conflict():
    event = base()
    event["risk_evidence"] = {**event["risk_evidence"], "direction": "SELL"}
    result = assemble_decision_event(**event)
    assert result["status"] == "NO_TRADE"
    assert result["reason"] == "CANONICAL_RISK_DIRECTIONAL_GEOMETRY_INVALID"
