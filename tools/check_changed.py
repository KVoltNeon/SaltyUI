"""Plan and run focused SaltyUI checks from changed Git or explicit paths.

Uses only the Python standard library. Inspects staged, unstaged, and untracked
files by default, prints every check that runs (and why) plus every skipped
check (and why), falls back to broader checks for shared core or unknown paths,
and propagates non-zero exit codes cleanly on failure.
"""
from __future__ import annotations

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import asdict, dataclass
from itertools import groupby
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter
from typing import Callable, Iterable, Mapping, Sequence, TextIO

if __package__:
    from .compiler_env import child_env
else:
    from compiler_env import child_env

REPO_ROOT = Path(__file__).resolve().parents[1]

# These commands stage private BLOOD workspaces, with separate outputs per
# platform. Keep every other compiler invocation on one workspace at a time.
ISOLATED_CHECKS = {
    "consumer-verify", "toolchain-verify", "release-verify", "release-verify-pinned",
    "web-build", "web-test", "mobile-build", "mobile-bridge",
}

CORE_SMOKE_DEMOS = ("hello", "editor", "data", "workspace", "gallery")
GUI_COPY_DEMOS = (*CORE_SMOKE_DEMOS, "atlas", "motion", "prism", "console", "library", "preferences", "sona")
ALL_BUILD_PS1_DEMOS = (*GUI_COPY_DEMOS, "probe", "fairness")
GUI_COPY_CHECKS = ("atlas-interaction", "atlas-lifetime", "prism-interaction")
INLINE_TEST_EXAMPLES = {
    "examples/atlas.blood",
    "examples/data.blood",
    "examples/gallery.blood",
    "examples/prism.blood",
    "examples/console.blood",
    "examples/library.blood",
    "examples/preferences.blood",
}
LAYOUT_NATIVE_RELEASE_TESTS = {
    "tests/layout/row_heights_tests.blood",
    "tests/layout/layout_tests.blood",
    "tests/layout/composition_tests.blood",
    "tests/layout/input_tests.blood",
}
GUI_ORDER = (
    "windows-smoke", "windows-gui-smoke", "accessibility-probe", "picker-probe",
    "ime-probe", "premium-pixels", "native-recovery", *GUI_COPY_CHECKS,
)

SHARED_CORE_BLOOD = {
    "src/app.blood", "src/window.blood", "src/effects.blood",
    "src/geometry.blood", "src/render.blood", "src/box_coverage.blood",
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
    ".envrc", "blood.sh",
}
RELEASE_PACKAGED_LICENSES = {
    "LICENSE", "NOTICE.md", "inventory/rune/LICENSE",
    "inventory/gpui/notices/LICENSE-APACHE", "tools/toolchain/BLOOD-LICENSE",
}
ATLAS_REPORT_INPUTS = {
    "tools/premium/report.py", "docs/atlas.md",
}
PURE_DOC_FILES = {
    "AGENTS.md", "BOARD.md", "README.md", "CONTRIBUTING.md", ".gitignore", ".gitattributes",
}

# Subsystem-local BLOOD modules -> (tests, demos, gui checks).
_CHART_MODULES = ("chart", "chart_labels", "chart_scale", "chart_values", "line_chart", "bar_chart")
_CHART_TESTS = tuple(f"tests/{module}_tests.blood" for module in _CHART_MODULES)
_DIFF_MODULES = ("diff", "diff_ansi", "diff_paths", "diff_export", "diff_pairs", "diff_similarity", "diff_words")
_DIFF_TESTS = tuple(f"tests/{module}_tests.blood" for module in _DIFF_MODULES)
_RANGE_TESTS = ("tests/slider_tests.blood", "tests/range_slider_tests.blood", "tests/element_controls_tests.blood")
_ROW_TESTS = ("tests/table_tests.blood", "tests/tree_tests.blood", "tests/row_paint_tests.blood",
              "tests/command_queue_tests.blood")
