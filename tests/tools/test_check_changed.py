"""Unit tests for tools/check_changed.py."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Barrier, Lock
import unittest
from unittest.mock import patch
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import check_changed as cc


class CheckChangedMappingTests(unittest.TestCase):
    def _plan(self, paths: list[str], *, include_gui: bool = False, run_all: bool = False, is_windows: bool = True) -> cc.Plan:
        return cc.build_plan(
            paths,
            root=REPO_ROOT,
            blood="blood.exe",
            python_exe=sys.executable,
            include_gui=include_gui,
            run_all=run_all,
            is_windows=is_windows,
        )

    def test_bindings_follow_action_mount_and_disclosure_changes(self) -> None:
        for module in ("actions", "view_check", "transitions", "transaction", "inspection",
                       "interaction", "view", "widgets"):
            with self.subTest(module=module):
                plan = self._plan([f"src/{module}.blood"])
                self.assertEqual(plan.mode, "focused")
                check = next(c for c in plan.checks if c.name == "blood-test")
                self.assertIn("tests/binding_tests.blood", check.argv)

    def test_standalone_models_have_focused_suites(self) -> None:
        for module in cc._MODEL_MODULES:
            with self.subTest(module=module):
                suite = f"tests/{module}_tests.blood"
                self.assertTrue((REPO_ROOT / suite).is_file())
                plan = self._plan([f"src/{module}.blood"])
                self.assertEqual(plan.mode, "focused")
                self.assertIn(suite, next(c.argv for c in plan.checks if c.name == "blood-test"))

    def test_showreel_pose_samples_follow_the_spring(self) -> None:
        pose = "examples/showreel/shock.blood"
        for path in (pose, "src/motion.blood"):
            plan = self._plan([path])
            self.assertEqual(plan.mode, "focused")
            self.assertIn(pose, next(c.argv for c in plan.checks if c.name == "blood-test"))

    def test_composite_controls_recheck_their_shared_routing(self) -> None:
        for modules, suites in (
            (("table", "tree", "element_scroll"), ("table", "tree", "element_scroll", "command_queue")),
            (("date_time", "date_labels", "calendar", "date_field", "wheel_picker"),
             ("date_time", "calendar", "date_field", "binding", "picker", "wheel_picker")),
            (("number_field", "color_picker", "field"), ("number_field", "color_picker", "date_field")),
            (("services",), ("element_controls", "number_field", "clipboard", "text_area")),
            (("document",), ("text_area", "clipboard", "static_text", "command_queue")),
            (("actions", "transaction", "replay"), ("element_action", "dispatch")),
            (("motion",), ("wheel_picker", "element_popup", "swipe_row")),
            (("range_slider", "widgets", "view"), ("range_slider", "slider", "element_controls", "control_polish")),
            (("popup", "overlay", "drawer", "picker"), ("element_popup", "picker", "menu", "menubar")),
            (("disclosure",), ("disclosure", "binding", "element_presence", "element_motion")),
            (("loading",), ("loading", "feedback", "element_motion")),
            (("sortable", "swipe_row"), ("sortable", "swipe_row", "dispatch", "element_scroll")),
            (("dialog", "sheet", "hover_card"), ("element_popup", "dispatch")),
            (("navigation", "split_pane"), ("split_pane", "page_navigation")),
            (("diff", "diff_ansi", "diff_paths", "diff_export", "diff_pairs", "diff_similarity", "diff_words"),
             ("diff", "diff_ansi", "diff_paths", "diff_export", "diff_pairs", "diff_similarity", "diff_words")),
            (("ansi_log", "ansi_parser", "ansi_style", "ansi_filter"),
             ("ansi_log", "ansi_parser", "ansi_style", "ansi_filter")),
            (("find",), ("document", "text_area", "ansi_log")),
            (("zoom_pan",), ("zoom_pan", "gesture", "geometry", "node_graph")),
            (("chart", "chart_labels", "chart_scale", "chart_values", "line_chart", "bar_chart"),
             ("chart", "chart_labels", "chart_scale", "chart_values", "line_chart", "bar_chart")),
            (("element", "element_layout", "element_paint"), ("chart", "loading")),
            (("services",), ("chart",)),
            (("node_graph",), ("node_graph", "zoom_pan")),
            (("image_zoom", "zoom_pan"), ("image_zoom", "zoom_pan")),
            (("media_viewer",), ("media_viewer", "geometry")),
            (("media_viewer_paint",), ("media_viewer", "render/path")),
            (("line_selection",), ("line_selection", "document", "diff")),
            (("document", "diff"), ("line_selection",)),
            (("syntax", "rich_spans_pills"), ("syntax", "rich_spans_pills")),
            (("dock",), ("dock", "geometry")),
            (("clip_timeline",), ("clip_timeline",)),
        ):
            for module in modules:
                with self.subTest(module=module):
                    plan = self._plan([f"src/{module}.blood"])
                    self.assertEqual(plan.mode, "focused")
                    argv = next(c.argv for c in plan.checks if c.name == "blood-test")
                    for suite in suites:
                        self.assertIn(f"tests/{suite}_tests.blood", argv)

    def test_studio_examples_do_not_build_the_legacy_namesake(self) -> None:
        path = "examples/studio/hello.blood"
        checks = {c.name: c.argv for c in self._plan([path]).checks}
        self.assertEqual(checks["blood-test"], ["blood.exe", "test", path])
        self.assertEqual(checks["studio-review"][-2:], ["--review", "hello"])
        self.assertNotIn("build-demos", checks)
        for plan in (self._plan([path, "tools/showcase/studio.html"]), self._plan(["examples/studio/shared.blood"]), self._plan([], run_all=True)):
            self.assertEqual(next(c.argv for c in plan.checks if c.name == "studio-review")[-1], "--review")

    def test_studio_uses_the_same_linux_renderer_gate_as_offscreen(self) -> None:
        for available in (False, True):
            with patch.object(cc, "linux_preview", return_value=available):
                for all_checks in (False, True):
                    plan = self._plan(["examples/studio/gallery.blood"], is_windows=False, run_all=all_checks)
                    self.assertEqual("studio-review" in [c.name for c in plan.checks], available)
                    self.assertEqual("studio-review" in [c.name for c in plan.skipped], not available)

    def test_sona_catalog_and_artwork_rebuild_the_app(self) -> None:
        for path in ("examples/sona_catalog.blood", "assets/sona/hero.png", "examples/sona.blood"):
            plan = self._plan([path])
            build = next(c for c in plan.checks if c.name == "build-demos")
            self.assertIn("@('sona')", build.argv[-1])

    def test_quick_and_inspection_tools_have_focused_checks(self) -> None:
        quick = self._plan(["tools/premium/quick.py"], include_gui=True)
        self.assertEqual([c.name for c in quick.checks], ["tools-unittest"])
        for path in ("tools/bench/inspection.py", "tools/bench/inspection.blood.in"):
            with self.subTest(path=path):
                plan = self._plan([path])
                self.assertEqual(plan.mode, "focused")
                self.assertEqual([c.name for c in plan.checks], ["inspection-cost"])
                self.assertEqual(plan.checks[0].argv, [sys.executable, "-B", "tools/bench/inspection.py",
                                                       "--blood", "blood.exe"])

    def test_focused_row_heights_mapping(self) -> None:
        plan = self._plan(["src/row_heights.blood"])
        self.assertEqual(plan.mode, "focused")
        by_name = {c.name: c for c in plan.checks}
        self.assertEqual(list(by_name.keys()), ["blood-check", "blood-lint", "blood-test"])
        self.assertEqual(
            by_name["blood-test"].argv,
            ["blood.exe", "test", "tests/layout/row_heights_tests.blood", "--engine", "native", "--release"],
        )
        skipped_names = {s.name for s in plan.skipped}
        self.assertIn("full-blood-test", skipped_names)
        self.assertIn("example-builds", skipped_names)
        self.assertIn("desktop-gui-checks", skipped_names)

    def test_mixed_layout_and_work_tests_keep_default_engine(self) -> None:
        # tests/work_tests.blood includes VM-only deterministic tests that fail under --engine native.
        plan = self._plan(["src/row_heights.blood", "src/work.blood"])
        by_name = {c.name: c for c in plan.checks}
        self.assertEqual(
            by_name["blood-test"].argv,
            ["blood.exe", "test", "tests/layout/row_heights_tests.blood", "tests/work_tests.blood"],
        )

    def test_gui_windows_smoke_expands_core_smoke_demos(self) -> None:
        headless = self._plan(["src/layout.blood"], include_gui=False)
        headless_by_name = {c.name: c for c in headless.checks}
        self.assertIn("tests/layout/row_heights_tests.blood", headless_by_name["blood-test"].argv)
        self.assertIn("@('data')", headless_by_name["build-demos"].argv[-1])

        with_gui = self._plan(["src/layout.blood"], include_gui=True)
        gui_demos = {c.name: c for c in with_gui.checks}["build-demos"].argv[-1]
        self.assertIn("@('hello','editor','data','workspace','gallery')", gui_demos)

    def test_premium_win_inc_focused_and_gui_gating(self) -> None:
        headless = self._plan(["native/premium_win.inc"], include_gui=False)
        self.assertEqual(headless.mode, "focused")
        names = [c.name for c in headless.checks]
        self.assertEqual(names, ["blood-check", "blood-lint", "blood-test", "build-demos"])
        by_name = {c.name: c for c in headless.checks}
        self.assertEqual(
            by_name["blood-test"].argv,
            ["blood.exe", "test", "tests/premium_tests.blood", "tests/render/render_tests.blood"],
        )
        self.assertIn("@('atlas','prism','probe')", " ".join(by_name["build-demos"].argv))
        skipped = {s.name: s for s in headless.skipped}
        self.assertIn("focused mode skips release packaging", skipped["release-verify"].reason)
        for gui_name in ("premium-pixels", "atlas-interaction", "atlas-lifetime"):
            self.assertIn(gui_name, skipped)
            self.assertIn("--gui", skipped[gui_name].reason)
            self.assertEqual(skipped[gui_name].triggers, ["native/premium_win.inc"])

        with_gui = self._plan(["native/premium_win.inc"], include_gui=True)
        gui_by_name = {c.name: c for c in with_gui.checks}
        gui_names = [c.name for c in with_gui.checks]
        self.assertIn("build-gui-copies", gui_names)
        self.assertIn("premium-pixels", gui_names)
        self.assertIn("atlas-interaction", gui_names)
        self.assertIn("atlas-lifetime", gui_names)
        # windows_gui.ps1 copies every interactive demo.
        self.assertIn(
            "@('hello','editor','data','workspace','gallery','atlas','motion','prism','console','library','preferences','sona','probe')",
            gui_by_name["build-demos"].argv[-1],
        )
        self.assertLess(gui_names.index("build-demos"), gui_names.index("build-gui-copies"))
        self.assertLess(gui_names.index("build-gui-copies"), gui_names.index("atlas-interaction"))

    def test_creative_modules_and_prism_share_fresh_gui_copies(self) -> None:
        for module in ("timeline", "path"):
            with self.subTest(module=module):
                headless = self._plan([f"src/{module}.blood"])
                selected = {c.name: c for c in headless.checks}
                self.assertIn(f"tests/render/{module}_tests.blood", selected["blood-test"].argv)
                self.assertIn("examples/prism.blood", selected["blood-test"].argv)
                self.assertIn("'prism'", selected["build-demos"].argv[-1])
                self.assertIn("prism-interaction", {s.name for s in headless.skipped})
        for path in ("examples/prism.blood", "tools/prism.py", "src/timeline.blood", "src/path.blood"):
            with self.subTest(path=path):
                plan = self._plan([path], include_gui=True)
                by_name = {c.name: c for c in plan.checks}
                self.assertEqual(by_name["prism-interaction"].argv[-1], "tools/prism.py")
                self.assertEqual(by_name["prism-interaction"].requires, "build-gui-copies")
                self.assertEqual(by_name["build-gui-copies"].requires, "build-demos")
                if path == "examples/prism.blood":
                    self.assertIn(path, by_name["blood-test"].argv)
        grouped = self._plan(["tools/windows_gui.ps1", "tools/prism.py"], include_gui=True)
        by_name = {c.name: c for c in grouped.checks}
        self.assertEqual(by_name["prism-interaction"].requires, "windows-gui-smoke")
        self.assertNotIn("build-gui-copies", by_name)

    def test_native_recovery_routing(self) -> None:
        for path in ("tests/native/recovery.py", "native/render_win.cpp", "src/render.blood"):
            with self.subTest(path=path):
                selected = {c.name: c for c in self._plan([path], include_gui=True).checks}
                self.assertEqual(selected["native-recovery"].argv[-3:], ["tests/native/recovery.py", "--blood", "blood.exe"])
                self.assertTrue(selected["native-recovery"].gui)

    def test_composition_and_shaped_caret_routes(self) -> None:
        grid = {c.name: c for c in self._plan(["src/composition.blood"]).checks}
        self.assertIn("tests/layout/composition_tests.blood", grid["blood-test"].argv)
        self.assertIn("examples/prism.blood", grid["blood-test"].argv)
        caret = {c.name: c for c in self._plan(["src/caret.blood"], include_gui=True).checks}
        self.assertIn("tests/render/caret_tests.blood", caret["blood-test"].argv)
        self.assertIn("tests/editor_caret_tests.blood", caret["blood-test"].argv)
        self.assertIn("ime-probe", caret)
        self.assertIn("windows-smoke", caret)

    def test_bridge_checks_build_current_inputs_with_the_selected_compiler(self) -> None:
        for inputs in (["web/bridge.blood.in"], ["web/build-bridge.mjs"], ["web/build.mjs", "mobile/commands.c"]):
            selected = {c.name: c for c in self._plan(inputs).checks}
            self.assertEqual(list(selected), ["web-build", "web-test", "mobile-build", "mobile-bridge"])
            self.assertEqual(selected["web-build"].argv, ["node", "web/build.mjs"])
            self.assertEqual(selected["mobile-build"].argv, ["node", "mobile/build.mjs", "windows-x64"])
            self.assertEqual(selected["web-test"].requires, "web-build")
            self.assertEqual(selected["mobile-bridge"].requires, "mobile-build")
            for name in ("web-build", "mobile-build"):
                self.assertEqual(selected[name].env, {"BLOOD": "blood.exe"})
        non_windows = self._plan(["mobile/commands.c"], is_windows=False)
        self.assertEqual(non_windows.checks, [])
        self.assertIn("mobile-bridge", {s.name for s in non_windows.skipped})

    def test_shared_core_and_manifest_trigger_broad_checks(self) -> None:
        for path in ("src/app.blood", "native/window.h", "package.blood", "workspace.blood",
                     "build.ps1", "blood.sh", ".envrc"):
            with self.subTest(path=path):
                plan = self._plan([path])
                self.assertEqual(plan.mode, "broad")
                by_name = {c.name: c for c in plan.checks}
                self.assertEqual(by_name["blood-test"].argv, ["blood.exe", "test"])
                self.assertIn("consumer-verify", by_name)
                self.assertIn("build-demos", by_name)

    def test_unknown_paths_trigger_broad_fallback(self) -> None:
        for path in ("src/unmapped_subsystem.blood", "native/new_backend.cpp", "unexpected_root_file.xyz"):
            with self.subTest(path=path):
                plan = self._plan([path])
                self.assertEqual(plan.mode, "broad")
                by_name = {c.name: c for c in plan.checks}
                self.assertEqual(by_name["blood-check"].argv, ["blood.exe", "check"])
                self.assertEqual(by_name["blood-lint"].argv, ["blood.exe", "lint"])
                self.assertEqual(by_name["blood-test"].argv, ["blood.exe", "test"])
                self.assertIn("fallback", by_name["blood-test"].reason)
                self.assertTrue(any("Unmapped path" in n for n in plan.notes))

    def test_special_triggers_and_docs_only(self) -> None:
        docs_only = self._plan(["docs/agent-map.md", "BOARD.md", "AGENTS.md"])
        self.assertEqual(docs_only.mode, "docs-only")
        self.assertEqual(docs_only.checks, [])
        skipped = {s.name: s for s in docs_only.skipped}
        self.assertIn("documentation-only", skipped["blood-test"].reason)

        api_doc = self._plan(["docs/api.md"])
        self.assertEqual([c.name for c in api_doc.checks], ["consumer-verify"])

        license_plan = self._plan(["NOTICE.md"])
        self.assertEqual([c.name for c in license_plan.checks], ["release-verify"])

        release_plan = self._plan(["tools/release/package.py"])
        self.assertEqual([c.name for c in release_plan.checks], ["release-verify", "release-verify-pinned"])

        inventory_plan = self._plan(["upstream.lock.json", "tools/inventory/gpui_evidence.tsv"])
        self.assertEqual([c.name for c in inventory_plan.checks], ["inventory-check"])

        atlas_doc = self._plan(["docs/atlas.md"])
        self.assertEqual([c.name for c in atlas_doc.checks], ["atlas-report-check"])

        tools_plan = self._plan(["tools/check_changed.py", "tests/tools/test_check_changed.py"])
        self.assertEqual([c.name for c in tools_plan.checks], ["tools-unittest"])

        linux_plan = self._plan(["native/desktop_linux.c"])
        self.assertIn("release-verify", [c.name for c in linux_plan.checks])
        self.assertTrue(any("Linux" in n for n in linux_plan.notes))

    def test_pass2_premium_cache_probe_and_lifetime_routing(self) -> None:
        cache_headless = self._plan(["tests/premium/cache_probe.blood.in"], include_gui=False)
        self.assertEqual(cache_headless.mode, "focused")
        self.assertEqual(
            [c.name for c in cache_headless.checks],
            ["blood-check", "blood-lint", "blood-test"],
        )
        self.assertEqual(
            {c.name: c for c in cache_headless.checks}["blood-test"].argv,
            ["blood.exe", "test", "tests/premium_tests.blood"],
        )
        self.assertIn("premium-pixels", {s.name for s in cache_headless.skipped})

        cache_gui = self._plan(["tests/premium/cache_probe.blood.in"], include_gui=True)
        self.assertIn("premium-pixels", [c.name for c in cache_gui.checks])

        lifetime_gui = self._plan(["tools/premium/lifetime.py"], include_gui=True)
        lifetime_names = [c.name for c in lifetime_gui.checks]
        self.assertIn("atlas-lifetime", lifetime_names)
        self.assertNotIn("atlas-interaction", lifetime_names)

    def test_inline_example_tests_and_window_win_premium_pixels(self) -> None:
        atlas_plan = self._plan(["examples/atlas.blood"])
        self.assertEqual(
            {c.name: c for c in atlas_plan.checks}["blood-test"].argv,
            ["blood.exe", "test", "examples/atlas.blood", "tests/premium_tests.blood"],
        )

        for example in ("examples/data.blood", "examples/gallery.blood"):
            with self.subTest(example=example):
                plan = self._plan([example])
                by_name = {c.name: c for c in plan.checks}
                self.assertIn("blood-test", by_name)
                self.assertEqual(by_name["blood-test"].argv, ["blood.exe", "test", example])

        win_headless = self._plan(["native/window_win.cpp"], include_gui=False)
        self.assertIn("premium-pixels", {s.name for s in win_headless.skipped})
        win_gui = self._plan(["native/window_win.cpp"], include_gui=True)
        self.assertIn("premium-pixels", [c.name for c in win_gui.checks])

    def test_deleted_blood_test_falls_back_to_full_suite(self) -> None:
        plan = self._plan(["tests/does_not_exist_anymore_tests.blood"])
        self.assertEqual(plan.mode, "broad")
        by_name = {c.name: c for c in plan.checks}
        self.assertEqual(by_name["blood-test"].argv, ["blood.exe", "test"])

    def test_all_mode_and_no_gui(self) -> None:
        full = self._plan([], include_gui=True, run_all=True, is_windows=True)
        self.assertEqual(full.mode, "all")
        names = [c.name for c in full.checks]
        for expected in (
            "tools-unittest",
            "blood-check",
            "blood-lint",
            "blood-test",
            "toolchain-verify",
            "build-smoke",
            "windows-gui-smoke",
            "consumer-verify",
            "offscreen-scene",
            "software-smoke",
            "ime-probe",
            "picker-probe",
            "premium-pixels",
            "native-recovery",
            "prism-interaction",
            "atlas-interaction",
            "atlas-lifetime",
            "web-build",
            "web-test",
            "mobile-build",
            "mobile-bridge",
            "release-verify",
            "release-verify-pinned",
            "inventory-check",
        ):
            self.assertIn(expected, names)
        by_name = {c.name: c for c in full.checks}
        self.assertIn("-Smoke", by_name["build-smoke"].argv)
        self.assertNotIn("-Verify", by_name["build-smoke"].argv)
        self.assertFalse(by_name["offscreen-scene"].gui)
        self.assertEqual([c.name for c in full.checks if c.gui], names[names.index("build-smoke"):])
        self.assertEqual(by_name["software-smoke"].env, {"SALTY_D2D": "software"})
        self.assertEqual(by_name["premium-pixels"].argv[-1], "both")
        for check in full.checks:
            if check.requires:
                self.assertLess(names.index(check.requires), names.index(check.name))

        no_gui = self._plan([], include_gui=False, run_all=True, is_windows=True)
        no_gui_names = [c.name for c in no_gui.checks]
        self.assertIn("build-demos", no_gui_names)
        self.assertIn("toolchain-verify", no_gui_names)
        self.assertIn("offscreen-scene", no_gui_names)
        self.assertFalse(any("-Verify" in c.argv for c in no_gui.checks))
        self.assertNotIn("atlas-interaction", no_gui_names)
        self.assertIn("atlas-interaction", {s.name for s in no_gui.skipped})
        self.assertIn("consumer-verify", no_gui_names)
        self.assertFalse(any(c.gui for c in no_gui.checks))
        self.assertEqual({s.name for s in no_gui.skipped}, {c.name for c in full.checks if c.gui})

    def test_offscreen_scene_reused_between_focused_and_all(self) -> None:
        focused = self._plan(["tools/premium/offscreen.py"], include_gui=False, is_windows=True)
        focused_by_name = {c.name: c for c in focused.checks}
        self.assertEqual(list(focused_by_name), ["tools-unittest", "offscreen-scene"])

        full = self._plan([], include_gui=True, run_all=True, is_windows=True)
        no_gui = self._plan([], include_gui=False, run_all=True, is_windows=True)
        all_check = {c.name: c for c in full.checks}["offscreen-scene"]
        no_gui_check = {c.name: c for c in no_gui.checks}["offscreen-scene"]

        self.assertEqual(all_check, replace(focused_by_name["offscreen-scene"], triggers=["--all"]))
        self.assertEqual(no_gui_check, all_check)
        self.assertFalse(all_check.gui)
        self.assertIn("tools/premium/offscreen.py", all_check.argv)
        self.assertIn("tools/premium/reveal.blood.in", all_check.argv)

    @patch.object(cc.sys, "platform", "linux")
    @patch.object(cc.sys, "byteorder", "little")
    @patch.object(cc.shutil, "which", return_value="/usr/bin/ffmpeg")
    def test_linux_offscreen_scene(self, which) -> None:
        for full in (True, False):
            plan = self._plan(["tools/premium/offscreen.py"], include_gui=False, run_all=full, is_windows=False)
            self.assertIn("offscreen-scene", {c.name for c in plan.checks})

    @patch.object(cc.sys, "platform", "linux")
    def test_linux_services_use_the_display_free_probes(self) -> None:
        for path in ("tests/services/ime_linux.c", "tests/services/picker.sh", "native/desktop_linux.c", "native/window.h"):
            with self.subTest(path=path):
                plan = self._plan([path], is_windows=False)
                steps = [c for c in plan.checks if c.name == "linux-services"]
                self.assertEqual(len(steps), 1)
                self.assertEqual(steps[0].argv, ["bash", "tests/services/picker.sh", "--headless"])
                self.assertIn(path, steps[0].triggers)
        full = self._plan([], run_all=True, is_windows=False)
        self.assertEqual(sum(c.name == "linux-services" for c in full.checks), 1)
        atk = self._plan(["tests/services/picker_atk.c"], is_windows=False)
        self.assertTrue(any("Linux display" in note for note in atk.notes))
        windows = self._plan(["tests/services/ime_linux.c"])
        self.assertFalse(any(c.name in ("ime-probe", "linux-services") for c in windows.checks))
        self.assertIn("linux-services", {step.name for step in windows.skipped})

    def test_new_composites_select_their_regressions(self) -> None:
        plan = self._plan(["src/window_toolbar.blood", "src/hover_card.blood", "src/tabs.blood"])
        command = next(c for c in plan.checks if c.name == "blood-test")
        for suite in ("window_toolbar", "tab_motion", "tab_strip", "element_popup", "element_controls"):
            self.assertIn(f"tests/{suite}_tests.blood", command.argv)

    @patch.object(cc.sys, "platform", "darwin")
    def test_host_without_offscreen_scene(self) -> None:
        non_windows_all = self._plan([], include_gui=False, run_all=True, is_windows=False)
        self.assertNotIn("offscreen-scene", {c.name for c in non_windows_all.checks})
        self.assertIn("offscreen-scene", {s.name for s in non_windows_all.skipped})

        non_windows_focused = self._plan(["tools/premium/reveal.blood.in"], include_gui=False, is_windows=False)
        self.assertEqual([c.name for c in non_windows_focused.checks], ["tools-unittest"])
        self.assertTrue(any("Bitmap previews" in note for note in non_windows_focused.notes))

    @unittest.skipUnless(os.name == "nt", "Desktop-only runs require Windows")
    def test_gui_only_rebuilds_prerequisites_and_matches_desktop_suite(self) -> None:
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(cc.main(["--all", "--gui-only", "--plan", "--json"]), 0)
        plan = json.loads(output.getvalue())
        self.assertEqual(plan["mode"], "gui-only")
        full = self._plan([], include_gui=True, run_all=True, is_windows=True)
        self.assertEqual([step["name"] for step in plan["checks"]], [c.name for c in full.checks if c.gui])
        self.assertIn("offscreen-scene", {step["name"] for step in plan["skipped"]})
        self.assertIn("-Smoke", plan["checks"][0]["argv"])

    def test_format_plan_prints_run_and_skip_reasons(self) -> None:
        plan = self._plan(["src/keymap.blood"])
        text = cc.format_plan(plan)
        self.assertIn("Mode: focused", text)
        self.assertIn("src/keymap.blood", text)
        self.assertIn("Checks to run", text)
        self.assertIn("triggered by: src/keymap.blood", text)
        self.assertIn("Checks skipped", text)
        self.assertIn("full-blood-test", text)

    def test_segmented_form_field_flow_and_transitions_focused_routing(self) -> None:
        segmented = self._plan(["src/segmented.blood"], include_gui=True)
        self.assertEqual(segmented.mode, "focused")
        self.assertEqual([c.name for c in segmented.checks], ["blood-check", "blood-lint", "blood-test", "build-demos"])
        seg_by_name = {c.name: c for c in segmented.checks}
        self.assertEqual(
            seg_by_name["blood-test"].argv,
            [
                "blood.exe",
                "test",
                "examples/preferences.blood",
                "tests/dispatch_tests.blood",
                "tests/segmented_tests.blood",
                "tests/view_tests.blood",
            ],
        )
        self.assertIn("@('preferences')", seg_by_name["build-demos"].argv[-1])
        self.assertEqual(seg_by_name["blood-test"].argv,
                         next(c.argv for c in self._plan(["src/radio.blood"]).checks if c.name == "blood-test"))
        self.assertIn("desktop-gui-checks", {s.name for s in segmented.skipped})

        form_field = self._plan(["src/form_field.blood"], include_gui=True)
        self.assertEqual(form_field.mode, "focused")
        self.assertEqual([c.name for c in form_field.checks], ["blood-check", "blood-lint", "blood-test", "build-demos"])
        ff_by_name = {c.name: c for c in form_field.checks}
        self.assertEqual(
            ff_by_name["blood-test"].argv,
            [
                "blood.exe",
                "test",
                "examples/preferences.blood",
                "tests/flow_tests.blood",
                "tests/form_field_tests.blood",
                "tests/picker_tests.blood",
                "tests/view_tests.blood",
            ],
        )
        self.assertIn("@('preferences')", ff_by_name["build-demos"].argv[-1])
        self.assertIn("desktop-gui-checks", {s.name for s in form_field.skipped})

        flow = self._plan(["src/flow.blood"])
        self.assertEqual(flow.mode, "focused")
        flow_by_name = {c.name: c for c in flow.checks}
        for test_path in (
            "tests/flow_tests.blood",
            "tests/form_field_tests.blood",
            "tests/segmented_tests.blood",
            "tests/reflow_tests.blood",
            "examples/console.blood",
            "examples/preferences.blood",
        ):
            self.assertIn(test_path, flow_by_name["blood-test"].argv)
        self.assertIn("@('console','library','preferences')", flow_by_name["build-demos"].argv[-1])
        self.assertIn("picker-probe", {s.name for s in flow.skipped})

        transitions = self._plan(["src/transitions.blood"])
        self.assertEqual(transitions.mode, "focused")
        tr_by_name = {c.name: c for c in transitions.checks}
        for test_path in (
            "tests/reflow_tests.blood",
            "tests/binding_tests.blood",
            "tests/render/animation_tests.blood",
            "examples/preferences.blood",
        ):
            self.assertIn(test_path, tr_by_name["blood-test"].argv)
        self.assertNotIn("tests/segmented_tests.blood", tr_by_name["blood-test"].argv)
        self.assertNotIn("tests/form_field_tests.blood", tr_by_name["blood-test"].argv)
        self.assertIn("@('console','library','preferences')", tr_by_name["build-demos"].argv[-1])

    def test_new_control_tests_and_preferences_demo_inline_routing(self) -> None:
        for test_path in (
            "tests/segmented_tests.blood",
            "tests/form_field_tests.blood",
            "tests/reflow_tests.blood",
        ):
            with self.subTest(path=test_path):
                plan = self._plan([test_path], include_gui=True)
                self.assertEqual(plan.mode, "focused")
                self.assertEqual([c.name for c in plan.checks], ["blood-check", "blood-lint", "blood-test"])
                self.assertEqual(plan.checks[2].argv, ["blood.exe", "test", test_path])
                skipped = {s.name for s in plan.skipped}
                self.assertIn("example-builds", skipped)
                self.assertIn("desktop-gui-checks", skipped)

        win_pref = self._plan(["examples/preferences.blood"], include_gui=True, is_windows=True)
        self.assertEqual(win_pref.mode, "focused")
        self.assertEqual([c.name for c in win_pref.checks], ["blood-check", "blood-lint", "blood-test", "build-demos"])
        win_by_name = {c.name: c for c in win_pref.checks}
        self.assertEqual(win_by_name["blood-test"].argv, ["blood.exe", "test", "examples/preferences.blood"])
        self.assertIn("@('preferences')", win_by_name["build-demos"].argv[-1])
        self.assertIn("desktop-gui-checks", {s.name for s in win_pref.skipped})

        non_win_pref = self._plan(["examples/preferences.blood"], is_windows=False)
        self.assertEqual(non_win_pref.mode, "focused")
        self.assertEqual(
            [c.name for c in non_win_pref.checks],
            ["blood-check", "blood-lint", "blood-test", "build-demo-preferences"],
        )
        non_win_by_name = {c.name: c for c in non_win_pref.checks}
        self.assertEqual(
            non_win_by_name["build-demo-preferences"].argv,
            ["blood.exe", "build", "salty.preferences.main", "-o", "build/preferences"],
        )

        normalized = self._plan(["examples\\preferences.blood", "src\\segmented.blood"])
        self.assertEqual(normalized.mode, "focused")
        self.assertEqual(normalized.changed_paths, ["examples/preferences.blood", "src/segmented.blood"])

    def test_view_keyboard_motion_and_recipe_starter_triggers(self) -> None:
        for path in ("src/view.blood", "src/view_check.blood"):
            with self.subTest(view_module=path):
                plan = self._plan([path])
                self.assertEqual(plan.mode, "focused")
                by_name = {c.name: c for c in plan.checks}
                for expected in (
                    "tests/segmented_tests.blood",
                    "tests/form_field_tests.blood",
                    "tests/reflow_tests.blood",
                    "examples/preferences.blood",
                ):
                    self.assertIn(expected, by_name["blood-test"].argv)
                self.assertIn("'preferences'", by_name["build-demos"].argv[-1])

        for path in ("src/transaction.blood", "src/widgets.blood"):
            with self.subTest(control_module=path):
                plan = self._plan([path])
                self.assertEqual(plan.mode, "focused")
                by_name = {c.name: c for c in plan.checks}
                self.assertIn("tests/segmented_tests.blood", by_name["blood-test"].argv)
                self.assertIn("tests/form_field_tests.blood", by_name["blood-test"].argv)

        for path in ("src/field.blood", "src/picker.blood", "src/popup.blood",
                     "src/multiselect.blood", "src/text_area.blood", "src/menu.blood", "src/menubar.blood"):
            with self.subTest(editor_module=path):
                plan = self._plan([path])
                self.assertEqual(plan.mode, "focused")
                argv = {c.name: c for c in plan.checks}["blood-test"].argv
                self.assertIn("tests/form_field_tests.blood", argv)
                for target in ("menu", "menubar", "multiselect", "text_area"):
                    self.assertIn(f"tests/{target}_tests.blood", argv)
                self.assertNotIn("tests/segmented_tests.blood", argv)
                self.assertNotIn("tests/reflow_tests.blood", argv)

        keyboard = self._plan(["src/input.blood"])
        self.assertEqual(keyboard.mode, "focused")
        kb_argv = {c.name: c for c in keyboard.checks}["blood-test"].argv
        self.assertIn("tests/segmented_tests.blood", kb_argv)
        self.assertNotIn("tests/form_field_tests.blood", kb_argv)
        self.assertNotIn("tests/reflow_tests.blood", kb_argv)

        for path in ("src/animation.blood", "src/motion.blood"):
            with self.subTest(motion_module=path):
                plan = self._plan([path])
                self.assertEqual(plan.mode, "focused")
                argv = {c.name: c for c in plan.checks}["blood-test"].argv
                self.assertIn("tests/segmented_tests.blood", argv)
                self.assertIn("tests/reflow_tests.blood", argv)
                self.assertNotIn("tests/form_field_tests.blood", argv)

        for path in ("tests/consumer/recipes.blood.in", "tests/consumer/starter.blood.in", "assets/Inter.ttc"):
            for win in (True, False):
                with self.subTest(template=path, is_windows=win):
                    plan = self._plan([path], is_windows=win)
                    self.assertEqual(plan.mode, "focused")
                    self.assertEqual([c.name for c in plan.checks], ["tools-unittest", "release-verify"])
                    self.assertEqual(
                        plan.checks[1].argv,
                        [sys.executable, "-B", "tools/release/verify.py", "--blood", "blood.exe"],
                    )
                    skipped = {s.name for s in plan.skipped}
                    self.assertIn("consumer-verify", skipped)
                    self.assertIn("blood-test", skipped)

        catalog_plan = self._plan(["tools/release/catalog.py"])
        self.assertEqual(
            [c.name for c in catalog_plan.checks],
            ["tools-unittest", "release-verify", "release-verify-pinned"],
        )

    def test_unrelated_focused_routes_are_not_broadened_by_new_controls(self) -> None:
        new_targets = (
            "tests/segmented_tests.blood",
            "tests/form_field_tests.blood",
            "tests/reflow_tests.blood",
            "examples/preferences.blood",
        )
        for path in (
            "src/row_heights.blood",
            "src/keymap.blood",
            "src/typography.blood",
            "src/timeline.blood",
            "src/document.blood",
            "src/work.blood",
            "src/edits.blood",
            "src/composition.blood",
            "src/icons.blood",
            "src/layout.blood",
        ):
            with self.subTest(path=path):
                plan = self._plan([path])
                self.assertEqual(plan.mode, "focused")
                by_name = {c.name: c for c in plan.checks}
                for target in new_targets:
                    self.assertNotIn(target, by_name["blood-test"].argv)
                if "build-demos" in by_name:
                    self.assertNotIn("'preferences'", by_name["build-demos"].argv[-1])

        layout_gui = self._plan(["src/layout.blood"], include_gui=True)
        layout_demos = {c.name: c for c in layout_gui.checks}["build-demos"].argv[-1]
        self.assertNotIn("'preferences'", layout_demos)


class CheckChangedGitAndExecutionTests(unittest.TestCase):
    cache_limits = ((None, "2"), ("", "2"), ("1", "1"), ("2", "2"), ("9", "2"), ("off", "2"), ("0", "2"))

    def test_cache_limit_is_capped_for_children_on_both_platforms(self) -> None:
        for windows in (False, True):
            for limit, expected in self.cache_limits:
                with self.subTest(windows=windows, limit=limit):
                    base = {"BLOOD_DB": "private"}
                    if limit is not None:
                        base["BLOOD_CACHE_MAX_GB"] = limit
                    env = cc.child_env(is_windows=windows, base_env=base)
                    self.assertEqual(env["BLOOD_CACHE_MAX_GB"], expected)
                    self.assertNotIn("BLOOD_DB", env)
                    self.assertEqual(base.get("BLOOD_CACHE_MAX_GB"), limit)
                    self.assertEqual(base["BLOOD_DB"], "private")

    def test_staged_benchmarks_and_previews_override_cpu_only_when_requested(self) -> None:
        base = {"BLOOD_CPU": "native", "BLOOD_CACHE_MAX_GB": "9"}
        self.assertEqual(cc.child_env(False, base)["BLOOD_CPU"], "native")
        self.assertEqual(cc.child_env(False, base, cpu="x86-64"),
                         {"BLOOD_CPU": "x86-64", "BLOOD_CACHE_MAX_GB": "2"})
        self.assertEqual(base["BLOOD_CPU"], "native")

    @unittest.skipIf(os.name == "nt", "POSIX checkout and shell")
    def test_blood_launcher_forwards_arguments_status_and_cache_limit(self) -> None:
        with tempfile.TemporaryDirectory(prefix="salty cache ") as tmp:
            compiler = Path(tmp) / "fake blood"
            compiler.write_text('#!/bin/sh\nprintf "%s\\n" "$BLOOD_CACHE_MAX_GB" "$@"\nexit 23\n')
            compiler.chmod(0o755)
            env = dict(os.environ, SALTY_BLOOD=str(compiler))
            env.pop("BLOOD_CACHE_MAX_GB", None)
            for override, expected in self.cache_limits:
                if override is not None:
                    env["BLOOD_CACHE_MAX_GB"] = override
                result = subprocess.run([REPO_ROOT / "blood.sh", "build", "path with spaces", "*"],
                                        env=env, cwd=tmp, text=True, capture_output=True)
                self.assertEqual(result.returncode, 23, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [expected, "build", "path with spaces", "*"])

    def _git(self, repo: Path, *args: str) -> None:
        proc = subprocess.run(
            ["git", *args],
            cwd=repo,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if proc.returncode != 0:
            raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")

    def test_git_discovers_staged_unstaged_untracked_and_base(self) -> None:
        with tempfile.TemporaryDirectory(prefix="salty-cc-git-") as tmp:
            repo = Path(tmp)
            self._git(repo, "init")
            self._git(repo, "config", "user.name", "Test User")
            self._git(repo, "config", "user.email", "test@example.com")
            (repo / "src").mkdir()
            (repo / "tests").mkdir()
            (repo / "AGENTS.md").write_text("base\n", encoding="utf-8")
            (repo / "src" / "keymap.blood").write_text("// k\n", encoding="utf-8")
            (repo / "src" / "row_heights.blood").write_text("// r\n", encoding="utf-8")
            self._git(repo, "add", ".")
            self._git(repo, "commit", "-m", "initial")

            # Staged change, unstaged change, and untracked file.
            (repo / "src" / "keymap.blood").write_text("// k staged\n", encoding="utf-8")
            self._git(repo, "add", "src/keymap.blood")
            (repo / "src" / "row_heights.blood").write_text("// r unstaged\n", encoding="utf-8")
            (repo / "tests" / "untracked_tests.blood").write_text("// u\n", encoding="utf-8")

            found = cc.discover_git_paths(repo)
            self.assertEqual(
                found,
                ["src/keymap.blood", "src/row_heights.blood", "tests/untracked_tests.blood"],
            )

            # Commit one change and verify --base HEAD~1 captures committed + unstaged + untracked.
            self._git(repo, "commit", "-m", "second")
            found_from_base = cc.discover_git_paths(repo, base="HEAD~1")
            self.assertEqual(
                found_from_base,
                ["src/keymap.blood", "src/row_heights.blood", "tests/untracked_tests.blood"],
            )

            # Renaming a source to a doc must keep the deleted source in the plan.
            self._git(repo, "config", "diff.renames", "true")
            (repo / "docs").mkdir()
            self._git(repo, "mv", "src/keymap.blood", "docs/old.md")
            found_rename = cc.discover_git_paths(repo, base="HEAD")
            self.assertIn("src/keymap.blood", found_rename)
            self.assertIn("docs/old.md", found_rename)
            argv = next(c.argv for c in cc.build_plan(found_rename, root=repo).checks if c.name == "blood-test")
            self.assertIn("tests/keymap_tests.blood", argv)

    def test_unavailable_only_runs_are_incomplete_but_docs_and_empty_plans_are_valid(self) -> None:
        for paths, expected in (([], 0), (["BOARD.md"], 0), (["tests/services/ime.blood.in"], 2),
                                (["BOARD.md", "tests/native/recovery.py"], 2)):
            with self.subTest(paths=paths), redirect_stderr(StringIO()) as stderr, redirect_stdout(StringIO()):
                plan = cc.build_plan(paths, include_gui=False, is_windows=True)
                self.assertEqual(cc.execute_plan(plan, REPO_ROOT, os.environ.copy()), expected)
                self.assertEqual("INCOMPLETE" in stderr.getvalue(), expected == 2)

    def test_zero_skipped_or_unrecognized_test_results_never_report_success(self) -> None:
        for result, expected in (
            ("ok listed=0 picked=0 executed=0 passed=0 failed=0 skipped=1 refused=0", 2),
            ("ok listed=0 picked=2 executed=2 passed=2 failed=0 skipped=1 refused=0", 2),
            ("ok listed=0 picked=1 executed=1 passed=1 failed=0 refused=0", 2),
            ("ok listed=0 picked=1 executed=1 passed=1 failed=1 failed=0 skipped=0 refused=0", 2),
            ("ok listed=0 picked=1 passed=1 failed=0 skipped=0 refused=0 cached=1", 2),
            ("ok listed=0 picked=1 executed=0 passed=1 failed=0 skipped=0 refused=0", 2),
            ("", 2),
            ("ok listed=0 picked=1 executed=0 passed=1 failed=0 skipped=0 refused=0 cached=1", 0),
            ("ok listed=0 picked=2 executed=2 passed=2 failed=0 skipped=0 refused=0", 0),
        ):
            with self.subTest(result=result), redirect_stderr(StringIO()), redirect_stdout(StringIO()) as stdout:
                check = cc.Check("blood-test", [sys.executable, "-c", f"print({result!r})"], "", [])
                plan = cc.Plan("focused", [], [check], [], [])
                self.assertEqual(cc.execute_plan(plan, REPO_ROOT, os.environ.copy()), expected)
                self.assertEqual("PASS [blood-test]" in stdout.getvalue(), expected == 0)

    def test_brief_preserves_commands_status_and_one_complete_log(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = ["--root", tmp, "--paths", "BOARD.md", "--brief"]
            log = root / "build/checks.log"
            for code in (0, 7):
                script = f"import sys; print('start-{code}'); print('middle\\n' * 100); print('end'); sys.exit({code})"
                check = cc.Check("probe", [sys.executable, "-c", script], "reason", [])
                plan = cc.Plan("focused", ["BOARD.md"], [check], [cc.SkippedCheck("gui", "host", [])], [])
                with patch.object(cc, "build_plan", return_value=plan), \
                        redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
                    self.assertEqual(cc.main([*args, "--plan"]), 0)
                    self.assertEqual(log.exists(), code != 0)
                    self.assertEqual(cc.main([*args, "--run"]), code)
                self.assertIn("Skipped: gui", out.getvalue())
                self.assertNotIn("middle", out.getvalue())
                self.assertEqual("FAIL" in err.getvalue(), bool(code))
                self.assertLess(err.getvalue().count("middle"), 12)
                saved = log.read_text(encoding="utf8")
                self.assertIn(cc.format_plan(plan), saved)
                self.assertEqual(saved.count("middle\n"), 100)
                self.assertEqual(list(log.parent.iterdir()), [log])

    def test_brief_lint_keeps_warning_between_long_advice_blocks(self) -> None:
        advice = "src/a.blood:12:1: advice lint[unmarked_copy] " + "x" * 400 + "\n"
        warning = "src/b.blood:21:2: warning lint[redundant_self_copy] remove copy\n"
        output = advice * 8 + warning + advice * 8
        check = cc.Check("blood-lint", ["blood", "lint"], "", [])
        plan = cc.Plan("focused", [], [check], [], [])
        log = StringIO()
        with patch.object(cc, "_run_check", return_value=(1, output, 0.1)), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()) as err:
            self.assertEqual(cc.execute_plan(plan, REPO_ROOT, {}, log=log), 1)
        self.assertIn(warning, err.getvalue())
        self.assertIn("lint advice (16 lines)", err.getvalue())
        self.assertNotIn("unmarked_copy", err.getvalue())
        self.assertIn(output, log.getvalue())
        self.assertIn("unmarked_copy", cc._brief_failure("blood-lint", advice.splitlines()))
        self.assertIn("unmarked_copy", cc._brief_failure("blood-check", output.splitlines()))
        warnings = "".join(warning.replace(":21:", f":{n}:") for n in range(21, 34))
        brief = cc._brief_failure("blood-lint", (advice * 8 + warnings + advice * 8).splitlines())
        self.assertIn(warnings, brief)
        self.assertIn("lint advice (16 lines)", brief)
        self.assertIn("...", cc._brief_failure("blood-lint", (warnings * 4).splitlines()))

    def test_isolated_builds_overlap_but_gui_and_workspace_have_exclusive_access(self) -> None:
        barrier = Barrier(2, timeout=5)
        lock = Lock()
        active = set()
        finished = []

        def fake_run(check, root, env, capture):
            with lock:
                if check.gui:
                    self.assertFalse(active)
                if check.name not in cc.ISOLATED_CHECKS:
                    self.assertFalse(active - cc.ISOLATED_CHECKS)
                if check.requires:
                    self.assertIn(check.requires, finished)
                active.add(check.name)
            if check.name in ("blood-check", "web-build"):
                barrier.wait()
            with lock:
                active.remove(check.name)
                finished.append(check.name)
            return 0, "", 0.1

        checks = [
            cc.Check("blood-check", [], "", []),
            cc.Check("blood-lint", [], "", []),
            cc.Check("web-build", [], "", []),
            cc.Check("web-test", [], "", [], requires="web-build"),
            cc.Check("windows-smoke", [], "", [], gui=True),
            cc.Check("picker-probe", [], "", [], gui=True),
            cc.Check("mobile-build", [], "", []),
        ]
        plan = cc.Plan("focused", [], checks, [], [])
        with patch.object(cc, "_run_check", fake_run), redirect_stdout(StringIO()) as log:
            self.assertEqual(cc.execute_plan(plan, REPO_ROOT, {}, jobs=3), 0)
        self.assertEqual(finished[-3:], ["windows-smoke", "picker-probe", "mobile-build"])
        self.assertCountEqual(finished, [c.name for c in checks])
        self.assertIn("7/7 checks passed", log.getvalue())

    def test_failed_build_prevents_stale_binary_test_even_with_keep_going(self) -> None:
        with tempfile.TemporaryDirectory(prefix="salty-cc-bridge-") as tmp:
            root = Path(tmp)
            plan = cc.build_plan(["mobile/commands.c"], root=root, is_windows=True)
            build, test = plan.checks
            plan.checks[0] = replace(build, argv=[sys.executable, "-c", "raise SystemExit(5)"])
            plan.checks[1] = replace(test, argv=[sys.executable, "-c", "open('stale.txt', 'w').close()"])
            with redirect_stderr(StringIO()) as stderr, redirect_stdout(StringIO()):
                self.assertEqual(cc.execute_plan(plan, root, os.environ.copy(), keep_going=True, jobs=3), 5)
            self.assertFalse((root / "stale.txt").exists())
            self.assertIn("INCOMPLETE [mobile-bridge]", stderr.getvalue())

    def test_execute_plan_failure_propagation_and_keep_going(self) -> None:
        with tempfile.TemporaryDirectory(prefix="salty-cc-exec-") as tmp:
            root = Path(tmp)
            marker = root / "ran_second.txt"
            plan = cc.Plan(
                mode="focused",
                changed_paths=["src/keymap.blood"],
                checks=[
                    cc.Check(
                        name="failing-step",
                        argv=[sys.executable, "-c", "raise SystemExit(7)"],
                        reason="deliberate failure",
                        triggers=["src/keymap.blood"],
                    ),
                    cc.Check(
                        name="second-step",
                        argv=[sys.executable, "-c", f"open({str(marker)!r}, 'w').write('ok')"],
                        reason="should only run with --keep-going",
                        triggers=["src/keymap.blood"],
                    ),
                ],
                skipped=[],
                notes=[],
            )
            rc = cc.execute_plan(plan, root=root, env=os.environ.copy(), keep_going=False)
            self.assertEqual(rc, 7)
            self.assertFalse(marker.exists())

            rc_keep = cc.execute_plan(plan, root=root, env=os.environ.copy(), keep_going=True)
            self.assertEqual(rc_keep, 7)
            self.assertTrue(marker.exists())

    def test_cli_subprocess_propagates_nonzero_exit_code(self) -> None:
        with tempfile.TemporaryDirectory(prefix="salty-cc-cli-") as tmp:
            root = Path(tmp)
            test_dir = root / "tests" / "tools"
            test_dir.mkdir(parents=True)
            (test_dir / "test_intentional_fail.py").write_text(
                "import unittest\n"
                "class Probe(unittest.TestCase):\n"
                "    def test_fail(self):\n"
                "        self.fail('expected failure propagation probe')\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "tools" / "check_changed.py"),
                    "--root",
                    str(root),
                    "--paths",
                    "tests/tools/test_intentional_fail.py",
                    "--run",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("FAIL [tools-unittest]", proc.stderr)

    def test_cli_json_plan_output(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                str(REPO_ROOT / "tools" / "check_changed.py"),
                "--paths",
                "src/row_heights.blood",
                "--json",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["mode"], "focused")
        self.assertEqual(data["changed_paths"], ["src/row_heights.blood"])
        self.assertEqual(
            data["checks"][2]["argv"][-4:],
            ["tests/layout/row_heights_tests.blood", "--engine", "native", "--release"],
        )

    @unittest.skipUnless(os.name == "nt", "PowerShell parameter binding test is Windows-only")
    def test_powershell_demo_array_binds_multiple_items(self) -> None:
        with tempfile.TemporaryDirectory(prefix="salty-cc-ps-") as tmp:
            script = Path(tmp) / "probe.ps1"
            script.write_text(
                'param([string]$Blood, [ValidateSet("atlas","probe")][string[]]$Demos)\n'
                'Write-Output ("$Blood|" + ($Demos -join ","))\n',
                encoding="utf-8",
            )
            cmd = cc._ps_build_demos_cmd("blood.exe", ["atlas", "probe"])
            cmd[-1] = cmd[-1].replace("'.\\build.ps1'", cc._ps_quote(str(script)))
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), "blood.exe|atlas,probe")


if __name__ == "__main__":
    unittest.main()
