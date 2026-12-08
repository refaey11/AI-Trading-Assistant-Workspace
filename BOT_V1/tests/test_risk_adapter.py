from bot_v1.strategy import Candidate
from bot_v1.risk_adapter import evaluate_candidate


def candidate(target):
    return Candidate(
        timestamp="2024-01-01T00:00:00+00:00",
        symbol="EURUSD", timeframe="H1", side="BUY",
        entry=1.1000, stop_loss=1.0900, take_profit=target,
        atr=0.005, reason="test",
    )


def test_canonical_risk_engine_accepts_exact_three_r():
    result = evaluate_candidate(candidate(1.1300), equity=10_000, peak_equity=10_000)
    assert result["risk_pass"] is True
    assert result["rr"] == 3.0


def test_canonical_risk_engine_rejects_below_three_r():
    result = evaluate_candidate(candidate(1.1299), equity=10_000, peak_equity=10_000)
    assert result["risk_pass"] is False
    assert result["reason"] == "RR_BELOW_CURRENT_CANONICAL_MINIMUM"
