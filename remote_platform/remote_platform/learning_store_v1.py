"""Append-only local persistence for governed learning observations.

The store records validated observations; it does not train, tune, or promote
models. Database rows are immutable and keyed idempotently by decision_id.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from enum import Enum
from pathlib import Path
from typing import Any

from remote_platform.learning_governance_v1 import LearningObservation


class AppendResult(str, Enum):
    INSERTED = "INSERTED"
    ALREADY_PRESENT = "ALREADY_PRESENT"


class DuplicateDecisionConflict(ValueError):
    """Raised when one decision_id is presented with conflicting content."""


class LearningObservationStore:
    def __init__(self, database_path: str | Path):
        self.database_path = str(database_path)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS learning_observations (
                    observation_id TEXT PRIMARY KEY,
                    decision_id TEXT NOT NULL UNIQUE,
                    decision_at_utc TEXT NOT NULL,
                    dataset_use TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    inserted_at_utc TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                """
                CREATE TRIGGER IF NOT EXISTS learning_observations_no_update
                BEFORE UPDATE ON learning_observations
                BEGIN
                    SELECT RAISE(ABORT, 'learning observations are append-only');
                END
                """
            )
            connection.execute(
                """
                CREATE TRIGGER IF NOT EXISTS learning_observations_no_delete
                BEFORE DELETE ON learning_observations
                BEGIN
                    SELECT RAISE(ABORT, 'learning observations are append-only');
                END
                """
            )

    @staticmethod
    def _serialize(observation: LearningObservation) -> tuple[str, str]:
        payload = observation.model_dump(mode="json")
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        return encoded, digest

    def append(self, observation: LearningObservation) -> AppendResult:
        if not isinstance(observation, LearningObservation):
            raise TypeError("append requires a validated LearningObservation")
        payload_json, payload_sha256 = self._serialize(observation)
        with self._connect() as connection:
            existing = connection.execute(
                "SELECT payload_sha256 FROM learning_observations WHERE decision_id = ?",
                (str(observation.decision_id),),
            ).fetchone()
            if existing:
                if existing["payload_sha256"] == payload_sha256:
                    return AppendResult.ALREADY_PRESENT
                raise DuplicateDecisionConflict(
                    "decision_id already exists with different immutable observation content"
                )
            connection.execute(
                """
                INSERT INTO learning_observations (
                    observation_id, decision_id, decision_at_utc,
                    dataset_use, payload_json, payload_sha256
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    str(observation.observation_id),
                    str(observation.decision_id),
                    observation.decision_at_utc.isoformat(),
                    observation.dataset_use.value,
                    payload_json,
                    payload_sha256,
                ),
            )
        return AppendResult.INSERTED

    def get_by_decision_id(self, decision_id: str) -> LearningObservation | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload_json FROM learning_observations WHERE decision_id = ?",
                (decision_id,),
            ).fetchone()
        if row is None:
            return None
        return LearningObservation.model_validate_json(row["payload_json"])

    def count(self, *, dataset_use: str | None = None) -> int:
        with self._connect() as connection:
            if dataset_use is None:
                row = connection.execute(
                    "SELECT COUNT(*) AS total FROM learning_observations"
                ).fetchone()
            else:
                row = connection.execute(
                    "SELECT COUNT(*) AS total FROM learning_observations WHERE dataset_use = ?",
                    (dataset_use,),
                ).fetchone()
        return int(row["total"])
