# Verification record

This is an engineering preview. A successful build, an executed host test, a model assertion and an upstream comparison answer different questions. This document records each separately.

## Running checks after an edit

Use `python -B tools/check_changed.py --plan` and `python -B tools/check_changed.py --run` while editing. Use `--base REF` to include committed changes since a revision or `--paths FILE ...` to select specific inputs. Add `--gui` for matched desktop interactions.

Run integration once on the release sources with BLOOD 0.0.26. On Windows use an unobstructed 96 DPI desktop.

~~~powershell
python -B tools/check_changed.py --all --plan
python -B tools/check_changed.py --all --run
~~~

The runner prints elapsed time per check and the three slowest commands. Up to three headless processes can run together. The repository's compiler commands share a single queue. ABI, consumer, release and bridge builds use independent workspaces. Use `--jobs 1` for serial execution and streaming logs. Each bridge test waits for its own build. After a failure the runner drains active commands and returns a nonzero status. `--keep-going` runs the remaining independent checks.

Windows runs each desktop command alone after headless work finishes. To split the run across desktop sessions, use `--all --no-gui --run` followed by `--all --gui-only --run` on the same sources. The desktop pass rebuilds its demos to avoid testing stale binaries. After a successful headless run you can repeat the desktop pass independently. Keep timing measurements separate from compilation and other validation work.

## Published v0.4.0

