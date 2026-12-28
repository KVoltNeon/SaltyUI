"""Plan and run focused SaltyUI checks from changed Git or explicit paths.

Uses only the Python standard library. Inspects staged, unstaged, and untracked
files by default, prints every check that runs (and why) plus every skipped
check (and why), falls back to broader checks for shared core or unknown paths,
and propagates non-zero exit codes cleanly on failure.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Iterable, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]

ALL_BUILD_PS1_DEMOS = (
    "hello", "editor", "data", "workspace", "gallery", "atlas", "motion", "probe", "fairness",
)
CORE_SMOKE_DEMOS = ("hello", "editor", "data", "workspace", "gallery")
GUI_COPY_DEMOS = ("hello", "editor", "data", "workspace", "gallery", "atlas", "motion")
INLINE_TEST_EXAMPLES = {
    "examples/atlas.blood",
    "examples/data.blood",
    "examples/gallery.blood",
}
LAYOUT_NATIVE_RELEASE_TESTS = {
    "tests/layout/row_heights_tests.blood",
    "tests/layout/layout_tests.blood",
    "tests/layout/input_tests.blood",
}
GUI_ORDER = (
    "windows-smoke", "windows-gui-smoke", "accessibility-probe",
    "ime-probe", "premium-pixels", "atlas-interaction", "atlas-lifetime",
)

SHARED_CORE_BLOOD = {
    "src/app.blood", "src/window.blood", "src/effects.blood",
    "src/geometry.blood", "src/render.blood",
}
SHARED_NATIVE_WINDOWS = {
    "native/window.h", "native/path_stream.h",
    "native/window_win.cpp", "native/render_win.cpp", "native/services_win.cpp",
}
OTHER_PLATFORM_NATIVE = {
    "native/desktop_linux.c", "native/premium_linux.inc",
    "native/desktop_mac.m", "native/premium_mac.inc",
}
BUILD_AND_MANIFEST = {
    "package.blood", "workspace.blood", "blood-lint.json", "build.ps1", "tools/windows_gui.ps1",
}
RELEASE_PACKAGED_LICENSES = {
    "LICENSE", "NOTICE.md", "inventory/rune/LICENSE",
    "inventory/gpui/notices/LICENSE-APACHE", "tools/toolchain/BLOOD-LICENSE",
}
ATLAS_REPORT_INPUTS = {
    "tools/premium/report.py", "docs/atlas.md",
    "benchmarks/atlas-windows.json", "benchmarks/atlas-scroll.json", "benchmarks/atlas-profile.json",
}
PURE_DOC_FILES = {
    "AGENTS.md", "BOARD.md", "README.md", "CONTRIBUTING.md", ".gitignore", ".gitattributes",
}

# Subsystem-local BLOOD modules -> (tests, demos, gui checks).
FOCUSED_SRC_MAP: dict[str, tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = {
    "src/row_heights.blood": (("tests/layout/row_heights_tests.blood",), (), ()),
    "src/layout.blood": (("tests/layout/layout_tests.blood", "tests/layout/row_heights_tests.blood", "tests/view_tests.blood"), ("data",), ("windows-smoke",)),
    "src/input.blood": (("tests/layout/input_tests.blood", "tests/keymap_tests.blood", "tests/dispatch_tests.blood"), ("workspace",), ("windows-smoke",)),
    "src/keymap.blood": (("tests/keymap_tests.blood",), (), ()),
    "src/motion.blood": (("tests/render/motion_tests.blood", "tests/motion_showcase_tests.blood", "tests/rune_parity_tests.blood"), ("motion", "gallery"), ("windows-smoke",)),
    "src/premium.blood": (("tests/premium_tests.blood",), ("atlas", "probe"), ("premium-pixels", "atlas-interaction")),
    "src/document.blood": (("tests/document_tests.blood", "tests/navigation_tests.blood", "tests/clipboard_tests.blood"), ("editor",), ("windows-smoke",)),
    "src/state.blood": (("tests/state_tests.blood", "tests/view_tests.blood"), ("workspace",), ("windows-smoke",)),
    "src/view.blood": (("tests/view_tests.blood", "tests/dispatch_tests.blood"), ("gallery", "workspace"), ("windows-smoke",)),
    "src/widgets.blood": (("tests/services/widgets_tests.blood", "tests/view_tests.blood", "tests/dispatch_tests.blood"), ("hello", "gallery", "workspace"), ("accessibility-probe", "windows-smoke")),
    "src/services.blood": (("tests/services/services_tests.blood", "tests/services/widgets_tests.blood", "tests/clipboard_tests.blood"), ("hello", "editor", "probe"), ("accessibility-probe", "windows-smoke")),
    "src/replay.blood": (("tests/replay_tests.blood", "tests/dispatch_tests.blood"), (), ()),
    "src/work.blood": (("tests/work_tests.blood",), (), ()),
}


@dataclass(frozen=True)
class Check:
    name: str
    argv: list[str]
    reason: str
    triggers: list[str]
    gui: bool = False


@dataclass(frozen=True)
class SkippedCheck:
    name: str
    reason: str
    triggers: list[str]


@dataclass(frozen=True)
class Plan:
    mode: str
    changed_paths: list[str]
    checks: list[Check]
    skipped: list[SkippedCheck]
    notes: list[str]


def normalize_path(raw: str, root: Path) -> str:
    text = raw.strip().replace("\\", "/")
    candidate = Path(raw)
    if candidate.is_absolute():
        try:
            text = candidate.resolve(strict=False).relative_to(root.resolve(strict=False)).as_posix()
        except ValueError:
            text = candidate.as_posix()
    while text.startswith("./"):
        text = text[2:]
    return text.rstrip("/")


def resolve_blood(root: Path, explicit: str | None = None, is_windows: bool | None = None) -> str:
    if explicit:
        return explicit
    if env_blood := os.environ.get("SALTY_BLOOD"):
        return env_blood
    win = (os.name == "nt") if is_windows is None else is_windows
    exe = "blood.exe" if win else "blood"
    sibling = root.parent / "SaltyUI-references" / "blood-0.0.25" / "bin" / exe
    if sibling.is_file():
        return str(sibling)
    return shutil.which(exe) or shutil.which("blood") or (str(sibling) if win else "blood")


def child_env(is_windows: bool | None = None) -> dict[str, str]:
    env = os.environ.copy()
    win = (os.name == "nt") if is_windows is None else is_windows
    if win:
        llvm_bin = Path(env.get("ProgramFiles", r"C:\Program Files")) / "LLVM" / "bin"
        if (llvm_bin / "clang.exe").is_file():
            current = env.get("PATH", "")
            parts = [p for p in current.split(os.pathsep) if p]
            if not parts or os.path.normcase(parts[0]) != os.path.normcase(str(llvm_bin)):
                env["PATH"] = str(llvm_bin) + (os.pathsep + current if current else "")
    return env


def _git_bytes(root: Path, args: Sequence[str]) -> bytes:
    proc = subprocess.run(["git", *args], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"git {' '.join(args)} failed (exit {proc.returncode}): {detail}")
    return proc.stdout


def parse_porcelain_z(payload: bytes, root: Path) -> list[str]:
    """Parse `git status --porcelain=v1 -z -uall` output into normalized paths."""
    tokens = payload.split(b"\0")
    paths: set[str] = set()
    i = 0
    while i < len(tokens):
        entry = tokens[i]
        i += 1
        if len(entry) < 4:
            continue
        status = entry[:2].decode("ascii", errors="replace")
        if first := entry[3:].decode("utf-8", errors="surrogateescape"):
            paths.add(normalize_path(first, root))
        if ("R" in status or "C" in status) and i < len(tokens) and tokens[i]:
            paths.add(normalize_path(tokens[i].decode("utf-8", errors="surrogateescape"), root))
            i += 1
    return sorted(paths)


def discover_git_paths(root: Path, base: str | None = None) -> list[str]:
    """Return changed repo-relative paths (staged, unstaged, untracked, plus --base diff)."""
    if not base:
        return parse_porcelain_z(_git_bytes(root, ["status", "--porcelain=v1", "-z", "-uall"]), root)
    paths: set[str] = set()
    for blob in (
        _git_bytes(root, ["diff", "--name-only", "-z", base]),
        _git_bytes(root, ["ls-files", "--others", "--exclude-standard", "-z"]),
    ):
        for item in blob.split(b"\0"):
            if item:
                paths.add(normalize_path(item.decode("utf-8", errors="surrogateescape"), root))
    return sorted(paths)


def _ps_cmd(script: str, *extra: str) -> list[str]:
    return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, *extra]


def _ps_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _ps_build_demos_cmd(blood: str, demos: Sequence[str]) -> list[str]:
    # PowerShell -File does not split comma-separated values into [string[]].
    # Pass an explicit array literal via -Command so ValidateSet checks each demo.
    demo_array = "@(" + ",".join(_ps_quote(d) for d in demos) + ")"
    return [
        "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
        f"& '.\\build.ps1' -Blood {_ps_quote(blood)} -Demos {demo_array}",
    ]


def _add(bucket: dict[str, set[str]], key: str, paths: Iterable[str]) -> None:
    bucket.setdefault(key, set()).update(paths)


def _gui_check_spec(name: str, blood: str, py: str, triggers: list[str]) -> Check:
    specs: dict[str, tuple[list[str], str]] = {
        "build-gui-copies": (_ps_cmd("tools/windows_gui.ps1"), "prepare build/gui/*.exe copies required by Atlas suites"),
        "windows-smoke": ([py, "-B", "tools/windows_smoke.py"], "Windows desktop smoke checks for core demos"),
        "windows-gui-smoke": (_ps_cmd("tools/windows_gui.ps1", "-Smoke"), "build GUI subsystem copies and run GUI smoke"),
        "accessibility-probe": (_ps_cmd("tests/services/accessibility.ps1"), "Windows MSAA accessibility client verification"),
        "ime-probe": (_ps_cmd("tests/services/ime.ps1", "-Blood", blood), "Windows IME and surrogate input probe"),
        "premium-pixels": ([py, "-B", "tests/premium/verify.py", "--compiler", blood, "--mode", "pixels"], "Windows Direct2D pixel, image cache eviction/reload, and minimize/restore probes"),
        "atlas-interaction": ([py, "-B", "tools/premium/interaction.py"], "27-check Windows Atlas desktop interaction suite"),
        "atlas-lifetime": ([py, "-B", "tools/premium/lifetime.py"], "Atlas adaptive renderer handoff and early-close lifetime trials"),
    }
    argv, reason = specs[name]
    return Check(name=name, argv=argv, reason=reason, triggers=triggers, gui=True)


def build_all_plan(blood: str, py: str, include_gui: bool, is_windows: bool, changed_paths: list[str]) -> Plan:
    triggers = changed_paths or ["--all"]
    checks = [
        Check("tools-unittest", [py, "-B", "-m", "unittest", "discover", "-s", "tests/tools", "-p", "test_*.py", "-v"], "full integration (--all): focused-check CLI unit tests", triggers),
        Check("blood-check", [blood, "check"], "full integration (--all): typecheck and ownership", triggers),
        Check("blood-lint", [blood, "lint"], "full integration (--all): lint rules from blood-lint.json", triggers),
        Check("blood-test", [blood, "test"], "full integration (--all): complete BLOOD test suite", triggers),
    ]
    skipped: list[SkippedCheck] = []
    notes: list[str] = []
    gui_names = ("build-verify-smoke", "windows-gui-smoke", "atlas-interaction", "atlas-lifetime")
    if is_windows and include_gui:
        checks.append(Check("build-verify-smoke", _ps_cmd("build.ps1", "-Verify", "-Smoke", "-Blood", blood), "full integration (--all): ABI probe, all demo builds, probe/fairness, MSAA, and Windows smoke", triggers, gui=True))
        checks.extend(_gui_check_spec(n, blood, py, triggers) for n in gui_names[1:])
    elif is_windows:
        checks.append(Check("build-verify", _ps_cmd("build.ps1", "-Verify", "-Blood", blood), "full integration (--all --no-gui): ABI probe and all demo builds without desktop GUI", triggers))
        reason = "--no-gui passed; desktop GUI checks remain mandatory on an unobstructed 96 DPI desktop before integration"
        skipped.extend(SkippedCheck(n, reason, triggers) for n in gui_names)
    else:
        notes.append("Non-Windows host: skipped Windows-only build.ps1, GUI smoke, and Atlas Windows suites.")
        skipped.extend(SkippedCheck(n, "Windows-only desktop check; not available on this host OS", triggers) for n in gui_names)
    checks.extend([
        Check("release-verify", [py, "-B", "tools/release/verify.py", "--blood", blood], "full integration (--all): candidate consumer packaging and updater verification", triggers),
        Check("release-verify-pinned", [py, "-B", "tools/release/verify.py", "--pinned", "--blood", blood], "full integration (--all): pinned v0.1.0 consumer restore and release build", triggers),
        Check("inventory-check", [py, "-B", "tools/inventory/report.py", "--check"], "full integration (--all): verify source pins and inventory/README.md", triggers),
    ])
    return Plan("all", changed_paths, checks, skipped, notes)


def build_plan(
    changed_paths: Sequence[str],
    *,
    root: Path = REPO_ROOT,
    blood: str | None = None,
    python_exe: str | None = None,
    include_gui: bool = False,
    run_all: bool = False,
    is_windows: bool | None = None,
) -> Plan:
    win = (os.name == "nt") if is_windows is None else is_windows
    compiler = resolve_blood(root, explicit=blood, is_windows=win)
    py = python_exe or sys.executable
    normalized = sorted({normalize_path(p, root) for p in changed_paths if p.strip()})
    if run_all:
        return build_all_plan(compiler, py, include_gui, win, normalized)
    if not normalized:
        return Plan(
            "empty", [], [],
            [SkippedCheck("all-checks", "no changed staged, unstaged, or untracked paths detected; pass --all for full integration checks", [])],
            ["Full integration validation remains mandatory before milestones (see docs/validation.md)."],
        )

    blood_triggers: set[str] = set()
    full_test_triggers: set[str] = set()
    full_test_reasons: list[str] = []
    focused_tests: dict[str, set[str]] = {}
    demos: dict[str, set[str]] = {}
    gui: dict[str, set[str]] = {}
    special: dict[str, set[str]] = {}
    notes, unknown, doc_only = [], [], []
    broad = False

    def mark_broad(path: str, reason: str, build_demos: Iterable[str] = (), consumer: bool = False, release: bool = False) -> None:
        nonlocal broad
        broad = True
        blood_triggers.add(path)
        full_test_triggers.add(path)
        if reason not in full_test_reasons:
            full_test_reasons.append(reason)
        for d in build_demos:
            _add(demos, d, [path])
        if consumer:
            _add(special, "consumer-verify", [path])
        if release:
            _add(special, "release-verify", [path])

    for path in normalized:
        if path in SHARED_CORE_BLOOD:
            mark_broad(path, "shared core BLOOD module changed", ALL_BUILD_PS1_DEMOS, consumer=True)
            _add(gui, "windows-smoke", [path])
            extra_gui = {"src/render.blood": ("premium-pixels", "atlas-interaction", "atlas-lifetime"),
                         "src/app.blood": ("accessibility-probe", "atlas-interaction"),
                         "src/window.blood": ("ime-probe",)}.get(path, ())
            for g in extra_gui:
                _add(gui, g, [path])
        elif path in FOCUSED_SRC_MAP:
            t_files, d_names, g_names = FOCUSED_SRC_MAP[path]
            blood_triggers.add(path)
            for t in t_files:
                _add(focused_tests, t, [path])
            for d in d_names:
                _add(demos, d, [path])
            for g in g_names:
                _add(gui, g, [path])
        elif path == "native/premium_win.inc":
            blood_triggers.add(path)
            for t in ("tests/premium_tests.blood", "tests/render/render_tests.blood"):
                _add(focused_tests, t, [path])
            for d in ("atlas", "probe"):
                _add(demos, d, [path])
            for g in ("premium-pixels", "atlas-interaction", "atlas-lifetime"):
                _add(gui, g, [path])
        elif path in SHARED_NATIVE_WINDOWS:
            mark_broad(path, "shared native ABI header or core Windows binding changed", ALL_BUILD_PS1_DEMOS, consumer=True, release=True)
            _add(gui, "windows-smoke", [path])
            if path in ("native/render_win.cpp", "native/path_stream.h"):
                for g in ("premium-pixels", "atlas-interaction", "atlas-lifetime"):
                    _add(gui, g, [path])
            if path in ("native/window_win.cpp", "native/window.h"):
                _add(gui, "ime-probe", [path])
                _add(gui, "premium-pixels", [path])
            if path in ("native/services_win.cpp", "native/window_win.cpp", "native/window.h"):
                _add(gui, "accessibility-probe", [path])
        elif path in OTHER_PLATFORM_NATIVE:
            blood_triggers.add(path)
            _add(special, "release-verify", [path])
            target = "Linux" if "linux" in path else "macOS"
            notes.append(f"{path}: {target} native code cannot be interactively verified on Windows; run {target} checks per docs/{target.lower()}.md.")
        elif path in BUILD_AND_MANIFEST or path.startswith(("tools/toolchain/", ".github/workflows/")):
            mark_broad(path, "manifest, lint config, build script, or toolchain configuration changed", ALL_BUILD_PS1_DEMOS, consumer=True, release=True)
            if path.startswith("tools/toolchain/") or path in ("package.blood", "workspace.blood", "build.ps1"):
                _add(special, "toolchain-verify", [path])
            if path in ("build.ps1", "tools/windows_gui.ps1"):
                for g in ("windows-smoke", "windows-gui-smoke"):
                    _add(gui, g, [path])
        elif path.startswith("examples/") and path.endswith(".blood"):
            blood_triggers.add(path)
            stem = Path(path).stem
            if stem in ALL_BUILD_PS1_DEMOS:
                _add(demos, stem, [path])
            elif stem == "scale2":
                notes.append("examples/scale2.blood is the Linux 2x scale probe (see docs/linux.md).")
            else:
                unknown.append(path)
                mark_broad(path, f"unmapped example {path} changed")
                continue
            if path in INLINE_TEST_EXAMPLES and (root / path).is_file():
                _add(focused_tests, path, [path])
            for t in {"motion": ("tests/motion_showcase_tests.blood",), "editor": ("tests/clipboard_tests.blood",), "atlas": ("tests/premium_tests.blood",)}.get(stem, ()):
                _add(focused_tests, t, [path])
            for g in {"atlas": ("atlas-interaction", "atlas-lifetime"), "hello": ("accessibility-probe", "windows-smoke"),
                      "editor": ("windows-smoke",), "data": ("windows-smoke",), "workspace": ("windows-smoke",), "gallery": ("windows-smoke",)}.get(stem, ()):
                _add(gui, g, [path])
        elif path.startswith("tests/") and path.endswith(".blood"):
            blood_triggers.add(path)
            if (root / path).is_file():
                _add(focused_tests, path, [path])
            else:
                mark_broad(path, "deleted or non-existent BLOOD test file triggered full suite")
        elif path == "tools/check_changed.py" or path.startswith("tests/tools/"):
            _add(special, "tools-unittest", [path])
        elif path == "docs/api.md" or path.startswith("tests/consumer/"):
            _add(special, "consumer-verify", [path])
        elif path.startswith("tests/premium/"):
            blood_triggers.add(path)
            _add(focused_tests, "tests/premium_tests.blood", [path])
            _add(gui, "premium-pixels", [path])
        elif path.startswith("tests/services/ime"):
            _add(gui, "ime-probe", [path])
        elif path == "tests/services/accessibility.ps1":
            _add(demos, "hello", [path])
            _add(gui, "accessibility-probe", [path])
        elif path.startswith("tests/toolchain/"):
            _add(special, "toolchain-verify", [path])
        elif path.startswith("tools/release/"):
            _add(special, "release-verify", [path])
            _add(special, "release-verify-pinned", [path])
        elif path in RELEASE_PACKAGED_LICENSES:
            _add(special, "release-verify", [path])
        elif path == "upstream.lock.json" or path.startswith(("inventory/", "tools/inventory/")):
            _add(special, "inventory-check", [path])
        elif path in ATLAS_REPORT_INPUTS or path.startswith("assets/atlas/"):
            _add(special, "atlas-report-check", [path])
            if path.startswith("assets/atlas/"):
                _add(demos, "atlas", [path])
                _add(gui, "atlas-interaction", [path])
        elif path == "tools/premium/lifetime.py":
            _add(demos, "atlas", [path])
            _add(gui, "atlas-lifetime", [path])
        elif path == "tools/premium/interaction.py":
            _add(demos, "atlas", [path])
            _add(gui, "atlas-interaction", [path])
        elif path.startswith("tools/premium/"):
            _add(demos, "atlas", [path])
            for g in ("atlas-interaction", "atlas-lifetime"):
                _add(gui, g, [path])
        elif path == "tools/windows_smoke.py":
            for d in CORE_SMOKE_DEMOS:
                _add(demos, d, [path])
            _add(gui, "windows-smoke", [path])
        elif path.startswith("tools/comparison/gpui/") or path == "benchmarks/gpui-geometry.json":
            blood_triggers.add(path)
            _add(focused_tests, "tests/gpui_geometry_tests.blood", [path])
        elif path.startswith("tools/comparison/rune/") or path == "benchmarks/rune-motion.json":
            blood_triggers.add(path)
            _add(focused_tests, "tests/rune_parity_tests.blood", [path])
        elif path.startswith("web/"):
            _add(special, "web-test", [path])
        elif path.startswith("mobile/"):
            _add(special, "mobile-bridge", [path])
        elif path in PURE_DOC_FILES or path.startswith("docs/"):
            doc_only.append(path)
        else:
            unknown.append(path)
            mark_broad(path, "unknown or unmapped path triggered broad fallback")

    checks: list[Check] = []
    skipped: list[SkippedCheck] = []

    if "tools-unittest" in special:
        checks.append(Check("tools-unittest", [py, "-B", "-m", "unittest", "discover", "-s", "tests/tools", "-p", "test_*.py", "-v"], "focused-check CLI or tool tests changed", sorted(special["tools-unittest"])))
    if "inventory-check" in special:
        checks.append(Check("inventory-check", [py, "-B", "tools/inventory/report.py", "--check"], "inventory tables, evidence TSVs, or upstream.lock.json changed", sorted(special["inventory-check"])))
    else:
        skipped.append(SkippedCheck("inventory-check", "no inventory tables, evidence TSVs, or upstream.lock.json changed", []))
    if "atlas-report-check" in special:
        checks.append(Check("atlas-report-check", [py, "-B", "tools/premium/report.py", "--check"], "Atlas benchmark evidence, assets, or docs/atlas.md changed", sorted(special["atlas-report-check"])))

    if blood_triggers:
        bt = sorted(blood_triggers)
        checks.append(Check("blood-check", [compiler, "check"], "BLOOD source, native binding, manifest, or unmapped path changed", bt))
        checks.append(Check("blood-lint", [compiler, "lint"], "verify blood-lint.json rules on changed BLOOD or native code", bt))
        if full_test_triggers:
            checks.append(Check("blood-test", [compiler, "test"], "; ".join(full_test_reasons), sorted(full_test_triggers)))
        elif focused_tests:
            targets = sorted(focused_tests)
            triggers = sorted({t for vals in focused_tests.values() for t in vals})
            test_argv = [compiler, "test", *targets]
            test_reason = f"focused BLOOD test subset ({len(targets)} file(s)) matching changed subsystems"
            if set(targets) <= LAYOUT_NATIVE_RELEASE_TESTS:
                test_argv.extend(["--engine", "native", "--release"])
                test_reason += " (--engine native --release per docs/row_heights.md and docs/layout.md)"
            checks.append(Check("blood-test", test_argv, test_reason, triggers))
            skipped.append(SkippedCheck("full-blood-test", "focused subset selected for subsystem-local changes; run --all or 'blood test' before integration", []))
        else:
            skipped.append(SkippedCheck("blood-test", "no BLOOD unit test file maps to these changes (check and lint still run)", []))
    else:
        why = "documentation-only changes" if doc_only and not (special or gui or demos) else "no BLOOD, native, manifest, or unmapped paths changed"
        skipped.extend(SkippedCheck(n, why, []) for n in ("blood-check", "blood-lint", "blood-test"))

    for key, script, reason in (
        ("toolchain-verify", "tools/toolchain/verify.ps1", "toolchain scripts, ABI probe, or package/build config changed"),
        ("consumer-verify", "tests/consumer/verify.ps1", "consumer template, docs/api.md sample, shared core, or manifest changed"),
    ):
        if key in special:
            if win:
                checks.append(Check(key, _ps_cmd(script, "-Blood", compiler), reason, sorted(special[key])))
            else:
                skipped.append(SkippedCheck(key, f"Windows PowerShell {key} skipped on non-Windows host", sorted(special[key])))
        elif key == "consumer-verify":
            skipped.append(SkippedCheck(key, "no docs/api.md, tests/consumer/, shared core, or manifest changes", []))

    if "release-verify" in special:
        checks.append(Check("release-verify", [py, "-B", "tools/release/verify.py", "--blood", compiler], "release tooling, packaged licenses/notices, native bindings, or manifest changed", sorted(special["release-verify"])))
    else:
        release_skip_reason = (
            "focused mode skips release packaging for native/premium_win.inc; run --all or tools/release/verify.py before integration"
            if "native/premium_win.inc" in normalized
            else "no release tooling, packaged license, shared native binding, or manifest changes"
        )
        skipped.append(SkippedCheck("release-verify", release_skip_reason, []))
    if "release-verify-pinned" in special:
        checks.append(Check("release-verify-pinned", [py, "-B", "tools/release/verify.py", "--pinned", "--blood", compiler], "tools/release/ changed; verify pinned v0.1.0 restore and release build", sorted(special["release-verify-pinned"])))

    matched_gui = [g for g in GUI_ORDER if g in gui]
    if matched_gui and include_gui and win:
        if "windows-smoke" in matched_gui:
            smoke_src = sorted(gui["windows-smoke"])
            for d in CORE_SMOKE_DEMOS:
                _add(demos, d, smoke_src)
        needs_gui_copies = ("atlas-interaction" in matched_gui or "atlas-lifetime" in matched_gui) and "windows-gui-smoke" not in matched_gui
        if needs_gui_copies or "windows-gui-smoke" in matched_gui:
            gui_copy_src = sorted(
                gui.get("windows-gui-smoke", set())
                | gui.get("atlas-interaction", set())
                | gui.get("atlas-lifetime", set())
            )
            for d in GUI_COPY_DEMOS:
                _add(demos, d, gui_copy_src)
    else:
        needs_gui_copies = False

    if demos:
        ordered = [d for d in ALL_BUILD_PS1_DEMOS if d in demos]
        sources = sorted({t for vals in demos.values() for t in vals})
        if win:
            checks.append(Check("build-demos", _ps_build_demos_cmd(compiler, ordered), f"build affected demo executable(s): {', '.join(ordered)}", sources))
        else:
            for d in ordered:
                checks.append(Check(f"build-demo-{d}", [compiler, "build", f"salty.{d}.main", "-o", f"build/{d}"], f"build affected demo {d}", sorted(demos[d])))
        if len(ordered) < len(ALL_BUILD_PS1_DEMOS):
            skipped.append(SkippedCheck("other-example-builds", f"only affected demos selected ({', '.join(ordered)}); full set runs in --all", []))
    else:
        skipped.append(SkippedCheck("example-builds", "no changed paths require rebuilding demo executables", []))

    if matched_gui and include_gui and win:
        if needs_gui_copies:
            atlas_src = sorted(gui.get("atlas-interaction", set()) | gui.get("atlas-lifetime", set()))
            checks.append(_gui_check_spec("build-gui-copies", compiler, py, atlas_src))
        checks.extend(_gui_check_spec(g, compiler, py, sorted(gui[g])) for g in matched_gui)
    elif matched_gui:
        why = "requires unobstructed 96 DPI Windows desktop; pass --gui or --all to run serially" if win else "Windows-only desktop GUI check; not available on this host OS"
        skipped.extend(SkippedCheck(g, why, sorted(gui[g])) for g in matched_gui)
    else:
        skipped.append(SkippedCheck("desktop-gui-checks", "no desktop GUI checks map to the changed paths", []))

    if "web-test" in special:
        checks.append(Check("web-test", ["node", "web/test.mjs"], "web/ WebAssembly bridge or tests changed", sorted(special["web-test"])))
    if "mobile-bridge" in special:
        checks.append(Check("mobile-bridge", [py, "-B", "mobile/test_bridge.py"], "mobile/ bridge or host files changed", sorted(special["mobile-bridge"])))

    mode = "broad" if broad else ("docs-only" if not checks and doc_only else "focused")
    if unknown:
        notes.append("Unmapped path(s) triggered broad BLOOD fallback: " + ", ".join(unknown))
    notes.append("Full integration checks remain mandatory before milestones (run with --all or see docs/validation.md).")
    return Plan(mode, normalized, checks, skipped, notes)


def format_plan(plan: Plan) -> str:
    lines = [f"Mode: {plan.mode}"]
    lines.append(f"Changed paths ({len(plan.changed_paths)}):" if plan.changed_paths else "Changed paths (0): none")
    lines.extend(f"  - {p}" for p in plan.changed_paths)
    lines.append(f"Checks to run ({len(plan.checks)}):")
    if plan.checks:
        for c in plan.checks:
            lines.append(f"  * {c.name}{' [GUI]' if c.gui else ''}: {' '.join(c.argv)}")
            lines.append(f"      why: {c.reason}")
            if c.triggers:
                lines.append(f"      triggered by: {', '.join(c.triggers)}")
    else:
        lines.append("  (none)")
    lines.append(f"Checks skipped ({len(plan.skipped)}):")
    if plan.skipped:
        for s in plan.skipped:
            lines.append(f"  - {s.name}: {s.reason}")
            if s.triggers:
                lines.append(f"      matched: {', '.join(s.triggers)}")
    else:
        lines.append("  (none)")
    if plan.notes:
        lines.append("Notes:")
        lines.extend(f"  ! {n}" for n in plan.notes)
    return "\n".join(lines)


def execute_plan(plan: Plan, root: Path, env: dict[str, str], keep_going: bool = False) -> int:
    if not plan.checks:
        print("No checks to execute.", flush=True)
        return 0
    first_failure = 0
    for check in plan.checks:
        print(f"\n==> [{check.name}] {' '.join(check.argv)}", flush=True)
        try:
            code = subprocess.run(check.argv, cwd=root, env=env).returncode
        except FileNotFoundError as exc:
            print(f"FAIL [{check.name}]: command not found ({exc})", file=sys.stderr, flush=True)
            code = 127
        if code != 0:
            print(f"FAIL [{check.name}] exited with code {code}", file=sys.stderr, flush=True)
            if first_failure == 0:
                first_failure = code
            if not keep_going:
                return code
        else:
            print(f"PASS [{check.name}]", flush=True)
    return first_failure


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="print planned and skipped checks without executing (default)")
    mode.add_argument("--run", action="store_true", help="print the plan and run every planned check, propagating non-zero exit codes")
    parser.add_argument("--paths", nargs="+", help="explicit repo-relative paths instead of inspecting git status")
    parser.add_argument("--base", help="inspect git diff against REF plus untracked files instead of working tree only")
    parser.add_argument("--gui", action="store_true", help="include matched Windows desktop GUI checks (unobstructed 96 DPI desktop)")
    parser.add_argument("--no-gui", action="store_true", help="exclude desktop GUI checks when combined with --all")
    parser.add_argument("--all", action="store_true", help="plan or run the core integration suite (tools-unittest, check/lint/test, build/GUI smoke, Atlas interaction/lifetime, release verify + --pinned, inventory check)")
    parser.add_argument("--keep-going", action="store_true", help="continue running remaining checks after a failure (still exits non-zero)")
    parser.add_argument("--blood", help="explicit path to the BLOOD 0.0.25 executable")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="repository root directory")
    parser.add_argument("--json", action="store_true", help="output the plan as JSON")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve(strict=False)
    if args.paths and args.base:
        print("Error: --paths and --base cannot be combined.", file=sys.stderr)
        return 2
    if args.all:
        changed = list(args.paths) if args.paths else []
    elif args.paths:
        changed = list(args.paths)
    else:
        try:
            changed = discover_git_paths(root, base=args.base)
        except RuntimeError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2

    include_gui = (not args.no_gui) if args.all else (args.gui and not args.no_gui)
    plan = build_plan(changed, root=root, blood=args.blood, include_gui=include_gui, run_all=args.all)
    print(json.dumps(asdict(plan), indent=2) if args.json else format_plan(plan))
    return execute_plan(plan, root=root, env=child_env(), keep_going=args.keep_going) if args.run else 0


if __name__ == "__main__":
    raise SystemExit(main())
