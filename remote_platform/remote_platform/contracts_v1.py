"""Strict versioned contracts for read-only remote MT5 monitoring.

This module validates payloads. It does not connect to MT5, generate decisions,
calculate risk, or submit broker orders.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AccountMode(str, Enum):
    DEMO = "DEMO"
    REAL = "REAL"
    UNKNOWN = "UNKNOWN"


class Freshness(str, Enum):
    FRESH = "FRESH"
    STALE = "STALE"
    UNKNOWN = "UNKNOWN"


class ClockStatus(str, Enum):
    VERIFIED_UTC = "VERIFIED_UTC"
    UNVERIFIED = "UNVERIFIED"


class DecisionStatus(str, Enum):
    SIGNAL_READY = "SIGNAL_READY"
    NO_TRADE = "NO_TRADE"
    BLOCKED = "BLOCKED"
    NOT_EVALUABLE = "NOT_EVALUABLE"


class Direction(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    NO_TRADE = "NO_TRADE"


class AuthorizationStatus(str, Enum):
    AUTHORIZED = "AUTHORIZED"
    BLOCKED = "BLOCKED"


class AlertSeverity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


def _require_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware UTC")
    if value.utcoffset() != timedelta(0):
        raise ValueError("timestamp must be UTC (+00:00); implicit conversion is forbidden")
    return value


class AccountSnapshot(StrictModel):
    schema_version: str = "account_snapshot.v1"
    snapshot_id: UUID
    account_alias: str = Field(min_length=1, max_length=80)
    server_label: str = Field(min_length=1, max_length=120)
    environment: AccountMode
    currency: str = Field(min_length=3, max_length=8)
    balance: Decimal = Field(ge=0)
    equity: Decimal = Field(ge=0)
    margin: Decimal = Field(ge=0)
    free_margin: Decimal = Field(ge=0)
    margin_level_pct: Decimal | None = Field(default=None, ge=0)
    observed_at_utc: datetime
    source_id: str = Field(min_length=1, max_length=120)
    freshness: Freshness

    @field_validator("observed_at_utc")
    @classmethod
    def validate_observed_time(cls, value: datetime) -> datetime:
        return _require_utc(value)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper()


class MarketSnapshot(StrictModel):
    schema_version: str = "market_snapshot.v1"
    snapshot_id: UUID
    symbol: str = Field(min_length=1, max_length=32)
    timeframe: str = Field(min_length=2, max_length=8)
    bid: Decimal = Field(gt=0)
    ask: Decimal = Field(gt=0)
    spread: Decimal | None = Field(default=None, ge=0)
    source_time_raw: str | None = Field(default=None, max_length=100)
    source_clock_status: ClockStatus
    bar_open_time_utc: datetime | None = None
    bar_close_time_utc: datetime | None = None
    available_at_utc: datetime | None = None
    ingested_at_utc: datetime
    source_id: str = Field(min_length=1, max_length=120)
    freshness: Freshness

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, value: str) -> str:
        return value.upper()

    @field_validator("ingested_at_utc", "bar_open_time_utc", "bar_close_time_utc", "available_at_utc")
    @classmethod
    def validate_utc_fields(cls, value: datetime | None) -> datetime | None:
        return _require_utc(value) if value is not None else None

    @model_validator(mode="after")
    def validate_market_semantics(self) -> "MarketSnapshot":
        if self.bid > self.ask:
            raise ValueError("bid cannot exceed ask")
        if self.source_clock_status == ClockStatus.UNVERIFIED:
            if any((self.bar_open_time_utc, self.bar_close_time_utc, self.available_at_utc)):
                raise ValueError("unverified source clock cannot populate normalized UTC source-time fields")
        if self.bar_open_time_utc and self.bar_close_time_utc:
            if self.bar_close_time_utc <= self.bar_open_time_utc:
                raise ValueError("bar close must be later than bar open")
        return self


class DecisionResult(StrictModel):
    schema_version: str = "decision_result.v1"
    decision_id: UUID
    symbol: str = Field(min_length=1, max_length=32)
    status: DecisionStatus
    direction: Direction
    explanation: str = Field(min_length=1, max_length=2000)
    evidence_ids: tuple[str, ...] = ()
    abstention_reasons: tuple[str, ...] = ()
    evaluated_at_utc: datetime
    brain_version: str = Field(min_length=1, max_length=80)

    @field_validator("evaluated_at_utc")
    @classmethod
    def validate_eval_time(cls, value: datetime) -> datetime:
        return _require_utc(value)

    @model_validator(mode="after")
    def validate_decision_state(self) -> "DecisionResult":
        if self.status == DecisionStatus.SIGNAL_READY and self.direction == Direction.NO_TRADE:
            raise ValueError("SIGNAL_READY requires BUY or SELL")
        if self.status != DecisionStatus.SIGNAL_READY and self.direction != Direction.NO_TRADE:
            raise ValueError("non-signal status must use NO_TRADE direction")
        if self.status in {DecisionStatus.BLOCKED, DecisionStatus.NOT_EVALUABLE, DecisionStatus.NO_TRADE} and not self.abstention_reasons:
            raise ValueError("blocked, not-evaluable, and no-trade results require explicit reasons")
        return self


class RiskAuthorization(StrictModel):
    schema_version: str = "risk_authorization.v1"
    authorization_id: UUID
    status: AuthorizationStatus
    risk_contract_version: str = Field(min_length=1, max_length=80)
    account_snapshot_id: UUID
    symbol: str = Field(min_length=1, max_length=32)
    direction: Direction
    rr: Decimal | None = Field(default=None, ge=0)
    minimum_rr: Decimal = Field(default=Decimal("3.0"), ge=Decimal("3.0"))
    risk_percent: Decimal | None = Field(default=None, gt=0, le=Decimal("0.015"))
    reason: str = Field(min_length=1, max_length=1000)
    authorized_at_utc: datetime
    expires_at_utc: datetime

    @field_validator("authorized_at_utc", "expires_at_utc")
    @classmethod
    def validate_authorization_times(cls, value: datetime) -> datetime:
        return _require_utc(value)

    @model_validator(mode="after")
    def validate_authorization(self) -> "RiskAuthorization":
        if self.expires_at_utc <= self.authorized_at_utc:
            raise ValueError("authorization expiry must be later than authorization time")
        if self.status == AuthorizationStatus.AUTHORIZED:
            if self.direction == Direction.NO_TRADE:
                raise ValueError("authorized risk result requires BUY or SELL")
            if self.rr is None or self.rr < self.minimum_rr:
                raise ValueError("authorized risk result must satisfy the declared minimum RR")
            if self.risk_percent is None:
                raise ValueError("authorized risk result requires risk_percent")
        elif self.direction != Direction.NO_TRADE:
            raise ValueError("blocked risk result must use NO_TRADE direction")
        return self


class AuditEvent(StrictModel):
    schema_version: str = "audit_event.v1"
    event_id: UUID
    correlation_id: UUID
    actor: str = Field(min_length=1, max_length=120)
    action: str = Field(min_length=1, max_length=120)
    outcome: str = Field(min_length=1, max_length=80)
    occurred_at_utc: datetime
    component_version: str = Field(min_length=1, max_length=80)
    evidence_ids: tuple[str, ...] = ()
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("metadata")
    @classmethod
    def reject_secret_metadata(cls, value: dict[str, Any]) -> dict[str, Any]:
        forbidden = ("password", "passwd", "token", "secret", "account_number", "login_id", "access_key")

        def find_sensitive_keys(item: Any, path: str = "metadata") -> list[str]:
            found: list[str] = []
            if isinstance(item, dict):
                for key, nested in item.items():
                    key_text = str(key)
                    if any(term in key_text.lower() for term in forbidden):
                        found.append(f"{path}.{key_text}")
                    found.extend(find_sensitive_keys(nested, f"{path}.{key_text}"))
            elif isinstance(item, (list, tuple)):
                for index, nested in enumerate(item):
                    found.extend(find_sensitive_keys(nested, f"{path}[{index}]"))
            return found

        bad = find_sensitive_keys(value)
        if bad:
            raise ValueError(f"sensitive metadata keys are forbidden: {bad}")
        return value

    @field_validator("occurred_at_utc")
    @classmethod
    def validate_event_time(cls, value: datetime) -> datetime:
        return _require_utc(value)


class AlertEvent(StrictModel):
    schema_version: str = "alert_event.v1"
    alert_id: UUID
    deduplication_key: str = Field(min_length=1, max_length=180)
    severity: AlertSeverity
    category: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=1000)
    created_at_utc: datetime
    acknowledged: bool = False

    @field_validator("created_at_utc")
    @classmethod
    def validate_alert_time(cls, value: datetime) -> datetime:
        return _require_utc(value)


__all__ = [
    "AccountMode", "AccountSnapshot", "AlertEvent", "AlertSeverity",
    "AuditEvent", "AuthorizationStatus", "ClockStatus", "DecisionResult",
    "DecisionStatus", "Direction", "Freshness", "MarketSnapshot",
    "RiskAuthorization",
]
