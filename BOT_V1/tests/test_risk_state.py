import json

from bot_v1.risk_state import RiskStateStore


def test_risk_state_persists_peak_equity_and_loss_streak(tmp_path):
    store = RiskStateStore(tmp_path / "risk.json")
    state = store.load(10_000)
    state = store.record_closed_trade(state, -50, 9_950)
    assert state["prior_loss_streak"] == 1
    state = store.record_closed_trade(state, -40, 9_910)
    assert state["prior_loss_streak"] == 2
    reloaded = store.load(9_900)
    assert reloaded["peak_equity"] == 10_000
    assert reloaded["prior_loss_streak"] == 2


def test_risk_state_resets_loss_streak_after_non_loss(tmp_path):
    store = RiskStateStore(tmp_path / "risk.json")
    state = store.load(10_000)
    state = store.record_closed_trade(state, -20, 9_980)
    state = store.record_closed_trade(state, 30, 10_010)
    assert state["prior_loss_streak"] == 0
    assert state["peak_equity"] == 10_010
