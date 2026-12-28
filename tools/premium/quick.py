"""Fast, repeatable windowless developer feedback for SaltyUI performance checks.

Uses only the Python standard library. Reuses existing windowless BLOOD tests
and measurement entry points in this checkout, batches compatible BLOOD test
files into a single native-release invocation to avoid repeated compiles, and
reports coverage, command failures, measured wall-clock runtime, and parsed
metrics from the underlying commands.

Developer feedback only: this tool does not alter, weaken, or replace release
gates or thresholds documented in docs/validation.md or docs/benchmarks.md.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, field
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter
from typing import Any, Callable, Sequence, TextIO

REPO_ROOT = Path(__file__).resolve().parents[2]

if __package__ in (None, ""):
    sys.path.insert(0, str(REPO_ROOT / "tools"))
from check_changed import (REVEAL_REPORT, REVEAL_TIMES_MS, child_env, offscreen_scene_check,
                           parse_blood_test_summary, resolve_blood)

SCOPE_LABEL = "developer-feedback-only"
DEFAULT_AREAS: tuple[str, ...] = (
    "alloc-rest",
    "frame-motion",
    "scroll-scale",
    "picker-profile",
)
BLOOD_TEST_AREAS: tuple[str, ...] = (
    "alloc-rest",
    "frame-motion",
    "scroll-scale",
)


@dataclass(frozen=True)
class AreaSpec:
    name: str
    kind: str
    summary: str
    files: tuple[str, ...]


AREA_SPECS: dict[str, AreaSpec] = {
    "alloc-rest": AreaSpec(
        name="alloc-rest",
        kind="blood-test",
        summary=(
            "Zero BLOOD heap allocations on warmed animation, timeline, and stock "
            "control passes; wake suppression at rest and across stepped holds"
        ),
        files=(
            "tests/render/animation_tests.blood",
            "tests/render/timeline_tests.blood",
            "tests/control_polish_tests.blood",
            "tests/render/stepped_tests.blood",
        ),
    ),
    "frame-motion": AreaSpec(
        name="frame-motion",
        kind="blood-test",
        summary=(
            "Frame-rate-independent springs, reversals, tab motion, hover delay "
            "scheduling, View.reveal transitions, Save pulses, and motion stagger"
        ),
        files=(
            "tests/render/motion_tests.blood",
            "tests/tab_motion_tests.blood",
            "tests/feedback_tests.blood",
            "tests/authoring_tests.blood",
            "tests/services/button_content_tests.blood",
            "tests/motion_showcase_tests.blood",
        ),
    ),
    "scroll-scale": AreaSpec(
        name="scroll-scale",
        kind="blood-test",
        summary=(
            "10,000-row picker virtualization and 100-cycle wake retirement, "
            "1,000,000-row RowHeights indexing, and Atlas culling/wheel boundaries"
        ),
        files=(
            "tests/picker_tests.blood",
            "tests/layout/row_heights_tests.blood",
            "examples/atlas.blood",
        ),
    ),
    "picker-profile": AreaSpec(
        name="picker-profile",
        kind="picker-profile",
        summary=(
            "Windowless 10,000-row picker CPU latency (p50/p95/p99/max) and BLOOD "
            "heap allocation counters across 500 alternating filter and draw frames"
        ),
        files=("benchmarks/picker_profile.blood",),
    ),
}

ALWAYS_EXCLUDED: tuple[tuple[str, str, str | None], ...] = (
    (
        "svg-path-ab-timings",
        (
            "runs blood check, blood lint, and two staged A/B parser builds "
            "(digits vs general) across 160,000 frames; excluded to avoid "
            "repeated builds during quick feedback"
        ),
        "python -B tests/premium/verify.py --compiler <blood> --mode timings",
    ),
    (
        "archived-benchmark-audits",
        (
            "audits saved benchmarks/*.json archives rather than measuring "
            "current checkout edits"
        ),
        "python -B tools/premium/wheel_report.py",
    ),
    (
        "desktop-gui-and-hardware",
        (
            "requires a live 96 DPI Windows desktop, Direct2D presentation/EndDraw, "
            "a private desktop, or external Rust reference harnesses "
            "(benchmarks/frame_profile.blood, benchmarks/atlas_profile.blood, "
            "tools/premium/compare.py, profile.py, animation.py, private_latency.py, "
            "external graphics harnesses)"
        ),
        "see docs/benchmarks.md and tools/premium/README.md",
    ),
    (
        "full-integration-gates",
        (
            "blood check, blood lint, full blood test (including VM/native "
            "work_tests and native Graphics tests), demo builds, consumer, "
            "release, bridge, and inventory gates remain mandatory before milestones"
        ),
        "python -B tools/check_changed.py --all --run",
    ),
)

PICKER_INT_FIELDS = (
    "rows",
    "frames",
    "filter_allocs",
    "filter_bytes",
    "draw_allocs",
    "draw_bytes",
)
PICKER_QUANTILE_FIELDS = ("p50", "p95", "p99", "max")


@dataclass(frozen=True)
class Step:
    name: str
    kind: str
    argv: list[str]
    areas: list[str]
    files: list[str]
    reason: str
    requires: str | None = None
    output_path: str | None = None
    missing_prerequisites: list[str] = field(default_factory=list)
    wheel_rounds: int = 1


@dataclass(frozen=True)
class ExcludedItem:
    name: str
    reason: str
    command: str | None = None


@dataclass(frozen=True)
class Plan:
    mode: str
    scope: str
    release_gate: bool
    windowless: bool
    root: str
    compiler: str
    selected_areas: list[str]
    filter_text: str | None
    steps: list[Step]
    excluded: list[ExcludedItem]
    notes: list[str]


@dataclass(frozen=True)
class StepResult:
    name: str
    kind: str
    status: str
    returncode: int
    duration_s: float
    argv: list[str]
    areas: list[str]
    files: list[str]
    metrics: dict[str, Any] | None = None
    diagnostic: str | None = None
    stdout: str = ""
    stderr: str = ""


@dataclass(frozen=True)
class RunReport:
    mode: str
    scope: str
    release_gate: bool
    windowless: bool
    ok: bool
    exit_code: int
    total_duration_s: float
    root: str
    compiler: str
    selected_areas: list[str]
    filter_text: str | None
    results: list[StepResult]
    excluded: list[ExcludedItem]
    notes: list[str]


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _decode_output(payload: bytes | str | None) -> str:
    if payload is None:
        return ""
    if isinstance(payload, bytes):
        text = payload.decode("utf-8", errors="replace")
    else:
        text = payload
    return text.replace("\r\n", "\n")


def _valid_picker_times(bucket: Any) -> bool:
    if not isinstance(bucket, dict):
        return False
    values = [bucket.get(key) for key in PICKER_QUANTILE_FIELDS]
    return all(_is_int(v) and 0 <= v < 2**64 for v in values) and values == sorted(values)


def parse_picker_profile_output(output: str) -> tuple[bool, dict[str, Any] | None, str | None]:
    """Parse the JSON line emitted by benchmarks/picker_profile.blood."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    for line in reversed(lines):
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict):
            continue
        if not all(_is_int(data.get(k)) and 0 <= data[k] < 2**64 for k in PICKER_INT_FIELDS):
            continue
        if data["rows"] != 10_000 or data["frames"] != 500:
            continue
        if all(_valid_picker_times(data.get(k)) for k in ("filter_ns", "draw_ns")):
            return True, data, None
    return False, None, "picker_profile exited 0 but did not emit valid JSON metrics"


