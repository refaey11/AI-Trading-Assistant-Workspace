import sqlite3
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from remote_platform.contracts_v1 import DecisionStatus, Direction
from remote_platform.learning_governance_v1 import (
    DatasetUse, LearningObservation, ObservationKind, OutcomeLabel,
)
from remote_platform.learning_store_v1 import (
    AppendResult, DuplicateDecisionConflict, LearningObservationStore,
)


NOW = datetime(2024, 12, 31, 20, 0, tzinfo=timezone.utc)
HASH = "a" * 64


def observation(**overrides):
    data = dict(
        observation_id=uuid4(), decision_id=uuid4(), kind=ObservationKind.TRADE,
        symbol="EURUSD", direction=Direction.BUY,
        decision_status=DecisionStatus.SIGNAL_READY, decision_at_utc=NOW,
        features_as_of_utc=NOW - timedelta(minutes=1),
        outcome_window_start_utc=NOW,
        outcome_window_end_utc=NOW + timedelta(hours=2),
        label_available_at_utc=NOW + timedelta(hours=2),
        outcome_label=OutcomeLabel.WIN, realized_r=Decimal("1.2"),
        source_manifest_sha256=HASH, feature_contract_version="feature-v1",
        brain_version="brain-v1", risk_contract_version="risk-v1",
        dataset_use=DatasetUse.TRAINING,
    )
    data.update(overrides)
    return LearningObservation(**data)


def test_store_persists_and_reads_observation(tmp_path):
    path = tmp_path / "learning" / "observations.sqlite3"
    store = LearningObservationStore(path)
    item = observation()
    assert store.append(item) == AppendResult.INSERTED
    assert store.count() == 1

    reopened = LearningObservationStore(path)
    recovered = reopened.get_by_decision_id(str(item.decision_id))
    assert recovered == item
    assert reopened.count(dataset_use="TRAINING") == 1


def test_store_append_is_idempotent_for_exact_duplicate(tmp_path):
    store = LearningObservationStore(tmp_path / "observations.sqlite3")
    item = observation()
    assert store.append(item) == AppendResult.INSERTED
    assert store.append(item) == AppendResult.ALREADY_PRESENT
    assert store.count() == 1


def test_store_rejects_conflicting_record_for_same_decision_id(tmp_path):
    store = LearningObservationStore(tmp_path / "observations.sqlite3")
    item = observation()
    store.append(item)
    conflicting = item.model_copy(update={"observation_id": uuid4(), "realized_r": Decimal("2.0")})
    with pytest.raises(DuplicateDecisionConflict):
        store.append(conflicting)
    assert store.count() == 1


def test_store_is_append_only_even_if_sql_is_called_directly(tmp_path):
    path = tmp_path / "observations.sqlite3"
    store = LearningObservationStore(path)
    item = observation()
    store.append(item)
    with sqlite3.connect(path) as connection:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute(
                "UPDATE learning_observations SET dataset_use = 'VALIDATION' WHERE decision_id = ?",
                (str(item.decision_id),),
            )
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute(
                "DELETE FROM learning_observations WHERE decision_id = ?",
                (str(item.decision_id),),
            )


def test_store_rejects_unvalidated_input(tmp_path):
    store = LearningObservationStore(tmp_path / "observations.sqlite3")
    with pytest.raises(TypeError):
        store.append({"decision_id": "not-a-model"})
