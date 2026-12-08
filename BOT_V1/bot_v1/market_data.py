from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import numpy as np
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
            "equity": float(getattr(account, "equity", 0.0)),
            "company": str(getattr(terminal, "company", "")),
            "read_only_mode": True,
        }

    def _timeframe_constant(self, timeframe: str):
        if timeframe not in TIMEFRAMES:
            raise ValueError(f"UNSUPPORTED_TIMEFRAME:{timeframe}")
        tf = getattr(self.mt5, TIMEFRAMES[timeframe], None)
        if tf is None:
            raise RuntimeError(f"MT5_TIMEFRAME_CONSTANT_MISSING:{timeframe}")
        return tf

    def _snapshot(self, raw: Any, symbol: str, timeframe: str) -> MarketSnapshot:
        if raw is None or len(raw) < 1:
            raise RuntimeError(f"NO_MT5_BARS:{symbol}:{timeframe}")
        frame = pd.DataFrame(raw)
        required = {"time", "open", "high", "low", "close", "tick_volume", "spread"}
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f"MT5_SCHEMA_MISSING:{sorted(missing)}")
        frame["timestamp"] = pd.to_datetime(frame["time"], unit="s", utc=True, errors="coerce")
        if frame["timestamp"].isna().any():
            raise ValueError("INVALID_MT5_BAR_TIMESTAMPS")
        frame = frame[["timestamp", "open", "high", "low", "close", "tick_volume", "spread"]]
        # Preserve the source order: sorting would conceal a malformed feed.
        if frame["timestamp"].duplicated().any():
            raise ValueError("DUPLICATE_BAR_TIMESTAMPS")
        if not frame["timestamp"].is_monotonic_increasing:
            raise ValueError("NON_MONOTONIC_MT5_BAR_TIMESTAMPS")
        frame = frame.reset_index(drop=True)
        numeric = ["open", "high", "low", "close", "tick_volume", "spread"]
        for col in numeric:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
        if frame[numeric].isna().any().any():
            raise ValueError("NON_NUMERIC_OR_NULL_MARKET_DATA")
        if not np.isfinite(frame[numeric].to_numpy(dtype=float)).all():
            raise ValueError("NON_FINITE_MARKET_DATA")
        if (frame["spread"] < 0).any() or (frame["tick_volume"] < 0).any():
            raise ValueError("NEGATIVE_SPREAD_OR_TICK_VOLUME")
        if (frame[["open", "high", "low", "close"]] <= 0).any().any():
            raise ValueError("NON_POSITIVE_OHLC")
        if (frame["high"] < frame[["open", "close", "low"]].max(axis=1)).any():
            raise ValueError("INVALID_OHLC_HIGH")
        if (frame["low"] > frame[["open", "close", "high"]].min(axis=1)).any():
            raise ValueError("INVALID_OHLC_LOW")
        return MarketSnapshot(symbol, timeframe, frame, datetime.now(timezone.utc))

    def fetch_completed_bars(self, symbol: str, timeframe: str, count: int) -> MarketSnapshot:
        if not self.connected:
            raise RuntimeError("MT5_NOT_CONNECTED")
        if count < 250:
            raise ValueError("INSUFFICIENT_REQUESTED_HISTORY:minimum_250_bars")
        tf = self._timeframe_constant(timeframe)
        if not self.mt5.symbol_select(symbol, True):
            raise RuntimeError(f"MT5_SYMBOL_UNAVAILABLE:{symbol}")
        # start_pos=1 excludes the currently forming candle.
        raw = self.mt5.copy_rates_from_pos(symbol, tf, 1, count)
        if raw is None or len(raw) < 250:
            raise RuntimeError(f"INSUFFICIENT_MT5_BARS:{symbol}:{timeframe}")
        return self._snapshot(raw, symbol, timeframe)

    def fetch_historical_bars(self, symbol: str, timeframe: str, start_utc: str, end_utc: str) -> MarketSnapshot:
        """Fetch only the governed 2016–2024 research window; 2025 is rejected."""
        if not self.connected:
            raise RuntimeError("MT5_NOT_CONNECTED")
        start = datetime.fromisoformat(start_utc.replace("Z", "+00:00"))
        end = datetime.fromisoformat(end_utc.replace("Z", "+00:00"))
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("HISTORICAL_RANGE_MUST_BE_TIMEZONE_AWARE_UTC")
        start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
        allowed_start = datetime(2016, 1, 1, tzinfo=timezone.utc)
        locked_end = datetime(2025, 1, 1, tzinfo=timezone.utc)
        if start < allowed_start or end >= locked_end or end <= start:
            raise ValueError("RESEARCH_RANGE_MUST_BE_WITHIN_2016_2024;_2025_LOCKED")
        tf = self._timeframe_constant(timeframe)
        if not self.mt5.symbol_select(symbol, True):
            raise RuntimeError(f"MT5_SYMBOL_UNAVAILABLE:{symbol}")
        raw = self.mt5.copy_rates_range(symbol, tf, start, end)
        snapshot = self._snapshot(raw, symbol, timeframe)
        if (snapshot.bars["timestamp"].dt.year == 2025).any():
            raise ValueError("OOS_2025_DATA_DETECTED_AND_REJECTED")
        return snapshot

    def get_symbol_contract_info(self, symbol: str) -> Any:
        if not self.connected:
            raise RuntimeError("MT5_NOT_CONNECTED")
        info = self.mt5.symbol_info(symbol)
        if info is None:
            raise RuntimeError(f"MT5_SYMBOL_INFO_UNAVAILABLE:{symbol}")
        return info

    def close(self) -> None:
        if self.connected:
            self.mt5.shutdown()
            self.connected = False
