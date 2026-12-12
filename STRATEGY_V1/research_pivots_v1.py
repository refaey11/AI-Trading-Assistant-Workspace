"""Isolated research pivot detector; not a replacement for legacy MTF producers.

Uses strict L=2/R=2 local extrema by default. A pivot is only available after
all right-side bars are explicitly closed. Equal-high/low plateaus are not
resolved by a tie-break; simultaneous high+low candidates are quarantined.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

DEFAULT_LEFT_BARS = 2
DEFAULT_RIGHT_BARS = 2


def detect_confirmed_pivots(
    bars: Sequence[Mapping[str, Any]],
    left_bars: int = DEFAULT_LEFT_BARS,
    right_bars: int = DEFAULT_RIGHT_BARS,
) -> list[dict[str, Any]]:
    if isinstance(left_bars, bool) or not isinstance(left_bars, int) or left_bars < 1:
        raise ValueError("left_bars must be a positive integer")
    if isinstance(right_bars, bool) or not isinstance(right_bars, int) or right_bars < 1:
        raise ValueError("right_bars must be a positive integer")

    previous_index = None
    for i, bar in enumerate(bars):
        if bar.get("is_closed") is not True:
            raise ValueError(f"bar {i} is not closed")
        index = bar.get("bar_index")
        if isinstance(index, bool) or not isinstance(index, int):
            raise ValueError(f"bar {i} requires integer bar_index")
        if previous_index is not None and index != previous_index + 1:
            raise ValueError("bar_index must be contiguous and increasing")
        previous_index = index
        for field in ("high", "low"):
            value = bar.get(field)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"bar {i} {field} must be numeric")
        if float(bar["high"]) < float(bar["low"]):
            raise ValueError(f"bar {i} has high below low")
        if not isinstance(bar.get("timestamp"), str) or not bar["timestamp"]:
            raise ValueError(f"bar {i} requires opaque timestamp")

    events: list[dict[str, Any]] = []
    first_confirmation = left_bars + right_bars
    for confirmation_pos in range(first_confirmation, len(bars)):
        pivot_pos = confirmation_pos - right_bars
        candidate = bars[pivot_pos]
        left = bars[pivot_pos - left_bars:pivot_pos]
        right = bars[pivot_pos + 1:confirmation_pos + 1]
        high = float(candidate["high"])
        low = float(candidate["low"])
        is_high = all(high > float(x["high"]) for x in left + right)
        is_low = all(low < float(x["low"]) for x in left + right)

        common = {
            "pivot_bar_index": candidate["bar_index"],
            "pivot_timestamp": candidate["timestamp"],
            "confirmed_at_bar_index": bars[confirmation_pos]["bar_index"],
            "confirmed_at_timestamp": bars[confirmation_pos]["timestamp"],
            "left_bars": left_bars,
            "right_bars": right_bars,
            "availability_rule": "AFTER_RIGHT_BARS_CLOSED",
            "decision_authority": "NONE_RESEARCH_STRUCTURE_ONLY",
        }
        if is_high and is_low:
            events.append({**common, "side": "AMBIGUOUS", "price": None, "event_status": "QUARANTINED_DUAL_PIVOT"})
        elif is_high:
            events.append({**common, "side": "HIGH", "price": high, "event_status": "CONFIRMED"})
        elif is_low:
            events.append({**common, "side": "LOW", "price": low, "event_status": "CONFIRMED"})
    return events
