# Verification record

This is an engineering preview. A successful build, an executed host test, a model assertion and an upstream comparison answer different questions. This document records each separately.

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
python tools/comparison/rune/compare.py --blood (Join-Path $refs 'blood-0.0.25/bin/blood.exe')
~~~

The [GPUI fixture](../tools/comparison/gpui/README.md) measures eight operations on 100 ordered pairs of Bounds in Pixels. [The BLOOD test](../tests/gpui_geometry_tests.blood) checks all 800 observations from [the pinned release build](../benchmarks/gpui-geometry.json). This covers negative positions, touching edges, empty rectangles, negative extents and half-pixel centers. Generic arithmetic types, NaNs and infinities are outside this corpus. We also ran all three GPUI geometry unit tests in the external checkout with `cargo test --locked --release -j 3 -p gpui --lib geometry::tests::` on Windows x64. All three passed. Their BLOOD counterparts exercise saturation including NaN and infinities, empty-region joins and strict intersection.

The [Rune motion comparison](../tools/comparison/rune/README.md) passed 114 of 114 samples on the same host. The [raw report](../benchmarks/rune-motion.json) distinguishes easing slope and terminal velocity. The original quadratic EaseIn returned 0.25 halfway through. The corrected cubic returned 0.315356821 against Rune's 0.315356791.

## Reproduction notes

The compiler database must live outside the checkout. A database explicitly bound to a different workspace may cause BLOOD to select that workspace. The ABI and independent consumer probes clear the inherited database during their temporary builds. The Windows script leaves the caller's PATH unchanged after completion. On this host, inspection of the final executable imports showed system libraries, Direct2D, DirectWrite and the Microsoft C runtime. A fresh Windows machine still needs the appropriate runtime.

The [GUI subsystem copies](../tools/windows_gui.ps1) use the original smoke checks for five demos and [a separate Windows interaction suite for Atlas](../tools/premium/interaction.py). They are unsigned, local build products. The [benchmark runs](benchmarks.md) used the regular BLOOD output. The [background work example](work.md) also compiled and exited successfully using Ready to schedule the first poll.

The first macOS check exposed inconsistent handling of line breaks. Single-line APIs now reject CR and LF before entering the platform. The Windows CI image paired Clang 20 with an STL expecting Clang 22. Class-local placement construction removed the STL header dependency. The Android ABI export restriction is documented in the [mobile notes](../mobile/README.md).
