"""Headless tests for the offline Atlas timing report."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "premium"))
import wheel_report as report


def fixture():
    # Alternating launch order and a single slow up event in each candidate process.
    order = ("baseline", "adaptive", "adaptive", "baseline")
    trials = [dict(app=app, clicks_ms=[10, 10], scroll_ms=[20, 50 if app == "adaptive" else 20])
              for app in order]
    click = dict(n=4, min=10, max=10, median=10, p95=10)
    baseline = dict(n=4, min=20, max=20, median=20, p95=20)
    adaptive = dict(n=4, min=20, max=50, median=35, p95=50)
    return {
        "exe_sha256": {"baseline": "abc", "adaptive": "def"},
        "trials": trials, "aborts": [{"round": 2, "app": "baseline"}],
        "summary": {"baseline": dict(click_ms=click, scroll_ms=baseline),
                    "adaptive": dict(click_ms=click, scroll_ms=adaptive)},
    }


class WheelReportTests(unittest.TestCase):
    def test_nearest_rank_and_round_pairing(self):
        self.assertEqual(report.quantile(range(1, 61)), 57)
        data = fixture()
        discrete, clusters, retries = [], [], []
        report.paired_report("sample", data, discrete, clusters, retries)
        self.assertIn("20.000 / 50.000 | +30.000 (+150.0%) | 0 / 2 | 0 / 2", discrete[1])
        self.assertIn("| 0 / 0 | 0 / 2 | 0, 0 | 1, 1 | +150.0% to +150.0%", clusters[0])
        self.assertEqual(retries, ["sample round 2 baseline (1)"])

    def test_whole_round_resampling_preserves_matched_changes(self):
        a = [{"scroll_ms": [i, i * 2]} for i in range(1, 6)]
        b = [{"scroll_ms": [i * 2, i * 4]} for i in range(1, 6)]
        self.assertEqual(report.sensitivity(a, b), "+100.0% to +100.0% | +100.0% to +100.0%")

    def test_rejects_missing_trial_or_stale_summary(self):
        data = fixture()
        data["trials"][0]["app"] = "adaptive"
        with self.assertRaisesRegex(ValueError, "duplicate or missing"):
            report.paired_report("bad", data, [], [], [])
        data = fixture()
        data["summary"]["adaptive"]["scroll_ms"]["p95"] = 20
        with self.assertRaisesRegex(ValueError, "inconsistent p95"):
            report.paired_report("bad", data, [], [], [])
        with self.assertRaisesRegex(ValueError, "invalid time"):
            report.checked([1, math.nan], {}, "bad")

    def test_rejects_malformed_instrumentation(self):
        data = {"instrumented_sha256": dict.fromkeys(report.APPS, "test"),
                "columns_ms": report.COLUMNS,
                "trials": [dict(app=app, samples=[[1, 2, 3, 9, 30]] * 2) for app in report.APPS]}
        with self.assertRaisesRegex(ValueError, "instrumented total"):
            report.instrumented_report("bad", data, [])

    def test_continuous_observer_units_and_stall_threshold(self):
        trials = [dict(app=app, intervals_ns=[10000000, 50000000], elapsed_ns=60000000,
                       stationary_getpixel_ns=[1500000] * 24) for app in report.APPS]
        summary = dict(interval_ms=dict(median=30, p95=50, p99=50, max=50),
                       at_least_50_ms=1, observed_scrolls=2)
        data = dict(trials=trials, pairs_per_trial=1, binary_sha256=dict.fromkeys(report.APPS, "test"),
                    summary=dict.fromkeys(report.APPS, summary))
        lines = []
        report.continuous_report("sample", data, lines)
        self.assertIn("| 2 | 30.000 / 50.000 | 1 | 24 | 1.500 / 1.500 |", lines[1])
        trials[0]["elapsed_ns"] = 0
        with self.assertRaisesRegex(ValueError, "continuous trial"):
            report.continuous_report("bad", data, [])


if __name__ == "__main__":
    unittest.main()
