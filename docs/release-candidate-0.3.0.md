# SaltyUI 0.3.0 release validation

[Release notes](notes-0.3.0.md) · [Acceptance plan](release-0.3.0.md) · [Screen review](appearance-0.3.md) · [Wheel measurements](wheel-latency.md) · [Build instructions](../tools/release/README.md)

This document records the pre-publication checks. The three unsigned archives are under `build/rc-0.3.0-final`. The offline review ZIP is a separate engineering aid. See the [verification record](validation.md) for host and download checks.

## What changed

- [Frame motion](motion.md) uses stable keys and one pending wake per window. Retarget a spring at its current velocity, declare a timed sequence or transition layout, color and geometry directly. Removed declarations retire, and reduced motion reaches the endpoint immediately.
- [Controls](view.md) share typography, semantic palettes, spacing, density, focus and interaction states. The measured toolbar preserves logical order as it wraps. [Popups and fields](pickers.md) share input ownership, composition handling and focus restoration. Search is single-select with ASCII case folding.
- Gallery combines working controls and motion examples with a virtualized list. Atlas adds reversible photo previews, favorites, search, partial wheel takeover and two- and three-column grid turns. A sort popup receives Down first and consumes a dismissing click through release. Workspace shares tab selection with its inspectors. Editor wraps its toolbar. Prism and Motion honor host reduction while retaining manual steps.

## Validation record

Local checks used Windows 11 x64 build 26200, Core i5-1335U, Intel Iris Xe 32.0.101.6733, 96 DPI, BLOOD 0.0.25 and LLVM 23.1.6. No Rust build dependency was added. The native ABI adds queries for the OS motion preference and refresh rate. Framework interaction and animation logic lives in BLOOD.

