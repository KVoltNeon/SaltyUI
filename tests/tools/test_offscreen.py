"""Portable checks for the bitmap replay motion report."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"tools"))
from premium import offscreen


class SceneInputTests(unittest.TestCase):
    def test_escape_follows_click_before_next_paint(self):
        body = offscreen.scene_events([(50, 8, 9)], [(50, 27)], [0, 50], 10, 10)
        self.assertLess(body.index("frame.hit"), body.index("salty.Kind.KeyDown"))
        self.assertIn("salty.Kind.KeyUp", body)
        self.assertIn("key: 27", body)

    def test_reject_unobservable_events(self):
        for clicks, keys in (([], [(0, 27)]), ([], [(30, 27)]), ([], [(50, 255)]),
                             ([(50, 10, 9)], []), ([(0, 8, 9)], [])):
            with self.assertRaises(ValueError):
                offscreen.scene_events(clicks, keys, [0, 50], 10, 10)


def sample(ms, x, target, key="42", width=80):
    node = {"name": "card", "key": key, "bounds": [x, 0, 16, 16], "target": [target, 0, 16, 16],
            "visible": True, "clip": [0, 0, width, 40], "moving": x != target}
    return {"ms": ms, "tree": {"nodes": [node]}}


def reflow(*positions):
    return [sample(i*16, x, x, width=1120) for i, x in enumerate(positions)]


class SceneTests(unittest.TestCase):
    def test_layout_motion_needs_a_stationary_sample_while_tree_animates(self):
        frames = reflow(247, 247, 302, 419)
        frames[-1]["tree"]["animating"] = True
        issues = offscreen.motion_issues(frames, "card", 230, False, False)
        self.assertEqual(issues, [{"control": "card", "ms": 48, "reason": "unsettled at final sample"}])
        frames.append(sample(64, 419, 419, width=1120))
        frames[-1]["tree"]["animating"] = True
        self.assertEqual(offscreen.motion_issues(frames, "card", 230, False, False), [])

    def test_layout_sibling_follows_expansion_and_collapse(self):
        frames = reflow(247, 247, 302, 419, 533, 533, 314, 250, 247)
        self.assertEqual(offscreen.motion_issues(frames, "card", 230, False, False), [])
        issues = offscreen.motion_issues(frames, "card", 200, False, False)
        self.assertEqual(issues, [{"control": "card", "ms": 96, "reason": "step 219.00 DIP exceeds 200"}])

    def test_layout_jumps_require_an_intermediate_pose_in_each_direction(self):
        for positions, times in [((0, 0, 24, 24), [32]), ((0, 24, 0), [16, 32]),
                                 ((0, 12, 24, 0), [48]), ((0, 12, 12, 24), [16, 48])]:
            with self.subTest(positions=positions):
                issues = offscreen.motion_issues(reflow(*positions), "card", 32, False, False)
                self.assertEqual([i["ms"] for i in issues], times)
                self.assertTrue(all(i["reason"] == "no intermediate pose between samples" for i in issues))

    def test_reaching_known_target_in_one_step_still_fails(self):
        frames = [sample(0, 0, 0), sample(16, 0, 24), sample(32, 24, 24)]
        issues = offscreen.motion_issues(frames, "card", 32, False, False)
        self.assertEqual(issues, [{"control": "card", "ms": 32, "reason": "no intermediate pose between samples"}])

    def test_motion_diagnostics_retain_control_and_time(self):
        samples = [sample(0, 0, 0), sample(15, 0, 56), sample(32, 70, 56)]
        issues = offscreen.motion_issues(samples, "card", 48, False, False)
        self.assertTrue(all(i["control"] == "card" and i["ms"] == 32 for i in issues))
        self.assertEqual([i["reason"].split()[0] for i in issues],
                         ["hidden", "step", "overshoot", "unsettled"])

    def test_spring_and_instant_policies(self):
        spring = [sample(0, 0, 0), sample(16, 0, 24), sample(32, 28, 24), sample(80, 24, 24)]
        self.assertEqual(offscreen.motion_issues(spring, "42", 32, False, True), [])
        snap = [sample(0, 0, 0), sample(16, 24, 24)]
        self.assertTrue(offscreen.motion_issues(snap, "card", 32, False, False))
        self.assertEqual(offscreen.motion_issues(snap, "card", 32, True, False), [])

    def test_instant_policy_rejects_no_op(self):
        still = [sample(0, 0, 0), sample(16, 0, 0)]
        issues = offscreen.motion_issues(still, "card", 32, True, False)
        self.assertEqual(issues[0]["reason"], "no sampled movement")

    def test_missing_ambiguous_or_no_transition_fails(self):
        still = sample(0, 0, 0)
        for count, reason in ((0, "missing"), (1, "no sampled movement"), (2, "ambiguous")):
            frame = {"ms": 0, "tree": {"nodes": still["tree"]["nodes"] * count}}
            issues = offscreen.motion_issues([frame], "card", 48, False, False)
            self.assertEqual(issues[0]["reason"], reason)
