"""Portable checks for the bitmap replay motion report."""
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"tools"))
from premium import offscreen


class SceneInputTests(unittest.TestCase):
    def test_sizes_replay_the_same_tap_and_identify_failures(self):
        runs = []

        def capture(args, *_):
            runs.append((args.width, args.height, args.tap))
            if args.width == 360:
                raise ValueError("obscured")

        argv = ["preview", "--app", "main.blood", "--sizes", "360x800", "1120x800",
                "--times-ms", "0", "16", "--tap", "16", "play"]
        with (tempfile.TemporaryDirectory() as tmp, patch.object(offscreen, "ROOT", Path(tmp)),
              patch.object(offscreen, "capture", capture), patch.object(sys, "argv", argv),
              patch.object(sys, "platform", "linux"), patch.object(sys, "byteorder", "little"),
              patch.object(offscreen.shutil, "which", return_value="tool"),
              patch("sys.stdout", StringIO()), patch("sys.stderr", StringIO()) as errors,
              self.assertRaises(SystemExit) as failure):
            offscreen.main()
        self.assertEqual(failure.exception.code, 1)
        self.assertIn("360x800 failed: obscured", errors.getvalue())
        self.assertEqual(runs, [(360, 800, [(16, "play")]), (1120, 800, [(16, "play")])])

    def test_workspace_keeps_native_sources_and_caps_private_to_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            app = root/"desk/main.blood"
            manifest = root/"desk/package.blood"
            stage = root/"scratch"
            stage.mkdir()
            (root/"workspace.blood").write_text('Workspace { members: [\n'
                '"desk", "audio", // "unrelated"\n"salty"] }')
            for name in ("desk", "audio", "salty", "unrelated"):
                (root/name).mkdir()
                (root/name/"package.blood").write_text("Package { caps: [.Fs] }")
            app.touch()
            (root/"audio/host.c").touch()
            (root/"audio/state.json").touch()
            client = offscreen.stage_workspace(stage,root,app,"desk")
            self.assertTrue((stage/"audio/host.c").exists())
            self.assertFalse((stage/"audio/state.json").exists())
            self.assertFalse((stage/"salty").exists())
            self.assertFalse((stage/"unrelated").exists())
            self.assertIn(".Stdio", (client/"package.blood").read_text())
            self.assertNotIn(".Stdio", manifest.read_text())
            self.assertNotIn(".Stdio", (stage/"audio/package.blood").read_text())

    def test_preview_caps_preserve_dependencies_and_implicit_defaults(self):
        deps = 'deps: [Dep { name: "salty" caps: [.Fs] }]'
        source = 'Package { // caps: [.Env]\n' + deps + '\n    caps : [ .Fs, .Env ]\n}'
        prepared = offscreen.preview_manifest(source)
        self.assertIn(deps, prepared)
        self.assertEqual(prepared.replace('.Stdio, ', ''), source)
        self.assertEqual(prepared.count('.Stdio'), 1)
        self.assertEqual(offscreen.preview_manifest(prepared), prepared)
        self.assertEqual(offscreen.preview_manifest("Package { caps: [] }"), "Package { caps: [.Stdio] }")
        implicit = 'Package { ' + deps + ' }'
        self.assertEqual(offscreen.preview_manifest(implicit), implicit)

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

    def test_key_hold_separates_repeat_and_release(self):
        keys = [(50, "down+shift+32"), (300, "repeat+shift+32"), (600, "up+shift+32")]
        body = offscreen.scene_events([], keys, [0, 50, 300, 600], 10, 10)
        self.assertEqual(body.count("[salty.Kind.KeyDown]"), 2)
        self.assertEqual(body.count("[salty.Kind.KeyUp]"), 1)
        self.assertEqual(body.count("key: 32, modifiers: 1"), 3)
        self.assertEqual(body.count("delta: 1.0"), 1)
        self.assertLess(body.index("delta: 1.0"), body.index("salty.Kind.KeyUp"))
        for invalid in ("repeat", "down+up+32", "shift+up+32"):
            with self.assertRaises(ValueError):
                offscreen.scene_events([], [(50, invalid)], [0, 50], 10, 10)

    def test_named_tap_uses_checked_click_at_sample_time_before_keys(self):
        body = offscreen.scene_events([], [(50, 27)], [0, 50], 10, 10, [(50, "play-1")])
        self.assertLess(body.index("frame.time_ns = now"), body.index("salty.interact"))
        self.assertIn('frame.snapshot(),"play-1",.Click', body)
        self.assertLess(body.index("!(outcome is .Delivered(_))"), body.index("salty.Kind.KeyDown"))

    def test_tap_requires_a_later_sample_and_safe_literal(self):
        for tap in ((0, "a"), (20, "a"), (50, ""), (50, 'a"'), (50, "$name")):
            with self.subTest(tap=tap), self.assertRaises(ValueError):
                offscreen.scene_events([], [], [0, 50], 10, 10, [tap])

    def test_drag_modifiers_and_composition_reach_dispatch_in_order(self):
        body = offscreen.scene_events([], [(70, "ctrl+shift+35")], [0, 30, 50, 70], 20, 10,
            pointers=[("down", 30, 2, 5, 0), ("move", 50, 19, 5, 0), ("up", 70, 19, 5, 0)],
            inputs=[("Composition", 70, "文"), ("Text", 70, '$"\n🌸')])
        steps = ["[salty.Kind.Down]", "[salty.Kind.Move]", "[salty.Kind.Up]", "key: 35, modifiers: 3",
                 "kind: .Composition", "kind: .Text"]
        self.assertEqual(sorted(steps, key=body.index), steps)
        self.assertIn(r"\u{24}\u{22}\u{a}\u{1f338}", body)
        self.assertEqual(body.count("sample_effects("), 6)
        self.assertNotIn("frame.hit(", body)

    def test_preedit_cursor_uses_one_based_transport_and_rejects_split_utf8(self):
        for at in [0, 3, 7]:
            body = offscreen.scene_events([], [], [0, 10], 10, 10, inputs=[("Composition", 10, "文🌸", at)])
            self.assertIn("kind: .Composition, data: .{ key: "+str(at+1)+" }", body)
        for at in [-1, 1, 2, 4, 5, 6, 8, "0", True]:
            with self.subTest(at=at), self.assertRaisesRegex(ValueError, "UTF-8 byte boundary"):
                offscreen.scene_events([], [], [0, 10], 10, 10, inputs=[("Composition", 10, "文🌸", at)])

    def test_secondary_press_and_release_keep_their_own_button(self):
        body = offscreen.scene_events([], [(150, "shift+121")], [0, 50, 100, 150], 64, 64,
            pointers=[("secondary-down", 50, 8, 9, 0), ("secondary-up", 100, 12, 15, 0)])
        self.assertEqual(body.count("if code < 5 { 2 }"), 2)
        self.assertLess(body.index("salty.Kind.Down"), body.index("salty.Kind.Up"))
        self.assertIn("key: 121, modifiers: 1", body)
        self.assertNotIn("frame.hit(", body)

    def test_precise_wheel_distinguishes_whole_steps_and_keeps_fractions(self):
        body = offscreen.scene_events([], [], [0, 50, 100, 150], 64, 64,
            pointers=[("wheel", 50, 8, 9, -1), ("precise-wheel", 100, 8, 9, -1),
                      ("precise-wheel", 150, 8, 9, 0.125)])
        self.assertEqual(body.count("[salty.Kind.Wheel]"), 3)
        self.assertEqual(body.count("else { 1 }, kind: code"), 2)
        self.assertEqual(body.count("delta: -1.0"), 2)
        self.assertIn("delta: 0.125", body)
        for delta in [float("nan"), float("inf"), -4e38, True, "1"]:
            with self.subTest(delta=delta), self.assertRaisesRegex(ValueError, "finite f32"):
                offscreen.scene_events([], [], [0, 10], 10, 10, pointers=[("wheel", 10, 0, 0, delta)])

    def test_replay_rejects_invalid_modifiers_and_out_of_sample_text(self):
        self.assertEqual(offscreen.key_parts("super+ctrl+75"), (75, 18))
        for spec in ("ctrl+ctrl+9", "cmd+8", "shift+", "0", "alt+255", "1}"):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                offscreen.scene_events([], [(10, spec)], [0, 10], 10, 10)
        for event in (("Text", 0, "x"), ("Text", 5, "x"), ("Text", 10, "\0")):
            with self.assertRaises(ValueError):
                offscreen.scene_events([], [], [0, 10], 10, 10, inputs=[event])


