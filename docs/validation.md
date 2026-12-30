# Verification record

This is an engineering preview. A successful build, an executed host test, a model assertion and an upstream comparison answer different questions. This document records each separately.

## Running checks after an edit

Use `python -B tools/check_changed.py --plan` and `python -B tools/check_changed.py --run` while editing. Use `--base REF` to include committed changes since a revision or `--paths FILE ...` to select specific inputs. Add `--gui` for matched desktop interactions.

The optional source inventory and timing reports read their original inputs from Git history. In a shallow clone, run `git fetch origin tag v0.3.0 tag v0.4.0` before running these reports or the integration suite. Building the framework and running `blood test` need neither tag.

Run integration once on the release sources with BLOOD 0.0.27. On Windows use an unobstructed 96 DPI desktop.

~~~powershell
python -B tools/check_changed.py --all --plan
python -B tools/check_changed.py --all --run
~~~

The runner prints elapsed time per check and the three slowest commands. Up to three headless processes can run together. The repository's compiler commands share a single queue. ABI, consumer, release and bridge builds use independent workspaces. Use `--jobs 1` for serial execution and streaming logs. Each bridge test waits for its own build. After a failure the runner drains active commands and returns a nonzero status. `--keep-going` runs the remaining independent checks.

Windows runs each desktop command alone after headless work finishes. To split the run across desktop sessions, use `--all --no-gui --run` followed by `--all --gui-only --run` on the same sources. The desktop pass rebuilds its demos to avoid testing stale binaries. After a successful headless run you can repeat the desktop pass independently. Keep timing measurements separate from compilation and other validation work.

## Local 0.5.0 checks

### Linux after the Windows sync

2026-12-30, Arch Linux x86-64, BLOOD 0.0.27, Clang and GTK 3. From `933bc0f` through `b2ea9f5`, four commits changed 103 files. The baseline retained only the root workspace migration over the synced tree. Its source manifest in `../SaltyUI-references/parity-050/series/linux027-base/` starts with SHA-256 `36798945`. Logs are in the sibling `parity-050/linux027/` directory. Use the [Linux dependencies](linux.md) and an isolated Xvfb display at 96 DPI.

- `xvfb-run -a ./blood.sh test` passed all 1,122 tests. Forcing `--engine native` passed 1,120 and refused two deterministic task cases. Forcing `--engine vm` on `tests/work_tests.blood` passed those two and refused two host cases. Both forced runs returned nonzero. Use automatic engine selection for the whole workspace.
- `xvfb-run -a -s "-screen 0 1024x768x24 -dpi 96" dbus-run-session -- bash tests/services/picker.sh` passed the private font, image cache, GTK input and direct ATK checks. The input test injects GTK callbacks. Neither a live input method nor a screen reader was driven.
- Snapshot `linux027-b`, source manifest prefix `5d98fe2d`, passed the 27 focused checks with `python -B tools/check_changed.py --run --jobs 1 --keep-going`. This included 1,135 BLOOD tests, 122 Python cases with three skips, 14 builds, Studio review, 34 offline client tests against each of the archive and checkout, the pinned 0.1.0 client and 10,000 web activations. The local candidate TAR SHA-256 was `b43b5e553bb4cc5d88fe6cfd600bfbc26a97cf29aef1a9098710ae2347527a4c`. Later controls need separate validation.

The same snapshot passed all 12 Linux checks with `python -B tools/check_changed.py --all --run --jobs 1 --keep-going`, the four GTK probes above and Android ARM64 IR generation. The latter checks compiler output only. The Linux runner skips Windows GUI and Atlas desktop suites.

Snapshot `linux027-c1` passed the probe, 2× and fairness programs on isolated X11 and Wayland displays. The GTK host logged icon theme warnings on Wayland. The local mirror upgrade test restored the manifest and complete original tree for v0.4.0, v0.3.0 and v0.2.0. Run `python -B tools/release/upgrade.py --from-version v0.4.0` and repeat with the two earlier versions. The cross build checked Win32 translation units with Clang and MinGW headers. It cannot establish Windows runtime behavior.

