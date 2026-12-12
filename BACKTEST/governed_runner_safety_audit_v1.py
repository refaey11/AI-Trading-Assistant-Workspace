"""Fail-closed audit for the legacy governed E2E runner.

This does not execute the legacy runner. It detects known unsafe defaults and
missing source bundles so the project cannot mistake a wiring smoke for a
valid Decision Brain historical run.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "BACKTEST" / "GOVERNED_E2E_RUNNER_V1.py"
REQUIRED_SOURCE_PATHS = {
    "h1": ROOT / "artifacts/raw/h1.csv",
    "market_state": ROOT / "artifacts/raw/market_state.csv",
    "mtf": ROOT / "artifacts/raw/mtf.csv",
    "murphy": ROOT / "artifacts/raw/murphy.csv",
    "nison": ROOT / "artifacts/raw/nison.csv",
    "historical_context": ROOT / "artifacts/raw/historical_context.csv",
    "historical_outcome": ROOT / "artifacts/raw/historical_outcome.csv",
}
FORBIDDEN_PATTERNS = {
    "zero_filled_mtf": 'out = {k: 0.0 for k in ["mtf_trend_score"',
    "unknown_trend_coerced_to_zero": '"UNKNOWN": 0.0',
    "hardcoded_account_equity": "equity=100000.0",
    "hardcoded_peak_equity": "peak_equity=100000.0",
    "hardcoded_loss_streak": "prior_loss_streak=0",
    "atr_derived_execution_plan": "d = 0.75 * atr",
    "fixed_rr_target_generation": "t = 3.0 * d",
}


def audit(root: Path = ROOT) -> dict:
    runner = root / "BACKTEST" / "GOVERNED_E2E_RUNNER_V1.py"
    source = runner.read_text(encoding="utf-8") if runner.exists() else ""
    unsafe = [name for name, token in FORBIDDEN_PATTERNS.items() if token in source]
    missing = [name for name, path in REQUIRED_SOURCE_PATHS.items()
               if not (root / path.relative_to(ROOT)).is_file()]
    return {
        "audit": "governed_e2e_runner_safety_audit_v1",
        "status": "NOT_ADMITTED" if unsafe or missing else "REVIEW_REQUIRED",
        "legacy_runner_executed": False,
        "unsafe_runner_patterns": unsafe,
        "missing_source_files": missing,
        "decision": "DO_NOT_RUN_AS_CANONICAL_DECISION_BRAIN" if unsafe or missing else "MANUAL_SOURCE_PROVENANCE_REVIEW_REQUIRED",
        "required_repairs": [
            "Remove all zero/default MTF values; missing fields must remain missing and fail closed.",
            "Use actual account/risk state; never hardcode equity, peak equity, or loss streak.",
            "Consume authoritative execution geometry; do not synthesize SL/TP inside the historical runner.",
            "Restore and verify all source files with hashes, timezone, producer lineage, and as-of freshness.",
            "Complete byte-level Nison 44-rule join and execute TIZ process-only boundary.",
            "Only then run the existing Gate 3C / Decision Brain path without modifying Brain V1 semantics.",
        ],
        "oos_2025_locked": True,
    }


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "NOT_ADMITTED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
