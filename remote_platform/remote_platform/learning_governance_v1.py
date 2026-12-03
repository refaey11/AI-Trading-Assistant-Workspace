"""Governed learning and improvement contracts.

This module records outcomes and validates candidate-learning eligibility.
It intentionally does NOT train models, tune trading rules, alter risk, or
promote a candidate automatically.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from remote_platform.contracts_v1 import (
    DecisionStatus,
    Direction,
    StrictModel,
    _require_utc,
)


class ObservationKind(str, Enum):
    TRADE = "TRADE"
    NO_TRADE = "NO_TRADE"


class OutcomeLabel(str, Enum):
    WIN = "WIN"
    LOSS = "LOSS"
    BREAKEVEN = "BREAKEVEN"


class DatasetUse(str, Enum):
    TRAINING = "TRAINING"
    VALIDATION = "VALIDATION"
    OBSERVATION_ONLY = "OBSERVATION_ONLY"


class GateStatus(str, Enum):
    ELIGIBLE_FOR_OFFLINE_CANDIDATE_EVALUATION = "ELIGIBLE_FOR_OFFLINE_CANDIDATE_EVALUATION"
    BLOCKED = "BLOCKED"


class PromotionStatus(str, Enum):
    NOT_PROPOSED = "NOT_PROPOSED"
    PROPOSED = "PROPOSED"
    APPROVED_MANUALLY = "APPROVED_MANUALLY"
    REJECTED = "REJECTED"


class LearningObservation(StrictModel):
    """Point-in-time decision + subsequently finalized outcome.

    Feature/evidence timestamps may not be later than the decision.
    Outcome labels become available only after the declared outcome window.
    """

    schema_version: str = "learning_observation.v1"
    observation_id: UUID
    decision_id: UUID
    kind: ObservationKind
    symbol: str = Field(min_length=1, max_length=32)
    direction: Direction
    decision_status: DecisionStatus
    decision_at_utc: datetime
    features_as_of_utc: datetime
    outcome_window_start_utc: datetime | None = None
    outcome_window_end_utc: datetime | None = None
    label_available_at_utc: datetime | None = None
    outcome_label: OutcomeLabel | None = None
    realized_r: Decimal | None = None
    source_manifest_sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    feature_contract_version: str = Field(min_length=1, max_length=80)
    brain_version: str = Field(min_length=1, max_length=80)
    risk_contract_version: str = Field(min_length=1, max_length=80)
    dataset_use: DatasetUse

    @field_validator(
        "decision_at_utc", "features_as_of_utc", "outcome_window_start_utc",
        "outcome_window_end_utc", "label_available_at_utc",
    )
    @classmethod
    def validate_times(cls, value: datetime | None) -> datetime | None:
        return _require_utc(value) if value is not None else None

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, value: str) -> str:
        return value.upper()

    @model_validator(mode="after")
    def validate_temporal_and_outcome_rules(self) -> "LearningObservation":
        if self.features_as_of_utc > self.decision_at_utc:
            raise ValueError("feature/evidence as-of cannot be later than decision time")

        if self.kind == ObservationKind.NO_TRADE:
            if self.direction != Direction.NO_TRADE:
                raise ValueError("NO_TRADE observation must have NO_TRADE direction")
            if self.outcome_label is not None or self.realized_r is not None:
                raise ValueError("NO_TRADE observations cannot be assigned a trade outcome")
            if any((self.outcome_window_start_utc, self.outcome_window_end_utc, self.label_available_at_utc)):
                raise ValueError("NO_TRADE observations cannot declare a trade outcome window")
        else:
            if self.direction == Direction.NO_TRADE:
                raise ValueError("TRADE observation requires BUY or SELL direction")
            if self.decision_status != DecisionStatus.SIGNAL_READY:
                raise ValueError("TRADE observation requires SIGNAL_READY decision status")
            if not all((self.outcome_window_start_utc, self.outcome_window_end_utc, self.label_available_at_utc)):
                raise ValueError("trade outcome window and label availability timestamps are required")
            if self.outcome_window_start_utc < self.decision_at_utc:
                raise ValueError("outcome window cannot begin before the decision")
            if self.outcome_window_end_utc <= self.outcome_window_start_utc:
                raise ValueError("outcome window end must be later than start")
            if self.label_available_at_utc < self.outcome_window_end_utc:
                raise ValueError("outcome label cannot be available before its window closes")
            if (self.outcome_label is None) != (self.realized_r is None):
                raise ValueError("outcome label and realized_r must be supplied together")

        temporal_fields = (
            self.decision_at_utc,
            self.features_as_of_utc,
            self.outcome_window_start_utc,
            self.outcome_window_end_utc,
            self.label_available_at_utc,
        )
        if any(value is not None and value.year == 2025 for value in temporal_fields):
            raise ValueError("2025 is locked OOS and is not admitted in any learning timestamp")
        if self.dataset_use in {DatasetUse.TRAINING, DatasetUse.VALIDATION}:
            if any(value is not None and not 2016 <= value.year <= 2024 for value in temporal_fields):
                raise ValueError("all development learning timestamps must remain within 2016-2024")
        if self.dataset_use == DatasetUse.OBSERVATION_ONLY and self.decision_at_utc.year < 2026:
            raise ValueError("observation-only forward records must be from 2026 or later")
        return self


class LearningDatasetManifest(StrictModel):
    schema_version: str = "learning_dataset_manifest.v1"
    dataset_id: UUID
    dataset_use: DatasetUse
    start_at_utc: datetime
    end_at_utc: datetime
    training_start_at_utc: datetime | None = None
    training_end_at_utc: datetime | None = None
    validation_start_at_utc: datetime | None = None
    validation_end_at_utc: datetime | None = None
    included_years: tuple[int, ...]
    excluded_years: tuple[int, ...] = (2025,)
    row_count: int = Field(gt=0)
    source_manifest_sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    data_sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    official_runner_path: str = Field(min_length=1, max_length=240)
    official_run_id: str = Field(min_length=1, max_length=80)
    validation_manifest_sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    official_validation_status: str = Field(pattern=r"^(PASS|NOT_RUN|FAIL)$")

    @field_validator(
        "start_at_utc", "end_at_utc", "training_start_at_utc", "training_end_at_utc",
        "validation_start_at_utc", "validation_end_at_utc",
    )
    @classmethod
    def validate_manifest_times(cls, value: datetime | None) -> datetime | None:
        return _require_utc(value) if value is not None else None

    @model_validator(mode="after")
    def validate_dataset_scope(self) -> "LearningDatasetManifest":
        if self.end_at_utc <= self.start_at_utc:
            raise ValueError("dataset end must be later than start")
        if 2025 in self.included_years:
            raise ValueError("2025 is locked OOS and cannot appear in any learning dataset")
        if self.start_at_utc.year <= 2025 <= self.end_at_utc.year:
            raise ValueError("dataset time range must not cross the locked 2025 OOS year")
        if self.dataset_use in {DatasetUse.TRAINING, DatasetUse.VALIDATION}:
            if not self.included_years:
                raise ValueError("candidate-learning dataset must declare included years")
            if any(year < 2016 or year > 2024 for year in self.included_years):
                raise ValueError("candidate-learning included years must be within 2016-2024")
            if self.start_at_utc.year < 2016 or self.end_at_utc.year > 2024:
                raise ValueError("candidate-learning time range must be within 2016-2024")
            required = (
                self.training_start_at_utc, self.training_end_at_utc,
                self.validation_start_at_utc, self.validation_end_at_utc,
            )
            if not all(required):
                raise ValueError("chronological train and validation windows are required")
            if any(value.year == 2025 for value in required):
                raise ValueError("training and validation windows cannot contain 2025 OOS")
            if any(value < self.start_at_utc or value > self.end_at_utc for value in required):
                raise ValueError("training and validation windows must be contained within the dataset range")
            if any(value.year < 2016 or value.year > 2024 for value in required):
                raise ValueError("training and validation windows must remain within 2016-2024")
            if self.training_end_at_utc >= self.validation_start_at_utc:
                raise ValueError("validation must begin strictly after training ends")
            if self.training_start_at_utc >= self.training_end_at_utc:
                raise ValueError("training window is invalid")
            if self.validation_start_at_utc >= self.validation_end_at_utc:
                raise ValueError("validation window is invalid")
        return self


class CandidateExperiment(StrictModel):
    schema_version: str = "candidate_experiment.v1"
    experiment_id: UUID
    baseline_version: str = Field(min_length=1, max_length=100)
    challenger_version: str = Field(min_length=1, max_length=100)
    dataset_manifest_id: UUID
    dataset_manifest_sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    official_validation_status: str = Field(pattern=r"^(PASS|NOT_RUN|FAIL)$")
    evaluation_artifact_sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    metrics: dict[str, Decimal]
    promotion_status: PromotionStatus = PromotionStatus.NOT_PROPOSED
    manual_approval_reference: str | None = Field(default=None, max_length=240)
    manual_approver: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def validate_experiment_governance(self) -> "CandidateExperiment":
        if self.baseline_version == self.challenger_version:
            raise ValueError("challenger must be distinct from baseline")
        if self.official_validation_status != "PASS":
            raise ValueError("candidate evaluation requires official governed validation PASS")
        if not self.metrics:
            raise ValueError("candidate experiment must include measured metrics")
        if self.promotion_status == PromotionStatus.APPROVED_MANUALLY:
            if not self.manual_approval_reference or not self.manual_approver:
                raise ValueError("manual promotion requires approver and approval reference")
        elif self.manual_approval_reference or self.manual_approver:
            raise ValueError("approval metadata is only valid for manually approved promotion")
        return self


class LearningGateResult(StrictModel):
    schema_version: str = "learning_gate_result.v1"
    status: GateStatus
    reasons: tuple[str, ...] = ()
    automatic_training_enabled: bool = False
    automatic_promotion_enabled: bool = False
    checked_at_utc: datetime

    @field_validator("checked_at_utc")
    @classmethod
    def validate_check_time(cls, value: datetime) -> datetime:
        return _require_utc(value)

    @model_validator(mode="after")
    def fail_closed(self) -> "LearningGateResult":
        if self.status == GateStatus.BLOCKED and not self.reasons:
            raise ValueError("blocked learning gate requires reasons")
        if self.automatic_training_enabled or self.automatic_promotion_enabled:
            raise ValueError("automatic training and promotion are disabled by governance")
        return self


def assess_candidate_learning_eligibility(
    manifest: LearningDatasetManifest,
    *,
    checked_at_utc: datetime,
) -> LearningGateResult:
    """Allow offline candidate evaluation only after official validation PASS."""
    reasons: list[str] = []
    if manifest.dataset_use not in {DatasetUse.TRAINING, DatasetUse.VALIDATION}:
        reasons.append("DATASET_NOT_APPROVED_FOR_CANDIDATE_LEARNING")
    if 2025 in manifest.included_years:
        reasons.append("2025_OOS_LOCKED")
    if manifest.official_validation_status != "PASS":
        reasons.append("OFFICIAL_2016_2024_VALIDATION_NOT_PASS")
    if not manifest.validation_manifest_sha256:
        reasons.append("VALIDATION_MANIFEST_MISSING")
    return LearningGateResult(
        status=GateStatus.BLOCKED if reasons else GateStatus.ELIGIBLE_FOR_OFFLINE_CANDIDATE_EVALUATION,
        reasons=tuple(reasons),
        checked_at_utc=checked_at_utc,
    )


__all__ = [
    "CandidateExperiment", "DatasetUse", "GateStatus", "LearningDatasetManifest",
    "LearningGateResult", "LearningObservation", "ObservationKind", "OutcomeLabel",
    "PromotionStatus", "assess_candidate_learning_eligibility",
]
