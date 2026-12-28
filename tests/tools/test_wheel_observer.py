"""Pure Python replay of wheel observation. No application or desktop imports."""
import argparse
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from premium import wheel_observer as observer


class FakeDesktop:
    def __init__(self):
        self.time = 8_000_000_000_000_000
        self.actions = []
        self.colors = []
        self.cost = 4_000_000
        self.exit = None

    def clock(self):
        return self.time

    def sleep(self, seconds):
        self.actions.append("sleep")
        self.time += round(seconds * 1e9) + 17

    def read(self, x, y):
        if (x, y) != (580, 656):
            raise AssertionError("Wrong marker")
        self.actions.append("pixel")
        self.time += self.cost
        return self.colors.pop(0)

    def post(self, delta):
        self.actions.append(delta)
        self.time += 1_000_000

    def poll(self):
        self.time += 200_000
        return self.exit

    def attach(self, variant):
        return observer.WheelObserver(variant, self.time, clock=self.clock, sleep=self.sleep)

    def measure(self, probe, delta=-120):
        previous, expected = (50, 200) if delta < 0 else (200, 50)
        return probe.observe(previous, expected, delta, read=self.read, post=self.post,
                             poll=self.poll, distance=lambda x, y: abs(x-y))


class WheelObserverTests(unittest.TestCase):
    def test_counterbalanced_variants_preserve_single_default_launch(self):
        self.assertEqual(observer.variants(False, 1), (None,))
        self.assertEqual(observer.variants(True, 0), ("after_sleep", "before_sleep"))
        self.assertEqual(observer.variants(True, 1), ("before_sleep", "after_sleep"))
        with self.assertRaises(ValueError):
            FakeDesktop().attach("unknown")

    def test_separate_output_and_explicit_override(self):
        default = Path("build/wheel.json")
        for flags, expected in [
                ([], default), (["--diagnose-wheel"], Path("build/wheel-observer.json")),
                (["--diagnose-wheel", "--output", "tmp.json"], Path("tmp.json"))]:
            with patch.object(sys, "argv", ["fake", *flags]):
                args = observer.parse_options(argparse.ArgumentParser(), default)
                self.assertEqual(args.output, expected)
        flags = ["fake", "--diagnose-wheel", "--output", str(default)]
        with patch.object(sys, "argv", flags), redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            observer.parse_options(argparse.ArgumentParser(), default)

    def test_each_read_has_an_offset_and_cost_with_clock_origin_removed(self):
        for phase in (observer.BEFORE, observer.AFTER):
            host = FakeDesktop()
            probe = host.attach(phase)
            host.colors = [58, 191, 192]
            self.assertEqual(host.measure(probe), 9.2)
            layout = ["pixel", "sleep"] if phase == observer.BEFORE else ["sleep", "pixel"]
            self.assertEqual(host.actions, layout + [-120, "pixel", "pixel"])
            record = probe.samples[0]
            self.assertEqual(record["variant"], phase)
            self.assertEqual(record["programmed_delay_ms"], 61)
            self.assertEqual(record["sleep_ns"], 61_000_017)
            self.assertEqual(record["prior"]["duration_ns"], 4_000_000)
            self.assertEqual(record["prior_end_to_post_ns"], 61_000_017 if phase == observer.BEFORE else 0)
            self.assertEqual(record["post_start_ns"], 65_000_017)
            self.assertEqual(record["post_end_ns"], 66_000_017)
            self.assertEqual(record["observed_ns"], 74_200_017)
            self.assertEqual(record["poll_ns"], 8_000_000)
            a, b = record["polls"]
            self.assertEqual(a["from_post_ns"], 1_000_000)
            self.assertIsNone(a["start_interval_ns"])
            self.assertEqual(b["start_interval_ns"], 4_200_000)
            self.assertEqual(b["end_ns"] - b["start_ns"], 4_000_000)
            self.assertIsNone(record["observed_interval_ns"])
            self.assertIsNone(record["post_interval_ns"])

    def test_intervals_and_phase_differences_align_identical_directions_and_delays(self):
        trials = []
        for phase in (observer.AFTER, observer.BEFORE):
            host = FakeDesktop()
            probe = host.attach(phase)
            if phase == observer.AFTER:
                host.cost += 1_000_000
            for i in range(8):
                host.colors = [200, 50] if i % 2 else [50, 200]
                host.measure(probe, 120 if i % 2 else -120)
            self.assertEqual([r["programmed_delay_ms"] for r in probe.samples], [61, 62, 63, 64, 65, 66, 67, 61])
            trials.append(dict(app="example", round=1, variant=phase, observer=probe.samples))
        pairs = observer.paired_differences(trials)["pairs"][0]["samples"]
        self.assertEqual(pairs[0]["latency_ns"], 1_000_000)
        self.assertIsNone(pairs[0]["post_interval_ns"])
        self.assertEqual(pairs[1]["post_interval_ns"], 2_000_000)
        self.assertEqual(pairs[1]["observed_interval_ns"], 2_000_000)
        self.assertEqual(pairs[1]["prior_end_to_post_ns"], -62_000_017)
        with self.assertRaises(ValueError):
            observer.paired_differences(trials[:1])
        trials[0]["observer"][1]["delta"] = -120
        with self.assertRaises(ValueError):
            observer.paired_differences(trials)

    def test_failed_precondition_exit_and_timeout_do_not_report_samples(self):
        host = FakeDesktop()
        probe = host.attach(observer.BEFORE)
        host.colors = [59]
        with self.assertRaisesRegex(RuntimeError, "expected prior"):
            host.measure(probe)
        self.assertEqual(host.actions, ["pixel"])
        host.colors = [50, 50]
        host.exit = 7
        with self.assertRaisesRegex(RuntimeError, "exited with 7"):
            host.measure(probe)
        host.exit = None
        host.cost = 1_000_000_000
        host.colors = [50] * 4
        with self.assertRaises(TimeoutError):
            host.measure(probe)
        self.assertEqual(probe.samples, [])


if __name__ == "__main__":
    unittest.main()
