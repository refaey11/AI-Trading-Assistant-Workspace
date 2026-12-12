"""Research-only OHLC feature extraction for Adaptive Multi-Evidence Strategy V1.

Descriptive features only: no BUY/SELL, trade candidates, sizing, SL/TP or orders.
Input bars must be closed and supplied in source order with contiguous bar_index.
Timestamps are opaque strings: no timezone or UTC inference is performed.
Volume is optional and requires a declared source identifier.
"""
from __future__ import annotations

from collections import deque
from math import isfinite
from typing import Any, Mapping, Sequence

EMA_FAST = 20
EMA_SLOW = 50
ATR_PERIOD = 14
STRUCTURE_LOOKBACK = 20
VOLUME_LOOKBACK = 20


class FeatureInputError(ValueError):
    """Input violates the research feature contract."""


def _number(row: Mapping[str, Any], key: str) -> float:
    value = row.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FeatureInputError(f"{key} must be a finite number")
    value = float(value)
    if not isfinite(value):
        raise FeatureInputError(f"{key} must be a finite number")
    return value


def _validate_bars(bars: Sequence[Mapping[str, Any]]) -> None:
    previous_index = None
    for pos, row in enumerate(bars):
        if not isinstance(row, Mapping):
            raise FeatureInputError(f"bar {pos} must be a mapping")
        if row.get("is_closed") is not True:
            raise FeatureInputError(f"bar {pos} is not explicitly marked closed")
        index = row.get("bar_index")
        if isinstance(index, bool) or not isinstance(index, int):
            raise FeatureInputError(f"bar {pos} requires integer bar_index")
        if previous_index is not None and index != previous_index + 1:
            raise FeatureInputError("bar_index must be contiguous and increasing")
        previous_index = index
        if not isinstance(row.get("timestamp"), str) or not row["timestamp"]:
            raise FeatureInputError(f"bar {pos} requires opaque source timestamp")
        o, h, low, c = (_number(row, k) for k in ("open", "high", "low", "close"))
        if min(o, h, low, c) <= 0:
            raise FeatureInputError(f"bar {pos} prices must be positive")
        if h < max(o, low, c) or low > min(o, h, c):
            raise FeatureInputError(f"bar {pos} has inconsistent OHLC geometry")
        volume = row.get("volume")
        if volume is not None:
            if isinstance(volume, bool) or not isinstance(volume, (int, float)):
                raise FeatureInputError(f"bar {pos} volume must be numeric or null")
            if not isfinite(float(volume)) or float(volume) < 0:
                raise FeatureInputError(f"bar {pos} volume must be finite and non-negative")
            source_id = row.get("volume_source_id")
            if not isinstance(source_id, str) or not source_id.strip():
                raise FeatureInputError(f"bar {pos} volume requires volume_source_id")


