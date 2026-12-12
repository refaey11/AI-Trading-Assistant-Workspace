import unittest

from research_pivots_v1 import detect_confirmed_pivots
from research_chart_patterns_v1 import detect_double_extremes


def bars_from(highs, lows):
    rows = []
    for i, (high, low) in enumerate(zip(highs, lows)):
        rows.append({
            "bar_index": i,
            "timestamp": f"opaque-{i}",
            "is_closed": True,
            "open": (high + low) / 2,
            "high": high,
            "low": low,
            "close": (high + low) / 2,
        })
    return rows


class ResearchPivotTests(unittest.TestCase):
    def test_pivot_is_only_available_after_right_bars_close(self):
        bars = bars_from([102, 102, 106, 102, 102], [99, 99, 99, 99, 99])
        self.assertEqual(detect_confirmed_pivots(bars[:4]), [])
        events = detect_confirmed_pivots(bars)
        high = [e for e in events if e["side"] == "HIGH"]
        self.assertEqual(len(high), 1)
        self.assertEqual(high[0]["pivot_bar_index"], 2)
        self.assertEqual(high[0]["confirmed_at_bar_index"], 4)

    def test_equal_high_plateau_is_not_tie_broken(self):
        bars = bars_from([102, 102, 106, 106, 102, 102], [99] * 6)
        events = detect_confirmed_pivots(bars)
        self.assertFalse(any(e["side"] == "HIGH" for e in events))

    def test_dual_high_low_candidate_is_quarantined(self):
        bars = bars_from([102, 102, 106, 102, 102], [99, 99, 95, 99, 99])
        events = detect_confirmed_pivots(bars)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["side"], "AMBIGUOUS")
        self.assertEqual(events[0]["event_status"], "QUARANTINED_DUAL_PIVOT")

    def test_future_append_does_not_change_confirmed_past_events(self):
        bars = bars_from([102, 102, 106, 102, 102, 102], [99] * 6)
        before = detect_confirmed_pivots(bars)
        extended = bars + [{
            "bar_index": 6, "timestamp": "future", "is_closed": True,
            "open": 100, "high": 130, "low": 70, "close": 100,
        }]
        after = detect_confirmed_pivots(extended)
        self.assertEqual(before, after[:len(before)])

    def test_double_top_candidate_appears_only_after_second_pivot_confirmation(self):
        highs = [102.0] * 15
        lows = [99.0] * 15
        highs[3] = 106.0
        lows[7] = 97.0
        highs[12] = 106.2
        bars = bars_from(highs, lows)

        early_pivots = detect_confirmed_pivots(bars[:14])
        self.assertEqual(detect_double_extremes(early_pivots, {14: 2.0}), [])

        pivots = detect_confirmed_pivots(bars)
        patterns = detect_double_extremes(pivots, {14: 2.0})
        self.assertEqual(len(patterns), 1)
        self.assertEqual(patterns[0]["pattern_type"], "DOUBLE_TOP")
        self.assertEqual(patterns[0]["detected_at_bar_index"], 14)
        self.assertEqual(patterns[0]["pattern_status"], "FORMED_AWAITING_NECKLINE_BREAK")
        self.assertEqual(patterns[0]["decision_authority"], "NONE_RESEARCH_PATTERN_ONLY")

    def test_missing_atr_does_not_infer_pattern(self):
        highs = [102.0] * 15
        lows = [99.0] * 15
        highs[3] = 106.0
        lows[7] = 97.0
        highs[12] = 106.2
        pivots = detect_confirmed_pivots(bars_from(highs, lows))
        self.assertEqual(detect_double_extremes(pivots, {}), [])

    def test_invalid_pivot_parameters_are_rejected(self):
        bars = bars_from([102, 106, 102], [99, 99, 99])
        with self.assertRaises(ValueError):
            detect_confirmed_pivots(bars, left_bars=0, right_bars=2)


if __name__ == "__main__":
    unittest.main()