| Area | Executed checks and limits |
| --- | --- |
| Integration | All 13 steps in `tools/check_changed.py --all --no-gui --run` passed, including 241 BLOOD tests without skips or refusals, 37 Python tests, ABI, compiler checks, independent consumer, eight demo builds, WebAssembly, Windows mobile bridge, package tests and inventory. Lint reported four large-copy advisories for WidgetStyle, WidgetTheme, BoxMotion and TintMotion. |
| Motion | [Clock tests](../tests/render/animation_tests.blood) and [motion tests](../tests/render/motion_tests.blood) cover reversal, wake coalescing, interruption, direct input, retirement and 60/120 Hz simulations. See [interaction coverage](candidate-0.3.md) for the test families. |
| Desktop | The [private Windows suite](../tools/premium/private_suite.py) used Direct2D readback before EndDraw. It exercised all eight apps, 40 Atlas checks, default and software rendering, the 48-image and 96 MiB cache limits, resize bursts, early exit, multiple windows and simulated target loss. Changed clients were exercised again after refinement. The private suite also injected host reduction into a staged copy for Lights, Gallery, Workspace, Prism and Motion. No user settings changed. |
| Semantics | The picker replay performed 100 filter and choose-or-cancel cycles in each motion mode. Each produced 50 commits and zero actions on cancellation. [MSAA](../tests/services/picker.ps1) exercised the packaged Gallery picker, including its disabled action and selection after reopening. The Windows message probe checked composition placement, CJK characters, UTF-16 surrogate input, cancellation and capture. The en-US input service returned empty preedit and result strings. |
| Visual review | [36 stills and four recordings](appearance-0.3.md) cover 360, 768 and 1280 DIPs. Six pairs of settled normal and reduced endpoints matched pixel for pixel. The recordings use Direct2D and DirectWrite on WIC bitmaps with an injected clock. [Earlier native desktop captures](screens/README.md) include the v0.2.0 baseline. |
| Throughput | The path replay completed 16 runs of 10,000 frames with nine paths per frame, zero BLOOD heap allocations and zero buffer copies. The [10,000-choice benchmark](pickers.md#large-list-measurements) separates filtering from drawing. Each measured filter allocated twice. Each draw allocated zero times on the BLOOD heap. |
| Distribution | Two local packaging runs produced the same three SHA-256 values. A private desktop extracted the ZIP and launched all eight executables with System32 as the only child PATH. All acquired a target and exited cleanly. The two MSAA checks passed against the extracted binaries. |

## Native pacing

The [instrumented trace](../benchmarks/030/animation-turn.json) records real window paint starts, scene completion and return from the graphics call on an inactive desktop with a 60 Hz host clock. Each interval starts at a paint requesting another frame. Recording was disabled. The missed-refresh estimate rounds to the nearest number of nominal refresh intervals, then subtracts one with a floor of zero. Exact budget overruns include small deviations above 16.667 ms. These timestamps cannot measure scanout.

| Demo and target | Active intervals | p50 / p95 / p99 in ms | Max in ms | Over budget | Estimated misses | ≥50 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gallery, default | 244 | 16.632 / 17.814 / 18.624 | 20.031 | 114 | 0 | 0 |
| Atlas, adaptive upgraded | 154 | 16.788 / 18.059 / 20.784 | 31.487 | 90 | 1 | 0 |
| Both with reduction | 0 | No active intervals | N/A | 0 | 0 | 0 |

The [first Gallery trace](../benchmarks/030/animation-isolated.json) showed a 29.215 ms p95 and a stall over 50 ms. Batching the 17 wave contours into one path brought the [next p95](../benchmarks/030/animation-release.json) to 17.582 ms. The final capture above includes the later Atlas grid change. A wheel now moves the first painted frame, including at zero elapsed time. See the [matched timings, variability and original 27.2% regression](wheel-latency.md).

## Pinned comparisons

The [source pins](../upstream.lock.json) and [fixture procedures](../tools/comparison/animation/README.md) identify the comparison clients. The latest headless rerun matched 10/10 Rune lifecycle pairs, all ten GPUI poses and 8/10 GPUI pairs including wake behavior. Two GPUI callbacks differed. The BloodUI fixture matched 46/48 progress and completion samples. Two zero-duration cases during delay differ. Its clock-only median was 2.915 ns per sample against 7.970 ns for SaltyUI on this run. These values do not measure drawing. The [earlier native four-client comparison](candidate-0.3.md#performance) predates the final changes. No new upstream parity claim or inventory promotion follows from these results.

## Artifacts

| Archive | SHA-256 |
| --- | --- |
| SaltyUI-Demos-v0.3.0-windows-x64.zip | `4bb84e7e91d80bba12726b5ac64d7b0ed677ef5439b822980355396a4755467c` |
| SaltyUI-Starter-v0.3.0.zip | `35fd907191f505e58d38e4e6cca59497f07213840f4dd939b6cda48ea92a1742` |
| SaltyUI-v0.3.0.tar | `bdc7e1e3dcd83b9e5a6ac9e1a8e5ce1d06e2b3c626a8b9a98bd095d8f029b249` |

The real published v0.2.0 starter was downloaded and verified against its pin. The [upgrade harness](../tools/release/upgrade.py) supplied the candidate TAR from a temporary local mirror, tested and built the consumer offline, then restored the old updater and downloaded v0.2.0 from a cold cache. All 39 managed files including the manifest matched the original bytes. The older v0.1.0 consumer and rejection of corrupt or edited packages passed separately.

## Reproduce

Use the [toolchain setup](toolchain.md), a clean v0.2.0 checkout at `../SaltyUI-references/salty-020` and the [isolated Windows instructions](../tools/premium/README.md). Run the following from the repository root. The GUI packaging script only prepares Windows subsystem copies when invoked without its smoke option.

~~~powershell
$env:BLOOD_CPU = 'x86-64'
python -B tools/check_changed.py --all --no-gui --plan
python -B tools/check_changed.py --all --no-gui --run
./tools/windows_gui.ps1
$dist = Split-Path -Parent (Split-Path -Parent (Get-Command blood.exe).Source)
python -B tools/release/package.py --windows $dist --output build/rc-0.3.0-final
python -B tools/release/upgrade.py --candidate build/rc-0.3.0-final --sha256 bdc7e1e3dcd83b9e5a6ac9e1a8e5ce1d06e2b3c626a8b9a98bd095d8f029b249
python -B tools/isolated_windows.py python -B tools/release/check_demos.py build/rc-0.3.0-final/SaltyUI-Demos-v0.3.0-windows-x64.zip --isolated
python -B tools/premium/candidate.py --release
python -B tools/review_bundle.py --release
~~~

## Remaining checks

The original laptop's unobstructed active desktop, physical high-refresh and mixed-DPI displays, live CJK preedit and commit, and screen-reader sessions remain unverified. Host accessibility API probes cannot stand in for assistive technology. Physical device loss was simulated. Verify the downloadable v0.3.0 starter and a public-to-public upgrade and rollback after publication.
