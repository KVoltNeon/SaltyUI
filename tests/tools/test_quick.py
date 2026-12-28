"""Unit tests for tools/premium/quick.py."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from premium import quick

VALID_BLOOD_SUMMARY = "ok listed=82 picked=82 executed=82 passed=82 failed=0 skipped=0 refused=0\n"
VALID_PICKER_JSON = json.dumps(
    {
        "rows": 10000,
        "frames": 500,
        "filter_ns": {"p50": 36800, "p95": 83000, "p99": 149600, "max": 196800},
        "draw_ns": {"p50": 1300, "p95": 3400, "p99": 6400, "max": 16900},
        "filter_allocs": 1000,
        "filter_bytes": 48000,
        "draw_allocs": 0,
        "draw_bytes": 0,
    }
) + "\n"


class QuickPlanTests(unittest.TestCase):
    def test_default_plan_batches_blood_perf_tests_into_single_native_release_run(self) -> None:
        plan = quick.build_plan(
            root=REPO_ROOT,
            blood="blood.exe",
            python_exe=sys.executable,
            is_windows=True,
            which=lambda _: None,
        )
        self.assertEqual(plan.mode, "plan")
        self.assertEqual(plan.scope, "developer-feedback-only")
        self.assertFalse(plan.release_gate)
        self.assertTrue(plan.windowless)
        self.assertEqual(
            [step.name for step in plan.steps],
            ["blood-perf-tests", "picker-profile-build", "picker-profile-run"],
        )

        blood_steps = [step for step in plan.steps if step.kind == "blood-test"]
        self.assertEqual(len(blood_steps), 1)
        blood_step = blood_steps[0]
        self.assertEqual(blood_step.argv[:2], ["blood.exe", "test"])
        self.assertEqual(blood_step.argv[-3:], ["--engine", "native", "--release"])
        self.assertEqual(len(blood_step.files), len(set(blood_step.files)))
        self.assertEqual(len(blood_step.files), 13)
        for required_file in (
            "tests/render/animation_tests.blood",
            "tests/render/timeline_tests.blood",
            "tests/control_polish_tests.blood",
            "tests/render/stepped_tests.blood",
            "tests/render/motion_tests.blood",
            "tests/tab_motion_tests.blood",
            "tests/feedback_tests.blood",
            "tests/authoring_tests.blood",
            "tests/services/button_content_tests.blood",
            "tests/motion_showcase_tests.blood",
            "tests/picker_tests.blood",
            "tests/layout/row_heights_tests.blood",
            "examples/atlas.blood",
        ):
            self.assertIn(required_file, blood_step.files)
            self.assertIn(required_file, blood_step.argv)
        self.assertNotIn("tests/work_tests.blood", blood_step.files)
        self.assertNotIn("tests/render/render_tests.blood", blood_step.files)

        # Every step in the real checkout must resolve existing inputs cleanly.
        for step in plan.steps:
            self.assertEqual(step.missing_prerequisites, [], step.name)

        by_name = {step.name: step for step in plan.steps}
        self.assertEqual(
            by_name["picker-profile-build"].argv,
            [
                "blood.exe",
                "build",
                "salty.picker_profile.main",
                "--release",
                "-o",
                "build/quick-perf/picker_profile.exe",
            ],
        )
        self.assertEqual(by_name["picker-profile-run"].requires, "picker-profile-build")
        self.assertTrue(by_name["picker-profile-run"].argv[0].endswith("picker_profile.exe"))

        excluded_names = {item.name for item in plan.excluded}
        for expected_excluded in (
            "offscreen-reveal",
            "headless-wheel",
            "svg-path-ab-timings",
            "archived-benchmark-audits",
            "desktop-gui-and-hardware",
            "full-integration-gates",
        ):
            self.assertIn(expected_excluded, excluded_names)
        self.assertTrue(any("release gates" in note for note in plan.notes))

    def test_area_filtering_deduplicates_and_preserves_single_blood_invocation(self) -> None:
        alloc_only = quick.build_plan(
            root=REPO_ROOT,
            blood="blood.exe",
            areas=["alloc-rest"],
            is_windows=True,
        )
        self.assertEqual([s.name for s in alloc_only.steps], ["blood-perf-tests"])
        self.assertEqual(
            alloc_only.steps[0].files,
            [
                "tests/render/animation_tests.blood",
                "tests/render/timeline_tests.blood",
                "tests/control_polish_tests.blood",
                "tests/render/stepped_tests.blood",
            ],
        )
        excluded_names = {item.name for item in alloc_only.excluded}
        self.assertIn("area:frame-motion", excluded_names)
        self.assertIn("area:scroll-scale", excluded_names)
        self.assertIn("area:picker-profile", excluded_names)

        reordered = quick.build_plan(
            root=REPO_ROOT,
            blood="blood.exe",
            areas=["scroll-scale", "alloc-rest", "alloc-rest"],
            filter_text="reuse buffers",
            is_windows=True,
        )
        self.assertEqual(reordered.selected_areas, ["alloc-rest", "scroll-scale"])
        self.assertEqual(len(reordered.steps), 1)
        self.assertEqual(reordered.steps[0].argv[-2:], ["-k", "reuse buffers"])
        self.assertTrue(any("-k 'reuse buffers'" in note for note in reordered.notes))

        picker_only = quick.build_plan(
            root=REPO_ROOT,
            blood="blood.exe",
            areas=["picker-profile"],
            is_windows=False,
        )
        self.assertEqual(
            [s.name for s in picker_only.steps],
            ["picker-profile-build", "picker-profile-run"],
        )
        self.assertEqual(picker_only.steps[0].output_path, "build/quick-perf/picker_profile")

        with self.assertRaises(ValueError):
            quick.build_plan(root=REPO_ROOT, areas=["not-a-real-area"])
        with self.assertRaises(ValueError):
            quick.build_plan(root=REPO_ROOT, wheel_rounds=0)

    def test_reuse_picker_build_avoids_compile_only_when_binary_exists(self) -> None:
        with tempfile.TemporaryDirectory(prefix="salty-quick-reuse-") as tmp:
            repo = Path(tmp)
            (repo / "benchmarks").mkdir()
            (repo / "benchmarks" / "picker_profile.blood").write_text("// fixture\n", encoding="utf-8")

            missing_bin = quick.build_plan(
                root=repo,
                blood="blood.exe",
                areas=["picker-profile"],
                reuse_picker_build=True,
                is_windows=True,
            )
            self.assertEqual(
                [s.name for s in missing_bin.steps],
                ["picker-profile-build", "picker-profile-run"],
            )
            self.assertTrue(any("does not exist yet" in note for note in missing_bin.notes))

            binary = repo / "build" / "quick-perf" / "picker_profile.exe"
            binary.parent.mkdir(parents=True)
            binary.write_bytes(b"stub")

            reused = quick.build_plan(
                root=repo,
                blood="blood.exe",
                areas=["picker-profile"],
                reuse_picker_build=True,
                is_windows=True,
            )
            self.assertEqual([s.name for s in reused.steps], ["picker-profile-run"])
            self.assertIsNone(reused.steps[0].requires)
            self.assertEqual(reused.steps[0].missing_prerequisites, [])
            self.assertTrue(any("Reusing existing" in note for note in reused.notes))

    def test_opt_in_offscreen_and_headless_wheel_prerequisites(self) -> None:
        offscreen_ok = quick.build_plan(
            root=REPO_ROOT,
            blood="blood.exe",
            python_exe="python.exe",
            areas=["alloc-rest"],
            with_offscreen=True,
            is_windows=True,
            which=lambda name: "ffmpeg.exe" if name == "ffmpeg" else None,
        )
        self.assertIn("offscreen-reveal", offscreen_ok.selected_areas)
        self.assertNotIn("offscreen-reveal", {e.name for e in offscreen_ok.excluded})
        step = {s.name: s for s in offscreen_ok.steps}["offscreen-reveal"]
        self.assertEqual(step.missing_prerequisites, [])
        self.assertEqual(
            step.argv[:6],
            ["python.exe", "-B", "tools/premium/offscreen.py", "--blood", "blood.exe", "--app"],
        )
        self.assertIn("tools/premium/reveal.blood.in", step.argv)
        self.assertEqual(step.argv[-2:], ["--watch", "42"])

        offscreen_non_win = quick.build_plan(
            root=REPO_ROOT,
            blood="blood",
            areas=["alloc-rest"],
            with_offscreen=True,
            is_windows=False,
            which=lambda _: None,
        )
        non_win_step = {s.name: s for s in offscreen_non_win.steps}["offscreen-reveal"]
        self.assertTrue(any("Windows" in msg for msg in non_win_step.missing_prerequisites))
        self.assertTrue(any("ffmpeg" in msg for msg in non_win_step.missing_prerequisites))

        with tempfile.TemporaryDirectory(prefix="salty-quick-wheel-") as tmp:
            base = Path(tmp)
            repo = base / "SaltyUI"
            (repo / "tools" / "premium").mkdir(parents=True)
            (repo / "benchmarks").mkdir(parents=True)
            (repo / "tools" / "premium" / "headless_wheel.py").write_text("# stub\n", encoding="utf-8")
            (repo / "tools" / "premium" / "atlas_wheel.blood.in").write_text("// stub\n", encoding="utf-8")
            (repo / "benchmarks" / "picker_profile.blood").write_text("// stub\n", encoding="utf-8")

            without_ref = quick.build_plan(
                root=repo,
                blood="blood.exe",
                areas=["picker-profile"],
                with_headless_wheel=True,
                wheel_rounds=2,
                is_windows=True,
            )
            wheel_step = {s.name: s for s in without_ref.steps}["headless-wheel"]
            self.assertIn("headless-wheel", without_ref.selected_areas)
            self.assertTrue(any("salty-020" in msg for msg in wheel_step.missing_prerequisites))
            self.assertEqual(
                wheel_step.argv[-4:],
                ["--rounds", "2", "--output", "build/quick-perf/wheel-model.json"],
            )

            (base / "SaltyUI-references" / "salty-020").mkdir(parents=True)
            with_ref = quick.build_plan(
                root=repo,
                blood="blood.exe",
                areas=["picker-profile"],
                with_headless_wheel=True,
                wheel_rounds=2,
                is_windows=True,
            )
            wheel_step_ok = {s.name: s for s in with_ref.steps}["headless-wheel"]
            self.assertEqual(wheel_step_ok.missing_prerequisites, [])

    def test_resolve_blood_precedence_and_child_env_isolation(self) -> None:
        with tempfile.TemporaryDirectory(prefix="salty-quick-env-") as tmp:
            base = Path(tmp)
            repo = base / "SaltyUI"
            repo.mkdir()
            sibling = base / "SaltyUI-references" / "blood-0.0.25" / "bin" / "blood.exe"
            sibling.parent.mkdir(parents=True)
            sibling.write_text("", encoding="utf-8")

            self.assertEqual(
                quick.resolve_blood(
                    repo,
                    explicit="explicit_blood.exe",
                    is_windows=True,
                    env={"SALTY_BLOOD": "env_blood.exe"},
                ),
                "explicit_blood.exe",
            )
            self.assertEqual(
                quick.resolve_blood(
                    repo,
                    is_windows=True,
                    env={"SALTY_BLOOD": "env_blood.exe"},
                ),
                "env_blood.exe",
            )
            self.assertEqual(
                quick.resolve_blood(
                    repo,
                    is_windows=True,
                    env={},
                    which=lambda _: "path_blood.exe",
                ),
                str(sibling),
            )
            sibling.unlink()
            self.assertEqual(
                quick.resolve_blood(
                    repo,
                    is_windows=True,
                    env={},
                    which=lambda name: "path_blood.exe" if name == "blood.exe" else None,
                ),
                "path_blood.exe",
            )
            self.assertEqual(
                quick.resolve_blood(repo, is_windows=False, env={}, which=lambda _: None),
                "blood",
            )

            pf = base / "ProgramFiles"
            llvm_bin = pf / "LLVM" / "bin"
            llvm_bin.mkdir(parents=True)
            (llvm_bin / "clang.exe").write_text("", encoding="utf-8")
            raw_env = {
                "ProgramFiles": str(pf),
                "PATH": str(base / "other"),
                "BLOOD_DB": str(base / "external.db"),
            }
            win_env = quick.child_env(is_windows=True, base_env=raw_env)
            self.assertNotIn("BLOOD_DB", win_env)
            self.assertIn("BLOOD_DB", raw_env)
            self.assertEqual(win_env["PATH"].split(os.pathsep)[0], str(llvm_bin))
            # Prepending again must not create a duplicate PATH prefix.
            win_env_twice = quick.child_env(is_windows=True, base_env=win_env)
            self.assertEqual(win_env_twice["PATH"], win_env["PATH"])

            posix_env = quick.child_env(is_windows=False, base_env=raw_env)
            self.assertNotIn("BLOOD_DB", posix_env)
            self.assertEqual(posix_env["PATH"], raw_env["PATH"])


class QuickParserTests(unittest.TestCase):
    def test_blood_test_summary_validation(self) -> None:
        valid_cases = (
            VALID_BLOOD_SUMMARY,
            "running tests...\nok listed=5 picked=5 executed=2 passed=5 failed=0 skipped=0 refused=0 cached=3\n",
        )
        for output in valid_cases:
            with self.subTest(output=output):
                ok, metrics, err = quick.parse_blood_test_summary(output)
                self.assertTrue(ok)
                self.assertIsNone(err)
                self.assertIsNotNone(metrics)
                assert metrics is not None
                self.assertGreater(metrics["passed"], 0)

        invalid_cases = (
            "",
            "unexpected output without summary",
            "ok listed=0 picked=0 executed=0 passed=0 failed=0 skipped=1 refused=0",
            "ok listed=1 picked=1 executed=0 passed=1 failed=0 skipped=0 refused=0",
            "ok listed=2 picked=2 executed=1 passed=1 failed=1 skipped=0 refused=0",
            "ok listed=2 picked=2 executed=1 passed=1 failed=0 skipped=0 refused=1",
            "ok listed=2 picked=2 executed=2 passed=2",
        )
        for output in invalid_cases:
            with self.subTest(output=output):
                ok, _, err = quick.parse_blood_test_summary(output)
                self.assertFalse(ok)
                self.assertIsNotNone(err)

    def test_picker_profile_output_parser(self) -> None:
        ok, data, err = quick.parse_picker_profile_output("warmup note\n" + VALID_PICKER_JSON)
        self.assertTrue(ok)
        self.assertIsNone(err)
        assert data is not None
        self.assertEqual(data["rows"], 10000)
        self.assertEqual(data["draw_allocs"], 0)

        bad_bool = VALID_PICKER_JSON.replace("10000", "true", 1)
        for bad in ("", "not json", "{}", bad_bool, '{"rows": 1, "frames": 1}'):
            with self.subTest(bad=bad):
                ok, parsed, err = quick.parse_picker_profile_output(bad)
                self.assertFalse(ok)
                self.assertIsNone(parsed)
                self.assertIsNotNone(err)

    def test_picker_requires_complete_fixture_and_consistent_metrics(self):
        for key, value in (("rows", 0), ("rows", 9999), ("frames", 0), ("frames", 499),
                           ("filter_allocs", -1), ("draw_bytes", -1), ("draw_allocs", False)):
            with self.subTest(key=key, value=value):
                data = json.loads(VALID_PICKER_JSON)
                data[key] = value
                self.assertFalse(quick.parse_picker_profile_output(json.dumps(data))[0])
        for bucket in ("filter_ns", "draw_ns"):
            for key, value in (("p50", -1), ("p95", 0), ("p99", 1), ("max", 1)):
                with self.subTest(bucket=bucket, key=key):
                    data = json.loads(VALID_PICKER_JSON)
                    data[bucket][key] = value
                    self.assertFalse(quick.parse_picker_profile_output(json.dumps(data))[0])


def reveal_report():
    return {"scene": "reveal", "samples": [{"ms": ms} for ms in quick.REVEAL_TIMES_MS], "issues": []}


def wheel_report(rounds=1):
    values = {"total_p50_ns": 3650, "total_p95_ns": 5750, "allocations": 0, "bytes": 0, "edge_redraws": 0}
    return {
        "trials": [{"app": app, "round": i, **values}
                   for i in range(1, rounds + 1) for app in ("baseline", "working")],
        "medians": {app: dict(values) for app in ("baseline", "working")},
    }


class QuickExecutionTests(unittest.TestCase):
    def test_optional_reports_must_be_fresh_and_complete_even_on_exit_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            plan = quick.build_plan(root=REPO_ROOT, areas=["alloc-rest"], with_offscreen=True,
                                    is_windows=True, which=lambda _: "ffmpeg",
                                    with_headless_wheel=True, wheel_rounds=2)
            plan.steps.pop(0)
            for step in plan.steps:
                step.missing_prerequisites.clear()
                (folder / step.output_path).parent.mkdir(parents=True, exist_ok=True)

            def run(reveal, wheel):
                def fake_runner(step, root, env, timeout_s):
                    output = reveal if step.kind == "offscreen-reveal" else wheel
                    if output is not None:
                        (root / step.output_path).write_text(json.dumps(output), encoding="utf-8")
                    return 0, "", ""

                return quick.execute_plan(plan, root=folder, runner=fake_runner, keep_going=True)

            valid = run(reveal_report(), wheel_report(2))
            self.assertTrue(valid.ok)
            self.assertEqual(valid.results[0].metrics["samples"], 8)
            self.assertEqual(valid.results[1].metrics["rounds"], 2)
            self.assertIn("total p50=3.65us", quick.format_report(valid))

            # The previous run left two valid files. A silent child must fail.
            for reveal, wheel in (
                (None, None),
                ({"scene": "reveal", "samples": [], "issues": []}, {}),
                (dict(reveal_report(), scene="wrong"), wheel_report(1)),
                (dict(reveal_report(), issues=["snap"]), wheel_report(3)),
                (dict(reveal_report(), samples=[{}] * 8), dict(wheel_report(2), medians={})),
            ):
                with self.subTest(reveal=reveal, wheel=wheel):
                    report = run(reveal, wheel)
                    self.assertFalse(report.ok)
                    self.assertEqual(report.exit_code, 2)
                    self.assertEqual([r.status for r in report.results], ["fail", "fail"])
                    self.assertTrue(all(r.diagnostic and r.metrics is None for r in report.results))
                    self.assertIn("Selected areas", quick.format_report(report))

            for bad in (float("nan"), float("inf"), -1, True, None):
                wheel = wheel_report(2)
                wheel["medians"]["working"]["total_p95_ns"] = bad
                self.assertFalse(run(reveal_report(), wheel).ok)
            wheel = wheel_report(2)
            wheel["trials"][-1]["round"] = 1
            self.assertFalse(run(reveal_report(), wheel).ok)

    def test_execute_plan_times_steps_and_reports_coverage_and_metrics(self) -> None:
        plan = quick.build_plan(
            root=REPO_ROOT,
            blood="blood.exe",
            is_windows=True,
            which=lambda _: None,
        )
        ticks = iter([10.0, 10.0, 11.25, 11.25, 13.75, 13.75, 13.8, 13.85])
        seen_steps: list[str] = []

        def fake_runner(step: quick.Step, root: Path, env: dict[str, str], timeout_s: float) -> tuple[int, str, str]:
            seen_steps.append(step.name)
            if step.kind == "blood-test":
                return 0, VALID_BLOOD_SUMMARY, ""
            if step.kind == "blood-build":
                return 0, "", ""
            if step.kind == "picker-profile":
                return 0, VALID_PICKER_JSON, ""
            raise AssertionError(f"Unexpected step: {step.name}")

        report = quick.execute_plan(
            plan,
            root=REPO_ROOT,
            env={},
            clock=lambda: next(ticks),
            runner=fake_runner,
        )
        self.assertTrue(report.ok)
        self.assertEqual(report.exit_code, 0)
        self.assertEqual(seen_steps, ["blood-perf-tests", "picker-profile-build", "picker-profile-run"])
        self.assertEqual([r.duration_s for r in report.results], [1.25, 2.5, 0.05])
        self.assertEqual(report.total_duration_s, 3.85)
        self.assertEqual(report.results[0].metrics["passed"], 82)
        self.assertEqual(report.results[2].metrics["draw_allocs"], 0)

        text = quick.format_report(report)
        self.assertIn("Result: PASS (exit 0) | 3/3 steps passed | total runtime: 3.850s", text)
        self.assertIn("filter p50=36.8us p95=83.0us", text)
        self.assertIn("draw p50=1.3us p95=3.4us", text)
        self.assertIn("developer feedback only - not a release gate", text)
        self.assertIn("Excluded from this quick run", text)

    def test_command_failure_propagates_exit_code_and_preserves_output(self) -> None:
        plan = quick.build_plan(root=REPO_ROOT, blood="blood.exe", is_windows=True)

        def failing_runner(step: quick.Step, root: Path, env: dict[str, str], timeout_s: float) -> tuple[int, str, str]:
            if step.name == "blood-perf-tests":
                return 7, "failing test stdout line\n", "assertion failed in animation_tests\n"
            if step.kind == "blood-build":
                return 0, "", ""
            return 0, VALID_PICKER_JSON, ""

        stop_report = quick.execute_plan(
            plan,
            root=REPO_ROOT,
            env={},
            keep_going=False,
            runner=failing_runner,
        )
        self.assertFalse(stop_report.ok)
        self.assertEqual(stop_report.exit_code, 7)
        self.assertEqual([r.status for r in stop_report.results], ["fail", "skipped", "skipped"])
        self.assertEqual(stop_report.results[0].stdout, "failing test stdout line\n")
        self.assertEqual(stop_report.results[0].stderr, "assertion failed in animation_tests\n")
        rendered = quick.format_report(stop_report)
        self.assertIn("failing test stdout line", rendered)
        self.assertIn("assertion failed in animation_tests", rendered)

        keep_report = quick.execute_plan(
            plan,
            root=REPO_ROOT,
            env={},
            keep_going=True,
            runner=failing_runner,
        )
        self.assertFalse(keep_report.ok)
        self.assertEqual(keep_report.exit_code, 7)
        self.assertEqual([r.status for r in keep_report.results], ["fail", "pass", "pass"])

    def test_failed_picker_build_blocks_picker_run_even_with_keep_going(self) -> None:
        plan = quick.build_plan(
            root=REPO_ROOT,
            blood="blood.exe",
            areas=["picker-profile"],
            is_windows=True,
        )
        invoked: list[str] = []

        def build_fails(step: quick.Step, root: Path, env: dict[str, str], timeout_s: float) -> tuple[int, str, str]:
            invoked.append(step.name)
            return 5, "", "compile error in picker_profile.blood\n"

        report = quick.execute_plan(
            plan,
            root=REPO_ROOT,
            env={},
            keep_going=True,
            runner=build_fails,
        )
        self.assertEqual(invoked, ["picker-profile-build"])
        self.assertFalse(report.ok)
        self.assertEqual(report.exit_code, 5)
        self.assertEqual([r.status for r in report.results], ["fail", "blocked"])
        self.assertIn("picker-profile-build", report.results[1].diagnostic or "")

    def test_incomplete_blood_summary_and_malformed_picker_json_fail(self) -> None:
        plan = quick.build_plan(root=REPO_ROOT, blood="blood.exe", is_windows=True)

        def bad_outputs(step: quick.Step, root: Path, env: dict[str, str], timeout_s: float) -> tuple[int, str, str]:
            if step.kind == "blood-test":
                return 0, "ok listed=1 picked=0 executed=0 passed=0 failed=0 skipped=1 refused=0\n", ""
            if step.kind == "blood-build":
                return 0, "", ""
            return 0, "plain text instead of json\n", ""

        report = quick.execute_plan(
            plan,
            root=REPO_ROOT,
            env={},
            keep_going=True,
            runner=bad_outputs,
        )
        self.assertFalse(report.ok)
        self.assertEqual(report.exit_code, 2)
        self.assertEqual([r.status for r in report.results], ["fail", "pass", "fail"])
        self.assertEqual(report.results[0].returncode, 2)
        self.assertEqual(report.results[2].returncode, 2)

    def test_missing_prerequisite_files_fail_without_invoking_runner(self) -> None:
        with tempfile.TemporaryDirectory(prefix="salty-quick-missing-") as tmp:
            empty_root = Path(tmp)
            plan = quick.build_plan(root=empty_root, blood="blood.exe", is_windows=True)
            calls: list[str] = []

            def should_not_run(step: quick.Step, root: Path, env: dict[str, str], timeout_s: float) -> tuple[int, str, str]:
                calls.append(step.name)
                return 0, "", ""

            report = quick.execute_plan(
                plan,
                root=empty_root,
                env={},
                keep_going=True,
                runner=should_not_run,
            )
            self.assertEqual(calls, [])
            self.assertFalse(report.ok)
            self.assertEqual(report.exit_code, 2)
            self.assertEqual([r.status for r in report.results], ["error", "error", "blocked"])
            self.assertIn("missing BLOOD test file", report.results[0].diagnostic or "")
            self.assertIn("missing benchmark source", report.results[1].diagnostic or "")

    def test_real_subprocess_missing_executable_and_timeout(self) -> None:
        with tempfile.TemporaryDirectory(prefix="salty-quick-proc-") as tmp:
            cwd = Path(tmp)
            missing_step = quick.Step(
                name="missing-bin",
                kind="blood-test",
                argv=["salty_nonexistent_blood_binary_99999"],
                areas=["alloc-rest"],
                files=[],
                reason="missing binary probe",
            )
            code, out, err = quick._run_subprocess(missing_step, cwd, os.environ.copy(), 5.0)
            self.assertEqual(code, 127)
            self.assertEqual(out, "")
            self.assertIn("command not found", err)

            slow_step = quick.Step(
                name="slow-bin",
                kind="picker-profile",
                argv=[sys.executable, "-c", "import time; time.sleep(10)"],
                areas=["picker-profile"],
                files=[],
                reason="timeout probe",
            )
            code, _, err = quick._run_subprocess(slow_step, cwd, os.environ.copy(), 0.2)
            self.assertEqual(code, 124)
            self.assertIn("timed out", err)

    def test_empty_plan_never_reports_success(self) -> None:
        empty_plan = quick.Plan(
            mode="plan",
            scope=quick.SCOPE_LABEL,
            release_gate=False,
            windowless=True,
            root=str(REPO_ROOT),
            compiler="blood.exe",
            selected_areas=[],
            filter_text=None,
            steps=[],
            excluded=[],
            notes=[],
        )
        report = quick.execute_plan(empty_plan, root=REPO_ROOT, env={})
        self.assertFalse(report.ok)
        self.assertEqual(report.exit_code, 2)


class QuickCliTests(unittest.TestCase):
    def test_cli_plan_text_and_json_do_not_execute_steps(self) -> None:
        def forbid_execute(*args: object, **kwargs: object) -> object:
            raise AssertionError("execute_plan must not run during --plan")

        with patch.object(quick, "execute_plan", forbid_execute):
            stdout = StringIO()
            with redirect_stdout(stdout):
                rc = quick.main(["--plan", "--blood", "blood.exe"])
            self.assertEqual(rc, 0)
            text = stdout.getvalue()
            self.assertIn("Mode: plan", text)
            self.assertIn("blood-perf-tests", text)
            self.assertIn("Excluded from this quick run", text)

            json_out = StringIO()
            with redirect_stdout(json_out):
                rc = quick.main(["--plan", "--json", "--blood", "blood.exe"])
            self.assertEqual(rc, 0)
            payload = json.loads(json_out.getvalue())
            self.assertEqual(payload["mode"], "plan")
            self.assertEqual(payload["scope"], "developer-feedback-only")
            self.assertFalse(payload["release_gate"])
            self.assertTrue(payload["windowless"])
            self.assertEqual(
                [step["name"] for step in payload["steps"]],
                ["blood-perf-tests", "picker-profile-build", "picker-profile-run"],
            )

    def test_cli_run_json_emits_pure_json_on_pass_and_fail(self) -> None:
        def fake_pass(step: quick.Step, root: Path, env: dict[str, str], timeout_s: float) -> tuple[int, str, str]:
            if step.kind == "blood-test":
                return 0, VALID_BLOOD_SUMMARY, ""
            if step.kind == "blood-build":
                return 0, "", ""
            return 0, VALID_PICKER_JSON, ""

        out, err = StringIO(), StringIO()
        with patch.object(quick, "_run_subprocess", fake_pass), redirect_stdout(out), redirect_stderr(err):
            rc = quick.main(["--json", "--blood", "blood.exe"])
        self.assertEqual(rc, 0)
        self.assertEqual(err.getvalue(), "")
        data = json.loads(out.getvalue())
        self.assertTrue(data["ok"])
        self.assertEqual(data["exit_code"], 0)
        self.assertFalse(data["release_gate"])
        self.assertGreaterEqual(data["total_duration_s"], 0.0)
        self.assertEqual(len(data["results"]), 3)
        self.assertEqual(data["results"][2]["metrics"]["filter_allocs"], 1000)

        def fake_fail(step: quick.Step, root: Path, env: dict[str, str], timeout_s: float) -> tuple[int, str, str]:
            return 9, "partial out\n", "boom stderr\n"

        out2, err2 = StringIO(), StringIO()
        with patch.object(quick, "_run_subprocess", fake_fail), redirect_stdout(out2), redirect_stderr(err2):
            rc2 = quick.main(["--json", "--blood", "blood.exe"])
        self.assertEqual(rc2, 9)
        self.assertEqual(err2.getvalue(), "")
        data2 = json.loads(out2.getvalue())
        self.assertFalse(data2["ok"])
        self.assertEqual(data2["exit_code"], 9)
        self.assertEqual(data2["results"][0]["stderr"], "boom stderr\n")

    def test_cli_run_text_prints_report_and_stderr_on_failure(self) -> None:
        def fake_fail(step: quick.Step, root: Path, env: dict[str, str], timeout_s: float) -> tuple[int, str, str]:
            return 4, "trace line\n", "failure line\n"

        out, err = StringIO(), StringIO()
        with patch.object(quick, "_run_subprocess", fake_fail), redirect_stdout(out), redirect_stderr(err):
            rc = quick.main(["--blood", "blood.exe"])
        self.assertEqual(rc, 4)
        self.assertIn("Result: FAIL (exit 4)", out.getvalue())
        self.assertIn("trace line", out.getvalue())
        self.assertIn("failure line", out.getvalue())
        self.assertIn("FAIL: quick perf feedback failed (exit 4): blood-perf-tests", err.getvalue())

    def test_cli_rejects_invalid_arguments(self) -> None:
        bad_argvs = (
            ["--filter", "spring", "--areas", "picker-profile"],
            ["--wheel-rounds", "0"],
            ["--timeout", "0"],
            ["--timeout", "nan"],
            ["--areas", "nonexistent"],
        )
        for bad_argv in bad_argvs:
            with self.subTest(argv=bad_argv), redirect_stderr(StringIO()), self.assertRaises(SystemExit) as ctx:
                quick.parse_args(bad_argv)
            self.assertEqual(ctx.exception.code, 2)

    def test_cli_subprocess_plan_json_end_to_end(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                str(REPO_ROOT / "tools" / "premium" / "quick.py"),
                "--plan",
                "--json",
                "--blood",
                "blood.exe",
            ],
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
        )
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["mode"], "plan")
        self.assertEqual(payload["scope"], "developer-feedback-only")
        self.assertEqual(len(payload["steps"]), 3)
        self.assertTrue(payload["steps"][1]["output_path"].startswith("build/quick-perf/picker_profile"))


if __name__ == "__main__":
    unittest.main()
