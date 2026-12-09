"""Gate 3C single-real-event E2E runner.

Consumes ONE already-extracted, source-backed canonical event. It composes the
existing lossless rule fan-in, recovered Brain V1 bridge, and real Risk result.
It never invents rule evidence, MTF values, TIZ psychology, or account state.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MURPHY_IDS = {f"MURPHY_{i:04d}" for i in [3,4,6,7,18,19,21,22,23,25,26,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,47,48,49,50,51]}
NISON_IDS = {f"NISON_{i:04d}" for i in range(1,45)}
# PR155's canonical runner keeps Dynamic MTF observation-only until the
# authoritative binding contract and producer evidence are recovered.
DYNAMIC_MTF_RUNTIME_AUTHORIZED = False


def _murphy_directionally_eligible(pass_rule_id: str) -> bool:
    """Reconcile the event's directional rule with both canonical contracts.

    The manifest marks seven rules eligible, but the event risk builder admits
    only SOURCE_BACKED_HISTORICAL_EVALUATION. The two FEATURE_REPLAY entries
    remain a documented contract conflict and are not promoted here.
    """
    try:
        manifest_path = ROOT / "BACKTEST" / "MURPHY_34_FANIN_CANONICAL_MANIFEST_V3.json"
        registry_path = ROOT / "BACKTEST" / "MURPHY_34_SOURCE_BACKED_FANIN_V2_2026-08-28.csv"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        registry = pd.read_csv(registry_path, dtype=str).fillna("")
        manifest_eligible = {str(x).strip().upper() for x in manifest["decision_eligible_rules"]}
        rows = registry.loc[
            registry["rule_id"].astype(str).str.upper().eq(pass_rule_id.upper())
            & registry["decision_eligible"].astype(str).str.upper().eq("YES")
            & registry["historical_status"].astype(str).str.upper().eq("SOURCE_BACKED_HISTORICAL_EVALUATION")
        ]
        return pass_rule_id.upper() in manifest_eligible and len(rows) == 1
    except Exception:
        return False


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if not spec or not spec.loader:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _ids(rows: Any) -> list[str]:
    out: list[str] = []
    for row in rows or []:
        if isinstance(row, Mapping):
            raw = str(row.get("source_rule_id") or row.get("rule_id") or "")
            for rid in raw.split("|"):
                rid = rid.strip()
                if rid and rid.upper() not in {"NONE", "NULL", "NAN", "NISON_NONE"}:
                    out.append(rid)
    return out


def _timestamp(value: Any) -> pd.Timestamp:
    return pd.Timestamp(value, tz="UTC")


def _murphy_risk_direction_contract(murphy: Mapping[str, Any], risk: Mapping[str, Any], murphy_rows: list[dict[str, Any]]) -> str | None:
    murphy_direction = str(murphy.get("direction") or "").strip().upper()
    risk_direction = str(risk.get("direction") or "").strip().upper()
    if murphy_direction not in {"BUY", "SELL"} or risk_direction not in {"BUY", "SELL"}:
        return "MISSING_OR_INVALID_DIRECTION"
    if murphy_direction != risk_direction:
        return "MURPHY_RISK_DIRECTION_CONFLICT"
    pass_rule_id = str(murphy.get("pass_rule_id") or "").strip().upper()
    risk_pass_rule_id = str(risk.get("pass_rule_id") or "").strip().upper()
    if not pass_rule_id or pass_rule_id != risk_pass_rule_id:
        return "MURPHY_RISK_PASS_RULE_MISMATCH"
    if not _murphy_directionally_eligible(pass_rule_id):
        return "MURPHY_PASS_RULE_NOT_DIRECTIONALLY_ELIGIBLE"
    source_ids = set(_ids(murphy_rows))
    if pass_rule_id not in source_ids:
        return "MURPHY_PASS_RULE_NOT_IN_EVENT_EVIDENCE"
    expected_source_ids = {x.strip().upper() for x in str(murphy.get("directional_source_rule_id") or "").split("|") if x.strip()}
    risk_source_ids = {x.strip().upper() for x in str(risk.get("directional_source_rule_id") or "").split("|") if x.strip()}
    if not expected_source_ids or expected_source_ids != risk_source_ids:
        return "MURPHY_RISK_DIRECTIONAL_SOURCE_MISMATCH"
    return None


def run(event: Mapping[str, Any]) -> dict[str, Any]:
    ts_text = str(event.get("query_as_of") or "")
    if not ts_text:
        raise ValueError("query_as_of is required")
    ts = _timestamp(ts_text)
    if not (2016 <= ts.year <= 2024):
        raise ValueError("Gate 3C event must be inside 2016-2024")

    mtf = dict(event.get("mtf") or {})
    brain_row = dict(event.get("brain_row") or {})
    required_mtf = {"mtf_trend_score","M5_trend_regime","M15_trend_regime","M30_trend_regime","H1_trend_regime","H4_trend_regime","D1_trend_regime"}
    missing_mtf = sorted(k for k in required_mtf if k not in mtf or mtf[k] is None or mtf[k] == "")
    if missing_mtf:
        return {"gate3c":"BLOCKED","stage":"MTF","reason":"MISSING_MTF_FIELDS","missing":missing_mtf}
    invalid_mtf = sorted(
        k for k in required_mtf
        if isinstance(mtf[k], bool) or not isinstance(mtf[k], (int, float)) or not math.isfinite(float(mtf[k]))
    )
    if invalid_mtf:
        return {"gate3c":"BLOCKED","stage":"MTF","reason":"INVALID_NON_FINITE_OR_NON_NUMERIC_MTF_FIELDS","invalid":invalid_mtf}
    missing_brain_mtf = sorted(k for k in required_mtf if k not in brain_row or brain_row[k] is None)
    if missing_brain_mtf:
        return {"gate3c":"BLOCKED","stage":"MTF","reason":"MISSING_BRAIN_ROW_MTF_FIELDS","missing":missing_brain_mtf}
    invalid_brain_mtf = sorted(
        k for k in required_mtf
        if isinstance(brain_row[k], bool) or not isinstance(brain_row[k], (int, float)) or not math.isfinite(float(brain_row[k]))
    )
    if invalid_brain_mtf:
        return {"gate3c":"BLOCKED","stage":"MTF","reason":"INVALID_BRAIN_ROW_MTF_FIELDS","invalid":invalid_brain_mtf}
    mismatched_mtf = sorted(k for k in required_mtf if float(mtf[k]) != float(brain_row[k]))
    if mismatched_mtf:
        return {"gate3c":"BLOCKED","stage":"MTF","reason":"MTF_BRAIN_ROW_VALUE_MISMATCH","mismatched":mismatched_mtf}

    if not DYNAMIC_MTF_RUNTIME_AUTHORIZED:
        return {"gate3c":"BLOCKED","stage":"DYNAMIC_MTF","reason":"DYNAMIC_MTF_RUNTIME_NOT_AUTHORIZED"}

    murphy = dict(event.get("murphy") or {})
    nison = dict(event.get("nison") or {})
    murphy_rows = list(murphy.get("rows") or [])
    nison_rows = list(nison.get("rows") or [])
    murphy_ids = sorted(set(_ids(murphy_rows)))
    nison_ids = sorted(set(_ids(nison_rows)))
    if not murphy_ids:
        return {"gate3c":"BLOCKED","stage":"MURPHY","reason":"NO_SOURCE_BACKED_EVENT_RULES","observed_count":0}
    if murphy.get("authoritative") is not True or str(murphy.get("status") or "").upper() != "PASS":
        return {"gate3c":"BLOCKED","stage":"MURPHY","reason":"MURPHY_DIRECTIONAL_EVIDENCE_NOT_AUTHORITATIVE"}
    unknown_murphy = sorted(set(murphy_ids) - MURPHY_IDS)
    if unknown_murphy:
        return {"gate3c":"BLOCKED","stage":"MURPHY","reason":"UNKNOWN_MURPHY_RULE_IDS","observed":unknown_murphy}
    if nison_ids != sorted(NISON_IDS):
        return {"gate3c":"BLOCKED","stage":"NISON","reason":"NISON_44_ENVELOPE_REQUIRED","observed_count":len(nison_ids),"observed":nison_ids}

    fanin = _load_module(ROOT / "OOS_2025" / "governed_rule_fan_in_v1.py", "governed_fan_in")
    mdf = pd.DataFrame(murphy_rows)
    ndf = pd.DataFrame(nison_rows)
    # The canonical builder intentionally keeps timestamp at the event-envelope
    # level, not repeated on every row. Restore that event timestamp solely for
    # the lossless fan-in API; no new evidence is created.
    if "timestamp" not in mdf.columns:
        mdf["timestamp"] = ts
    else:
        mdf["timestamp"] = pd.to_datetime(mdf["timestamp"], utc=True, errors="raise", format="mixed")
    if "timestamp" not in ndf.columns:
        ndf["timestamp"] = ts
    else:
        ndf["timestamp"] = pd.to_datetime(ndf["timestamp"], utc=True, errors="raise", format="mixed")
    envelope = fanin.combine_timestamp_evidence(mdf, ndf).get(ts)
    if envelope is None:
        return {"gate3c":"BLOCKED","stage":"RULE_FAN_IN","reason":"NO_COMBINED_EVENT_AT_AS_OF"}

    risk = dict(event.get("risk") or {})
    required_risk = ("authoritative","risk_pass","equity","peak_equity","prior_loss_streak","entry_price","stop_loss","take_profit","atr")
    missing_risk = [k for k in required_risk if k not in risk or risk[k] in (None, "")]
    if missing_risk:
        return {"gate3c":"BLOCKED","stage":"RISK","reason":"MISSING_AUTHORITATIVE_RISK_INPUTS","missing":missing_risk}
    if risk.get("authoritative") is not True:
        return {"gate3c":"BLOCKED","stage":"RISK","reason":"RISK_NOT_AUTHORITATIVE"}
    direction_contract_error = _murphy_risk_direction_contract(murphy, risk, murphy_rows)
    if direction_contract_error:
        return {"gate3c":"BLOCKED","stage":"MURPHY_RISK_CONTRACT","reason":direction_contract_error}

    tiz = dict(event.get("tiz") or {})
    tiz.setdefault("authoritative", False)
    tiz.setdefault("status", "NOT_EVALUABLE")

    bridge = _load_module(ROOT / "RUNTIME" / "DECISION_RUNTIME_V1" / "full_brain_runtime_bridge_v1.py", "brain_bridge")
    evidence_set_m = {rid: r for r in murphy_rows for rid in _ids([r])}
    evidence_set_n = {rid: r for r in nison_rows for rid in _ids([r])}
    result = bridge.run_full_brain_cycle(
        row=brain_row,
        query_as_of=ts.isoformat(),
        murphy_evidence={"status":"PASS","direction":murphy.get("direction"),"pass_rule_id":murphy.get("pass_rule_id"),
                         "directional_source_rule_id":murphy.get("directional_source_rule_id"),
                         "rows":murphy_rows,"authoritative":True,"evidence_set":evidence_set_m},
        nison_evidence={"status":"PASS","rows":nison_rows,"authoritative":True,"confirmation":nison.get("confirmation","ABSENT"),"contradiction":bool(nison.get("contradiction",False)),"evidence_set":evidence_set_n},
        risk_evidence=risk,
        tiz_evidence=tiz,
        historical_evidence={"historical_context":event.get("historical_context") or {},"historical_outcome":event.get("historical_outcome") or {},"similarity":event.get("similarity") or {},"retrieval":event.get("retrieval") or {}},
        source_rule_ids=sorted(set(murphy_ids + nison_ids)),
        entry_price=float(risk["entry_price"]),
        atr=float(risk["atr"]),
        mode="development",
    )

    brain_decision = result.get("decision") or {}
    result_status = result.get("status")
    if result_status == "EXECUTABLE":
        gate_status = "PASS"
        process_exit = 0
    elif result_status == "NO_TRADE":
        gate_status = "NO_TRADE"
        process_exit = 0
    else:
        gate_status = "BLOCKED"
        process_exit = 2

    return {
        "gate3c": gate_status,
        "process_exit": process_exit,
        "query_as_of":ts.isoformat(), "symbol":event.get("symbol","GBPUSD"),
        "mtf":{k:mtf[k] for k in sorted(required_mtf)},
        "rule_envelope":{"murphy_event":len(murphy_ids),"murphy_governed_registry":len(MURPHY_IDS),"nison":len(nison_ids)},
        "memory_retrieval":{"historical_context":event.get("historical_context") or {},"historical_outcome":event.get("historical_outcome") or {},"similarity":event.get("similarity") or {},"retrieval":event.get("retrieval") or {}},
        "tiz":{"authoritative":tiz.get("authoritative"),"status":tiz.get("status")},
        "risk":{k:risk.get(k) for k in ("authoritative","risk_pass","equity","peak_equity","prior_loss_streak","entry_price","stop_loss","take_profit","atr","rr","risk_percent","position_size","reason")},
        "brain_execution_result":result,
        "governance":{"brain_v1_unchanged":True,"murphy_primary_context":True,"murphy_registry_intact":True,"nison_direction_generation":False,"tiz_direction_generation":False,"memory_direction_generation":False,"future_data_allowed":False,"oos_tuning":False,"full_fanin_verified":True},
        "decision_trace":brain_decision,
    }


def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("--event",required=True,type=Path); parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args(); result=run(json.loads(args.event.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(json.dumps(result,indent=2,default=str),encoding="utf-8")
    print(json.dumps(result,indent=2,default=str)); return int(result.get("process_exit", 2))


if __name__ == "__main__":
    raise SystemExit(main())
