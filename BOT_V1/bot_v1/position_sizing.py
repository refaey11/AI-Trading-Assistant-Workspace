from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_DOWN
from typing import Any
import math


def calculate_volume_lots(
    *,
    equity: float,
    risk_percent: float,
    entry: float,
    stop_loss: float,
    symbol_info: Any,
) -> dict:
    """Convert canonical risk budget to broker-valid MT5 lots using decimal-safe arithmetic."""
    values = {
        "equity": equity,
        "risk_percent": risk_percent,
        "entry": entry,
        "stop_loss": stop_loss,
        "trade_tick_size": getattr(symbol_info, "trade_tick_size", None),
        "volume_min": getattr(symbol_info, "volume_min", None),
        "volume_max": getattr(symbol_info, "volume_max", None),
        "volume_step": getattr(symbol_info, "volume_step", None),
    }
    tick_value = getattr(symbol_info, "trade_tick_value_loss", None)
    if tick_value is None or tick_value <= 0:
        tick_value = getattr(symbol_info, "trade_tick_value", None)
    values["trade_tick_value"] = tick_value
    if any(v is None for v in values.values()):
        return {"valid": False, "lots": None, "reason": "MISSING_SYMBOL_CONTRACT_METADATA"}

    try:
        numeric_values = {key: Decimal(str(value)) for key, value in values.items()}
    except (InvalidOperation, ValueError, TypeError):
        return {"valid": False, "lots": None, "reason": "INVALID_RISK_OR_SYMBOL_METADATA"}
    if any(not value.is_finite() for value in numeric_values.values()):
        return {"valid": False, "lots": None, "reason": "INVALID_RISK_OR_SYMBOL_METADATA"}

    equity_d = numeric_values["equity"]
    risk_percent_d = numeric_values["risk_percent"]
    entry_d = numeric_values["entry"]
    stop_d = numeric_values["stop_loss"]
    tick_size_d = numeric_values["trade_tick_size"]
    tick_value_d = numeric_values["trade_tick_value"]
    volume_min_d = numeric_values["volume_min"]
    volume_max_d = numeric_values["volume_max"]
    volume_step_d = numeric_values["volume_step"]

    if equity_d <= 0 or not Decimal("0") < risk_percent_d <= Decimal("0.015") or entry_d <= 0:
        return {"valid": False, "lots": None, "reason": "INVALID_RISK_INPUT"}
    stop_distance_d = abs(entry_d - stop_d)
    if min(tick_size_d, tick_value_d, volume_min_d, volume_max_d, volume_step_d, stop_distance_d) <= 0:
        return {"valid": False, "lots": None, "reason": "INVALID_SYMBOL_CONTRACT_METADATA"}
    if volume_max_d < volume_min_d:
        return {"valid": False, "lots": None, "reason": "INVALID_SYMBOL_CONTRACT_METADATA"}

    risk_cash_d = equity_d * risk_percent_d
    loss_per_lot_d = (stop_distance_d / tick_size_d) * tick_value_d
    raw_lots_d = risk_cash_d / loss_per_lot_d
    rounded_d = (raw_lots_d / volume_step_d).to_integral_value(rounding=ROUND_DOWN) * volume_step_d
    max_aligned_d = (volume_max_d / volume_step_d).to_integral_value(rounding=ROUND_DOWN) * volume_step_d
    lots_d = min(rounded_d, max_aligned_d)
    if lots_d < volume_min_d:
        return {
            "valid": False, "lots": None, "reason": "RISK_BUDGET_BELOW_MINIMUM_VOLUME",
            "risk_cash": float(risk_cash_d), "raw_lots": float(raw_lots_d),
            "minimum_lots": float(volume_min_d),
        }

    estimated_loss_d = lots_d * loss_per_lot_d
    return {
        "valid": True,
        "lots": float(lots_d),
        "reason": "BROKER_VOLUME_STEP_VALIDATED",
        "risk_cash": float(risk_cash_d),
        "estimated_stop_loss_cash": float(estimated_loss_d),
        "raw_lots": float(raw_lots_d),
        "volume_step": float(volume_step_d),
        "volume_min": float(volume_min_d),
        "volume_max": float(volume_max_d),
        "tick_size": float(tick_size_d),
        "tick_value": float(tick_value_d),
    }
