from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import pandas as pd


TIMEFRAMES = {
    "M5": "TIMEFRAME_M5",
    "M15": "TIMEFRAME_M15",
    "M30": "TIMEFRAME_M30",
    "H1": "TIMEFRAME_H1",
    "H4": "TIMEFRAME_H4",
    "D1": "TIMEFRAME_D1",
}


@dataclass(frozen=True)
class MarketSnapshot:
    symbol: str
    timeframe: str
    bars: pd.DataFrame
    captured_at_utc: datetime
    source: str = "METATRADER5_TERMINAL"


class MT5ReadOnlyFeed:
    """Read-only adapter. Deliberately exposes no order/position mutation methods."""

    def __init__(self, mt5_module: Any | None = None) -> None:
        if mt5_module is None:
            try:
                import MetaTrader5 as mt5_module  # type: ignore[no-redef]
            except ImportError as exc:
                raise RuntimeError("MetaTrader5 package is required on the MT5 Windows host") from exc
        self.mt5 = mt5_module
        self.connected = False

    def connect(self) -> dict[str, Any]:
        if not self.mt5.initialize():
            raise RuntimeError(f"MT5_INITIALIZE_FAILED:{self.mt5.last_error()}")
        terminal = self.mt5.terminal_info()
        account = self.mt5.account_info()
        if terminal is None or account is None:
            self.mt5.shutdown()
            raise RuntimeError("MT5_TERMINAL_OR_ACCOUNT_INFO_UNAVAILABLE")
        self.connected = True
        return {
            "terminal_connected": bool(getattr(terminal, "connected", False)),
            "trade_allowed": bool(getattr(terminal, "trade_allowed", False)),
            "account_trade_allowed": bool(getattr(account, "trade_allowed", False)),
            "server": str(getattr(account, "server", "")),
            "currency": str(getattr(account, "currency", "")),
            "company": str(getattr(terminal, "company", "")),
            "read_only_mode": True,
        }

    def fetch_completed_bars(self, symbol: str, timeframe: str, count: int) -> MarketSnapshot:
        if not self.connected:
            raise RuntimeError("MT5_NOT_CONNECTED")
        if timeframe not in TIMEFRAMES:
            raise ValueError(f"UNSUPPORTED_TIMEFRAME:{timeframe}")
        if count < 250:
            raise ValueError("INSUFFICIENT_REQUESTED_HISTORY:minimum_250_bars")
        tf = getattr(self.mt5, TIMEFRAMES[timeframe], None)
        if tf is None:
            raise RuntimeError(f"MT5_TIMEFRAME_CONSTANT_MISSING:{timeframe}")
        if not self.mt5.symbol_select(symbol, True):
            raise RuntimeError(f"MT5_SYMBOL_UNAVAILABLE:{symbol}")
        # start_pos=1 excludes the currently forming candle.
        raw = self.mt5.copy_rates_from_pos(symbol, tf, 1, count)
        if raw is None or len(raw) < 250:
            raise RuntimeError(f"INSUFFICIENT_MT5_BARS:{symbol}:{timeframe}")
        frame = pd.DataFrame(raw)
        required = {"time", "open", "high", "low", "close", "tick_volume", "spread"}
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f"MT5_SCHEMA_MISSING:{sorted(missing)}")
        frame["timestamp"] = pd.to_datetime(frame["time"], unit="s", utc=True)
        frame = frame.rename(columns={"tick_volume": "tick_volume"})
        frame = frame[["timestamp", "open", "high", "low", "close", "tick_volume", "spread"]]
        frame = frame.sort_values("timestamp").reset_index(drop=True)
        if frame["timestamp"].duplicated().any():
            raise ValueError("DUPLICATE_BAR_TIMESTAMPS")
        if not frame["timestamp"].is_monotonic_increasing:
            raise ValueError("NON_MONOTONIC_BAR_TIMESTAMPS")
        numeric = ["open", "high", "low", "close", "tick_volume", "spread"]
        for col in numeric:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
        if frame[numeric].isna().any().any():
            raise ValueError("NON_NUMERIC_OR_NULL_MARKET_DATA")
        if (frame["high"] < frame[["open", "close", "low"]].max(axis=1)).any():
            raise ValueError("INVALID_OHLC_HIGH")
        if (frame["low"] > frame[["open", "close", "high"]].min(axis=1)).any():
            raise ValueError("INVALID_OHLC_LOW")
        return MarketSnapshot(symbol, timeframe, frame, datetime.now(timezone.utc))

    def close(self) -> None:
        if self.connected:
            self.mt5.shutdown()
            self.connected = False