[Release](https://github.com/KVoltNeon/SaltyUI/releases/tag/v0.4.0) · [Desktop validation](https://github.com/KVoltNeon/SaltyUI/actions/runs/52593353936) · [Retrospective](engineering/release-0.4.0.md)

The release commit is `e63c26fa74bf858551b63367bb15ed945164a903`. The 37,076,496-byte ZIP has SHA-256 `a1a3f1d3a23e2f94526ae05f06ffdb0bcd09d9fdd71af3e4e6dfd92f85c7efa8`. It includes 516 source files, 19 app files and 49 Windows files. The updater TAR is `349b2b809133f44dc50dd4a88767508cefdf038dc0b94ad81fabba6e13e420f7`. Its full library is already cached in the ZIP.

Windows 11 x64 build 26200, 1920 by 1080 at 96 DPI, BLOOD 0.0.26 build 2be6ca2d, LLVM 22.1.8 and Python 3.12.10. The focused pass ran 5/5 checks in 20.1 seconds. The complete pass ran 25/25 in 230.8 seconds. All 489 BLOOD tests and 89 Python tests passed. The build produced 12 desktop apps and two probes. The separate Studio replay ran 13 tests and sampled 12 examples. All 12 extracted public apps passed interaction tests, including opening and closing Sona's queue. A second verify, smoke and package pass matched the ZIP and TAR.

Run [the integration commands](#running-checks-after-an-edit), then the [distribution checks](../tools/release/README.md) on the tagged checkout. The extracted app passed 12 tests with both the cached library and the included Framework sources on a path containing spaces. The external [MSAA test](../tests/services/picker.ps1) incremented the count and confirmed its value after selecting Coastal path. The extracted framework passed all 489 tests. The IME probe could not exercise nonempty preedit or nonempty GCS_RESULTSTR. Live IME input, screen-reader sessions and mixed-DPI transfers remain unverified.

The earlier Windows run on 398704f timed out sampling a new inspector and a paint probe. The release check places the paint probe on screen and confirms the new inspector's first paint before resizing it. The expected pixels are unchanged. The full hosted Windows and Ubuntu jobs both passed 489 BLOOD and 89 Python tests. macOS 26 passed the same suites, native AppKit picker checks and the iOS 26.5 simulator run. All three hosts produced matching library and app fixture hashes. The portable manifest SHA-256 is `74077da92af5eb94272b3305006432b721934b17bc54d1e17929e9867ea3749e`.

The local study builds in `../SaltyUI-references/SaltyUI 0.4.0/` use the same runtime and catalog. Luma, Bloom Studio and Harbor passed 35 application tests and ten retained recipes. All 88 actions and ordered MSAA names matched the compact scenarios on a private desktop. This run covers labels and actions. See the earlier [pixel comparison](#blood-0026-study-build) for its separate scope.

### Distribution size and evidence

The tracked tree fell from 155,406,123 bytes at 398704f to 29,915,287 bytes at the tag. The 39 generated tables compressed from 103,549,148 to 10,670,552 bytes. The [inventory check](../tools/inventory/report.py) still processes 496,278 entries. The [Rune](../inventory/rune/README.md) and [GPUI](../inventory/gpui/README.md) generators reproduced every table using the pinned revisions. Rune's first check found CRLF differences in the license when Git auto-conversion was enabled. The generator now requests the original line endings from Git for that command only.

Historical media links use the exact v0.3.0 source revision. The 69 relocated files matched that revision byte for byte. The historical [review tool](../tools/review_bundle.py) rebuilt all 52 selected captures without a difference. The downloadable ZIP shrank from 71,105,093 to 37,076,496 bytes. Git history still contains the earlier uncompressed inputs.

### Public downloads

The public ZIP, library and SHA256SUMS matched the local bytes on 2026-12-29. The downloaded app passed all 12 tests and the Windows MSAA check. The unchanged public updaters fetched v0.4.0 after the workspace compiler migration, built the updated application and restored all 47 v0.3.0 and 39 v0.2.0 files including the managed manifest.

~~~powershell
python -B tools/release/verify.py --published
python -B tools/release/upgrade.py --published
python -B tools/release/upgrade.py --published --from-version v0.2.0
~~~

**Open Windows observation.** The exact ZIP passed all 12 visible checks before publication. A separate hosted build also passed. Later, three visible attempts with the downloaded ZIP timed out at the first Atlas artwork check. The sampled pixels were white across adaptive, software and default modes. The same samples were white in a verified v0.3.0 Atlas control. Local Lights and Gallery clients also returned white. The cause is unknown. On a private desktop, the 12 public executables passed launch, target creation and clean close. Lights and Gallery passed MSAA checks. This private run cannot establish visible rendering. Repeat the [ZIP check](../tools/release/README.md) on a fresh visible desktop with both Atlas versions. Logs are under `../SaltyUI-references/release-040/`, including compact-zip.log, published-zip.log and public-isolated.log.

## Local 0.4.0 checks

### BLOOD 0.0.26 study build

On 2026-12-29 the local runtime TAR with SHA-256 `349b2b809133f44dc50dd4a88767508cefdf038dc0b94ad81fabba6e13e420f7` passed 17 focused checks and 25 integration checks. The first full run took 269.8 seconds. BLOOD 0.0.26 build 2be6ca2d, LLVM 22.1.8, Windows x64, 1920 by 1080 at 96 DPI. All 489 BLOOD tests passed and all 14 examples built. Desktop checks ran serially. Earlier builds below have different pins.

The study uses three separately frozen sources with the newer package. Luma passed 12 native app tests, Bloom Studio eight and Harbor 15. Bloom Studio's suite also passed ten starter recipes. The 45 passes therefore include 35 app-specific checks. All 72 offscreen comparisons against their approved bb151960 builds matched the raw pixel buffers and inspection trees at 1280 by 800. Each app had 12 normal and 12 reduced-motion checkpoints. The private desktop replay matched 32, 31 and 25 actions respectively and the sampled MSAA names in order. This establishes agreement with those SaltyUI builds at the sampled states. The [Rune comparison](engineering/rune-study/iterations.md#selected-results) has separate limits.

The frozen historical interaction suite and an additional IME check passed 119 of 120. The remaining assertion requires the pre-fix behavior of transferring pending composition to a different editor. Both the old assertion and the new test remain in the evidence. See [keyboard contract](engineering/rune-study/authoring-trials.md#a-changed-keyboard-contract).

The first run used starter 6c49e482. After revising the guide, the new starter ZIP with SHA-256 `f397e9e1acda9be4bb3a24af4fd3bb91604ea43abeaab1942317f45637ba7626` passed the 17 focused checks in 198.4 seconds and all 25 integration checks in 251.3 seconds. Both runs printed the same runtime digest and passed the 489 BLOOD tests. Treat elapsed times as observations on this machine with different cache states.

The study-evidence folder under the local sibling SaltyUI-references contains latest-focused.log, latest-full.log, final-command.log, latest-verify.log and ship-current.log. `SaltyUI current/evidence` contains the executable, pixel, tree and accessibility evidence. The first packaging wrapper held the queue while its replay tried to acquire it again and timed out before launching. The standalone replay acquired the queue once and passed. The new Windows results leave physical devices, screen readers, macOS and Linux host behavior unverified.

The delivered ZIP and each of the three project folders also restored offline in separate temporary directories on a physical Windows path with spaces. The extracted starter passed 12 tests, both documented recipe filters and a counter build. The projects passed their 45 combined native tests and rebuilt from source. The separate 87-test Python run passed. See clean-delivery.log and latest-full.log.

The tracked preview recorder then ran a fresh starter at 720 by 520 and 400 by 458. Both private desktop traces had six actions, one targeted close, no forced termination and an executable hash matching the instrumented client. Tab showed a complete focus ring around Count 0. Enter changed the caption to Count 1. This is a software-rendered observer check. See recorder-starter.log and the [comparison with two earlier recorder failures](engineering/rune-study/authoring-trials.md#checking-the-two-preview-exceptions).

### Rune study candidate

The [candidate regression record](engineering/rune-study/changes.md) covers 25 integration checks on Windows x64 at 96 DPI with BLOOD 0.0.25. The combined run passed 396 BLOOD and 84 Python tests. The earlier Gallery behavior described below changed. Reset now preserves the dark theme, and the native smoke check uses the appearance switch to restore light mode.

### Reading preferences and starter

On Windows 11 build 26300 x64 at 96 DPI with BLOOD 0.0.25, `python -B tools/check_changed.py --all --run` passed **24 of 24 integration checks in 151.9 seconds**. All 319 BLOOD tests, 81 Python tests and four offline starter tests passed. All 13 demos built. The starter catalog covers 31 public `View` constructors. [Starter recipes](../tests/consumer/recipes.blood.in) · [Package verifier](../tools/release/verify.py)

All 11 apps in the local Windows ZIP passed a separate [live desktop check](../tools/release/check_demos.py). In [Reading preferences](../examples/preferences.blood), keyboard input switched the theme from light to dark and back to light.

The public v0.2.0 starter upgraded to the local v0.4.0 candidate. The rollback fetched the published v0.2.0 package and restored all 39 files, including the manifest. Run the [upgrade check](../tools/release/upgrade.py) against that candidate with `python -B tools/release/upgrade.py --candidate build/rune-release --sha256 7338cf6e47651c0bc538c432e35ec1c243cc656da5a0c0008f2232c03cc6ed22`.

The 16 offscreen samples tracked the Save button from y = 411 to y = 481 DIPs. The driver reported zero motion issues and the scene was at rest at 2350 ms. Reproduce with LLVM and FFmpeg on PATH.

~~~powershell
python -B tools/premium/offscreen.py --app examples/preferences.blood --factory 'preferences()' --scene reader-motion --width 860 --height 560 --times-ms 0 300 324 352 400 500 750 766 790 827 882 1000 1150 1185 1240 2350 --click 300 320 140 --click 750 182 372 --click 1150 720 42 --watch save --max-step 44
~~~

Check Tab entry and arrow activation with the [segmented tests](../tests/segmented_tests.blood), error and help priority with the [field tests](../tests/form_field_tests.blood) and interrupted sizing with the [reflow tests](../tests/reflow_tests.blood). The app tests simulate input at 360 and 860 DIPs. [Segmented choices](segmented.md) · [Labeled controls](form-field.md) · [Reveal capture commands](reflow.md)

### Earlier 0.4.0 integration run

The unreleased checkout passed **24 of 24 integration checks in 108.4 seconds** on a warmed Windows 11 build 26300 x64 host at 96 DPI with BLOOD 0.0.25, LLVM 23.1.6 and Windows PowerShell 5.1. All 292 BLOOD tests and 73 Python tests passed. All ten demos extracted from the local ZIP passed live desktop checks, including theme switching. Repackaging after the parallel build produced a byte-identical demo ZIP.

The [quick performance run](quick-perf.md) with offscreen capture took 13.139 seconds warm. All 133 tests passed. The run covered 500 profile frames and eight timed reveal samples with zero reported issues.

The [package verifier](../tools/release/verify.py) extracted a clean starter, validated its runtime digest and regenerated `components.json` from the shipped sources and recipes. The offline starter compiled and passed three tests covering the [photo counter](../tests/consumer/starter.blood.in), [transport and control recipes](../tests/consumer/recipes.blood.in). The catalog covers 29 public `View` constructors. [Generation](../tools/release/catalog.py) · [Inventory and stale recipe checks](../tests/tools/test_catalog.py)

~~~powershell
python -B tools/check_changed.py --all --run
python -B tools/premium/quick.py --with-offscreen
python -B -m unittest discover -s tests/tools -p test_catalog.py
python -B tools/release/verify.py
~~~

### Build and focused check timings

The [build script](../build.ps1) accepts `-Jobs 1`, `-Jobs 2` or `-Jobs 3`. One worker builds sequentially. Parallel workers each use a separate compiler slot. All 12 default demo executables had matching SHA-256 hashes across serial and three-worker scratch builds. PowerShell's `Measure-Command` measured elapsed wall time for each invocation. The warm row uses the final repeat with each mode's compiler stores populated.

| Work | One worker | Three workers |
| --- | ---: | ---: |
| Twelve demos, cold compiler stores | 48.88 s | 21.08 s |
| Twelve demos, warm compiler stores | 25.14 s | 12.36 s |
| Three focused validation paths | 5.0 s | 2.6 s |

Use two fresh scratch copies of the same sources with `BLOOD_DB` unset. Run one job count per copy from its root and repeat it in place for the warm measurement. Compare the 12 executable hashes by file name. The [build script](../build.ps1) uses a separate compiler slot per parallel worker. Run the two focused commands sequentially. [Check selection](../tools/check_changed.py)

~~~powershell
Measure-Command { .\build.ps1 -Jobs 1 }
Measure-Command { .\build.ps1 -Jobs 3 }
Get-FileHash -Algorithm SHA256 -Path build\*.exe | Sort-Object Path

$inputsToCheck = @('tests/tools/test_check_changed.py', 'tests/toolchain/main.blood.in', 'tools/premium/report.py')
python -B tools/check_changed.py --paths @inputsToCheck --jobs 1 --run
python -B tools/check_changed.py --paths @inputsToCheck --jobs 3 --run
~~~

For runtime measurements, see [windowless performance checks](quick-perf.md) and [inspection cost on a ten-node panel](inspection-cost.md).

## Replay a packaged application on Windows

Use [offscreen.py](../tools/premium/offscreen.py) with BLOOD 0.0.26, LLVM and FFmpeg on PATH. The scratch workspace links this checkout's Direct2D software renderer to a 96 DPI WIC bitmap. It uses the [consumer manifest](../tests/consumer/package.blood.in) for downstream applications. Supply the entry source, its sibling BLOOD files and an expression that constructs the initial application. The [motion fixture](../tools/premium/reveal.blood.in) supplies the default `scene()` factory.

~~~powershell
python -B tools/premium/offscreen.py --app tests/consumer/main.blood.in --factory 'Counter {}' --width 220 --height 96 --scene count --times-ms 0 16 80 316 --click 16 35 32
python -B tools/premium/offscreen.py --app tools/premium/reveal.blood.in --scene reveal --width 280 --height 80 --times-ms 0 16 56 96 136 176 216 316 --click 16 35 32 --watch 42
~~~

The runner builds once and samples up to 16 poses starting at zero. Repeat `--click MS X Y` for additional clicks. Each dispatch uses the prior frame for hit testing. The resulting paint happens at the supplied time. Set the initial background in the view. The driver supplies graphics and records queued UI state without starting the desktop host or processing external service replies.

Open `build/offscreen/reveal-280x80-strip.png`. The adjacent JSON pairs each PNG with its control tree, time, bitmap digest, host, font, rendering path and scale. The synthetic clock measures sampled poses. Use separate live measurements for compositor pacing.

`--watch` requires one name or numeric key. It checks visibility, identity, sampled movement, step size, overshoot and rest. The report identifies the control and time of each failure. When a sibling moves with an expanding or collapsing panel, its bounds can match the layout target at every sample. Capture two consecutive steps in the same direction to show an intermediate pose on each leg of the motion.

Set `--max-step` in DIPs for the chosen interval. Use `--allow-overshoot` for springs or `--reduced --allow-snap` for an intentional instant change. Inspect the strip for paint-only changes such as tint.

## Published v0.3.0

[SaltyUI v0.3.0](https://github.com/KVoltNeon/SaltyUI/releases/tag/v0.3.0) points to [44a17bd](https://github.com/KVoltNeon/SaltyUI/commit/44a17bd4a5e10aa1254263fa40157a950a14751d). All four public downloads matched the staged bytes. [SHA256SUMS](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.3.0/SHA256SUMS) has SHA-256 `f828a9d25016a4669b4c6593b5fda9a4bf6f9bd3c05257e19f59f666c6c5cd5d`.

The release [Windows](https://github.com/KVoltNeon/SaltyUI/actions/runs/52370677693/job/161985782722) and [Linux](https://github.com/KVoltNeon/SaltyUI/actions/runs/52370677693/job/161985782496) jobs each passed 241 BLOOD tests and built all eight demos. Windows tested the extracted demo ZIP, system reduction, the MSAA picker, simulated target loss, resize and shutdown. The hosted Atlas executable matched the binary used for the [final paired measurements](wheel-latency.md). Hosted and local Windows demo ZIPs have different binary hashes. The published ZIP is the locally rebuilt one listed in the release record. Ubuntu passed the ATK picker probe, Wayland 2x, APK signature and WebAssembly checks.

The [macOS 15 job](https://github.com/KVoltNeon/SaltyUI/actions/runs/52370677693/job/161994884738) timed out waiting for an Apple Silicon runner. The [three-host rerun](https://github.com/KVoltNeon/SaltyUI/actions/runs/52374898952) passed at [0e72986](https://github.com/KVoltNeon/SaltyUI/commit/0e7298646deb4bd925f98954ff72adae65e7686d). Only `.github/workflows/desktop.yml` changed from the release tag. To reproduce that matrix, dispatch Desktop with `macos_image=macos-26` and `measure_input=false`. The [paired input measurements](wheel-latency.md) ran separately.

The [macOS 26.7.3 arm64 job](https://github.com/KVoltNeon/SaltyUI/actions/runs/52374898952/job/162000316256) used BLOOD 0.0.25. It passed 241 framework tests with no skips or refusals, 37 Python tests, the native and timer fairness probes, and the [AppKit picker checks](macos.md#building-on-a-mac). All eight demos built, including the final Gallery and Atlas. The iOS 26.5 simulator drew Lights, handled cancellation and activated the switch. VoiceOver and live CJK composition remain unverified.

The [archive comparison](https://github.com/KVoltNeon/SaltyUI/actions/runs/52374898952/job/162009570406) confirmed identical SHA-256 values for the library TAR and starter ZIP on Windows, Ubuntu and macOS. They match the [published files](release-candidate-0.3.0.md#artifacts). The two-file portable manifest hashed to `7c2221cff50f256fbf3d5c86bfe6b78c1eb18b2db768d01b2f3d15eaee5816d5`. The public manifest also includes the Windows demo ZIP.

On Windows 11 build 26200, the public starter installed offline, passed its test and built with BLOOD 0.0.25. The [external MSAA check](../tests/services/picker.ps1) incremented Count, selected Coastal path and confirmed the count was preserved. All eight public demo executables started and closed on a private 96 DPI desktop. Lights and Gallery also passed MSAA checks. Both commands below passed on the release checkout. The original v0.2.0 updater fetched v0.3.0 over HTTPS, tested and rebuilt the existing app, then restored the v0.2.0 lock and all 39 staged files from a cold cache.

~~~powershell
python -B tools/release/verify.py --published
python -B tools/release/upgrade.py --published
~~~

For the separate Windows starter probe, build the downloaded starter as described in [the consumer guide](updates.md). From this checkout, supply the resulting executable to `python -B tools/isolated_windows.py powershell -NoProfile -ExecutionPolicy Bypass -File tests/services/picker.ps1 -Starter -Executable PATH`. The isolated runner requires pywin32.

## 0.3.0 release validation

The [release record](release-candidate-0.3.0.md) identifies the tested source, distributions, host results, current test counts and remaining manual checks. See the [wheel investigation](wheel-latency.md) and [recording procedure](appearance-0.3.md) for raw data and reproduction. The two sections immediately below are historical.

## Refined 0.3.0 build

See [focused commands, environment, test scope and archive digests](refinement-0.3.md#validation-and-artifacts). The [wheel report](wheel-latency.md) distinguishes CPU measurements, bitmap checks and desktop observations. The original integration run below predates these changes.

## Local 0.3.0 candidate

The [candidate report](candidate-0.3.md) separates native timings, captures and the earlier paired comparisons. On Windows 11 x64 build 26200, 96 DPI and BLOOD 0.0.25, the framework suite passed 198 of 198 with zero skips or refusals. All 24 runner tests passed. Lint reported four advisory large copies and one manual loop suggestion. No lint errors blocked the build.

Run `python -B tools/check_changed.py --plan` and `python -B tools/check_changed.py --run` for focused changes. Use `--all --plan` and `--all --run` for integration. Keep the desktop unobstructed. Run the [archive and consumer checks](../tools/release/README.md) and [capture commands](candidate-0.3.md#reproduce) separately.

The Windows probes cover Lights MSAA, Gallery picker expansion, disabled rows, selected-state flags and default actions, UTF-16 input, cancellation, focus, capture, IME message routing, simulated target recovery, cache churn and hardware handoff. The IME probe explicitly skipped nonempty preedit and result strings. Synthetic composition tests include graphemes and suppress inspector shortcuts while composing. These tests do not establish live CJK input or screen-reader behavior. The Linux, macOS and device results below pertain to earlier revisions.

## Published v0.2.0

The [Desktop workflow](https://github.com/KVoltNeon/SaltyUI/actions/runs/52255677709) at [0212979](https://github.com/KVoltNeon/SaltyUI/commit/0212979927d3555d57737a0125dfdc132e838ab9) ran all 148 framework tests and built eight demos on each of Windows, Ubuntu and macOS with BLOOD 0.0.25. All three hosts produced the same [library and starter checksums](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.2.0/SHA256SUMS). The iOS 26.2 simulator reported drawing, cancellation and switch activation. Ubuntu verified the Android APK signature and ran the WebAssembly checks. These mobile and web checks cover Lights only.

On Windows 11 x64 build 26200 at 96 DPI with LLVM 23.1.6, all 21 local integration steps passed. The four [public downloads](https://github.com/KVoltNeon/SaltyUI/releases/tag/v0.2.0) matched the staged files. The starter installed offline, passed its headless test and built a Counter that responded to a click. All eight downloaded demos passed. An earlier draft check timed out waiting for an inspector in Workspace. Six isolated repeats passed, as did the full public ZIP check.

To reproduce, check out `v0.2.0` and run `python -B tools/release/verify.py --published` with the pinned compiler on PATH. Follow the [demo ZIP checks](../tools/release/README.md) using the downloaded ZIP. In a separate fresh copy of the [v0.1.0 starter](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.1.0/SaltyUI-Starter-v0.1.0.zip), run the commands below. The upgrade staged all 38 library files, and rollback restored all 34 files from v0.1.0. Both versions passed the Counter test.

~~~sh
blood run salty.blood -- offline
blood run salty.blood -- update v0.2.0
blood test
blood build desk.main --release -o counter.exe
blood run salty.blood -- update v0.1.0
blood test
~~~

## 0.2.0 reproduction

With the pinned compiler on PATH, run `python -B tools/check_changed.py --all --plan` and then `python -B tools/check_changed.py --all --run`. On Windows this includes rebuilding the WebAssembly and Windows mobile bridges, testing both release paths and exercising the interactive programs serially. Keep the desktop visible at 96 DPI. [Prism](prism.md) has a separate capture option. [Atlas measurements](atlas-0.2.md) require additional pinned executables.

The Windows 11 x64 run executed 148 BLOOD tests with no skips or refusals, plus 24 focused-check runner tests. The IME probe exercised the shaped anchor and message paths. It skipped nonempty preedit and nonempty result strings on the en-US host. The recovery test injects a lost target during a delayed hardware handoff. It does not cause physical device loss.

## Native Windows

Run from the repository root on a visible Windows desktop. The Windows implementation was tested at 96 DPI on Windows 11 x64 build 26300 with BLOOD 0.0.25, LLVM 23.1.6, Visual Studio 18 Build Tools and SDK 10.0.26100.0. [Compiler setup](toolchain.md) includes archive integrity checks. The eight interactive demo executables use the native host without a browser or Rust runtime. The frame profile and external reference builders are separate programs.

~~~powershell
.\build.ps1 -Verify -Smoke
.\tests\consumer\verify.ps1
.\tests\services\ime.ps1
.\tools\windows_gui.ps1 -Smoke
$env:SALTY_D2D = "software"
python tools/windows_smoke.py
Remove-Item Env:SALTY_D2D
~~~

| Check | Observation | Limits |
| --- | --- | --- |
| Type check, lint and default-engine tests | BLOOD check and lint passed. The default test command includes deterministic VM scheduler cases and native integration cases. | [Lint configuration](../blood-lint.json) allows unwired library exports because applications may use public APIs outside the included demos. Generic payload owners are marked affine. |
| [External consumer](../tests/consumer/README.md) | Independent package and model linked and passed a pointer, keyboard and semantic test. The API guide counter also compiled from its Markdown source. Missing FFI and missing filesystem grants were each rejected. | Temporary local workspace. Registry and remote dependency installation are untested. |
| [Fairness](../examples/fairness.blood) | A window receives Ready once, reschedules a zero-delay timer and verifies a later paint from a committed element key before closing. | Bounded regression test. No frame rate guarantee. |
| [Clipboard](../tests/clipboard_tests.blood) | Injected failed and successful cut replies, a moved selection, an empty paste, Unicode replacement and undo. | No host clipboard access. System clipboard transactions still require isolated desktop profiles. |
| [Lights](../tools/windows_smoke.py) | Pixel changes verified after real Win32 message processing, pointer activation, keyboard activation and resize. | Synthetic posted messages, one physical display scale. |
| [Accessibility](../tests/services/accessibility.ps1) | A second process read the MSAA name, role, checked state and bounds, hit-tested the checkbox and activated it. Tab and Space toggled it again. | One Windows control. Narrator, VoiceOver, Orca, TalkBack, native UIA patterns and full editable text remain open. |
| [Editor](../examples/editor.blood) | Sent CJK, a UTF-16 surrogate pair and combining text. Checked active-line movement, deletion, click placement and close warning. Model tests cover grapheme boundaries, CRLF, selection and undo. | Direct character messages do not exercise a live IME. No user clipboard or files were changed by this check. |
| [IME probe](ime.md) | Passed Win32 synthetic result input, empty preedit, cancellation, two composition and candidate form readbacks, release of capture and interrupted surrogate pairs. | Only en-US was installed. Nonempty preedit was skipped. Real CJK input, native candidate selection and TSF are unverified. |
| [Table](../examples/data.blood) | End, Home, pointer selection and wheel input changed observed pixels. The stress path repeated 250 trips in an earlier build and 100 after the precision fix. The model test checks the last visible DIP. | Generated fixed-height records. No variable-height or asynchronous loading claim. |
| [Workspace](../examples/workspace.blood) | A click in the inspector changed the other window's pixels. After four inspector open and close cycles, the fifth new inspector updated the first window and responded after both original windows closed. | Placement and display migration remain open. |
| [Gallery](../examples/gallery.blood) | Verified the spring reached its target, the appearance switch changed the background and reset restored both. | Bounds and colors in the test are specific to the example. |
| [Atlas](atlas.md) | 27 Windows interaction checks cover custom title bar hit tests, save, filtering, dark mode, sorting, the preview, key navigation, scrolling, column changes and close. [Lifetime checks](../tools/premium/lifetime.py) observed six closes with a pending upgrade and six resizes followed by a successful upgrade and close. | 96 DPI on a single Windows system. These bounded process exits do not prove that all workers finish during in-process teardown. |
| [Image and path primitives](premium-api.md) | Synthetic JPEG and PNG, crop, cache, missing source, path, shadow and gradient pixel checks on Windows in default and software modes. | Other desktop apps exercise command submission. No cross-platform screenshot equivalence. |
| [Resource trace](benchmarks.md) | 2,112 transitions and 66 resizes with exit code zero and window destruction. Five additional process handles and one USER object remained at the final pre-exit sample. | 75 seconds. Attribution of that drift, longer tests and heavily occluded rendering remain open. |

An unpaced occlusion experiment did not observe the next pixel in time. The paced run kept the tested client visible. A separate race in the workspace test was fixed by waiting for presentation before moving both windows. Pixel polling has limits on occluded and composited surfaces.

On the software target, rapid inspector creation sometimes left wallpaper pixels visible after two successful EndDraw calls. The immediate Direct2D window state was normal. A manual invalidation made the pixels appear. The software backend now requests one additional paint after 50 ms on a new surface and cancels the timer on teardown. Five consecutive workspace runs passed per mode, each with five new windows, without test-driven invalidation. The cause of the lost initial presentation is still uncertain. This mitigation changes the early software frame count and needs checking on other hardware.

## SaltyUI v0.1.0

[Desktop run 52227710080](https://github.com/KVoltNeon/SaltyUI/actions/runs/52227710080) on [d7641c2](https://github.com/KVoltNeon/SaltyUI/commit/d7641c2c8d96896be91ac786cdcc7dabc588fa65) passed 90 tests each on Windows, Ubuntu and macOS. The packaged sample on each host passed offline install, local builds, a simulated upgrade, rollback, checksum rejection and edited-file protection. Each host generated the same library SHA-256, `d4e727b84f4c85c0b2183a4b162733d895be4c8d36e61cb342934398a95d843d`. The Android, iOS and web steps exercised the existing Lights hosts. [Release verification commands](../tools/release/README.md)

On Windows, the public release assets matched the local checksums. A cold sync fetched the pinned library. The downloaded starter also installed offline, fetched v0.1.0 metadata, passed its headless event test and built a native executable. All seven downloaded demos passed their [interaction checks](../tools/release/check_demos.py). A repeated Workspace check initially sampled a covered window. Keeping the temporary test windows above unrelated ones fixed that check in six consecutive runs without changing the released applications.

## Atlas build matrix

[Run 52225021901](https://github.com/KVoltNeon/SaltyUI/actions/runs/52225021901) at `1994a4b` passed on Windows, macOS and Linux with Atlas included in the build. The native probe submits a JPEG request, two-stop gradient, path, shadow and mixed-script text. It checks command count and presentation success. Missing images silently leave their placeholder, so cross-host image pixel tests are still needed. The [Windows comparison and checks](atlas.md) use real screens. The iOS, Android and WebAssembly checks on this run cover the smaller Lights hosts. Mobile rejects the new drawing command. The browser supports gradients and vector paths, and refuses local-file images.

## Other hosts

- The [desktop matrix](https://github.com/KVoltNeon/SaltyUI/actions/runs/52220463973) built the demos, ran the timer fairness probe and passed 78 tests on each of Windows, Ubuntu and macOS at commit `78db819`. The probe creates a native window, submits a mixed-script label and checks semantic publication.
- [Ubuntu](https://github.com/KVoltNeon/SaltyUI/actions/runs/52220463973/job/161484926088) observed actual 2x paint packets via Xvfb and nested Weston. The virtual compositor warned about the missing DRI3 device and disabled explicit GPU synchronization. This does not verify fractional scale or mixed-monitor placement. The job also built an arm64 debug APK, checked exported symbols, verified its signature and ran a WebAssembly trace.
- The [web test](../web/README.md) exercised 10,000 activations and checked WebAssembly memory size. Headless Edge verified Canvas pixels, Space and DOM accessibility state. The wasm host has a limited state and key format.
- [Mobile validation](../mobile/README.md) distinguishes library compilation, app packaging, simulator checks and physical device coverage. The iOS 26.2 simulator completed the in-app drawing, cancellation and activation checks. The ports support one shared switch example.

[Native client captures](screens/README.md) show the example state in the Windows build. Regenerate them with `python tools/capture.py`.

## Source comparisons

Refer to the [coverage index](../inventory/README.md). Parser recovery and expansion gaps prevent a declaration scan from proving semantic completeness. Use clean external checkouts at the exact pins. With the optional reference dependencies installed, run the commands below. These scripts are outside the application build.

~~~powershell
$refs = "../SaltyUI-references"
$env:PYTHONPATH = "$refs/index-deps"
python tools/inventory/rune.py "$refs/rune" --check
python tools/inventory/gpui.py $refs --check
python tools/inventory/report.py --check
python tools/comparison/gpui/geometry.py --check
python tools/comparison/rune/compare.py --blood (Join-Path $refs 'blood-0.0.26/bin/blood.exe')
~~~

The [GPUI fixture](../tools/comparison/gpui/README.md) measures eight operations on 100 ordered pairs of Bounds in Pixels. [The BLOOD test](../tests/gpui_geometry_tests.blood) checks all 800 observations from [the pinned release build](../benchmarks/gpui-geometry.json). This covers negative positions, touching edges, empty rectangles, negative extents and half-pixel centers. Generic arithmetic types, NaNs and infinities are outside this corpus. We also ran all three GPUI geometry unit tests in the external checkout with `cargo test --locked --release -j 3 -p gpui --lib geometry::tests::` on Windows x64. All three passed. Their BLOOD counterparts exercise saturation including NaN and infinities, empty-region joins and strict intersection.

The [Rune motion comparison](../tools/comparison/rune/README.md) passed 114 of 114 samples on the same host. The [raw report](../benchmarks/rune-motion.json) distinguishes easing slope and terminal velocity. The original quadratic EaseIn returned 0.25 halfway through. The corrected cubic returned 0.315356821 against Rune's 0.315356791.

## Reproduction notes

The compiler database must live outside the checkout. A database explicitly bound to a different workspace may cause BLOOD to select that workspace. The ABI and independent consumer probes clear the inherited database during their temporary builds. The Windows script leaves the caller's PATH unchanged after completion. On this host, inspection of the final executable imports showed system libraries, Direct2D, DirectWrite and the Microsoft C runtime. A fresh Windows machine still needs the appropriate runtime.

The [GUI subsystem copies](../tools/windows_gui.ps1) use the original smoke checks for five demos and [a separate Windows interaction suite for Atlas](../tools/premium/interaction.py). They are unsigned, local build products. The [benchmark runs](benchmarks.md) used the regular BLOOD output. The [background work example](work.md) also compiled and exited successfully using Ready to schedule the first poll.

The first macOS check exposed inconsistent handling of line breaks. Single-line APIs now reject CR and LF before entering the platform. The Windows CI image paired Clang 20 with an STL expecting Clang 22. Class-local placement construction removed the STL header dependency. The Android ABI export restriction is documented in the [mobile notes](../mobile/README.md).
