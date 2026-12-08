from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if not spec or not spec.loader:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _csv_files(root: Path) -> list[Path]:
    return sorted(root.rglob("*.csv")) if root.exists() else []


def _find_murphy(root: Path) -> Path:
    candidates: list[tuple[int, Path]] = []
    for p in _csv_files(root):
        try:
            cols = set(pd.read_csv(p, nrows=0).columns)
        except Exception:
            continue
        if {"timestamp", "direction", "status", "source_rule_id", "pass_rule_id"}.issubset(cols):
            score = sum(k in p.name.upper() for k in ("MURPHY", "HISTORICAL", "FANIN", "EVIDENCE"))
            candidates.append((score, p))
    if not candidates:
        raise FileNotFoundError(f"No Murphy CSV with timestamp+direction under {root}")
    candidates.sort(key=lambda x: (-x[0], str(x[1])))
    return candidates[0][1]


def _rows_at(path: Path, ts: pd.Timestamp) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "timestamp" not in df.columns:
        raise ValueError(f"{path}: missing timestamp")
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="raise", format="mixed")
    return df.loc[df["timestamp"].eq(ts)].copy()


def _directional_rule_allowlist(registry_path: Path) -> set[str]:
    registry = pd.read_csv(registry_path, dtype=str).fillna("")
    required = {"rule_id", "historical_status", "decision_eligible"}
    if not required.issubset(registry.columns):
        raise ValueError(f"{registry_path}: Murphy eligibility registry schema mismatch")
    eligible = registry.loc[
        registry["decision_eligible"].astype(str).str.upper().str.strip().eq("YES")
        & registry["historical_status"].astype(str).str.upper().str.strip().eq("SOURCE_BACKED_HISTORICAL_EVALUATION"),
        "rule_id",
    ]
    return {str(value).strip().upper() for value in eligible if str(value).strip()}


def _one_directional_murphy_row(path: Path, ts: pd.Timestamp, registry_path: Path | None = None) -> pd.Series:
    part = _rows_at(path, ts)
    if part.empty:
        raise ValueError(f"{path}: no Murphy evidence at {ts.isoformat()}")
    required = {"status", "direction", "source_rule_id", "pass_rule_id"}
    if not required.issubset(part.columns):
        raise ValueError(f"{path}: Murphy directional evidence missing {sorted(required - set(part.columns))}")
    registry = registry_path or (ROOT / "BACKTEST" / "MURPHY_34_SOURCE_BACKED_FANIN_V2_2026-08-28.csv")
    allowed = _directional_rule_allowlist(registry)
    status = part["status"].astype(str).str.upper().str.strip()
    direction = part["direction"].astype(str).str.upper().str.strip()
    candidates = part.loc[status.eq("PASS") & direction.isin({"BUY", "SELL", "BULLISH", "BEARISH"})].copy()
    if candidates.empty:
        raise ValueError(f"{path}: no directional PASS row at {ts.isoformat()}")
    candidates["_pass_rule_id"] = candidates["pass_rule_id"].astype(str).str.strip().str.upper()
    candidates["_source_rule_ids"] = candidates["source_rule_id"].astype(str).str.upper()
    candidates = candidates.loc[
        candidates["_pass_rule_id"].isin(allowed)
        & candidates.apply(lambda row: row["_pass_rule_id"] in {x.strip() for x in row["_source_rule_ids"].split("|")}, axis=1)
    ].copy()
    if len(candidates) != 1:
        raise ValueError(
            f"{path}: expected exactly one registry-eligible directional PASS row at {ts.isoformat()}, "
            f"observed={len(candidates)}"
        )
    return candidates.iloc[0].drop(labels=["_pass_rule_id", "_source_rule_ids"])


def _scalar(row: pd.Series, names: tuple[str, ...], label: str) -> float:
    for name in names:
        if name in row.index and pd.notna(row[name]) and str(row[name]).strip() != "":
            return float(row[name])
    raise ValueError(f"missing {label}; tried {names}")