Snapshot `linux027-k` (manifest prefix `c52d8542`) passed 534 targeted native tests and 37 installed client cases against each of the archive and checkout. Its local TAR SHA-256 was `0267a23ae356ad277087d8a007807589e5d55debbaad8c63bb4eba4c4b2b595c`. See the separate [paired control replays](engineering/authoring-0.5.0.md#linux-control-replay). These later partial checks do not cover every change.

### Windows follow-up and Linux handoff

The follow-up to `933bc0f` used Windows 11 x64, a 2560 × 1440 desktop at 96 DPI, BLOOD 0.0.26 and Clang 22.1.8. See the [regression index](engineering/gemini-0.5.0/README.md#windows-follow-up-on-933bc0f) and [control comparisons](engineering/authoring-0.5.0.md#windows-comparison-of-existing-controls). The Windows evidence directory is local to that machine. The regression tests run from this checkout.

- The [wheel follow-up](engineering/authoring-0.5.0.md#table-and-tree-wheel-replay) to `a0b2a5c` passed all 16 headless checks with `python -B tools/check_changed.py --all --no-gui --run --jobs 3 --keep-going`. This included 1,122 native tests, 115 Python tests, 34 packaged tests, both bridges, Studio review, demo builds and the inventory check. The full Windows GUI suite remains open.
- The same sources passed all three focused checks, including 227 native tests. A separate run of the table, tree, scroll and split pane files passed 107 tests. These counts overlap. The six new tests cover interrupted motion, device scale, resize, hit testing and the virtual row budget. The 0.75 scale case uses a simulated frame scale on the same 96 DPI desktop.
- Candidate 7 passed all 11 focused checks with `python -B tools/check_changed.py --run --jobs 2 --keep-going`. The run included 1,116 native tests, 115 Python tests, 34 packaged tests, all 14 affected demo and probe builds, and the web and Windows x64 mobile bridge checks. Each bridge ran 10,000 activations. Web and mobile report unavailable native caret geometry and retain the existing fallback. Physical mobile devices were outside this run.
- The previous candidate passed 15 of 16 headless integration checks, including Studio review, the offscreen scene, the inventory check and the v0.1.0 client. Its failed package check led to the two focus cases below. The corrected package passed pinned and local builds, bad archive and edited-file checks, upgrade and rollback. Keep the snapshot results separate.
- [Windows IME and accessibility](../tests/services/ime.ps1) checked candidate position, character handling, cancellation, capture, focus and MSAA progress objects, including location, hit testing and removal. The en-US input context supplied neither a nonempty live preedit nor a nonempty `GCS_RESULTSTR`. Both paths were skipped. No screen reader was driven.
- [GTK input](../tests/services/ime_linux.c) and [ATK](../tests/services/picker_atk.c) ran in an isolated Alpine 3.23.8 x86-64 guest on Xvfb at 96 DPI with GCC 15.2, GTK 3.24.51 and ATK 2.58.3. The probes failed on repeated-key transport and initial state notifications with the old Linux implementation. Both passed after the changes. GTK checked preedit, commit, candidate position and repeat at scales 1 and 2. The ATK probe called the object interface directly. This guest run covered the two native probes only.
- The packaged navigation recipe initially kept focus on the resize grip while opening a row. It now explicitly focuses the invoking row. A second case keeps focus on the grip and checks continued keyboard resizing through navigation and Back. Both paths are in the [packaged tests](../tests/consumer/recipes.blood.in).

On Linux, use the repository toolchain and run the checks below. The service script includes font and image checks. Its headless option skips ATK, so use a display for the full set. Keep live input-method and assistive technology checks separate.

~~~sh
python -B tools/check_changed.py --all --plan
python -B tools/check_changed.py --all --run
xvfb-run -a -s "-screen 0 1024x768x24 -dpi 96" dbus-run-session -- bash tests/services/picker.sh
~~~

### Earlier Linux integration

The 2026-12-29 integration run used Arch Linux x86-64, Clang, GTK 3, the LLVM WebAssembly linker and BLOOD 0.0.26. The source manifest in `../SaltyUI-references/parity-050/series/v02/` starts with SHA-256 `9140c987`. It includes the first menu bar, composite roles and civil values. Later [interaction measurements](engineering/authoring-0.5.0.md#measured-control-follow-up) use separate source snapshots.

- The focused plan passed 24 checks, including the 12 regular demos and two probes. All 11 Linux integration checks passed. BLOOD ran 622 tests. Python ran 106 with two Windows-only skips. The offline starter passed 15 tests and the pinned 0.1.0 application passed one.
- `python -B tools/showcase/studio.py --review` now runs in both Linux plans. It builds the twelve Studio applications and replays 96 samples through the local renderer. Use `--review --out build/studio` to generate the local review. Independent X11 and Wayland probes passed on private displays, including scale 2 and fairness. The ATK, image cache and private font checks in `tests/services/picker.sh` passed on X11. C++ cross-compilation of the three Windows translation units with MinGW headers passed. Live Windows and AppKit behavior remains unverified.
- The candidate library TAR had SHA-256 `a58cbe0d09e159c7dc5887579b810fc4c0faf6a14a456443570ed5c6fb6a1b20`. Upgrades from 0.4.0, 0.3.0 and 0.2.0 followed by rollback restored 65, 47 and 39 managed files, respectively. No release was published.

### Starting checkout

Arch Linux x86-64, BLOOD 0.0.26, 2026-12-29. The focused plan passed 23 checks in 18.5 seconds. The full Linux plan passed ten checks in 10.3 seconds with a warm cache. These times cover different selections. The full plan includes the web bridge. The focused run also built all 12 regular desktop demos. Lint completed with advisory findings.

- All 544 BLOOD tests passed, including 13 Studio tests. Python ran 97 tests with 95 passing and two Windows-only skips. All 14 offline starter tests passed. The pinned 0.1.0 consumer also built and passed.
- All 12 Studio examples built on Linux. The X11 and Wayland probes, X11 scale 2, fairness, GTK accessibility picker and private font probes passed. Linux Cairo previews covered the restored starter and Vesper at three sizes. Windows GUI, Windows package checks, macOS and cross-platform pixel comparisons remain unverified.
- The restored starter used Inter at 300 × 440, 480 × 458 and 960 × 640. Seven samples per size covered a theme toggle and opening the photo picker. None reported shortened labels. The private GTK Broadway run covered font metrics, mixed-state notifications and cache eviction. The Linux image probe also passed address, undefined behavior and leak checks. See [control comparisons](engineering/authoring-0.5.0.md#rerun-after-the-control-changes) for scope and remaining differences.
- The local library TAR had SHA-256 `c3ed42b02caac6465e28c2c8236c153bcaa696748a4d10dccdd27e085f941af7`. The 0.4.0 starter passed its 12 tests before upgrade, after upgrade and after rollback. All 65 managed files including its manifest were restored. The same local mirror process restored 47 files for 0.3.0 and 39 for 0.2.0. The two older clients used a temporary compiler pin update.

The next complete Arch Linux run used `series/v04/source.sha256` with SHA-256 `48a1ea79761ca07a796a6bd5b69e33f7d5e25a3cbbf3ec9d8033533425092ed6`. BLOOD passed 750 tests. The focused plan passed 24 checks and the full Linux plan passed 11. Python ran 108 tests with two Windows skips. Both packaged runs passed 21 client tests. The independent pinned 0.1.0 client built. The SDK TAR digest was `8364c7296b35949453e91a19f5f08493009a41257a2a2c475db8ec2a19cebac7`. The three upgrade and rollback runs restored 65, 47 and 39 managed files.

The `v05` check stopped during local resource recovery. Its results do not certify the later changes. The separate `series/sdk7` package check passed 27 consumer tests with both the archive and checkout. This includes a real cross-package style literal, a context menu, a window toolbar, toasts and an interactive hover card. The preceding package failed because private fields prevented clients from constructing the public popover style. The card now keeps its own timing state and shares the popover rendering path.

The Linux plan includes `bash tests/services/picker.sh --headless` for font shaping, image caching and injected GTK preedit callbacks. The display-dependent ATK checks require the full script without `--headless`. See [Linux](linux.md).

The [follow-up control study](engineering/authoring-0.5.0.md#measured-control-follow-up) retains the original 544-test checkout in `../SaltyUI-references/parity-050/baseline/`. In a private Xvfb display, `probe`, `scale2` with `GDK_SCALE=2`, and `fairness` passed. They also passed under a Weston 15 X11 backend with a scale-2 Wayland output, kiosk shell and Pixman renderer. The service probes in `tests/services/picker.sh` passed on X11 and GTK Broadway. They exercise the ATK object interface directly, including roles, mixed states and stale activation. Some runs emitted Breeze theme directory warnings. These checks do not measure live compositor smoothness, physical DPI, a screen reader or a hardware GPU path. Cross-compiling the three Windows C++ units with Clang and MinGW headers checks compilation only.

Run the checks above with BLOOD on PATH. For the local rollback probes fetch the corresponding tags and run the following commands.

~~~sh
python -B tools/release/upgrade.py
python -B tools/release/upgrade.py --from-version v0.3.0
python -B tools/release/upgrade.py --from-version v0.2.0
~~~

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

## Replay a packaged application on Windows or Linux

Use [offscreen.py](../tools/premium/offscreen.py) with BLOOD 0.0.27, LLVM and FFmpeg on PATH. A scratch build uses the checkout's Direct2D software renderer on Windows or a Cairo backing surface on little-endian Linux at scale one. It uses the [consumer manifest](../tests/consumer/package.blood.in) for downstream applications. Supply the entry source, its sibling BLOOD files and an expression that constructs the initial application. The [motion fixture](../tools/premium/reveal.blood.in) supplies the default `scene()` factory.

~~~powershell
python -B tools/premium/offscreen.py --app tests/consumer/main.blood.in --factory 'Counter {}' --width 220 --height 96 --scene count --times-ms 0 16 80 316 --click 16 35 32
python -B tools/premium/offscreen.py --app tools/premium/reveal.blood.in --scene reveal --width 280 --height 80 --times-ms 0 16 56 96 136 176 216 316 --click 16 35 32 --watch 42
~~~

For a multi-package client pass `--workspace PATH` pointing to a prepared flat workspace and `--app PATH/member/main.blood`. Use `--assets DIR` to supply local assets. Supply a pure fixture constructor and synthetic data. The preview uses this checkout's SaltyUI, replacing the client copy only in scratch. It does not run the regular desktop entry point. If the app processes pending actions in a host loop, supply a fixture that applies the model updates.

The runner builds once per size and samples up to 64 poses starting at zero. Use `--sizes 360x800 768x585 1120x800` instead of a single width and height. A named tap such as `--tap 16 Next` clicks one enabled, unobscured target by name. Ambiguous or missing targets fail that size. Repeat `--click MS X Y` for additional clicks. Each dispatch uses the prior frame for hit testing. The resulting paint happens at the supplied time. Set the initial background in the view. The driver supplies graphics, resolves shaped text hits and fires due timers before sampling. Use `--down`, `--move`, `--up`, `--secondary-down` and `--secondary-up` for pointer gestures. Compare `--wheel 50 24 40 -1` with `--precise-wheel 50 24 40 -1` to exercise a notch and a smooth device at the same normalized distance. Both accept fractional steps. Use `--key`, `--text`, `--composition` and `--composition-at MS BYTE VALUE` for editing. BYTE selects a zero-based UTF-8 boundary in the preedit. Inspect the separate `semantics` array as well as the layout tree when a popup shares a key with a trigger. Editor contents are excluded. This driver does not start the desktop host, use the clipboard or exercise native IME services.

Open `build/offscreen/reveal-280x80-strip.png`. The adjacent JSON pairs each PNG with its control tree, time, bitmap digest, host, font, rendering path and scale. The synthetic clock measures sampled poses. Use separate live measurements for compositor pacing.

`--watch` requires one name or numeric key. It checks visibility, identity, sampled movement, step size, overshoot and rest. The report identifies the control and time of each failure. When a sibling moves with an expanding or collapsing panel, its bounds can match the layout target at every sample. Capture two consecutive steps in the same direction to show an intermediate pose on each leg of the motion.

Set `--max-step` in DIPs for the chosen interval. Use `--allow-overshoot` for springs or `--reduced --allow-snap` for an intentional instant change. Inspect the strip for paint-only changes such as tint.

## Earlier releases

[Published 0.3.0 and 0.2.0 results and reproduction steps](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/validation.md#published-v030)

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
python tools/comparison/rune/compare.py --blood (Join-Path $refs 'blood-0.0.27/bin/blood.exe')
~~~

The [GPUI fixture](../tools/comparison/gpui/README.md) measures eight operations on 100 ordered pairs of Bounds in Pixels. [The BLOOD test](../tests/gpui_geometry_tests.blood) checks all 800 observations from [the pinned release build](../benchmarks/gpui-geometry.json). This covers negative positions, touching edges, empty rectangles, negative extents and half-pixel centers. Generic arithmetic types, NaNs and infinities are outside this corpus. We also ran all three GPUI geometry unit tests in the external checkout with `cargo test --locked --release -j 3 -p gpui --lib geometry::tests::` on Windows x64. All three passed. Their BLOOD counterparts exercise saturation including NaN and infinities, empty-region joins and strict intersection.

The [Rune motion comparison](../tools/comparison/rune/README.md) passed 114 of 114 samples on the same host. The [raw report](../benchmarks/rune-motion.json) distinguishes easing slope and terminal velocity. The original quadratic EaseIn returned 0.25 halfway through. The corrected cubic returned 0.315356821 against Rune's 0.315356791.

## Reproduction notes

The compiler database must live outside the checkout. A database explicitly bound to a different workspace may cause BLOOD to select that workspace. The ABI and independent consumer probes clear the inherited database during their temporary builds. The Windows script leaves the caller's PATH unchanged after completion. On this host, inspection of the final executable imports showed system libraries, Direct2D, DirectWrite and the Microsoft C runtime. A fresh Windows machine still needs the appropriate runtime.

The [GUI subsystem copies](../tools/windows_gui.ps1) use the original smoke checks for five demos and [a separate Windows interaction suite for Atlas](../tools/premium/interaction.py). They are unsigned, local build products. The [benchmark runs](benchmarks.md) used the regular BLOOD output. The [background work example](work.md) also compiled and exited successfully using Ready to schedule the first poll.

The first macOS check exposed inconsistent handling of line breaks. Single-line APIs now reject CR and LF before entering the platform. The Windows CI image paired Clang 20 with an STL expecting Clang 22. Class-local placement construction removed the STL header dependency. The Android ABI export restriction is documented in the [mobile notes](../mobile/README.md).
