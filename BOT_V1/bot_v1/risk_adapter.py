from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from RUNTIME.RISK_ENGINE_INTEGRATION_V1.risk_engine_integration_v1 import evaluate_risk  # noqa: E402


def evaluate_candidate(candidate: Any, *, equity: float, peak_equity: float, prior_loss_streak: int = 0):
    result = evaluate_risk(
        equity=equity,
        entry=candidate.entry,
        stop_loss=candidate.stop_loss,
        take_profit=candidate.take_profit,
        atr=candidate.atr,
        prior_loss_streak=prior_loss_streak,
        peak_equity=peak_equity,
    )
    return {
        "risk_pass": result.risk_pass,
        "risk_percent": result.risk_percent,
        "rr": result.rr,
        "risk_engine_position_size_unconverted": result.position_size,
        "reason": result.reason,
        "stop_loss": result.stop_loss,
        "take_profit": result.take_profit,
    }
