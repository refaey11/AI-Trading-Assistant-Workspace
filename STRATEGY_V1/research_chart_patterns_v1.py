"""Descriptive chart-pattern candidates for the isolated V1 research layer.

Patterns are not entries or trade directions. A double top/bottom is only
labelled FORMING_AWAITING_NECKLINE_BREAK. No legacy MTF fields are produced.
"""
from __future__ import annotations

from math import isfinite
from typing import Mapping, Sequence

DOUBLE_EXTREME_TOLERANCE_ATR = 0.5
MIN_PIVOT_SEPARATION_BARS = 3
MAX_PIVOT_SEPARATION_BARS = 100


def detect_double_extremes(
    pivots: Sequence[Mapping[str, object]],
    atr_by_confirmation_bar: Mapping[int, float],
    tolerance_atr: float = DOUBLE_EXTREME_TOLERANCE_ATR,
    min_separation_bars: int = MIN_PIVOT_SEPARATION_BARS,
    max_separation_bars: int = MAX_PIVOT_SEPARATION_BARS,
) -> list[dict[str, object]]:
    """Return double-top/bottom candidates only after the second pivot confirms."""
    if not isinstance(tolerance_atr, (int, float)) or not isfinite(float(tolerance_atr)) or tolerance_atr <= 0:
        raise ValueError("tolerance_atr must be finite and positive")
    if min_separation_bars < 1 or max_separation_bars < min_separation_bars:
        raise ValueError("invalid pivot separation bounds")

    confirmed = [p for p in pivots if p.get("event_status") == "CONFIRMED" and p.get("side") in ("HIGH", "LOW")]
    confirmed.sort(key=lambda p: int(p["pivot_bar_index"]))
    patterns: list[dict[str, object]] = []

    for side in ("HIGH", "LOW"):
        same_side = [p for p in confirmed if p.get("side") == side]
        for first, second in zip(same_side, same_side[1:]):
            first_index = int(first["pivot_bar_index"])
            second_index = int(second["pivot_bar_index"])
            separation = second_index - first_index
            if separation < min_separation_bars or separation > max_separation_bars:
                continue
            between = [
                p for p in confirmed
                if first_index < int(p["pivot_bar_index"]) < second_index
                and p.get("side") != side
            ]
            if not between:
                continue
            available_at = int(second["confirmed_at_bar_index"])
            if any(int(p["confirmed_at_bar_index"]) > available_at for p in between):
                continue
            atr = atr_by_confirmation_bar.get(available_at)
            if isinstance(atr, bool) or not isinstance(atr, (int, float)) or not isfinite(float(atr)) or atr <= 0:
                continue
            first_price = float(first["price"])
            second_price = float(second["price"])
            distance_atr = abs(second_price - first_price) / float(atr)
            if distance_atr > float(tolerance_atr):
                continue

            if side == "HIGH":
                neckline = min(float(p["price"]) for p in between)
                pattern_type = "DOUBLE_TOP"
            else:
                neckline = max(float(p["price"]) for p in between)
                pattern_type = "DOUBLE_BOTTOM"

            patterns.append({
                "pattern_type": pattern_type,
                "first_pivot_bar_index": first_index,
                "second_pivot_bar_index": second_index,
                "detected_at_bar_index": available_at,
                "first_price": first_price,
                "second_price": second_price,
                "neckline_reference": neckline,
                "similarity_distance_atr": distance_atr,
                "tolerance_atr": float(tolerance_atr),
                "pattern_status": "FORMED_AWAITING_NECKLINE_BREAK",
                "decision_authority": "NONE_RESEARCH_PATTERN_ONLY",
            })

    patterns.sort(key=lambda p: (int(p["detected_at_bar_index"]), str(p["pattern_type"])))
    return patterns