_FIELD_TESTS = ("tests/number_field_tests.blood", "tests/color_picker_tests.blood", "tests/date_field_tests.blood")
_MODEL_MODULES = (
    "accessible_text_navigation", "app_drags", "application_global_shortcuts", "audio_voice",
    "browser_accessibility_html", "credentials_privacy", "data_compression", "device_signals", "editable_grid", "gpu_submission",
    "hosted_native_views", "image_filters_lighting", "image_profiles_icons", "image_url",
    "long_press_touch", "memoized_subtrees", "native_overlay_geometry", "network_watch", "open_share_print",
    "parity_markdown_notes", "parity_math", "parity_mermaid", "persistence_recovery",
    "registration_live_tuning", "rich_editing_html", "scripting_hot_reload", "secret_entry",
    "shader_compute", "shared_utilities", "speech", "spelling_lookup", "system_notifications_shell",
    "text_item_flights", "unix_portals", "update_store", "video_playback",
)
FOCUSED_SRC_MAP: dict[str, tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = {
    **{f"src/{module}.blood": (("tests/authoring_tests.blood", "tests/binding_tests.blood", "tests/view_tests.blood", "tests/dispatch_tests.blood",
                               "tests/element_action_tests.blood", "tests/render/animation_tests.blood"),
                              ("console", "library"), ("windows-smoke",))
       for module in ("actions", "inspection", "interaction")},
    "src/view_check.blood": (("tests/authoring_tests.blood", "tests/binding_tests.blood", "tests/view_tests.blood", "tests/dispatch_tests.blood",
                              "tests/render/animation_tests.blood", "tests/segmented_tests.blood", "tests/form_field_tests.blood",
                              "tests/reflow_tests.blood", "examples/preferences.blood"),
                             ("console", "library", "preferences"), ("windows-smoke",)),
    "src/transitions.blood": (("tests/authoring_tests.blood", "tests/binding_tests.blood", "tests/view_tests.blood", "tests/dispatch_tests.blood",
                               "tests/render/animation_tests.blood", "tests/reflow_tests.blood", "examples/preferences.blood"),
                              ("console", "library", "preferences"), ("windows-smoke",)),
    "src/transaction.blood": (("tests/authoring_tests.blood", "tests/binding_tests.blood", "tests/view_tests.blood", "tests/dispatch_tests.blood",
                               "tests/render/animation_tests.blood", "tests/element_action_tests.blood",
                               "tests/segmented_tests.blood", "tests/form_field_tests.blood"),
                              ("console", "library"), ("windows-smoke",)),
    **{f"src/{module}.blood": (("tests/segmented_tests.blood", "tests/view_tests.blood", "tests/dispatch_tests.blood",
                               "examples/preferences.blood"), ("preferences",), ()) for module in ("segmented", "radio")},
    "src/form_field.blood": (("tests/form_field_tests.blood", "tests/flow_tests.blood", "tests/picker_tests.blood",
                              "tests/view_tests.blood", "examples/preferences.blood"),
                             ("preferences",), ()),
    "src/flow.blood": (("tests/flow_tests.blood", "tests/design_tests.blood", "tests/form_field_tests.blood",
                        "tests/segmented_tests.blood", "tests/reflow_tests.blood", "examples/console.blood",
                        "examples/preferences.blood"),
                       ("console", "library", "preferences"), ("picker-probe",)),
    **{f"src/{module}.blood": (("tests/element_tests.blood", "tests/element_authoring_tests.blood",
                               "tests/element_motion_tests.blood", "tests/element_presence_tests.blood",
                               "tests/element_action_tests.blood", "tests/element_scroll_tests.blood",
                               "tests/element_controls_tests.blood",
                               "tests/flow_tests.blood", "tests/render/animation_tests.blood",
                               *(("tests/chart_tests.blood", "tests/loading_tests.blood") if module in ("element", "element_layout", "element_paint") else ()),
                               *(_ROW_TESTS if module == "element_scroll" else ())),
                               (), ()) for module in ("controls", "element", "element_layout", "element_paint", "element_scroll", "replacement")},
    **{f"src/{module}.blood": (("tests/flow_tests.blood", "tests/design_tests.blood",
                               "tests/static_text_tests.blood", "examples/console.blood"),
                              ("console", "library"), ("picker-probe",))
       for module in ("typography", "text_selection")},
    **{f"src/{module}.blood": (("tests/services/button_content_tests.blood", "tests/design_tests.blood",
                               "examples/atlas.blood", "examples/library.blood"),
                              ("atlas", "console", "library"), ("atlas-interaction",))
       for module in ("icons", "button_content")},
    "src/edits.blood": (("tests/edits_tests.blood", "tests/authoring_tests.blood"), (), ()),
    "src/animation.blood": (("tests/render/animation_tests.blood", "tests/render/stepped_tests.blood", "tests/render/motion_tests.blood",
                             "tests/element_presence_tests.blood", "tests/segmented_tests.blood", "tests/reflow_tests.blood",
                             "examples/atlas.blood", "examples/gallery.blood"),
                            ("gallery", "atlas", "workspace"), ("atlas-interaction", "windows-smoke")),
    **{f"src/{module}.blood": (("tests/picker_tests.blood", "tests/dispatch_tests.blood", "tests/form_field_tests.blood",
                               "tests/menu_tests.blood", "tests/menubar_tests.blood", "tests/multiselect_tests.blood", "tests/text_area_tests.blood",
                               "tests/element_popup_tests.blood", "tests/command_queue_tests.blood",
                               *(_FIELD_TESTS if module == "field" else ()),
                               "examples/atlas.blood", "examples/gallery.blood"),
                              ("gallery", "atlas"), ("atlas-interaction", "picker-probe", "ime-probe"))
       for module in ("popup", "overlay", "drawer", "picker", "field", "menu", "menubar", "multiselect", "text_area")},
    **{f"src/{module}.blood": (("tests/date_time_tests.blood", "tests/calendar_tests.blood",
                               "tests/date_field_tests.blood", "tests/wheel_picker_tests.blood", "tests/binding_tests.blood",
                               "tests/picker_tests.blood"), (), ())
       for module in ("date_time", "date_labels", "calendar", "date_field", "wheel_picker")},
    **{f"src/{module}.blood": ((*_ROW_TESTS, "tests/element_scroll_tests.blood",
                               "tests/layout/row_heights_tests.blood"), (), ())
       for module in ("table", "tree")},
    **{f"src/{module}.blood": ((*_FIELD_TESTS, "tests/binding_tests.blood", "tests/form_field_tests.blood"), (), ())
       for module in ("number_field", "color_picker")},
    "src/slider.blood": ((*_RANGE_TESTS, "tests/services/widgets_tests.blood", "tests/authoring_tests.blood"), (), ()),
    "src/range_slider.blood": ((*_RANGE_TESTS, "tests/control_polish_tests.blood", "tests/binding_tests.blood"), (), ()),
    "src/details.blood": (("tests/details_tests.blood", "tests/static_text_tests.blood",
                           "tests/element_action_tests.blood"), (), ("picker-probe",)),
    "src/disclosure.blood": (("tests/disclosure_tests.blood", "tests/binding_tests.blood",
                              "tests/element_presence_tests.blood", "tests/element_motion_tests.blood"), (), ()),
    "src/loading.blood": (("tests/loading_tests.blood", "tests/feedback_tests.blood",
                           "tests/element_motion_tests.blood"), (), ()),
    **{f"src/{module}.blood": (("tests/sortable_tests.blood", "tests/swipe_row_tests.blood",
                               "tests/dispatch_tests.blood", "tests/element_scroll_tests.blood"), (), ())
       for module in ("sortable", "swipe_row")},
    "src/split_pane.blood": (("tests/split_pane_tests.blood", "tests/slider_tests.blood",
                              "tests/page_navigation_tests.blood", "tests/element_scroll_tests.blood"), (), ()),
    **{f"src/{module}.blood": (_CHART_TESTS, (), ()) for module in _CHART_MODULES},
    **{f"src/{module}.blood": ((f"tests/{module}_tests.blood",), (), ()) for module in _MODEL_MODULES},
    "src/image_zoom.blood": (("tests/image_zoom_tests.blood", "tests/zoom_pan_tests.blood"), (), ()),
    "src/media_viewer.blood": (("tests/media_viewer_tests.blood", "tests/geometry_tests.blood"), (), ()),
    "src/media_viewer_paint.blood": (("tests/media_viewer_tests.blood", "tests/render/path_tests.blood"), (), ()),
    "src/line_selection.blood": (("tests/line_selection_tests.blood", "tests/document_tests.blood", "tests/diff_tests.blood"), (), ()),
    **{f"src/{module}.blood": (("tests/syntax_tests.blood", "tests/rich_spans_pills_tests.blood"), (), ())
       for module in ("syntax", "rich_spans_pills")},
    "src/dock.blood": (("tests/dock_tests.blood", "tests/geometry_tests.blood"), (), ()),
    "src/clip_timeline.blood": (("tests/clip_timeline_tests.blood",), (), ()),
    "src/node_graph.blood": (("tests/node_graph_tests.blood", "tests/zoom_pan_tests.blood"), (), ()),
    **{f"src/{module}.blood": ((*_DIFF_TESTS, "tests/line_selection_tests.blood"), (), ()) for module in _DIFF_MODULES},
    **{f"src/ansi_{module}.blood": (("tests/ansi_log_tests.blood", "tests/ansi_parser_tests.blood",
                                    "tests/ansi_style_tests.blood", "tests/ansi_filter_tests.blood"), (), ())
       for module in ("log", "parser", "style", "filter")},
    "src/zoom_pan.blood": (("tests/zoom_pan_tests.blood", "tests/image_zoom_tests.blood", "tests/node_graph_tests.blood", "tests/gesture_tests.blood",
                            "tests/geometry_tests.blood"), (), ()),
    "src/navigation.blood": (("tests/page_navigation_tests.blood", "tests/element_motion_tests.blood",
                              "tests/split_pane_tests.blood", "tests/dispatch_tests.blood"), (), ()),
    "src/toasts.blood": (("tests/toast_tests.blood", "tests/dispatch_tests.blood", "tests/element_popup_tests.blood"),
                         (), ("picker-probe",)),
    **{f"src/{module}.blood": (("tests/element_popup_tests.blood", "tests/dispatch_tests.blood"), (), ("picker-probe",))
       for module in ("hover_card", "sheet", "dialog")},
    "src/window_toolbar.blood": (("tests/window_toolbar_tests.blood", "tests/element_controls_tests.blood",
                                  "tests/services/services_tests.blood"), (), ("picker-probe",)),
    **{f"src/{module}.blood": (("tests/design_tests.blood", "tests/view_tests.blood", "tests/feedback_tests.blood",
                               "tests/tab_motion_tests.blood", "tests/tab_strip_tests.blood", "examples/gallery.blood"),
                              ("workspace", "gallery", "editor"), ("windows-smoke",))
       for module in ("label_metrics", "tabs", "feedback", "surfaces")},
    "src/row_heights.blood": (("tests/layout/row_heights_tests.blood",), (), ()),
    "src/layout.blood": (("tests/layout/layout_tests.blood", "tests/layout/composition_tests.blood", "tests/layout/row_heights_tests.blood", "tests/view_tests.blood"), ("data",), ("windows-smoke",)),
    "src/composition.blood": (("tests/layout/composition_tests.blood", "examples/prism.blood"), ("prism",), ("prism-interaction",)),
    "src/caret.blood": (("tests/render/caret_tests.blood", "tests/editor_caret_tests.blood"), ("editor",), ("windows-smoke", "ime-probe")),
    "src/input.blood": (("tests/layout/input_tests.blood", "tests/keymap_tests.blood", "tests/dispatch_tests.blood", "tests/segmented_tests.blood"), ("workspace",), ("windows-smoke",)),
    "src/keymap.blood": (("tests/keymap_tests.blood", "tests/shortcut_tests.blood"), (), ()),
    "src/shortcut.blood": (("tests/shortcut_tests.blood", "tests/keymap_tests.blood", "tests/dispatch_tests.blood"), (), ()),
    "examples/showreel/shock.blood": (("examples/showreel/shock.blood",), (), ()),
    "src/motion.blood": (("examples/showreel/shock.blood", "tests/render/motion_tests.blood", "tests/render/timeline_tests.blood", "tests/motion_showcase_tests.blood",
                          "tests/rune_parity_tests.blood", "tests/segmented_tests.blood", "tests/reflow_tests.blood",
                          "tests/element_popup_tests.blood", "tests/swipe_row_tests.blood", "tests/wheel_picker_tests.blood"),
                         ("motion", "gallery", "prism"), ("windows-smoke", "prism-interaction")),
    "src/timeline.blood": (("tests/render/timeline_tests.blood", "tests/render/stepped_tests.blood", "examples/prism.blood"), ("prism",), ("prism-interaction",)),
    "src/path.blood": (("tests/render/path_tests.blood", "tests/premium_tests.blood", "examples/prism.blood"), ("prism", "probe"), ("premium-pixels", "prism-interaction")),
    "src/premium.blood": (("tests/premium_tests.blood", "tests/render/path_tests.blood"), ("atlas", "prism", "probe"), ("premium-pixels", "atlas-interaction", "prism-interaction")),
    "src/find.blood": (("tests/document_tests.blood", "tests/text_area_tests.blood", "tests/ansi_log_tests.blood"), ("editor",), ()),
    "src/document.blood": (("tests/document_tests.blood", "tests/line_selection_tests.blood", "tests/navigation_tests.blood", "tests/clipboard_tests.blood",
                            "tests/text_area_tests.blood", "tests/static_text_tests.blood", "tests/command_queue_tests.blood"),
                           ("editor",), ("windows-smoke",)),
    "src/state.blood": (("tests/state_tests.blood", "tests/view_tests.blood"), ("workspace",), ("windows-smoke",)),
    "src/view.blood": (("tests/view_tests.blood", "tests/dispatch_tests.blood", "tests/authoring_tests.blood", "tests/binding_tests.blood",
                        "tests/control_polish_tests.blood", *_RANGE_TESTS,
                        "tests/flow_tests.blood", "tests/services/button_content_tests.blood", "tests/segmented_tests.blood",
                        "tests/form_field_tests.blood", "tests/reflow_tests.blood", "examples/preferences.blood"),
                       ("gallery", "workspace", "console", "library", "preferences"), ("windows-smoke",)),
    "src/widgets.blood": (("tests/services/button_content_tests.blood", "tests/authoring_tests.blood", "tests/binding_tests.blood",
                           *_RANGE_TESTS,
                           "tests/services/widgets_tests.blood", "tests/control_polish_tests.blood", "tests/feedback_tests.blood",
                           "tests/view_tests.blood", "tests/dispatch_tests.blood", "tests/segmented_tests.blood",
                           "tests/form_field_tests.blood"),
                          ("hello", "gallery", "workspace"), ("accessibility-probe", "windows-smoke")),
    "src/services.blood": (("tests/chart_tests.blood", "tests/services/services_tests.blood", "tests/services/widgets_tests.blood", "tests/clipboard_tests.blood",
                            "tests/element_controls_tests.blood", "tests/number_field_tests.blood", "tests/text_area_tests.blood"),
                           ("hello", "editor", "probe"), ("accessibility-probe", "picker-probe", "windows-smoke")),
    "src/replay.blood": (("tests/replay_tests.blood", "tests/dispatch_tests.blood", "tests/element_action_tests.blood"), (), ()),
    "src/work.blood": (("tests/work_tests.blood",), (), ()),
}


@dataclass(frozen=True)
class Check:
    name: str
    argv: list[str]
    reason: str
    triggers: list[str]
    gui: bool = False
    requires: str | None = None
    env: dict[str, str] | None = None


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


def resolve_blood(root: Path, explicit: str | None = None, is_windows: bool | None = None,
                  *, which: Callable[[str], str | None] = shutil.which,
                  env: Mapping[str, str] | None = None) -> str:
    if explicit:
        return explicit
    if env_blood := (os.environ if env is None else env).get("SALTY_BLOOD"):
        return env_blood
    win = (os.name == "nt") if is_windows is None else is_windows
    exe = "blood.exe" if win else "blood"
    sibling = root.parent / "SaltyUI-references" / "blood-0.0.30" / "bin" / exe
    if sibling.is_file():
        return str(sibling)
    return which(exe) or which("blood") or (str(sibling) if win else "blood")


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
        # Include the deleted source of a rename even when the destination is docs.
        _git_bytes(root, ["diff", "--no-renames", "--name-only", "-z", base, "--"]),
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


def _gui_check_spec(name: str, blood: str, py: str, triggers: list[str], *, full: bool = False,
                    copied_by: str = "build-gui-copies") -> Check:
    specs: dict[str, tuple[list[str], str]] = {
        "build-gui-copies": (_ps_cmd("tools/windows_gui.ps1"), "prepare build/gui/*.exe copies required by Atlas and Prism"),
        "windows-smoke": ([py, "-B", "tools/windows_smoke.py"], "Windows desktop smoke checks for core demos"),
        "software-smoke": ([py, "-B", "tools/windows_smoke.py"], "Windows software-renderer smoke checks for core demos"),
        "windows-gui-smoke": (_ps_cmd("tools/windows_gui.ps1", "-Smoke"), "build GUI subsystem copies and run GUI smoke"),
        "accessibility-probe": (_ps_cmd("tests/services/accessibility.ps1"), "Windows MSAA accessibility client verification"),
        "picker-probe": (_ps_cmd("tests/services/picker.ps1"), "Windows MSAA picker expansion, disabled rows and selection"),
        "ime-probe": (_ps_cmd("tests/services/ime.ps1", "-Blood", blood), "Windows IME and surrogate input probe"),
        "premium-pixels": ([py, "-B", "tests/premium/verify.py", "--compiler", blood, "--mode", "both" if full else "pixels"], "Windows Direct2D pixel, image cache eviction/reload, and minimize/restore probes"),
        "native-recovery": ([py, "-B", "tests/native/recovery.py", "--blood", blood], "isolated Direct2D target recovery probe"),
        "prism-interaction": ([py, "-B", "tools/prism.py"], "Windows Prism showcase interaction and visual checks"),
        "atlas-interaction": ([py, "-B", "tools/premium/interaction.py"], "Atlas gallery, sort, search and preview input"),
        "atlas-lifetime": ([py, "-B", "tools/premium/lifetime.py"], "Atlas adaptive renderer handoff and early-close lifetime trials"),
    }
    argv, reason = specs[name]
    requires = None
    if name in GUI_COPY_CHECKS:
        requires = copied_by
    elif name in ("build-gui-copies", "windows-gui-smoke", "windows-smoke", "software-smoke", "accessibility-probe", "picker-probe"):
        requires = "build-smoke" if full else "build-demos"
    overrides = {"SALTY_D2D": "software"} if name == "software-smoke" else None
    return Check(name, argv, reason, triggers, gui=True, requires=requires, env=overrides)


def _bridge_checks(target: str, blood: str, py: str, triggers: list[str]) -> list[Check]:
    if target == "web-test":
        build, args, test = "web-build", ["web/build.mjs"], ["node", "web/test.mjs"]
    else:
        build, args, test = "mobile-build", ["mobile/build.mjs", "windows-x64"], [py, "-B", "mobile/test_bridge.py"]
    return [
        Check(build, ["node", *args], "compile the bridge from current sources", triggers, env={"BLOOD": blood}),
        Check(target, test, "exercise the freshly built bridge", triggers, requires=build),
    ]


REVEAL_TIMES_MS = (0, 16, 56, 96, 136, 176, 216, 316)
REVEAL_REPORT = "build/offscreen/reveal-280x80.json"


def linux_preview() -> bool:
    return sys.platform == "linux" and sys.byteorder == "little" and shutil.which("ffmpeg") is not None


def linux_services_check(triggers: list[str]) -> Check:
    return Check("linux-services", ["bash", "tests/services/picker.sh", "--headless"],
                 "exercise font metrics, image caching and IME transport without a display", triggers)


def offscreen_scene_check(blood: str, py: str, triggers: list[str]) -> Check:
    return Check(
        "offscreen-scene",
        [py, "-B", "tools/premium/offscreen.py", "--blood", blood,
         "--app", "tools/premium/reveal.blood.in", "--scene", "reveal",
         "--width", "280", "--height", "80", "--times-ms",
         *map(str, REVEAL_TIMES_MS),
         "--tap", "16", "Next", "--watch", "42"],
        "paint and inspect the downstream control on a memory bitmap",
        triggers,
    )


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
    gui_names = ("build-smoke", "windows-gui-smoke", "software-smoke", "ime-probe", "picker-probe",
                 "premium-pixels", "native-recovery", *GUI_COPY_CHECKS)
    if is_windows:
        checks.append(Check("toolchain-verify", _ps_cmd("tools/toolchain/verify.ps1", "-Blood", blood),
                            "BLOOD native ABI and Unicode round trip", triggers))
        checks.append(Check("consumer-verify", _ps_cmd("tests/consumer/verify.ps1", "-Blood", blood),
                            "independent package and documented API sample", triggers))
    else:
        skipped.append(SkippedCheck("consumer-verify", "Windows PowerShell consumer probe", triggers))
    if not is_windows and sys.platform == "linux":
        checks.append(linux_services_check(triggers))
    if is_windows or linux_preview():
        checks.append(offscreen_scene_check(blood, py, triggers))
        checks.append(Check("studio-review", [py, "-B", "tools/showcase/studio.py", "--blood", blood, "--review"],
                            "build and replay desktop design studies", triggers))
    else:
        for name in ("offscreen-scene", "studio-review"):
            skipped.append(SkippedCheck(name, "Bitmap previews require Windows or little-endian Linux with FFmpeg", triggers))
    if is_windows and not include_gui:
        checks.append(Check("build-demos", _ps_cmd("build.ps1", "-Blood", blood), "build all demos and native probes", triggers))
        reason = "--no-gui passed; desktop GUI checks remain mandatory on an unobstructed 96 DPI desktop before integration"
        skipped.extend(SkippedCheck(n, reason, triggers) for n in gui_names)
    elif not is_windows:
        notes.append("Non-Windows host: skipped Windows-only build.ps1, GUI smoke, and Atlas Windows suites.")
        skipped.extend(SkippedCheck(n, "Windows-only desktop check; not available on this host OS", triggers) for n in gui_names)
    checks.extend(_bridge_checks("web-test", blood, py, triggers))
    if is_windows:
        checks.extend(_bridge_checks("mobile-bridge", blood, py, triggers))
    else:
        skipped.append(SkippedCheck("mobile-bridge", "native mobile bridge probe uses a Windows x64 DLL", triggers))
    checks.extend([
        Check("release-verify", [py, "-B", "tools/release/verify.py", "--blood", blood], "full integration (--all): candidate consumer packaging and updater verification", triggers),
        Check("release-verify-pinned", [py, "-B", "tools/release/verify.py", "--pinned", "--blood", blood], "full integration (--all): pinned v0.1.0 consumer restore and release build", triggers),
        Check("inventory-check", [py, "-B", "tools/inventory/report.py", "--check"], "full integration (--all): verify source pins and inventory/README.md", triggers),
    ])
    if is_windows and include_gui:
        checks.append(Check("build-smoke", _ps_cmd("build.ps1", "-Smoke", "-Blood", blood),
                            "build all demos, run probe/fairness, MSAA and Windows smoke", triggers, gui=True))
        checks.extend(_gui_check_spec(n, blood, py, triggers, full=True, copied_by="windows-gui-smoke") for n in gui_names[1:])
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

    if any(path in normalized for path in ("tests/services/picker.sh", "tests/services/picker_atk.c",
                                            "tests/services/picker_fixture.h", "native/desktop_linux.c")):
        notes.append("Run tests/services/picker.sh on a Linux display for the native accessibility probe.")
    for path in normalized:
        if path in ("native/window.h", "native/desktop_linux.c", "tests/services/picker.sh",
                    "tests/services/font_linux.c", "tests/services/image_linux.c", "tests/services/ime_linux.c"):
            _add(special, "linux-services", [path])
            if path.startswith("tests/"):
                continue
        if path in SHARED_CORE_BLOOD:
            mark_broad(path, "shared core BLOOD module changed", ALL_BUILD_PS1_DEMOS, consumer=True)
            _add(gui, "windows-smoke", [path])
            extra_gui = {"src/render.blood": ("premium-pixels", "native-recovery", *GUI_COPY_CHECKS),
                         "src/app.blood": ("accessibility-probe", "atlas-interaction", "prism-interaction"),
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
            for d in ("atlas", "prism", "probe"):
                _add(demos, d, [path])
            for g in ("premium-pixels", *GUI_COPY_CHECKS):
                _add(gui, g, [path])
        elif path in SHARED_NATIVE_WINDOWS:
            mark_broad(path, "shared native ABI header or core Windows binding changed", ALL_BUILD_PS1_DEMOS, consumer=True, release=True)
            _add(gui, "windows-smoke", [path])
            if path in ("native/render_win.cpp", "native/path_stream.h"):
                for g in ("premium-pixels", *GUI_COPY_CHECKS):
                    _add(gui, g, [path])
            if path == "native/render_win.cpp":
                _add(gui, "native-recovery", [path])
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
                for g in ("windows-smoke", "windows-gui-smoke", *GUI_COPY_CHECKS):
                    _add(gui, g, [path])
            if path in (".github/workflows/desktop.yml", ".envrc", "blood.sh", "tools/toolchain/setup-cache.sh"):
                _add(special, "tools-unittest", [path])
        elif path == "examples/studio/shared.blood":
            blood_triggers.add(path)
            for source in sorted((root / "examples/studio").glob("*.blood")):
                if source.name != "shared.blood":
                    _add(focused_tests, source.relative_to(root).as_posix(), [path])
            _add(special, "studio-review", [path])
        elif path.startswith("examples/studio/") and path.endswith(".blood"):
            blood_triggers.add(path)
            _add(focused_tests, path, [path])
            _add(special, "studio-review", [path])
        elif path.startswith("tools/showcase/studio."):
            _add(special, "studio-review", [path])
        elif path.startswith("examples/") and path.endswith(".blood"):
            blood_triggers.add(path)
            stem = Path(path).stem
            if stem == "sona_catalog":
                stem = "sona"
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
            for t in {"motion": ("tests/motion_showcase_tests.blood",), "editor": ("tests/clipboard_tests.blood", "tests/editor_caret_tests.blood"), "atlas": ("tests/premium_tests.blood",)}.get(stem, ()):
                _add(focused_tests, t, [path])
            for g in {"atlas": ("atlas-interaction", "atlas-lifetime"), "prism": ("prism-interaction",), "hello": ("accessibility-probe", "windows-smoke"),
                      "editor": ("windows-smoke",), "data": ("windows-smoke",), "workspace": ("windows-smoke",), "gallery": ("windows-smoke",)}.get(stem, ()):
                _add(gui, g, [path])
        elif path.startswith("tests/native/"):
            _add(gui, "native-recovery", [path])
        elif path.startswith("tests/") and path.endswith(".blood"):
            blood_triggers.add(path)
            if (root / path).is_file():
                _add(focused_tests, path, [path])
            else:
                mark_broad(path, "deleted or non-existent BLOOD test file triggered full suite")
        elif path in ("tools/check_changed.py", "tools/compiler_env.py", "tools/reference_space.py", "tools/premium/quick.py") or path.startswith("tests/tools/"):
            _add(special, "tools-unittest", [path])
            if path == "tools/compiler_env.py":
                _add(special, "release-verify", [path])
        elif path in ("tools/bench/inspection.py", "tools/bench/inspection.blood.in"):
            _add(special, "inspection-cost", [path])
        elif path in ("tests/consumer/starter.blood.in", "tests/consumer/recipes.blood.in", "assets/Inter.ttc"):
            _add(special, "tools-unittest", [path])
            _add(special, "release-verify", [path])
        elif path == "docs/api.md" or path.startswith("tests/consumer/"):
            _add(special, "consumer-verify", [path])
        elif path.startswith("tests/premium/"):
            blood_triggers.add(path)
            _add(focused_tests, "tests/premium_tests.blood", [path])
            _add(gui, "premium-pixels", [path])
        elif path.startswith("tests/services/ime"):
            _add(gui, "ime-probe", [path])
        elif path == "tests/services/picker.ps1":
            _add(gui, "picker-probe", [path])
            _add(demos, "gallery", [path])
        elif path == "tests/services/accessibility.ps1":
            _add(demos, "hello", [path])
            _add(gui, "accessibility-probe", [path])
        elif path.startswith("tests/toolchain/"):
            _add(special, "toolchain-verify", [path])
        elif path.startswith("tools/release/"):
            if path == "tools/release/catalog.py":
                _add(special, "tools-unittest", [path])
            _add(special, "release-verify", [path])
            _add(special, "release-verify-pinned", [path])
        elif path in RELEASE_PACKAGED_LICENSES:
            _add(special, "release-verify", [path])
        elif path == "tools/archived.py":
            _add(special, "inventory-check", [path])
            _add(special, "atlas-report-check", [path])
        elif path == "upstream.lock.json" or path.startswith(("inventory/", "tools/inventory/")):
            _add(special, "inventory-check", [path])
        elif path.startswith("assets/sona/"):
            _add(demos, "sona", [path])
        elif path in ATLAS_REPORT_INPUTS or path.startswith("assets/atlas/"):
            _add(special, "atlas-report-check", [path])
            if path.startswith("assets/atlas/"):
                _add(demos, "atlas", [path])
                _add(gui, "atlas-interaction", [path])
        elif path == "tools/prism.py":
            _add(demos, "prism", [path])
            _add(gui, "prism-interaction", [path])
        elif path in ("tools/premium/offscreen.py", "tools/premium/scene.blood.in",
                      "tools/premium/reveal.blood.in", "tools/premium/bitmap.cpp.in"):
            _add(special, "tools-unittest", [path])
            if win or linux_preview():
                _add(special, "offscreen-scene", [path])
            else:
                notes.append("Bitmap previews require Windows or little-endian Linux with FFmpeg.")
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
            if path in ("web/bridge.blood.in", "web/build-bridge.mjs"):
                _add(special, "mobile-bridge", [path])
        elif path.startswith("mobile/"):
            _add(special, "mobile-bridge", [path])
        elif path in PURE_DOC_FILES or path.startswith("docs/"):
            doc_only.append(path)
        else:
            unknown.append(path)
            mark_broad(path, "unknown or unmapped path triggered broad fallback")

    checks: list[Check] = []
    skipped: list[SkippedCheck] = []

    if "linux-services" in special:
        triggers = sorted(special["linux-services"])
        if not win and sys.platform == "linux":
            checks.append(linux_services_check(triggers))
        else:
            skipped.append(SkippedCheck("linux-services", "Requires GTK 3 on Linux", triggers))
    if "tools-unittest" in special:
        checks.append(Check("tools-unittest", [py, "-B", "-m", "unittest", "discover", "-s", "tests/tools", "-p", "test_*.py", "-v"], "focused-check CLI, catalog, starter/recipe templates, or tool tests changed", sorted(special["tools-unittest"])))
    if "inventory-check" in special:
        checks.append(Check("inventory-check", [py, "-B", "tools/inventory/report.py", "--check"], "inventory tables, evidence TSVs, or upstream.lock.json changed", sorted(special["inventory-check"])))
    else:
        skipped.append(SkippedCheck("inventory-check", "no inventory tables, evidence TSVs, or upstream.lock.json changed", []))
    if "atlas-report-check" in special:
        checks.append(Check("atlas-report-check", [py, "-B", "tools/premium/report.py", "--check"], "Atlas benchmark evidence, assets, or docs/atlas.md changed", sorted(special["atlas-report-check"])))
    if "offscreen-scene" in special:
        checks.append(offscreen_scene_check(compiler, py, sorted(special["offscreen-scene"])))
    if "studio-review" in special:
        triggers = sorted(special["studio-review"])
        apps = [] if any(t.startswith("tools/") or t == "examples/studio/shared.blood" for t in triggers) else [Path(t).stem for t in triggers]
        if win or linux_preview():
            checks.append(Check("studio-review", [py, "-B", "tools/showcase/studio.py", "--blood", compiler,
                                                  "--review", *apps], "build and replay desktop design studies", triggers))
        else:
            skipped.append(SkippedCheck("studio-review", "Bitmap previews require Windows or little-endian Linux with FFmpeg", triggers))
    if "inspection-cost" in special:
        checks.append(Check("inspection-cost", [py, "-B", "tools/bench/inspection.py", "--blood", compiler],
                            "measure the staged inspection fixture", sorted(special["inspection-cost"])))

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
        checks.append(Check("release-verify", [py, "-B", "tools/release/verify.py", "--blood", compiler], "release tooling, starter or recipe templates, packaged licenses/notices, native bindings, or manifest changed", sorted(special["release-verify"])))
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
        if "picker-probe" in matched_gui:
            _add(demos, "gallery", gui["picker-probe"])
        if "windows-smoke" in matched_gui:
            smoke_src = sorted(gui["windows-smoke"])
            for d in CORE_SMOKE_DEMOS:
                _add(demos, d, smoke_src)
        copy_users = ("windows-gui-smoke", *GUI_COPY_CHECKS)
        gui_copy_src = sorted({p for name in copy_users for p in gui.get(name, ())})
        needs_gui_copies = bool(gui_copy_src) and "windows-gui-smoke" not in matched_gui
        if gui_copy_src:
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
            checks.append(_gui_check_spec("build-gui-copies", compiler, py, gui_copy_src))
        copied_by = "build-gui-copies" if needs_gui_copies else "windows-gui-smoke"
        checks.extend(_gui_check_spec(g, compiler, py, sorted(gui[g]), copied_by=copied_by) for g in matched_gui)
    elif matched_gui:
        why = "requires unobstructed 96 DPI Windows desktop; pass --gui or --all to run serially" if win else "Windows-only desktop GUI check; not available on this host OS"
        skipped.extend(SkippedCheck(g, why, sorted(gui[g])) for g in matched_gui)
    else:
        skipped.append(SkippedCheck("desktop-gui-checks", "no desktop GUI checks map to the changed paths", []))

    for target in ("web-test", "mobile-bridge"):
        if target not in special:
            continue
        if target == "mobile-bridge" and not win:
            skipped.append(SkippedCheck(target, "native mobile bridge probe uses a Windows x64 DLL", sorted(special[target])))
        else:
            checks.extend(_bridge_checks(target, compiler, py, sorted(special[target])))

    mode = "broad" if broad else ("docs-only" if doc_only == normalized else "focused")
    if unknown:
        notes.append("Unmapped path(s) triggered broad BLOOD fallback: " + ", ".join(unknown))
    notes.append("Full integration checks remain mandatory before milestones (run with --all or see docs/validation.md).")
    return Plan(mode, normalized, checks, skipped, notes)


def format_plan(plan: Plan, brief: bool = False) -> str:
    if brief:
        checks = ", ".join(c.name + (" [GUI]" if c.gui else "") for c in plan.checks)
        skipped = ", ".join(s.name for s in plan.skipped)
        lines = [f"{plan.mode} (paths={len(plan.changed_paths)}): {checks or 'no checks'}"]
        for c in plan.checks:
            if c.name == "blood-test":
                lines.append("Tests: " + (" ".join(c.argv[2:]) or "full suite"))
        if skipped:
            lines.append("Skipped: " + skipped)
        return "\n".join([*lines, *plan.notes])
    lines = [f"Mode: {plan.mode}"]
    lines.append(f"Changed paths ({len(plan.changed_paths)}):" if plan.changed_paths else "Changed paths (0): none")
    lines.extend(f"  - {p}" for p in plan.changed_paths)
    lines.append(f"Checks to run ({len(plan.checks)}):")
    if plan.checks:
        for c in plan.checks:
            lines.append(f"  * {c.name}{' [GUI]' if c.gui else ''}: {' '.join(c.argv)}")
            if c.env:
                lines.append("      env: " + " ".join(f"{k}={v}" for k, v in c.env.items()))
            if c.requires:
                lines.append(f"      requires: {c.requires}")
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


def parse_blood_test_summary(output: str) -> tuple[bool, dict | None, str | None]:
    """BLOOD 0.0.25 can exit zero with every test skipped. Count cached verdicts explicitly."""
    summary = output.rstrip().rpartition("\n")[2].strip()
    if not re.fullmatch(r"ok(?: \w+=\d+)+", summary):
        return False, None, f"unrecognized BLOOD test summary line: {summary}"
    fields = re.findall(r"(\w+)=(\d+)", summary)
    counts = {k: int(v) for k, v in fields}
    valid = (len(counts) == len(fields)
            and counts.get("failed") == counts.get("refused") == counts.get("skipped") == 0
            and counts.get("picked") == counts.get("passed")
            and counts.get("passed", 0) > 0
            and "executed" in counts
            and counts["passed"] == counts["executed"] + counts.get("cached", 0))
    return valid, {"summary": summary, **counts}, None if valid else f"incomplete BLOOD test summary: {summary}"


def _run_check(check: Check, root: Path, env: dict[str, str], capture: bool) -> tuple[int, str, float]:
    start = perf_counter()
    if check.env:
        env = {**env, **check.env}
    # Keep diagnostics together for parallel runs. BLOOD's summary must always
    # come from stdout, even if the compiler also emits warnings on stderr.
    try:
        proc = subprocess.run(check.argv, cwd=root, env=env,
                              stdout=subprocess.PIPE if capture or check.name == "blood-test" else None,
                              stderr=subprocess.PIPE if capture else None)
    except FileNotFoundError as exc:
        return 127, f"command not found ({exc})\n", perf_counter() - start
    output = (proc.stdout or b"").decode("utf-8", errors="replace").replace("\r\n", "\n")
    code = proc.returncode
    if check.name == "blood-test" and code == 0 and not parse_blood_test_summary(output)[0]:
        output += "\nINCOMPLETE [blood-test] expected a successful nonempty BLOOD test summary.\n"
        code = 2
    output += (proc.stderr or b"").decode("utf-8", errors="replace").replace("\r\n", "\n")
    return code, output, perf_counter() - start


def _brief_failure(name: str, lines: list[str]) -> str:
    # Long lint advice can push the actual warning out of both excerpts.
    note = ""
    if name == "blood-lint" and any(re.search(r": (warning|error) lint\[", line) for line in lines):
        diagnostics = [line for line in lines if not re.search(r":\d+:\d+: advice lint\[", line)]
        if len(diagnostics) < len(lines):
            note = f"\nSee full log for lint advice ({len(lines) - len(diagnostics)} lines)."
            lines = diagnostics
        # A short warning in the middle can fit even after twelve lines.
        if len(lines) <= 2000 and sum(map(len, lines)) + len(lines) - 1 + len(note) <= 2000:
            return "\n".join(lines) + note
    output = "\n".join(lines[:6] + ["..."] + lines[-6:] if len(lines) > 12 else lines)
    if len(output) + len(note) > 2000:
        output = output[:1000] + "\n...\n" + output[-1000 + len(note):]
    return output + note


def execute_plan(plan: Plan, root: Path, env: dict[str, str], keep_going: bool = False, jobs: int = 1,
                 log: TextIO | None = None) -> int:
    if not plan.checks:
        if plan.mode not in ("empty", "docs-only"):
            print("INCOMPLETE: all matching checks were skipped. See prerequisites in the plan.", file=sys.stderr)
            return 2
        print("No checks to execute.", flush=True)
        return 0
    first_failure = 0
    passed: set[str] = set()
    start = perf_counter()
    durations = {}
    # A GUI segment is a barrier even in focused plans with later bridge work.
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for gui, segment in groupby(plan.checks, key=lambda c: c.gui):
            limit = 1 if gui else jobs
            pending = list(segment)
            running = {}
            while pending or running:
                if first_failure and not keep_going:
                    pending.clear()  # Drain started checks before returning.
                active = {c.name for c in running.values()}
                workspace_busy = bool(active - ISOLATED_CHECKS)
                for check in pending.copy():
                    if len(running) == limit:
                        break
                    if check.requires and check.requires not in passed:
                        if check.requires in active or any(c.name == check.requires for c in pending):
                            continue
                        print(f"INCOMPLETE [{check.name}] prerequisite {check.requires} did not pass.", file=sys.stderr)
                        first_failure = first_failure or 2
                        pending.remove(check)
                        if not keep_going:
                            break
                        continue
                    if check.name not in ISOLATED_CHECKS:
                        if workspace_busy:
                            continue
                        workspace_busy = True
                    pending.remove(check)
                    print(f"\n==> [{check.name}] {' '.join(check.argv)}", file=log, flush=True)
                    running[pool.submit(_run_check, check, root, env, limit > 1 or log is not None)] = check
                    active.add(check.name)
                if not running:
                    if pending and not first_failure:
                        raise ValueError("Circular validation prerequisites")
                    break
                done, _ = wait(running, return_when=FIRST_COMPLETED)
                for future in done:
                    check = running.pop(future)
                    code, output, elapsed = future.result()
                    durations[check.name] = elapsed
                    if log is not None:
                        print(f"[{check.name}] exit={code} ({elapsed:.1f}s)\n{output.rstrip()}", file=log, flush=True)
                        lines = output.splitlines()
                        if code:
                            output = _brief_failure(check.name, lines)
                        elif check.name == "blood-test":
                            output = next((line for line in lines if line.startswith("ok listed=")), "")
                        else:
                            output = ""
                    if output:
                        print(f"[{check.name}]\n{output.rstrip()}", file=sys.stderr if code else sys.stdout, flush=True)
                    if code:
                        first_failure = first_failure or code
                        print(f"FAIL [{check.name}] exited with code {code} ({elapsed:.1f}s)", file=sys.stderr, flush=True)
                    else:
                        passed.add(check.name)
                        print(f"PASS [{check.name}] ({elapsed:.1f}s)", flush=True)
    slowest = sorted(durations, key=durations.get, reverse=True)[:3]
    print(f"{len(passed)}/{len(plan.checks)} checks passed in {perf_counter() - start:.1f}s. "
          + "Slowest: " + ", ".join(f"{name} {durations[name]:.1f}s" for name in slowest), flush=True)
    return first_failure


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="print planned and skipped checks without executing (default)")
    mode.add_argument("--run", action="store_true", help="print the plan and run every planned check, propagating non-zero exit codes")
    parser.add_argument("--paths", nargs="+", help="explicit repo-relative paths instead of inspecting git status")
    parser.add_argument("--base", help="inspect git diff against REF plus untracked files instead of working tree only")
    desktop = parser.add_mutually_exclusive_group()
    desktop.add_argument("--gui", action="store_true", help="include matched Windows desktop GUI checks (unobstructed 96 DPI desktop)")
    desktop.add_argument("--no-gui", action="store_true", help="exclude desktop GUI checks when combined with --all")
    desktop.add_argument("--gui-only", action="store_true", help="run just the Windows --all desktop checks with fresh demo builds")
    parser.add_argument("--jobs", type=int, default=3, help="maximum concurrent headless commands (default 3, use 1 for serial logs)")
    parser.add_argument("--all", action="store_true", help="plan or run platform integration checks including bridge builds (Node.js), release and inventory. Windows adds consumer, renderer, input and interactive checks.")
    parser.add_argument("--keep-going", action="store_true", help="continue running remaining checks after a failure (still exits non-zero)")
    parser.add_argument("--blood", help="explicit path to the BLOOD 0.0.30 executable")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="repository root directory")
    display = parser.add_mutually_exclusive_group()
    display.add_argument("--json", action="store_true", help="output the plan as JSON")
    display.add_argument("--brief", action="store_true", help="summarize the plan and save the last run in build/checks.log")
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    if args.gui_only and (not args.all or os.name != "nt"):
        parser.error("--gui-only requires --all on Windows")
    return args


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
    if args.gui_only:
        skipped = [SkippedCheck(c.name, "headless step excluded by --gui-only", c.triggers)
                   for c in plan.checks if not c.gui]
        plan = Plan("gui-only", changed, [c for c in plan.checks if c.gui], skipped,
                    ["Run --all --no-gui on the same sources for the headless checks."])
    print(json.dumps(asdict(plan), indent=2) if args.json else format_plan(plan, args.brief), flush=True)
    if not args.run:
        return 0
    if args.brief:
        target = root / "build/checks.log"
        target.parent.mkdir(exist_ok=True)
        # Concurrent runs publish complete transcripts, never interleaved writes.
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            path = Path(tmp) / target.name
            with path.open("w", encoding="utf8") as log:
                print(format_plan(plan), file=log)
                result = execute_plan(plan, root, child_env(), args.keep_going, args.jobs, log)
            path.replace(target)
        print(f"Full plan and output: {target}", flush=True)
        return result
    return execute_plan(plan, root, child_env(), args.keep_going, args.jobs)


if __name__ == "__main__":
    raise SystemExit(main())
