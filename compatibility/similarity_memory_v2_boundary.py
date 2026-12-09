"""Fail-closed development boundary for Similarity Memory V2.

Preserves the frozen source method semantics and prevents 2025 OOS data from
being used as development retrieval evidence. This layer is evidence-only and
cannot emit direction or a final trade decision.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping, Optional, Sequence

LOCKED_OOS_YEAR = 2025
MAX_SUPPORTED_YEAR = 2024
DECLARED_TOP_K = 20


@dataclass(frozen=True)
class SimilarityResult:
    status: str
    result: Mapping[str, Any]
    reason: Optional[str] = None


def _parse_timestamp(timestamp: Any) -> Optional[datetime]:
    if isinstance(timestamp, datetime):
        parsed = timestamp
    elif isinstance(timestamp, str):
        text = timestamp.strip().replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            return None
    else:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _parse_year(timestamp: Any) -> Optional[int]:
    parsed = _parse_timestamp(timestamp)
    return parsed.year if parsed is not None else None


def validate_similarity_read(
    *,
    current_context: Mapping[str, Any],
    similar_contexts: Sequence[Mapping[str, Any]],
) -> SimilarityResult:
    if not isinstance(current_context, Mapping):
        return SimilarityResult("NOT_EVALUABLE", {}, "INVALID_CURRENT_CONTEXT")
    if not isinstance(similar_contexts, Sequence) or isinstance(similar_contexts, (str, bytes)):
        return SimilarityResult("NOT_EVALUABLE", {}, "INVALID_SIMILAR_CONTEXTS")

    current_timestamp = _parse_timestamp(current_context.get("timestamp"))
    if current_timestamp is None:
        return SimilarityResult("NOT_EVALUABLE", {}, "INVALID_CURRENT_TIMESTAMP")
    current_year = current_timestamp.year
    if current_year == LOCKED_OOS_YEAR:
        return SimilarityResult("NOT_EVALUABLE", {}, "2025_OOS_LOCKED")
    if current_year > LOCKED_OOS_YEAR:
        return SimilarityResult("NOT_EVALUABLE", {}, "FUTURE_DATA_FORBIDDEN")
    if current_year > MAX_SUPPORTED_YEAR:
        return SimilarityResult("NOT_EVALUABLE", {}, "UNSUPPORTED_DEVELOPMENT_WINDOW")

    if len(similar_contexts) > DECLARED_TOP_K:
        return SimilarityResult("NOT_EVALUABLE", {}, "TOP_K_EXCEEDED")

    clean_matches = []
    for row in similar_contexts:
        if not isinstance(row, Mapping):
            return SimilarityResult("NOT_EVALUABLE", {}, "INVALID_SIMILAR_CONTEXT")
        match_timestamp = _parse_timestamp(row.get("timestamp"))
        if match_timestamp is None:
            return SimilarityResult("NOT_EVALUABLE", {}, "INVALID_SIMILAR_TIMESTAMP")
        year = match_timestamp.year
        if year == LOCKED_OOS_YEAR:
            return SimilarityResult("NOT_EVALUABLE", {}, "2025_SIMILAR_MATCH_LOCKED")
        if year > LOCKED_OOS_YEAR:
            return SimilarityResult("NOT_EVALUABLE", {}, "FUTURE_SIMILAR_MATCH_FORBIDDEN")
        if year > MAX_SUPPORTED_YEAR:
            return SimilarityResult("NOT_EVALUABLE", {}, "UNSUPPORTED_SIMILAR_MATCH_WINDOW")
        if match_timestamp >= current_timestamp:
            return SimilarityResult("NOT_EVALUABLE", {}, "SIMILAR_MATCH_NOT_STRICTLY_BEFORE_QUERY")
        clean_matches.append(dict(row))

    return SimilarityResult(
        "PASS",
        {
            "current_context": dict(current_context),
            "similar_contexts": clean_matches,
            "top_k": DECLARED_TOP_K,
            "not_a_strategy": True,
            "direction": None,
            "final_trade_decision": None,
        },
    )