def build(*, timestamp: str, h1: Path, market_state: Path, murphy_root: Path, output: Path,
          equity: float = 10000.0, peak_equity: float = 10000.0,
          prior_loss_streak: int = 0) -> dict:
    ts = pd.Timestamp(timestamp, tz="UTC")
    if not (2016 <= ts.year <= 2024):
        raise ValueError("Gate 3C risk evidence is restricted to 2016-2024")
    if equity <= 0 or peak_equity <= 0 or prior_loss_streak < 0:
        raise ValueError("invalid evaluation account bootstrap")

    h1_rows = _rows_at(h1, ts)
    market_rows = _rows_at(market_state, ts)
    if len(h1_rows) != 1:
        raise ValueError(f"{h1}: expected exactly one row at {ts.isoformat()}, observed={len(h1_rows)}")
    if len(market_rows) != 1:
        raise ValueError(f"{market_state}: expected exactly one row at {ts.isoformat()}, observed={len(market_rows)}")
    h1_row = h1_rows.iloc[0]
    market_row = market_rows.iloc[0]
    murphy_path = _find_murphy(murphy_root)
    murphy_row = _one_directional_murphy_row(murphy_path, ts)

    direction = str(murphy_row.get("direction") or "").upper()
    if direction == "BULLISH":
        direction = "BUY"
    elif direction == "BEARISH":
        direction = "SELL"
    if direction not in {"BUY", "SELL"}:
        raise ValueError(f"INVALID_DIRECTION:{direction}")

    entry = _scalar(h1_row, ("entry_price", "close"), "entry_price")
    atr = _scalar(market_row, ("atr", "atr20", "H1_atr"), "atr")

    frozen = _load(ROOT / "OOS_2025" / "frozen_candidate_risk_profile_v1.py", "frozen_candidate_risk")
    canonical = _load(ROOT / "RUNTIME" / "RISK_ENGINE_INTEGRATION_V1" / "risk_engine_integration_v1.py", "canonical_risk")

    frozen_result = frozen.evaluate_frozen_candidate_risk(direction=direction, equity=equity, peak_equity=peak_equity,
                                                          entry=entry, atr=atr, prior_loss_streak=prior_loss_streak)
    if not frozen_result.risk_pass:
        raise ValueError(f"FROZEN_CANDIDATE_RISK_BLOCKED:{frozen_result.reason}")

    # Preserve the frozen candidate's risk budget and 0.75 ATR stop only.
    # The canonical Risk Engine owns the hard RR>=3.0 gate and final sizing.
    stop_loss = float(frozen_result.stop_loss)
    stop_distance = abs(entry - stop_loss)
    if stop_distance <= 0:
        raise ValueError("FROZEN_CANDIDATE_STOP_DISTANCE_INVALID")
    reward_distance = 3.0 * stop_distance
    take_profit = entry + reward_distance if direction == "BUY" else entry - reward_distance
    canonical_result = canonical.evaluate_risk(
        equity=equity, entry=entry, stop_loss=stop_loss, take_profit=take_profit,
        atr=atr, prior_loss_streak=prior_loss_streak, peak_equity=peak_equity,
        risk_budget_pct=frozen_result.risk_percent)
    if not canonical_result.risk_pass:
        raise ValueError(f"CANONICAL_RISK_ENGINE_BLOCKED:{canonical_result.reason}")

    fields = {
        "timestamp": ts.isoformat(), "direction": direction,
        "pass_rule_id": str(murphy_row["pass_rule_id"]).strip().upper(),
        "directional_source_rule_id": str(murphy_row["source_rule_id"]).strip(),
        "equity": equity,
        "peak_equity": peak_equity, "prior_loss_streak": prior_loss_streak,
        "entry_price": entry, "atr": atr, "risk_percent": frozen_result.risk_percent,
        "stop_loss": canonical_result.stop_loss, "take_profit": canonical_result.take_profit,
        "position_size": canonical_result.position_size, "risk_pass": True,
        "risk_money": equity * frozen_result.risk_percent, "rr": canonical_result.rr,
        "risk_budget_locked": True, "stop_mode": "structure", "authoritative": True,
        "authority_scope": "evaluation_single_event",
        "account_state_source": "explicit_single_event_evaluation_bootstrap",
        "risk_profile_source": "OOS_2025/frozen_candidate_risk_profile_v1.py",
        "canonical_risk_engine_source": "RUNTIME/RISK_ENGINE_INTEGRATION_V1/risk_engine_integration_v1.py",
        "frozen_candidate_contract": "0.75_ATR_stop_and_risk_budget_only;_canonical_3R_target",
    }
    if canonical_result.rr is None or canonical_result.rr < 3.0 - 1e-12:
        raise ValueError("CANONICAL_RR_BELOW_3R")

    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([fields]).to_csv(output, index=False)
    return {"status": "PASS", "timestamp": ts.isoformat(), "direction": direction,
            "risk_percent": frozen_result.risk_percent, "stop_loss": canonical_result.stop_loss,
            "take_profit": canonical_result.take_profit, "position_size": canonical_result.position_size,
            "rr": canonical_result.rr,
            "authority_scope": "evaluation_single_event"}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--timestamp", required=True)
    p.add_argument("--h1", required=True, type=Path)
    p.add_argument("--market-state", required=True, type=Path)
    p.add_argument("--murphy-root", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--equity", type=float, default=10000.0)
    p.add_argument("--peak-equity", type=float, default=10000.0)
    p.add_argument("--prior-loss-streak", type=int, default=0)
    a = p.parse_args()
    report = build(timestamp=a.timestamp, h1=a.h1, market_state=a.market_state, murphy_root=a.murphy_root,
                   output=a.output, equity=a.equity, peak_equity=a.peak_equity,
                   prior_loss_streak=a.prior_loss_streak)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