def _read_report(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def parse_offscreen_metrics(report_path: Path) -> dict[str, Any] | None:
    data = _read_report(report_path)
    samples = data.get("samples")
    if data.get("scene") != "reveal" or data.get("issues") != []:
        return None
    if not isinstance(samples, list) or len(samples) != len(REVEAL_TIMES_MS):
        return None
    if any(not isinstance(sample, dict) or sample.get("ms") != ms
           for sample, ms in zip(samples, REVEAL_TIMES_MS)):
        return None
    return {"scene": "reveal", "samples": len(samples), "issues": 0, "report": str(report_path)}


def parse_headless_wheel_metrics(report_path: Path, rounds: int = 1) -> dict[str, Any] | None:
    data = _read_report(report_path)
    trials, medians = data.get("trials"), data.get("medians")
    if not isinstance(trials, list) or len(trials) != 2 * rounds or not isinstance(medians, dict):
        return None
    expected = {(app, i) for app in ("baseline", "working") for i in range(1, rounds + 1)}
    for trial in trials:
        if not isinstance(trial, dict) or not _is_int(trial.get("round")):
            return None
        app = trial.get("app")
        if app not in ("baseline", "working") or (app, trial["round"]) not in expected:
            return None
        expected.remove((app, trial["round"]))
    required = ("total_p50_ns", "total_p95_ns", "allocations", "bytes", "edge_redraws")
    for app in ("baseline", "working"):
        values = medians.get(app)
        if not isinstance(values, dict) or not all(k in values for k in required):
            return None
        if not all(type(v) in (int, float) and 0 <= v < 2**64 for v in values.values()):
            return None
        if values["total_p50_ns"] > values["total_p95_ns"]:
            return None
    return {"rounds": rounds, "working_medians": medians["working"], "report": str(report_path)}


def _select_areas(raw_areas: Sequence[str] | None) -> list[str]:
    if raw_areas is None:
        return list(DEFAULT_AREAS)
    requested = set(raw_areas)
    unknown = sorted(requested - set(DEFAULT_AREAS))
    if unknown:
        raise ValueError("Unknown area(s): " + ", ".join(unknown))
    return [name for name in DEFAULT_AREAS if name in requested]


def build_plan(
    *,
    root: Path = REPO_ROOT,
    blood: str | None = None,
    python_exe: str | None = None,
    areas: Sequence[str] | None = None,
    filter_text: str | None = None,
    with_offscreen: bool = False,
    with_headless_wheel: bool = False,
    wheel_rounds: int = 1,
    reuse_picker_build: bool = False,
    is_windows: bool | None = None,
    which: Callable[[str], str | None] = shutil.which,
) -> Plan:
    """Build a deduplicated, windowless quick-perf execution plan."""
    if wheel_rounds < 1:
        raise ValueError("wheel_rounds must be at least 1")
    selected_areas = _select_areas(areas)
    win = (os.name == "nt") if is_windows is None else is_windows
    compiler = resolve_blood(root, explicit=blood, is_windows=win, which=which)
    py = python_exe or sys.executable

    steps: list[Step] = []
    excluded: list[ExcludedItem] = []
    notes: list[str] = [
        (
            "Developer feedback only: this workflow does not alter, weaken, or "
            "replace release gates or thresholds in docs/validation.md or docs/benchmarks.md."
        ),
    ]

    selected_blood_areas = [a for a in BLOOD_TEST_AREAS if a in selected_areas]
    if selected_blood_areas:
        test_files = list(dict.fromkeys(path for area in selected_blood_areas for path in AREA_SPECS[area].files))
        missing_tests = [
            f"missing BLOOD test file: {rel_path}"
            for rel_path in test_files
            if not (root / rel_path).is_file()
        ]
        argv = [compiler, "test", *test_files, "--engine", "native", "--release"]
        if filter_text:
            argv.extend(["-k", filter_text])
            notes.append(f"BLOOD test filter active (-k {filter_text!r}); running matching tests only.")
        steps.append(
            Step(
                name="blood-perf-tests",
                kind="blood-test",
                argv=argv,
                areas=selected_blood_areas,
                files=test_files,
                reason=(
                    f"single batched native-release BLOOD test run across {len(test_files)} "
                    f"windowless perf file(s) (avoids {len(test_files)} separate compiles)"
                ),
                missing_prerequisites=missing_tests,
            )
        )

    for area_name in DEFAULT_AREAS:
        if area_name not in selected_areas:
            excluded.append(
                ExcludedItem(
                    name=f"area:{area_name}",
                    reason=f"omitted by --areas selection ({AREA_SPECS[area_name].summary})",
                    command=f"python -B tools/premium/quick.py --areas {area_name}",
                )
            )

    if "picker-profile" in selected_areas:
        exe_name = "picker_profile.exe" if win else "picker_profile"
        rel_bin = f"build/quick-perf/{exe_name}"
        abs_bin = root / "build" / "quick-perf" / exe_name
        bench_file = "benchmarks/picker_profile.blood"
        missing_bench = (
            []
            if (root / bench_file).is_file()
            else [f"missing benchmark source: {bench_file}"]
        )
        reuse = reuse_picker_build and abs_bin.is_file() and not missing_bench
        if reuse:
            notes.append(f"Reusing existing {rel_bin}. Omit --reuse-picker-build after source edits.")
        else:
            if reuse_picker_build:
                notes.append(f"--reuse-picker-build requested, but {rel_bin} does not exist yet or its source is missing.")
            steps.append(Step(
                name="picker-profile-build",
                kind="blood-build",
                argv=[compiler, "build", "salty.picker_profile.main", "--release", "-o", rel_bin],
                areas=["picker-profile"],
                files=[bench_file],
                reason="build the windowless picker profile once in release mode",
                output_path=rel_bin,
                missing_prerequisites=missing_bench,
            ))
        steps.append(Step(
            name="picker-profile-run",
            kind="picker-profile",
            argv=[str(abs_bin)],
            areas=["picker-profile"],
            files=[bench_file],
            reason="measure 10,000-row picker filter/draw latency and heap counters across 500 frames",
            requires=None if reuse else "picker-profile-build",
            output_path=rel_bin,
            missing_prerequisites=missing_bench,
        ))

    if with_offscreen:
        selected_areas.append("offscreen-reveal")
        offscreen_missing: list[str] = []
        if not win:
            offscreen_missing.append("offscreen-reveal requires Windows Direct2D/WIC")
        if not which("ffmpeg"):
            offscreen_missing.append("ffmpeg not found on PATH")
        check = offscreen_scene_check(compiler, py, [])
        inputs = ["tools/premium/offscreen.py", "tools/premium/reveal.blood.in",
                  "tools/premium/scene.blood.in", "tools/premium/bitmap.cpp.in"]
        offscreen_missing.extend(f"missing file: {path}" for path in inputs if not (root / path).is_file())
        steps.append(
            Step(
                name="offscreen-reveal",
                kind="offscreen-reveal",
                argv=check.argv,
                areas=["offscreen-reveal"],
                files=inputs,
                reason=check.reason,
                output_path=REVEAL_REPORT,
                missing_prerequisites=offscreen_missing,
            )
        )
    else:
        excluded.append(
            ExcludedItem(
                name="offscreen-reveal",
                reason=(
                    "opt-in (--with-offscreen): Windows+FFmpeg Direct2D/WIC replay "
                    "stages a separate C++/BLOOD release build"
                ),
                command="python -B tools/premium/quick.py --with-offscreen",
            )
        )

    if with_headless_wheel:
        selected_areas.append("headless-wheel")
        wheel_missing: list[str] = []
        for rel_path in ("tools/premium/headless_wheel.py", "tools/premium/atlas_wheel.blood.in"):
            if not (root / rel_path).is_file():
                wheel_missing.append(f"missing file: {rel_path}")
        ref_020 = root.parent / "SaltyUI-references" / "salty-020"
        if not ref_020.is_dir():
            wheel_missing.append(f"missing sibling v0.2.0 checkout: {ref_020}")
        wheel_out = "build/quick-perf/wheel-model.json"
        steps.append(
            Step(
                name="headless-wheel",
                kind="headless-wheel",
                argv=[
                    py,
                    "-B",
                    "tools/premium/headless_wheel.py",
                    "--blood",
                    compiler,
                    "--rounds",
                    str(wheel_rounds),
                    "--output",
                    wheel_out,
                ],
                areas=["headless-wheel"],
                files=["tools/premium/headless_wheel.py", "tools/premium/atlas_wheel.blood.in"],
                reason=(
                    f"opt-in paired v0.2.0 vs working Atlas headless wheel CPU replay "
                    f"({wheel_rounds} round(s))"
                ),
                output_path=wheel_out,
                wheel_rounds=wheel_rounds,
                missing_prerequisites=wheel_missing,
            )
        )
    else:
        excluded.append(
            ExcludedItem(
                name="headless-wheel",
                reason=(
                    "opt-in (--with-headless-wheel): requires a clean sibling v0.2.0 "
                    "checkout (../SaltyUI-references/salty-020) and builds two staged binaries"
                ),
                command="python -B tools/premium/quick.py --with-headless-wheel",
            )
        )

    for name, reason, command in ALWAYS_EXCLUDED:
        excluded.append(ExcludedItem(name=name, reason=reason, command=command))

    return Plan(
        mode="plan",
        scope=SCOPE_LABEL,
        release_gate=False,
        windowless=True,
        root=str(root),
        compiler=compiler,
        selected_areas=selected_areas,
        filter_text=filter_text,
        steps=steps,
        excluded=excluded,
        notes=notes,
    )


def _failure_summary(code: int, stdout: str, stderr: str) -> str:
    detail = ""
    for text in (stderr, stdout):
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if lines:
            detail = lines[-1]
            break
    if len(detail) > 240:
        detail = detail[:237] + "..."
    return f"exited with code {code}: {detail}" if detail else f"exited with code {code}"


def _run_subprocess(
    step: Step,
    root: Path,
    env: dict[str, str],
    timeout_s: float,
) -> tuple[int, str, str]:
    try:
        if step.output_path and step.kind in ("blood-build", "headless-wheel"):
            (root / step.output_path).parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(
            step.argv,
            cwd=root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout_s,
        )
    except FileNotFoundError as exc:
        return 127, "", f"command not found: {step.argv[0]} ({exc})\n"
    except PermissionError as exc:
        return 126, "", f"command not executable: {step.argv[0]} ({exc})\n"
    except OSError as exc:
        return 127, "", f"failed to launch {step.argv[0]} ({exc})\n"
    except subprocess.TimeoutExpired as exc:
        out = _decode_output(exc.stdout)
        err = _decode_output(exc.stderr)
        prefix = "\n" if err and not err.endswith("\n") else ""
        return 124, out, f"{err}{prefix}command timed out after {timeout_s:g}s\n"
    return proc.returncode, _decode_output(proc.stdout), _decode_output(proc.stderr)


def execute_plan(
    plan: Plan,
    *,
    root: Path = REPO_ROOT,
    env: dict[str, str] | None = None,
    keep_going: bool = False,
    timeout_s: float = 300.0,
    clock: Callable[[], float] | None = None,
    runner: Callable[[Step, Path, dict[str, str], float], tuple[int, str, str]] | None = None,
    stream: TextIO | None = None,
) -> RunReport:
    """Execute planned quick-perf steps serially, timing and reporting each step."""
    clock_fn = perf_counter if clock is None else clock
    run_start = clock_fn()
    notes = list(plan.notes)
    if not plan.steps:
        notes.append("No steps were planned to execute.")

    effective_env = child_env() if env is None else env
    exec_fn = _run_subprocess if runner is None else runner
    passed: set[str] = set()
    first_failure = 0 if plan.steps else 2
    results: list[StepResult] = []

    for step in plan.steps:
        step_info = dict(name=step.name, kind=step.kind, argv=step.argv, areas=step.areas, files=step.files)
        if first_failure and not keep_going:
            results.append(StepResult(**step_info, status="skipped", returncode=0, duration_s=0.0,
                                      diagnostic="skipped after earlier failure (pass --keep-going to run independent steps)"))
            continue
        if step.requires and step.requires not in passed:
            first_failure = first_failure or 2
            results.append(StepResult(**step_info, status="blocked", returncode=2, duration_s=0.0,
                                      diagnostic=f"prerequisite {step.requires} did not pass"))
            continue
        if step.missing_prerequisites:
            first_failure = first_failure or 2
            missing = "; ".join(step.missing_prerequisites)
            results.append(StepResult(**step_info, status="error", returncode=2, duration_s=0.0,
                                      diagnostic=f"missing prerequisite(s): {missing}"))
            continue

        if stream is not None:
            print(f"==> [{step.name}] {' '.join(step.argv)}", file=stream, flush=True)

        step_start = clock_fn()
        report_file = root / step.output_path if step.output_path and step.kind in ("offscreen-reveal", "headless-wheel") else None
        try:
            # Both probes reuse fixed generated paths. A successful run must produce its own report.
            if report_file:
                report_file.unlink(missing_ok=True)
            code, stdout, stderr = exec_fn(step, root, effective_env, timeout_s)
        except OSError as exc:
            code, stdout, stderr = 2, "", str(exc)
        elapsed = max(0.0, clock_fn() - step_start)

        metrics = diagnostic = None
        if code:
            diagnostic = _failure_summary(code, stdout, stderr)
        elif step.kind == "blood-test":
            _, metrics, diagnostic = parse_blood_test_summary(stdout)
        elif step.kind == "picker-profile":
            _, metrics, diagnostic = parse_picker_profile_output(stdout)
        elif step.kind in ("offscreen-reveal", "headless-wheel"):
            if report_file:
                metrics = (parse_offscreen_metrics(report_file) if step.kind == "offscreen-reveal"
                           else parse_headless_wheel_metrics(report_file, step.wheel_rounds))
            if metrics is None:
                diagnostic = f"{step.name} failed to produce a complete, valid report at {report_file}"

        if diagnostic:
            code = code or 2
            first_failure = first_failure or code
        else:
            passed.add(step.name)

        results.append(
            StepResult(
                **step_info,
                status="fail" if code else "pass",
                returncode=code,
                duration_s=round(elapsed, 6),
                metrics=metrics,
                diagnostic=diagnostic,
                stdout=stdout,
                stderr=stderr,
            )
        )

    total_duration = round(max(0.0, clock_fn() - run_start), 6)
    return RunReport(
        mode="run",
        scope=plan.scope,
        release_gate=plan.release_gate,
        windowless=plan.windowless,
        ok=(first_failure == 0),
        exit_code=first_failure,
        total_duration_s=total_duration,
        root=str(root),
        compiler=plan.compiler,
        selected_areas=list(plan.selected_areas),
        filter_text=plan.filter_text,
        results=results,
        excluded=list(plan.excluded),
        notes=notes,
    )


def format_metrics(kind: str, metrics: dict[str, Any] | None) -> str | None:
    """Format parsed metrics emitted by an underlying command."""
    if not metrics:
        return None
    if kind == "blood-test" and isinstance(metrics.get("summary"), str):
        return f"tests: {metrics['summary']}"
    if kind == "picker-profile":
        f_ns = metrics.get("filter_ns")
        d_ns = metrics.get("draw_ns")
        if isinstance(f_ns, dict) and isinstance(d_ns, dict):
            return (
                f"metrics: rows={metrics['rows']} frames={metrics['frames']} | "
                f"filter p50={f_ns['p50'] / 1000:.1f}us p95={f_ns['p95'] / 1000:.1f}us "
                f"p99={f_ns['p99'] / 1000:.1f}us max={f_ns['max'] / 1000:.1f}us "
                f"(allocs={metrics['filter_allocs']}, bytes={metrics['filter_bytes']}) | "
                f"draw p50={d_ns['p50'] / 1000:.1f}us p95={d_ns['p95'] / 1000:.1f}us "
                f"p99={d_ns['p99'] / 1000:.1f}us max={d_ns['max'] / 1000:.1f}us "
                f"(allocs={metrics['draw_allocs']}, bytes={metrics['draw_bytes']})"
            )
    if kind == "offscreen-reveal":
        return (
            f"metrics: scene={metrics.get('scene')} samples={metrics.get('samples')} "
            f"issues={metrics.get('issues')} report={metrics.get('report')}"
        )
    if kind == "headless-wheel":
        working = metrics["working_medians"]
        return (
            f"metrics: working rounds={metrics['rounds']} "
            f"total p50={working['total_p50_ns'] / 1000:.2f}us "
            f"p95={working['total_p95_ns'] / 1000:.2f}us "
            f"allocs={working['allocations']} bytes={working['bytes']} "
            f"edge_redraws={working['edge_redraws']}"
        )
    return None


def format_plan(plan: Plan) -> str:
    lines = [
        "SaltyUI quick perf feedback (windowless, developer feedback only - not a release gate)",
        f"Mode: {plan.mode}",
        f"Compiler: {plan.compiler}",
        f"Selected areas ({len(plan.selected_areas)}): {', '.join(plan.selected_areas)}",
    ]
    if plan.filter_text:
        lines.append(f"BLOOD test filter (-k): {plan.filter_text}")
    lines.append(f"Planned steps ({len(plan.steps)}):")
    for step in plan.steps:
        lines.append(f"  * {step.name} [{step.kind}]: {' '.join(step.argv)}")
        lines.append(f"      areas: {', '.join(step.areas)}")
        lines.append(f"      files ({len(step.files)}): {', '.join(step.files)}")
        if step.requires:
            lines.append(f"      requires: {step.requires}")
        lines.append(f"      why: {step.reason}")
        if step.missing_prerequisites:
            lines.append(
                "      missing prerequisites: " + "; ".join(step.missing_prerequisites)
            )
    lines.append(f"Excluded from this quick run ({len(plan.excluded)}):")
    for item in plan.excluded:
        lines.append(f"  - {item.name}: {item.reason}")
        if item.command:
            lines.append(f"      run separately: {item.command}")
    if plan.notes:
        lines.append("Notes:")
        lines.extend(f"  ! {note}" for note in plan.notes)
    return "\n".join(lines)


def format_report(report: RunReport, *, verbose: bool = False) -> str:
    passed = sum(1 for item in report.results if item.status == "pass")
    total = len(report.results)
    verdict = "PASS" if report.ok else "FAIL"
    lines = [
        "SaltyUI quick perf feedback (windowless, developer feedback only - not a release gate)",
        f"Result: {verdict} (exit {report.exit_code}) | {passed}/{total} steps passed | total runtime: {report.total_duration_s:.3f}s",
        f"Compiler: {report.compiler}",
        f"Selected areas ({len(report.selected_areas)}): {', '.join(report.selected_areas)}",
    ]
    if report.filter_text:
        lines.append(f"BLOOD test filter (-k): {report.filter_text}")
    lines.append("Step results:")
    for item in report.results:
        code_part = "" if item.status in ("pass", "skipped") else f" exit={item.returncode}"
        lines.append(f"  [{item.status.upper()}] {item.name}{code_part} ({item.duration_s:.3f}s)")
        lines.append(f"      areas: {', '.join(item.areas)} | files ({len(item.files)}): {', '.join(item.files)}")
        metric_line = format_metrics(item.kind, item.metrics)
        if metric_line:
            lines.append(f"      {metric_line}")
        if item.diagnostic:
            lines.append(f"      detail: {item.diagnostic}")
        show_output = verbose or item.status in ("fail", "error")
        if show_output and item.stdout.strip():
            lines.append("      stdout:")
            lines.extend(f"        {line}" for line in item.stdout.rstrip().splitlines())
        if show_output and item.stderr.strip():
            lines.append("      stderr:")
            lines.extend(f"        {line}" for line in item.stderr.rstrip().splitlines())
    lines.append(f"Excluded from this quick run ({len(report.excluded)}):")
    for item in report.excluded:
        lines.append(f"  - {item.name}: {item.reason}")
        if item.command:
            lines.append(f"      run separately: {item.command}")
    if report.notes:
        lines.append("Notes:")
        lines.extend(f"  ! {note}" for note in report.notes)
    return "\n".join(lines)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plan",
        action="store_true",
        help="preview planned steps, commands, and coverage without executing",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit machine-readable JSON (works with both --plan and default execution)",
    )
    parser.add_argument(
        "--areas",
        nargs="+",
        choices=DEFAULT_AREAS,
        help="subset of default windowless perf areas to run (default: all four)",
    )
    parser.add_argument(
        "-k",
        "--filter",
        dest="filter_text",
        help="pass a substring filter (-k TEXT) to the batched blood test invocation",
    )
    parser.add_argument(
        "--with-offscreen",
        action="store_true",
        help="opt in to Windows+FFmpeg Direct2D/WIC reveal replay (tools/premium/offscreen.py)",
    )
    parser.add_argument(
        "--with-headless-wheel",
        action="store_true",
        help="opt in to sibling v0.2.0 Atlas wheel replay (tools/premium/headless_wheel.py)",
    )
    parser.add_argument(
        "--wheel-rounds",
        type=int,
        default=1,
        help="rounds for --with-headless-wheel (default: 1)",
    )
    parser.add_argument(
        "--reuse-picker-build",
        action="store_true",
        help="reuse existing build/quick-perf/picker_profile binary if present (omit after source edits)",
    )
    parser.add_argument(
        "--keep-going",
        action="store_true",
        help="continue running remaining independent steps after a failure (still exits non-zero)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=300.0,
        help="per-step subprocess timeout in seconds (default: 300)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="include captured stdout and stderr for passing steps too",
    )
    parser.add_argument(
        "--blood",
        help="explicit path to the BLOOD 0.0.25 executable",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=REPO_ROOT,
        help="repository root directory",
    )
    args = parser.parse_args(argv)
    if args.wheel_rounds < 1:
        parser.error("--wheel-rounds must be at least 1")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be a finite positive number")
    selected = _select_areas(args.areas)
    if args.filter_text and not any(area in selected for area in BLOOD_TEST_AREAS):
        parser.error(
            "--filter requires at least one BLOOD test area "
            "(alloc-rest, frame-motion, or scroll-scale)"
        )
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve(strict=False)
    plan = build_plan(
        root=root,
        blood=args.blood,
        areas=args.areas,
        filter_text=args.filter_text,
        with_offscreen=args.with_offscreen,
        with_headless_wheel=args.with_headless_wheel,
        wheel_rounds=args.wheel_rounds,
        reuse_picker_build=args.reuse_picker_build,
    )
    if args.plan:
        print(json.dumps(asdict(plan), indent=2) if args.json else format_plan(plan))
        return 0

    report = execute_plan(
        plan,
        root=root,
        env=child_env(),
        keep_going=args.keep_going,
        timeout_s=args.timeout,
        stream=None if args.json else sys.stdout,
    )
    if args.json:
        print(json.dumps(asdict(report), indent=2))
    else:
        print(format_report(report, verbose=args.verbose))
        if not report.ok:
            failed = [
                item.name
                for item in report.results
                if item.status in ("fail", "error", "blocked")
            ]
            print(
                f"FAIL: quick perf feedback failed (exit {report.exit_code}): "
                + ", ".join(failed),
                file=sys.stderr,
            )
    return report.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
