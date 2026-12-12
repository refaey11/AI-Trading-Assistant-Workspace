import unittest

from adaptive_multi_evidence_features_v1 import FeatureInputError, build_features


def make_bars(count=60, volume=100.0, source="broker_tick_count"):
    rows = []
    for i in range(count):
        open_price = 100.0 + i * 0.1
        close_price = open_price + 0.05
        row = {
            "bar_index": i,
            "timestamp": f"source-time-{i}",
            "is_closed": True,
            "open": open_price,
            "high": close_price + 0.5,
            "low": open_price - 0.5,
            "close": close_price,
        }
        if volume is not None:
            row["volume"] = volume
            row["volume_source_id"] = source
        rows.append(row)
    return rows


class AdaptiveMultiEvidenceFeatureTests(unittest.TestCase):
    def test_empty_input(self):
        self.assertEqual(build_features([]), [])

    def test_warmup_and_ready_boundary(self):
        features = build_features(make_bars(60))
        self.assertEqual(features[48]["feature_status"], "WARMUP")
        self.assertEqual(features[49]["feature_status"], "READY")
        self.assertIsNone(features[48]["ema_slow"])
        self.assertIsNotNone(features[49]["ema_slow"])
        self.assertIsNotNone(features[49]["atr_14"])

    def test_support_resistance_use_prior_twenty_bars_only(self):
        bars = make_bars(25)
        features = build_features(bars)
        expected_resistance = max(row["high"] for row in bars[0:20])
        expected_support = min(row["low"] for row in bars[0:20])
        self.assertAlmostEqual(features[20]["prior_resistance_20"], expected_resistance)
        self.assertAlmostEqual(features[20]["prior_support_20"], expected_support)

    def test_future_append_does_not_change_past_features(self):
        bars = make_bars(60)
        baseline = build_features(bars)
        extended = build_features(bars + make_bars(1)[0:0] + [{
            "bar_index": 60,
            "timestamp": "future-only",
            "is_closed": True,
            "open": 106.0,
            "high": 120.0,
            "low": 90.0,
            "close": 115.0,
            "volume": 9000.0,
            "volume_source_id": "broker_tick_count",
        }])
        self.assertEqual(baseline, extended[:60])

    def test_volume_requires_twenty_contiguous_prior_bars_from_same_source(self):
        bars = make_bars(25)
        features = build_features(bars)
        self.assertEqual(features[19]["volume_ratio_20"], None)
        self.assertAlmostEqual(features[20]["volume_baseline_20"], 100.0)
        self.assertAlmostEqual(features[20]["volume_ratio_20"], 1.0)

        mixed = make_bars(25)
        mixed[10]["volume"] = None
        mixed[10].pop("volume_source_id")
        mixed_features = build_features(mixed)
        self.assertIsNone(mixed_features[20]["volume_baseline_20"])

    def test_volume_source_change_does_not_mix_feeds(self):
        bars = make_bars(25)
        bars[20]["volume_source_id"] = "different_feed"
        features = build_features(bars)
        self.assertIsNone(features[20]["volume_ratio_20"])

    def test_missing_volume_is_not_zero_filled(self):
        features = build_features(make_bars(25, volume=None))
        self.assertEqual(features[24]["volume_status"], "UNAVAILABLE")
        self.assertIsNone(features[24]["volume_ratio_20"])

    def test_engulfing_pattern_is_descriptive(self):
        bars = make_bars(2)
        bars[0].update({"open": 102.0, "high": 103.0, "low": 99.0, "close": 100.0})
        bars[1].update({"open": 99.0, "high": 104.0, "low": 98.0, "close": 103.0})
        features = build_features(bars)
        self.assertTrue(features[1]["bullish_engulfing"])
        self.assertFalse(features[1]["bearish_engulfing"])
        self.assertEqual(features[1]["decision_authority"], "NONE_RESEARCH_FEATURES_ONLY")

    def test_naive_or_opaque_timestamp_is_preserved_not_interpreted(self):
        bars = make_bars(1)
        bars[0]["timestamp"] = "2020-01-01 10:00:00"
        self.assertEqual(build_features(bars)[0]["timestamp"], "2020-01-01 10:00:00")

    def test_rejects_open_bar(self):
        bars = make_bars(1)
        bars[0]["is_closed"] = False
        with self.assertRaises(FeatureInputError):
            build_features(bars)

    def test_rejects_noncontiguous_bar_index(self):
        bars = make_bars(2)
        bars[1]["bar_index"] = 3
        with self.assertRaises(FeatureInputError):
            build_features(bars)

    def test_rejects_invalid_ohlc(self):
        bars = make_bars(1)
        bars[0]["high"] = bars[0]["close"] - 1.0
        with self.assertRaises(FeatureInputError):
            build_features(bars)

    def test_chart_patterns_and_legacy_mtf_remain_blocked(self):
        features = build_features(make_bars(55))
        last = features[-1]
        self.assertEqual(last["chart_pattern_status"], "BLOCKED_PIVOT_PRODUCER_CONTRACT")
        self.assertEqual(last["mtf_legacy_status"], "QUARANTINED_PRODUCER_SEMANTICS_UNRESOLVED")


if __name__ == "__main__":
    unittest.main()
