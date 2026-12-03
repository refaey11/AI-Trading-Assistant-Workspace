from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from remote_platform.contracts_v1 import (
    AccountMode, AccountSnapshot, AuthorizationStatus, ClockStatus,
    DecisionResult, DecisionStatus, Direction, Freshness, MarketSnapshot,
    RiskAuthorization,
)


NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)


def account():
    return AccountSnapshot(
        snapshot_id=uuid4(), account_alias="exness-demo-main",
        server_label="Demo server", environment=AccountMode.DEMO,
        currency="usd", balance=Decimal("10000"), equity=Decimal("10000"),
        margin=Decimal("0"), free_margin=Decimal("10000"),
        observed_at_utc=NOW, source_id="mt5-agent-v1", freshness=Freshness.FRESH,
    )


def test_account_snapshot_is_strict_and_normalizes_currency():
    result = account()
    assert result.currency == "USD"
    with pytest.raises(ValidationError):
        AccountSnapshot(**{**result.model_dump(), "account_number": "123456"})


def test_utc_fields_reject_naive_and_non_utc_offsets():
    payload = account().model_dump()
    payload["observed_at_utc"] = datetime(2026, 12, 4, 12, 0)
    with pytest.raises(ValidationError):
        AccountSnapshot(**payload)
    payload["observed_at_utc"] = NOW.astimezone(timezone(timedelta(hours=2)))
    with pytest.raises(ValidationError):
        AccountSnapshot(**payload)


def test_unverified_market_clock_cannot_claim_utc_source_times():
    base = dict(
        snapshot_id=uuid4(), symbol="eurusd", timeframe="M5",
        bid=Decimal("1.1000"), ask=Decimal("1.1002"),
        source_time_raw="2026.12.04 12:00:00",
        source_clock_status=ClockStatus.UNVERIFIED,
        ingested_at_utc=NOW, source_id="mt5-raw-capture-v1",
        freshness=Freshness.FRESH,
    )
    result = MarketSnapshot(**base)
    assert result.symbol == "EURUSD"
    with pytest.raises(ValidationError):
        MarketSnapshot(**{**base, "bar_open_time_utc": NOW})


def test_market_snapshot_rejects_inverted_quotes():
    with pytest.raises(ValidationError):
        MarketSnapshot(
            snapshot_id=uuid4(), symbol="EURUSD", timeframe="M1",
            bid=Decimal("1.1010"), ask=Decimal("1.1000"),
            source_clock_status=ClockStatus.UNVERIFIED,
            ingested_at_utc=NOW, source_id="feed", freshness=Freshness.FRESH,
        )


def test_decision_result_requires_explicit_abstention_reason():
    with pytest.raises(ValidationError):
        DecisionResult(
            decision_id=uuid4(), symbol="EURUSD", status=DecisionStatus.BLOCKED,
            direction=Direction.NO_TRADE, explanation="Blocked",
            evaluated_at_utc=NOW, brain_version="brain-v1",
        )


def test_decision_result_does_not_allow_nison_or_other_layers_to_emit_implicit_direction():
    with pytest.raises(ValidationError):
        DecisionResult(
            decision_id=uuid4(), symbol="EURUSD", status=DecisionStatus.NOT_EVALUABLE,
            direction=Direction.BUY, explanation="Not evaluable",
            abstention_reasons=("MTF_SOURCE_MISSING",),
            evaluated_at_utc=NOW, brain_version="brain-v1",
        )


def test_authorized_risk_must_meet_three_r_and_have_expiry():
    payload = dict(
        authorization_id=uuid4(), status=AuthorizationStatus.AUTHORIZED,
        risk_contract_version="canonical-risk-v1", account_snapshot_id=uuid4(),
        symbol="EURUSD", direction=Direction.BUY, rr=Decimal("3.0"),
        risk_percent=Decimal("0.005"), reason="Canonical risk gate passed",
        authorized_at_utc=NOW, expires_at_utc=NOW + timedelta(minutes=1),
    )
    assert RiskAuthorization(**payload).status == AuthorizationStatus.AUTHORIZED
    with pytest.raises(ValidationError):
        RiskAuthorization(**{**payload, "rr": Decimal("2.99")})
    with pytest.raises(ValidationError):
        RiskAuthorization(**{**payload, "minimum_rr": Decimal("2.0")})


def test_blocked_risk_never_carries_trade_direction():
    with pytest.raises(ValidationError):
        RiskAuthorization(
            authorization_id=uuid4(), status=AuthorizationStatus.BLOCKED,
            risk_contract_version="canonical-risk-v1", account_snapshot_id=uuid4(),
            symbol="EURUSD", direction=Direction.SELL, reason="Missing MTF",
            authorized_at_utc=NOW, expires_at_utc=NOW + timedelta(minutes=1),
        )


def test_audit_event_rejects_sensitive_metadata_keys():
    from remote_platform.contracts_v1 import AuditEvent

    with pytest.raises(ValidationError):
        AuditEvent(
            event_id=uuid4(), correlation_id=uuid4(), actor="system",
            action="snapshot_ingested", outcome="accepted",
            occurred_at_utc=NOW, component_version="agent-v1",
            metadata={"account_number": "do-not-store"},
        )


@pytest.mark.parametrize(
    "metadata",
    [
        {"details": {"password": "do-not-store"}},
        {"items": [{"refresh_token": "do-not-store"}]},
        {"nested": [{"account_number": "do-not-store"}]},
    ],
)
def test_audit_event_rejects_nested_sensitive_metadata_keys(metadata):
    from remote_platform.contracts_v1 import AuditEvent

    with pytest.raises(ValidationError):
        AuditEvent(
            event_id=uuid4(), correlation_id=uuid4(), actor="system",
            action="snapshot_ingested", outcome="accepted",
            occurred_at_utc=NOW, component_version="agent-v1",
            metadata=metadata,
        )
