from types import SimpleNamespace
from decimal import Decimal

from bot_v1.position_sizing import calculate_volume_lots


def test_volume_is_rounded_down_to_broker_step():
    info = SimpleNamespace(
        trade_tick_size=0.0001, trade_tick_value=10.0,
        trade_tick_value_loss=10.0, volume_min=0.01,
        volume_max=100.0, volume_step=0.01,
    )
    result = calculate_volume_lots(
        equity=10_000, risk_percent=0.005, entry=1.1000,
        stop_loss=1.0950, symbol_info=info,
    )
    assert result["valid"] is True
    assert result["lots"] == 0.10
    assert Decimal(str(result["lots"])) % Decimal("0.01") == Decimal("0")


def test_volume_rejects_when_risk_budget_below_minimum_lot():
    info = SimpleNamespace(
        trade_tick_size=0.0001, trade_tick_value=10.0,
        trade_tick_value_loss=10.0, volume_min=0.10,
        volume_max=100.0, volume_step=0.01,
    )
    result = calculate_volume_lots(
        equity=100, risk_percent=0.005, entry=1.1000,
        stop_loss=1.0950, symbol_info=info,
    )
    assert result["valid"] is False
    assert result["reason"] == "RISK_BUDGET_BELOW_MINIMUM_VOLUME"


def test_volume_rejects_missing_tick_value():
    info = SimpleNamespace(
        trade_tick_size=0.0001, trade_tick_value=0.0,
        trade_tick_value_loss=0.0, volume_min=0.01,
        volume_max=100.0, volume_step=0.01,
    )
    result = calculate_volume_lots(
        equity=10_000, risk_percent=0.005, entry=1.1000,
        stop_loss=1.0950, symbol_info=info,
    )
    assert result["valid"] is False
    assert result["reason"] == "INVALID_SYMBOL_CONTRACT_METADATA"
