from __future__ import annotations

import json
from pathlib import Path


class RiskStateStore:
    """Local high-water mark and loss-streak state; never commits account data."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self, current_equity: float) -> dict:
        if current_equity <= 0:
            raise ValueError("INVALID_CURRENT_EQUITY")
        if not self.path.exists():
            state = {"peak_equity": current_equity, "prior_loss_streak": 0, "version": 1}
            self.save(state)
            return state
        state = json.loads(self.path.read_text(encoding="utf-8"))
        if state.get("version") != 1 or float(state.get("peak_equity", 0)) <= 0:
            raise ValueError("RISK_STATE_INVALID_OR_UNSUPPORTED")
        state["peak_equity"] = max(float(state["peak_equity"]), current_equity)
        streak = state.get("prior_loss_streak")
        if not isinstance(streak, int) or streak < 0:
            raise ValueError("RISK_STATE_LOSS_STREAK_INVALID")
        self.save(state)
        return state

    def record_closed_trade(self, state: dict, net_pnl: float, closing_equity: float) -> dict:
        if closing_equity <= 0:
            raise ValueError("INVALID_CLOSING_EQUITY")
        updated = dict(state)
        updated["prior_loss_streak"] = int(updated["prior_loss_streak"]) + 1 if net_pnl < 0 else 0
        updated["peak_equity"] = max(float(updated["peak_equity"]), closing_equity)
        self.save(updated)
        return updated

    def save(self, state: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(json.dumps(state, indent=2), encoding="utf-8")
        temporary.replace(self.path)
