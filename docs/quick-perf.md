# Quick windowless performance feedback

[Quick](../tools/premium/quick.py) runs a batch of windowless BLOOD tests and profiles the searchable picker. Milestones require the full checks in [validation.md](validation.md) and [benchmarks.md](benchmarks.md).

## Commands

Run from the repository root with Python 3.11+ and [BLOOD 0.0.30](toolchain.md). It resolves the compiler using `--blood`, `SALTY_BLOOD`, the pinned sibling install, then `PATH`. It clears `BLOOD_DB` in the child environment. On Windows it prepends `%ProgramFiles%\LLVM\bin` when it finds `clang.exe` there.

~~~powershell
# Dry-run preview of steps, exact commands, and selected inputs:
python -B tools/premium/quick.py --plan

# Default windowless developer feedback run (batches BLOOD perf tests + picker profile):
python -B tools/premium/quick.py

# Machine-readable JSON output (works with both --plan and default execution):
python -B tools/premium/quick.py --plan --json
python -B tools/premium/quick.py --json

# Narrow to specific performance areas or test names:
python -B tools/premium/quick.py --areas alloc-rest
python -B tools/premium/quick.py --areas alloc-rest frame-motion
python -B tools/premium/quick.py --areas alloc-rest -k "reuse buffers"

# Re-sample the already-built picker profile binary without recompiling (omit after source edits):
python -B tools/premium/quick.py --areas picker-profile --reuse-picker-build

# Optional heavier windowless probes (excluded by default):
python -B tools/premium/quick.py --with-offscreen
python -B tools/premium/quick.py --with-headless-wheel --wheel-rounds 1

# Unit tests for the quick runner (fast, deterministic, windowless):
python -B -m unittest discover -s tests/tools -p test_quick.py -v
~~~

## Workloads

The runner combines the selected test files into one `blood test ... --engine native --release` command. It builds the picker once in `build/quick-perf/` and runs it only after a successful build. Use `--reuse-picker-build` for repeat measurements of the same binary. Omit that flag after editing sources.

| Step | Area(s) | Existing checkout inputs | What it covers |
| --- | --- | --- | --- |
| `blood-perf-tests` | `alloc-rest` | [animation_tests.blood](../tests/render/animation_tests.blood), [timeline_tests.blood](../tests/render/timeline_tests.blood), [control_polish_tests.blood](../tests/control_polish_tests.blood), [stepped_tests.blood](../tests/render/stepped_tests.blood) | Zero BLOOD heap allocations across 246 warmed animation paints, 256 prepared timeline/keyframe/color-track samples, and 24 warmed stock-control frames; single wake per active window; zero wakes at rest; stepped holds sleeping across 144 Hz refresh ticks |
| `blood-perf-tests` | `frame-motion` | [motion_tests.blood](../tests/render/motion_tests.blood), [tab_motion_tests.blood](../tests/tab_motion_tests.blood), [feedback_tests.blood](../tests/feedback_tests.blood), [authoring_tests.blood](../tests/authoring_tests.blood), [button_content_tests.blood](../tests/services/button_content_tests.blood), [motion_showcase_tests.blood](../tests/motion_showcase_tests.blood) | Frame-rate-independent spring sampling (75 ticks vs 1 tick), velocity-preserving reversals, constant `animation_count()` on tab inputs and resize, hover tooltip delay without intermediate refreshes, `View.reveal` and Save pulse settlement at 60/120 Hz, and 31-spring stagger/pause zero-timer rules |
| `blood-perf-tests` | `scroll-scale` | [picker_tests.blood](../tests/picker_tests.blood), [row_heights_tests.blood](../tests/layout/row_heights_tests.blood), [atlas.blood](../examples/atlas.blood) | 10,000-choice picker virtualization (6 visible rows, 8 semantic nodes) and 100-cycle wake retirement, 1,000,000-row `RowHeights` O(n)/O(log n) indexing in `f64`, and Atlas inline headless tests for 60-card culling, 60/120 Hz first-paint wheel response, and boundary zero-redraw suppression |
| `picker-profile-build` + `picker-profile-run` | `picker-profile` | [picker_profile.blood](../benchmarks/picker_profile.blood) (`salty.picker_profile.main`) | Windowless 10,000-row searchable picker CPU timings (`filter_ns` and `draw_ns` p50/p95/p99/max) and BLOOD heap allocation counters (`filter_allocs`, `filter_bytes`, `draw_allocs`, `draw_bytes`) across 50 warmup + 500 measured frames |

## Reading results

The plan lists commands and inputs. The report lists selected areas, each step's status and elapsed time, and the parsed counts or timings. Use `--json` for the exact arguments, metrics and captured output. A filter (`-k`) can match a subset of tests in a selected area. Check the BLOOD summary for how many actually ran or used cached results.

The runner exits with the first failure code. Use `--keep-going` to continue independent steps. A missing executable returns 127, a timeout returns 124, and missing prerequisites or invalid results return 2. A failed build blocks the dependent picker run.

The picker must report 10,000 rows and 500 measured frames, nonnegative integer counters, and ordered p50, p95, p99 and maximum times for filtering and drawing. Timings and allocation counts describe this run. The runner applies no latency threshold.

## Optional probes

Each probe requires a freshly written JSON report. The runner rejects a report left over from a previous run.

- `--with-offscreen` requires Windows and FFmpeg. The [offscreen driver](../tools/premium/offscreen.py) renders [the reveal fixture](../tools/premium/reveal.blood.in) into a software bitmap. The report in `build/offscreen/reveal-280x80.json` must show the reveal scene at all eight requested times and an empty issue list.
- `--with-headless-wheel` requires a clean v0.2.0 checkout at `../SaltyUI-references/salty-020` and a local v0.2.0 tag. The [Atlas wheel replay](../tools/premium/headless_wheel.py) builds two staged binaries. Each requested round must have a baseline trial and a working-tree trial. Both sets of medians in `build/quick-perf/wheel-model.json` must be finite.

Windowless timings exclude display presentation and compositor latency. For the separate staged inspection benchmark, see [Inspection cost](inspection-cost.md). For desktop measurements and archive checks, see [benchmarks](benchmarks.md) and [wheel latency](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/wheel-latency.md).
