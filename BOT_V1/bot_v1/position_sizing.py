from __future__ import annotations

from decimal import Decimal, ROUND_DOWN
from typing import Any


def calculate_volume_lots(
    *,
    equity: float,
    risk_percent: float,
    entry: float,
    stop_loss: float,
    symbol_info: Any,
) -> dict:
    """Convert canonical risk budget to broker-valid MT5 lots using symbol metadata."""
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
    if equity <= 0 or not 0 < risk_percent <= 0.015 or entry <= 0:
        return {"valid": False, "lots": None, "reason": "INVALID_RISK_INPUT"}
    tick_size = float(values["trade_tick_size"])
    tick_value = float(tick_value)
    volume_min = float(values["volume_min"])
    volume_max = float(values["volume_max"])
    volume_step = float(values["volume_step"])
    stop_distance = abs(entry - stop_loss)
    if min(tick_size, tick_value, volume_min, volume_max, volume_step, stop_distance) <= 0:
        return {"valid": False, "lots": None, "reason": "INVALID_SYMBOL_CONTRACT_METADATA"}

    risk_cash = equity * risk_percent
    loss_per_lot = (stop_distance / tick_size) * tick_value
    raw_lots = risk_cash / loss_per_lot
    step = Decimal(str(volume_step))
    rounded = (Decimal(str(raw_lots)) / step).to_integral_value(rounding=ROUND_DOWN) * step
    max_aligned = (Decimal(str(volume_max)) / step).to_integral_value(rounding=ROUND_DOWN) * step
    lots = float(min(rounded, max_aligned))
    if lots < volume_min:
        return {
            "valid": False, "lots": None, "reason": "RISK_BUDGET_BELOW_MINIMUM_VOLUME",
            "risk_cash": risk_cash, "raw_lots": raw_lots, "minimum_lots": volume_min,
        }
    lots = min(lots, volume_max)
    estimated_loss = lots * loss_per_lot
    return {
        "valid": True,
        "lots": lots,
        "reason": "BROKER_VOLUME_STEP_VALIDATED",
        "risk_cash": risk_cash,
        "estimated_stop_loss_cash": estimated_loss,
        "raw_lots": raw_lots,
        "volume_step": volume_step,
        "volume_min": volume_min,
        "volume_max": volume_max,
        "tick_size": tick_size,
        "tick_value": tick_value,
    }
