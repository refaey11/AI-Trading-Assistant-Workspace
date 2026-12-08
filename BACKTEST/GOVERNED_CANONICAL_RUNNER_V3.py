from __future__ import annotations

"""Governed canonical runtime entry for 2016-2024.

Reuses existing Decision Brain V1, handoff and Risk boundaries. It does not
rebuild Murphy/Nison knowledge and never manufactures TIZ PASS or SL/TP.
All historical joins are point-in-time/as-of. 2025 is excluded at ingestion.
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compatibility.market_state_contract_adapter_v1 import normalize_market_state
from compatibility.dynamic_mtf_event_input_adapter_v1 import (
    evidence_for_event,
    normalize_dynamic_mtf_records,
)
from compatibility.dynamic_mtf_runtime_resolver_v1 import resolve_mtf_event
from market_pipeline.development_source_manifest_gate_v1 import validate_development_window_source
from market_pipeline.h1_backtest_manifest_gate_v1 import validate_official_h1_source
from market_pipeline.knowledge_alignment_gate_v1 import (
    derive_knowledge_alignment_from_nison_evidence,
    summarize_nison_evidence,
    trade_permission_gate,
)
BRAIN = ROOT / "RECOVERED_SOURCES/DECISION_BRAIN_V1/decision_brain.py"
HANDOFF = ROOT / "compatibility/knowledge_decision_handoff.py"
RISK = ROOT / "RUNTIME/RISK_ENGINE_INTEGRATION_V1/risk_engine_integration_v1.py"
ALLOWLIST = ROOT / "governance/DECISION_BRAIN_RULE_ALLOWLIST_V1.json"
TIZ_BOUNDARY = ROOT / "03_TIZ/TIZ_RUNTIME_BOUNDARY_RESOLUTION_V2.json"
MTF_REQUIRED_FIELDS = (
    "mtf_trend_score", "M5_trend_regime", "M15_trend_regime",
    "M30_trend_regime", "H1_trend_regime", "H4_trend_regime",
    "D1_trend_regime",
)
DYNAMIC_MTF_RUNTIME_AUTHORIZED = False  # Contract/source review is still open; resolver output is evidence-only.
MARKET_STATE_REQUIRED_FIELDS = {
    "timestamp", "close", "trend", "structure_event", "volume_state",
    "volatility_state", "location", "market_interpretation",
}


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if not spec or not spec.loader:
        raise RuntimeError(f"Unable to load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_csv(path: Path, required: set[str], chunksize: int | None = None, deduplicate_timestamp: bool = True) -> pd.DataFrame:
    if chunksize:
        parts = []
        for part in pd.read_csv(path, chunksize=chunksize, low_memory=False):
            missing = sorted(required - set(part.columns))
            if missing:
                raise ValueError(f"{path}: missing {missing}")
            parts.append(part)
        df = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=sorted(required))
    else:
        df = pd.read_csv(path, low_memory=False)
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"{path}: missing {missing}")
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce", format="mixed")
    if df["timestamp"].isna().any():
        raise ValueError(f"{path}: invalid timestamp")
    df = df.sort_values("timestamp")
    if deduplicate_timestamp:
        df = df.drop_duplicates("timestamp", keep="last")
    return df.reset_index(drop=True)


def asof_join(left: pd.DataFrame, right: pd.DataFrame, suffix: str) -> pd.DataFrame:
    if right.empty:
        return left.copy()
    cols = [c for c in right.columns if c != "timestamp"]
    r = right[["timestamp", *cols]].sort_values("timestamp").drop_duplicates("timestamp", keep="last")
    return pd.merge_asof(left.sort_values("timestamp"), r, on="timestamp", direction="backward", allow_exact_matches=True, suffixes=("", suffix))


def norm_direction(value: Any) -> str | None:
    s = str(value or "").strip().upper()
    return {"BUY": "BULLISH", "BULL": "BULLISH", "BULLISH": "BULLISH", "SELL": "BEARISH", "BEAR": "BEARISH", "BEARISH": "BEARISH"}.get(s)


def aggregate_rule_frame(df: pd.DataFrame, rule_col: str, status_col: str = "status", direction_col: str = "direction") -> pd.DataFrame:
    rows = []
    for ts, g in df.groupby("timestamp", sort=True):
        passed = g[g[status_col].astype(str).str.upper().eq("PASS")]
        dirs = {d for d in (norm_direction(x) for x in passed[direction_col]) if d}
        direction = next(iter(dirs)) if len(dirs) == 1 else ("CONFLICTED" if len(dirs) > 1 else "ABSENT")
        rows.append({"timestamp": ts, "direction": direction, "rule_ids": "|".join(sorted(set(str(x) for x in g[rule_col].dropna()))), "rule_count": int(g[rule_col].nunique())})
    return pd.DataFrame(rows)


def source_snapshot(path: Path, label: str) -> dict[str, Any]:
    files = [p for p in path.rglob("*") if p.is_file()] if path.exists() else []
    data_files = [p for p in files if p.suffix.lower() in {".csv", ".json", ".parquet", ".txt"}]
    return {"source": label, "status": "CONNECTED_GOVERNED_SNAPSHOT" if data_files else "NOT_EVALUABLE", "artifact_count": len(data_files), "direction": None, "final_trade_decision": None}


def first_value(row: pd.Series, aliases: list[str]):
    for key in aliases:
        if key in row.index and pd.notna(row[key]):
            return row[key]
    return None


def brain_row(row: pd.Series) -> dict[str, Any]:
    """Pass through only producer-serialized numeric MTF contract fields."""
    out = {"volume_available": False}
    for field in MTF_REQUIRED_FIELDS:
        value = row.get(field)
        if value is not None and pd.notna(value):
            out[field] = float(value)
    # Volume remains unavailable until its source lineage is explicitly joined.
    for tf in ("M5", "M15", "M30", "H1", "H4", "D1"):
        out[f"{tf}_volume_regime"] = 0.0
    return out


def run(args) -> dict[str, Any]:
    # Validate authorization and artifact integrity before reading any H1 rows.
    validate_official_h1_source(args.h1)
    for source_label, source_path in (
        ("market", args.market),
        ("mtf", args.mtf),
        ("murphy", args.murphy),
        ("nison", args.nison),
        ("historical_context", args.historical_context),
        ("historical_outcome", args.historical_outcome),
    ):
        validate_development_window_source(source_path, source_label)
    dynamic_mtf_path = getattr(args, "dynamic_mtf", None)
    if dynamic_mtf_path is not None:
        validate_development_window_source(dynamic_mtf_path, "dynamic_mtf")

    bars = read_csv(args.h1, {"timestamp", "open", "high", "low", "close"})
    bars = bars[(bars.timestamp.dt.year >= 2016) & (bars.timestamp.dt.year <= 2024)].copy()
    if bars.empty:
        raise ValueError("No 2016-2024 H1 bars available")

    market = read_csv(
        args.market, MARKET_STATE_REQUIRED_FIELDS, deduplicate_timestamp=False
    )
    if market["timestamp"].duplicated().any():
        raise ValueError("MARKET_STATE_DUPLICATE_TIMESTAMP")
    market_results = [
        normalize_market_state(record)
        for record in market.to_dict(orient="records")
    ]
    market["market_state_status"] = [result.status for result in market_results]

    mtf = read_csv(
        args.mtf, {"timestamp", *MTF_REQUIRED_FIELDS}, deduplicate_timestamp=False
    )
    if mtf["timestamp"].duplicated().any():
        raise ValueError("MTF_SOURCE_DUPLICATE_TIMESTAMP")
    for field in MTF_REQUIRED_FIELDS:
        numeric = pd.to_numeric(mtf[field], errors="coerce")
        if numeric.isna().any():
            raise ValueError(f"MTF_SOURCE_NOT_CANONICAL_NUMERIC:{field}")
        mtf[field] = numeric
    murphy = read_csv(args.murphy, {"timestamp", "status", "direction", "source_rule_id"}, deduplicate_timestamp=False)
    nison = read_csv(args.nison, {"timestamp", "status", "direction", "rule_id"}, chunksize=400000, deduplicate_timestamp=False)
    hc = read_csv(args.historical_context, {"timestamp", "context_signature"})
    ho = read_csv(args.historical_outcome, {"timestamp", "context_signature"})

    dynamic_mtf_index = {}
    if dynamic_mtf_path is not None:
        dynamic_mtf = pd.read_csv(dynamic_mtf_path, low_memory=False)
        dynamic_required = {
            "event_timestamp", "available_at", "timeframe", "context_complete",
            "structure_complete", "setup_complete", "confirmation_complete",
            "contradicted", "risk_feasible", "alignment_state",
        }
        missing_dynamic = sorted(dynamic_required - set(dynamic_mtf.columns))
        if missing_dynamic:
            raise ValueError(f"DYNAMIC_MTF_REQUIRED_FIELDS_MISSING:{missing_dynamic}")
        for timestamp_field in ("event_timestamp", "available_at"):
            dynamic_mtf[timestamp_field] = pd.to_datetime(
                dynamic_mtf[timestamp_field], utc=True, errors="coerce", format="mixed"
            )
            if dynamic_mtf[timestamp_field].isna().any():
                raise ValueError(f"DYNAMIC_MTF_INVALID_TIMESTAMP:{timestamp_field}")
        dynamic_mtf_index = normalize_dynamic_mtf_records(
            dynamic_mtf.to_dict(orient="records")
        )

    allow = json.loads(ALLOWLIST.read_text(encoding="utf-8"))
    murphy_allowed = set(allow["verified_runtime"]["MURPHY"])
    nison_allowed = set(allow["verified_runtime"]["NISON"])
    murphy_ids = {x for v in murphy.source_rule_id.dropna() for x in str(v).split("|") if x}
    nison_ids = set(nison.rule_id.dropna().astype(str))
    blocked = {x["rule_id"] for x in allow.get("explicitly_blocked", [])}
    unknown_m = sorted(murphy_ids - murphy_allowed)
    unknown_n = sorted(nison_ids - nison_allowed)
    blocked_m = sorted(murphy_ids & blocked)
    if unknown_m or unknown_n or blocked_m:
        raise ValueError(json.dumps({"unknown_murphy": unknown_m, "unknown_nison": unknown_n, "blocked_murphy": blocked_m}))

    m = aggregate_rule_frame(murphy, "source_rule_id")
    nison_rows = []
    for ts, group in nison.groupby("timestamp", sort=True):
        summary = summarize_nison_evidence(group.to_dict(orient="records"))
        nison_rows.append({
            "timestamp": ts,
            "nison_pass_directions": "|".join(summary["pass_directions"]),
            "nison_fail_directions": "|".join(summary["fail_directions"]),
            "nison_not_evaluable_count": summary["not_evaluable_count"],
            "nison_unknown_direction_count": summary["unknown_direction_count"],
            "nison_rule_ids": "|".join(summary["rule_ids"]),
            "nison_rule_count": summary["rule_count"],
            "nison_record_count": summary["record_count"],
        })
    n = pd.DataFrame(nison_rows)
    joined = bars[["timestamp", "open", "high", "low", "close"]].copy()
    joined = asof_join(joined, market, "_market")
    joined = asof_join(joined, mtf, "_mtf")
    joined = asof_join(joined, m.rename(columns={"direction": "murphy_direction", "rule_ids": "murphy_rule_ids", "rule_count": "murphy_rule_count"}), "_murphy")
    joined = asof_join(joined, n, "_nison")
    joined = asof_join(joined, hc[["timestamp", "context_signature"]].rename(columns={"context_signature": "historical_context_signature"}), "_hc")
    joined = asof_join(joined, ho[["timestamp", "context_signature"]].rename(columns={"context_signature": "historical_outcome_signature"}), "_ho")
    joined["mtf_input_status"] = joined[list(MTF_REQUIRED_FIELDS)].notna().all(axis=1).map(
        {True: "PASS", False: "NOT_EVALUABLE"}
    )

    brain = load_module(BRAIN, "decision_brain_v1")
    handoff = load_module(HANDOFF, "knowledge_decision_handoff")
    risk = load_module(RISK, "risk_engine")
    tiz_boundary = json.loads(TIZ_BOUNDARY.read_text(encoding="utf-8"))
    sim_meta = source_snapshot(args.similarity, "Similarity V2")
    ret_meta = source_snapshot(args.retrieval, "Context-Aware Retrieval V2")

    events = []
    for _, row in joined.iterrows():
        ts = row.timestamp
        murphy_dir = row.get("murphy_direction")
        nison_pass_directions = row.get("nison_pass_directions")
        nison_fail_directions = row.get("nison_fail_directions")
        alignment = derive_knowledge_alignment_from_nison_evidence(
            murphy_dir, nison_pass_directions, nison_fail_directions
        )
        nison_contradiction = alignment == "NISON_CONTRADICTION"
        dynamic_mtf_result = resolve_mtf_event(
            timeframe_evidence=evidence_for_event(dynamic_mtf_index, ts)
        )
        evidence_bundle = {
            "h1": {"status": "CONNECTED", "timestamp": ts.isoformat()},
            "market_state": {
                "status": "CONNECTED" if row.get("market_state_status") == "PASS" else "NOT_EVALUABLE",
                "direction": None,
                "volume_status": "NOT_EVALUABLE_UNTIL_GOVERNED_VOLUME_JOIN",
            },
            "mtf_source": {
                "status": row.get("mtf_input_status", "NOT_EVALUABLE"),
                "required_fields": list(MTF_REQUIRED_FIELDS),
                "categorical_translation": False,
                "imputation": False,
            },
            "market_structure": {"status": "CONNECTED_OR_UNRESOLVED", "direction": None},
            "dynamic_mtf": {
                "status": dynamic_mtf_result.status,
                "runtime_authorized": DYNAMIC_MTF_RUNTIME_AUTHORIZED,
                "alignment_state": dynamic_mtf_result.alignment_state,
                "selected_execution_timeframe": dynamic_mtf_result.selected_execution_timeframe,
                "context_timeframes_used": list(dynamic_mtf_result.context_timeframes_used),
                "confirmation_timeframes_used": list(dynamic_mtf_result.confirmation_timeframes_used),
                "setup_timeframe": dynamic_mtf_result.setup_timeframe,
                "macro_timeframe": dynamic_mtf_result.macro_timeframe,
                "selection_reasons": list(dynamic_mtf_result.selection_reasons),
                "rejected_candidate_reasons": list(dynamic_mtf_result.rejected_candidate_reasons),
                "evidence_trace": list(dynamic_mtf_result.evidence_trace),
                "final_trade_decision": None,
            },
            "murphy": {"status": "CONNECTED", "direction": murphy_dir, "rule_ids": row.get("murphy_rule_ids")},
            "nison": {"status": "CONNECTED" if pd.notna(row.get("nison_record_count")) else "NOT_EVALUABLE", "pass_directions": nison_pass_directions, "fail_directions": nison_fail_directions, "not_evaluable_count": row.get("nison_not_evaluable_count"), "contradiction": nison_contradiction, "direction_generated": False},
            "historical_context": {"status": "CONNECTED" if pd.notna(row.get("historical_context_signature")) else "NOT_EVALUABLE", "context_signature": row.get("historical_context_signature")},
            "historical_outcome": {"status": "CONNECTED" if pd.notna(row.get("historical_outcome_signature")) else "NOT_EVALUABLE", "context_signature": row.get("historical_outcome_signature")},
            "similarity": sim_meta,
            "context_aware_retrieval": ret_meta,
            "tiz": {"status": "NOT_EVALUABLE", "direction": None, "final_trade_decision": None, "boundary": tiz_boundary["status"]},
        }
        h = handoff.build_handoff(
            brain_row(row),
            {
                "alignment_state": alignment,
                "candidate_direction": str(murphy_dir or "neutral").lower(),
                "contradiction_gate": "FAIL" if nison_contradiction else "PASS",
                "process_gate": "NOT_EVALUABLE",
                "book_evidence_status": "CONNECTED",
                "market_evidence_status": "CONNECTED" if row.get("market_state_status") == "PASS" else "NOT_EVALUABLE",
                "similarity_record_count": sim_meta["artifact_count"],
                "evidence_bundle": evidence_bundle,
            },
            similarity=sim_meta,
        )
        assessment = brain.assess(h["decision_brain_row"], similarity=sim_meta)

        entry = float(row["close"])
        stop = first_value(row, ["stop_loss", "sl", "execution_stop_loss"])
        target = first_value(row, ["take_profit", "tp", "execution_take_profit"])
        atr = first_value(row, ["atr", "ATR", "execution_atr"])
        equity = first_value(row, ["equity", "account_equity", "execution_equity"])
        peak = first_value(row, ["peak_equity", "account_peak_equity", "execution_peak_equity"])
        streak = first_value(row, ["prior_loss_streak", "loss_streak", "execution_loss_streak"])
        risk_status = "NOT_EVALUABLE"
        risk_reason = "MISSING_UPSTREAM_EXECUTION_INPUT"
        risk_size = None
        if all(x is not None for x in (equity, peak, streak, stop, target, atr)):
            rr = risk.evaluate_risk(equity=float(equity), entry=entry, stop_loss=float(stop), take_profit=float(target), atr=float(atr), prior_loss_streak=int(streak), peak_equity=float(peak))
            risk_status = "PASS" if rr.risk_pass else "FAIL"
            risk_reason = rr.reason
            risk_size = rr.position_size

        permission_reasons = list(assessment.no_trade_reasons)
        if row.get("market_state_status") != "PASS":
            permission_reasons.append("Market State source contract is not evaluable.")
        if row.get("mtf_input_status") != "PASS":
            permission_reasons.append("Source-backed MTF features are unavailable for this event.")
        if dynamic_mtf_result.status != "PASS":
            permission_reasons.append("Dynamic MTF event-level evidence is not evaluable.")
        if dynamic_mtf_result.alignment_state != "ALIGNED":
            permission_reasons.append("Dynamic MTF alignment is not explicitly ALIGNED.")
        if not DYNAMIC_MTF_RUNTIME_AUTHORIZED:
            permission_reasons.append("Dynamic MTF runtime is blocked pending authoritative binding-contract recovery and compatibility approval.")
        trade_allowed = trade_permission_gate(
            risk_pass=risk_status == "PASS",
            handoff_abstain=h["gates"]["abstain"],
            alignment_state=alignment,
            no_trade_reasons=permission_reasons,
        )
        events.append({
            "timestamp": ts,
            "murphy_direction": murphy_dir,
            "nison_confirmation": nison_pass_directions,  # Backward-compatible alias for PASS-only evidence.
            "nison_pass_directions": nison_pass_directions,
            "nison_fail_directions": nison_fail_directions,
            "nison_record_count": row.get("nison_record_count"),
            "nison_contradiction": nison_contradiction,
            "market_state_status": row.get("market_state_status", "NOT_EVALUABLE"),
            "mtf_input_status": row.get("mtf_input_status", "NOT_EVALUABLE"),
            "dynamic_mtf_status": "RESOLVED_NOT_AUTHORIZED" if dynamic_mtf_result.status == "PASS" else dynamic_mtf_result.status,
            "dynamic_mtf_resolver_status": dynamic_mtf_result.status,
            "dynamic_mtf_permission_status": "BLOCKED_CONTRACT_REVIEW" if not DYNAMIC_MTF_RUNTIME_AUTHORIZED else "AUTHORIZED",
            "dynamic_mtf_alignment": dynamic_mtf_result.alignment_state,
            "dynamic_mtf_execution_timeframe": dynamic_mtf_result.selected_execution_timeframe,
            "dynamic_mtf_roles": {
                "macro": dynamic_mtf_result.macro_timeframe,
                "setup": dynamic_mtf_result.setup_timeframe,
                "execution": dynamic_mtf_result.selected_execution_timeframe,
            },
            "historical_context_asof": pd.notna(row.get("historical_context_signature")),
            "historical_outcome_asof": pd.notna(row.get("historical_outcome_signature")),
            "similarity_status": sim_meta["status"],
            "retrieval_status": ret_meta["status"],
            "handoff_routing": h["routing"],
            "handoff_abstain": h["gates"]["abstain"],
            "brain_bias": assessment.directional_bias,
            "brain_confidence": assessment.confidence,
            "tiz_status": "NOT_EVALUABLE",
            "risk_status": risk_status,
            "risk_reason": risk_reason,
            "position_size": risk_size,
            "trade_allowed": trade_allowed,
            "2025_locked": True,
        })

    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    ev = pd.DataFrame(events)
    ev.to_csv(out / "decision_events_2016_2024.csv", index=False)
    manifest = {
        "status": "CANONICAL_GOVERNED_RUNNER_V3_COMPILED",
        "window": "2016-2024",
        "2025_locked": True,
        "murphy_observed_rule_count": len(murphy_ids),
        "nison_observed_rule_count": len(nison_ids),
        "similarity": sim_meta,
        "retrieval": ret_meta,
        "dynamic_mtf": {
            "status": "CONNECTED" if dynamic_mtf_path is not None else "NOT_SUPPLIED",
            "source_path": str(dynamic_mtf_path) if dynamic_mtf_path is not None else None,
            "event_resolver": "EXISTING_RESOLVER_V1",
            "runtime_authorized": DYNAMIC_MTF_RUNTIME_AUTHORIZED,
            "direction_generated": False,
        },
        "tiz": {"status": "NOT_EVALUABLE", "hardcoded_pass": False, "boundary": tiz_boundary["status"]},
        "risk": {"hardcoded_pass": False, "synthetic_sl_tp": False, "real_upstream_inputs_required": True},
        "decision_brain_v1_source_unchanged": True,
        "memory_or_retrieval_generated_direction": False,
        "events": int(len(ev)),
        "trade_allowed_events": int(ev["trade_allowed"].sum()) if not ev.empty else 0,
    }
    (out / "canonical_e2e_manifest_v3.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    print(json.dumps(manifest, indent=2, default=str))


def main() -> None:
    p = argparse.ArgumentParser()
    for name in ("h1", "market", "mtf", "murphy", "nison", "historical-context", "historical-outcome", "similarity", "retrieval", "output-dir"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--dynamic-mtf", required=False, type=Path)
    run(p.parse_args())


if __name__ == "__main__":
    main()