def build_features(bars: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Build point-in-time descriptive features; each row uses current/past bars only."""
    _validate_bars(bars)
    if not bars:
        return []

    output: list[dict[str, Any]] = []
    fast_ema = slow_ema = atr = None
    tr_seed: list[float] = []
    prior_highs: deque[float] = deque(maxlen=STRUCTURE_LOOKBACK)
    prior_lows: deque[float] = deque(maxlen=STRUCTURE_LOOKBACK)
    # One slot per prior bar, including missing volume. Never bridge gaps or mix feeds.
    prior_volumes: deque[tuple[float | None, str | None]] = deque(maxlen=VOLUME_LOOKBACK)
    previous_close = None
    previous_candle = None

    for i, row in enumerate(bars):
        o, h, low, c = (float(row[k]) for k in ("open", "high", "low", "close"))
        alpha_fast = 2.0 / (EMA_FAST + 1)
        alpha_slow = 2.0 / (EMA_SLOW + 1)
        fast_ema = c if fast_ema is None else alpha_fast * c + (1 - alpha_fast) * fast_ema
        slow_ema = c if slow_ema is None else alpha_slow * c + (1 - alpha_slow) * slow_ema

        tr = h - low if previous_close is None else max(
            h - low, abs(h - previous_close), abs(low - previous_close)
        )
        if atr is None:
            tr_seed.append(tr)
            if len(tr_seed) == ATR_PERIOD:
                atr = sum(tr_seed) / ATR_PERIOD
        else:
            atr = ((ATR_PERIOD - 1) * atr + tr) / ATR_PERIOD

        candle_range = h - low
        body = abs(c - o)
        upper_wick = h - max(o, c)
        lower_wick = min(o, c) - low
        resistance = max(prior_highs) if len(prior_highs) == STRUCTURE_LOOKBACK else None
        support = min(prior_lows) if len(prior_lows) == STRUCTURE_LOOKBACK else None
        spread_atr = (fast_ema - slow_ema) / atr if atr is not None and atr > 0 else None

        bullish_engulfing = bearish_engulfing = False
        if previous_candle is not None:
            po, pc = previous_candle
            bullish_engulfing = pc < po and c > o and o <= pc and c >= po
            bearish_engulfing = pc > po and c < o and o >= pc and c <= po

        volume = row.get("volume")
        source_id = row.get("volume_source_id") if volume is not None else None
        baseline = None
        if (
            volume is not None
            and len(prior_volumes) == VOLUME_LOOKBACK
            and all(v is not None and sid == source_id for v, sid in prior_volumes)
        ):
            baseline = sum(v for v, _ in prior_volumes if v is not None) / VOLUME_LOOKBACK
        volume_ratio = (
            float(volume) / baseline
            if volume is not None and baseline is not None and baseline > 0
            else None
        )

        output.append({
            "bar_index": row["bar_index"],
            "timestamp": row["timestamp"],
            "feature_status": "READY" if i >= max(EMA_SLOW - 1, ATR_PERIOD - 1, STRUCTURE_LOOKBACK) else "WARMUP",
            "ema_fast": fast_ema if i >= EMA_FAST - 1 else None,
            "ema_slow": slow_ema if i >= EMA_SLOW - 1 else None,
            "ema_spread_atr": spread_atr if i >= EMA_SLOW - 1 else None,
            "trend_context": (
                1 if spread_atr > 0 else -1 if spread_atr < 0 else 0
            ) if i >= EMA_SLOW - 1 and spread_atr is not None else None,
            "atr_14": atr,
            "prior_resistance_20": resistance,
            "prior_support_20": support,
            "distance_to_resistance_atr": (
                (resistance - c) / atr if resistance is not None and atr is not None and atr > 0 else None
            ),
            "distance_to_support_atr": (
                (c - support) / atr if support is not None and atr is not None and atr > 0 else None
            ),
            "candle_body": body,
            "candle_range": candle_range,
            "body_ratio": body / candle_range if candle_range > 0 else 0.0,
            "upper_wick_ratio": upper_wick / candle_range if candle_range > 0 else 0.0,
            "lower_wick_ratio": lower_wick / candle_range if candle_range > 0 else 0.0,
            "bullish_engulfing": bullish_engulfing,
            "bearish_engulfing": bearish_engulfing,
            "volume_source_id": source_id,
            "volume_baseline_20": baseline,
            "volume_ratio_20": volume_ratio,
            "volume_status": "SOURCE_BACKED" if volume is not None else "UNAVAILABLE",
            "chart_pattern_status": "BLOCKED_PIVOT_PRODUCER_CONTRACT",
            "mtf_legacy_status": "QUARANTINED_PRODUCER_SEMANTICS_UNRESOLVED",
            "decision_authority": "NONE_RESEARCH_FEATURES_ONLY",
        })

        # Append current bar only after emitting its features: all rolling levels
        # and volume baselines therefore use strictly prior bars.
        prior_highs.append(h)
        prior_lows.append(low)
        prior_volumes.append((float(volume), source_id) if volume is not None else (None, None))
        previous_close = c
        previous_candle = (o, c)

    return output