def sample(ms, x, target, key="42", width=80):
    node = {"name": "card", "key": key, "bounds": [x, 0, 16, 16], "target": [target, 0, 16, 16],
            "visible": True, "clip": [0, 0, width, 40], "moving": x != target}
    return {"ms": ms, "tree": {"nodes": [node]}}


def reflow(*positions):
    return [sample(i*16, x, x, width=1120) for i, x in enumerate(positions)]


class SceneTests(unittest.TestCase):
    def test_ime_bounds_keep_fractional_clipped_coordinates_and_match_the_clock(self):
        first = 'SALTY_FRAME {"time_ns":1000000000}\nSALTY_ACCESS []\nSALTY_IME null'
        second = 'SALTY_FRAME {"time_ns":1016000000}\nSALTY_ACCESS []'
        output = first+"\n"+second
        with self.assertRaises(ValueError):
            list(offscreen.scene_records(output, [0, 16]))
        a, b = offscreen.scene_records(output+"\nSALTY_IME [50.25,17.5,1.0,13.25]", [0, 16])
        self.assertIsNone(a["ime_bounds"])
        self.assertEqual(b["ime_bounds"], [50.25, 17.5, 1.0, 13.25])
        for bad in ['"draft"', '["draft",1,2,3]', '[2,3,0,5]', '[2,3,1,NaN]']:
            with self.assertRaisesRegex(ValueError, "Invalid IME geometry"):
                list(offscreen.scene_records(output+"\nSALTY_IME "+bad, [0, 16]))

    def test_popup_and_blocked_trigger_keep_distinct_semantic_and_layout_roles(self):
        tree = 'SALTY_FRAME {"time_ns":1000000000,"nodes":[{"key":"8","role":"button","modal_blocked":true}]}'
        access = 'SALTY_ACCESS [{"key":"8","role":"menu","state":16}]'
        record, = offscreen.scene_records(tree+"\n"+access, [0])
        self.assertEqual(record["tree"]["nodes"][0]["role"], "button")
        self.assertEqual(record["semantics"][0]["role"], "menu")
        for output in [tree, access, tree+"\n"+access+"\n"+access]:
            with self.assertRaises(ValueError):
                list(offscreen.scene_records(output, [0]))
        with self.assertRaisesRegex(ValueError, "clock mismatch"):
            list(offscreen.scene_records(tree+"\n"+access, [1]))

    def test_height_precedes_width_and_older_reports_still_work(self):
        node = {"bounds": [0, 0, 80, 12], "intrinsic": 95, "available": 80, "label": "private"}
        self.assertEqual(offscreen.shortening_reason(node), "needs 95 DIP across, has 80")
        node["font"] = {"line_height": 16.5}
        self.assertEqual(offscreen.shortening_reason(node), "needs 16.5 DIP of line height, has 12")
        del node["font"]
        node["intrinsic"] = 75
        self.assertEqual(offscreen.shortening_reason(node), "check height (12 DIP)")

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
