# SaltyUI 0.3.0 release candidate

**Historical build record.** The [refined build](refinement-0.3.md) has newer controls, source hashes, offscreen renders and [wheel measurements](wheel-latency.md). The desktop results and download digests below apply to the first candidate only.

**Local, unsigned and unpublished.** The candidate is on `plan/0.3.0` over `81c3e93`. BLOOD 0.0.25 is unchanged. [Acceptance plan](release-0.3.0.md) · [Windows captures](screens/README.md) · [Validation record](validation.md#local-030-candidate) · [Release procedure](../tools/release/README.md)

## Try the release test

Extract the starter ZIP to a new directory. With BLOOD and the [native tools](toolchain.md) installed, run these commands there.

~~~powershell
blood run salty.blood -- offline
blood test
blood build desk.main --release -o counter.exe
./counter.exe
~~~

Narrow the window until the toolbar wraps. Reverse **Dark appearance** twice. Open the picker, cancel immediately with Escape, reopen, type `coast` and press Enter. The result should read **Photo: Coastal path**. The [entire application](../tests/consumer/starter.blood.in) stores the data, selected photo and appearance. It never sets a timer. The starter contains its own library cache. Keep that cache until publication.

## What changed

| Area | Public behavior | Evidence |
| --- | --- | --- |
| [Motion](motion.md) | Declare keyed scalar, premultiplied linear-light color, rectangle, presence and timeline targets during view construction. Carry spring velocity through reversals. Keyframes, easing, stagger and independent playback still work. | [Clock and replay tests](../tests/render/animation_tests.blood) sample 60 and 120 Hz, skip 100 ms, compare poses at identical timestamps exactly, change targets, reduce, remove and close. |
| [Controls](view.md) | Light and dark semantic palettes, 30 and 36 DIP densities, text scale, spacing, corners, shadows, named timings and a separate focus ring. Primary, secondary, quiet, destructive and icon actions, checks, switches, sliders and tabs share feedback. | [Design tests](../tests/design_tests.blood) check disabled actions, hit geometry, label measurement and tab navigation. [Editor](../tests/editor_caret_tests.blood) checks original and doubled label widths at 360, 768 and 1280 DIPs. |
| [Input](pickers.md) | Application-owned single-line editors, search, dropdowns, anchored panels, modal scopes and fixed-row single selection. The top popup gets first use of input. A closing picker paints without owning input. | [Model and replay](../tests/picker_tests.blood) cover nested dismissal, removed triggers, stable IDs, clipping, composition, invisible rows, empty lists and 100 open/filter/commit-or-cancel cycles per motion setting. Fifty commits each, no commits on cancel. |
| [Atlas](atlas.md) | Down stays inside sort. An outside press and release dismiss without saving. Search by title or place, animate favorites, reorder by photo ID and reverse a thumbnail expansion. | [40 Windows checks](../tools/premium/interaction.py) include the original cases and both reported failures. [Eight model tests](../examples/atlas.blood) include hit testing during travel, narrow departures and offscreen preview fallback. |
| [Gallery](../examples/gallery.blood) | Appearance and density, editable preset, confirmation dialog, control search, an interruptible spring, three motion curves and 10,000 filterable samples. Preset changes live only in the demo. | [Controls](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/gallery.png) · [Dark](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/gallery-dark.png) · [Motion](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/gallery-motion.png) · [List](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/gallery-list.png) |
| Other examples | Workspace shares selected tabs with independent inspectors. Editor wraps measured actions above the document. Data adjusts column visibility and shows status badges. Lights animates on desktop. Prism and Motion retain their explicit playback controls, honor reduction and use shared feedback. | [Workspace](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/workspace.png) · [Editor at 360](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/editor-360.png) · [Data](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/data.png) · [Lights](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/hello.png) · [Prism](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/prism.png) · [Motion](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/motion.png) |

The [frame](../src/app.blood) owns each window's transient state. A paint reads one timestamp, builds the display list and publishes matching targets and semantics. Label requests are resolved by the host outside the pure view. The first pass can be rebuilt at the same timestamp with measured widths. Only the committed declarations survive. The [pump](../src/effects.blood) preserves an earlier deadline across intervening input and coalesces motion into at most one wake per window. At rest, a mounted value can retain its last pose without a wake. Omitted declarations and closed windows release their tracks. [Native calls](api.md) read OS preferences, refresh rates and accessibility state. Framework behavior stays in BLOOD.

Use the new card, badge and progress [helpers](../src/surfaces.blood) with any theme. The Data demo combines grid tracks and virtual rows. A general resizable table, delayed tooltips and a notification queue remain future work. Tooltips need hover and keyboard dismissal rules. Notifications need announcement, expiry and pause policies. A table needs column resize, sorting and keyboard semantics beyond a row list.

## What the reference implementations showed

The [source pins](../upstream.lock.json) and [BloodUI pin](../tools/comparison/animation/bloodui.py) identify separate external checkouts. Only the optional Rune and GPUI experiments need Rust. Original licenses and [notices](../NOTICE.md) remain in the distribution.

| Source reviewed | Design consequence and measured scope |
| --- | --- |
| Rune [motion store](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-motion/src/store.rs), [presence](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-motion/src/scene/presence.rs), switch, select and modal focus tests | Decouple the displayed pose and exit lifetime from logical focus, activation and the set of tracks still requiring frames. Ten paired samples agreed, including velocity at reversal and terminal removal at 110 ms. Nested scene effects were outside the fixture. |
| GPUI [animation element](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/animation.rs), [window hit testing](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/window.rs#L996), [virtual rows](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/uniform_list.rs#L423) and text layout | Keep keys across movement and rebuild visible choices with their current hit rectangles. All ten poses agreed. Eight combined pose and scheduler observations agreed. Queued GPUI callbacks and due SaltyUI deadlines differed twice. |
| BloodUI [layout reuse](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/layout.blood#L623), [window](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/window.blood#L110), [popover](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/showcase.blood#L241) and press identity tests | Reuse label measurements while preserving direct drawing, reject stale actions, retain paint through exit and sample clocks independently. Progress and completion matched on 46 of 48 samples. SaltyUI settles a zero-duration track even before its scheduled start. BloodUI waits. |

The [paired fixtures](../tools/comparison/animation/README.md) report tolerances, the clock microbenchmark and full method. The [select, dialog, anchored placement and scrolling cases](pickers.md#reference-cases) use expectations from source and locally executed fixtures. Full matching upstream UI runs for those four cases remain open. Search is single-select with ASCII case folding. Fuzzy ranking, modifier selection and automatic pending-key replay are outside this subset. The [inventory](../inventory/README.md) still counts 13 verified entries among 496,278 overlapping rows. Five stale GPUI evidence descriptions were reconciled. No coverage percentage follows from these comparisons.

## Performance

Windows 11 x64 build 26200, i5-1335U, Intel Iris Xe 32.0.101.6733, 1920 × 1080 at 60 Hz, 96 DPI, Direct2D and DirectWrite. BLOOD 0.0.25 with LLVM 23.1.6 and x86-64 code generation. GUI jobs ran serially. Other machine activity was uncontrolled. The older [144 Hz report](atlas-0.2.md) uses another machine and cannot serve as this baseline.

### Native paint timing

The [final trace](../benchmarks/030/animation-package.json) samples the same scripted inputs as the recordings in separate instrumented builds. Gallery uses the default renderer at 940 × 700. Atlas uses adaptive hardware at 1200 × 800, six photos and the same controls in both modes. Each interval starts at a paint that requested more motion. CPU assembly and the native present call are measured separately after two startup frames. All four traces ended settled.

| Client | Active intervals | p50 / p95 / p99 / max ms | Over 16.667 ms | Estimated missed refreshes | ≥50 ms | Assembly / present p95 ms |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| Gallery | 237 | 16.710 / 18.864 / 21.660 / 23.831 | 123 | 0 | 0 | 0.140 / 17.509 |
| Atlas | 153 | 16.721 / 18.307 / 20.070 / 20.271 | 80 | 0 | 0 | 0.196 / 15.931 |
| Gallery reduced | 0 | No animation intervals | 0 | 0 | 0 | 0.890 / 21.160 |
| Atlas reduced | 0 | No animation intervals | 0 | 0 | 0 | 0.426 / 12.333 |

An [earlier run](../benchmarks/030/animation-rc.json) estimated one missed Gallery refresh and zero in Atlas. A small positive scheduling error exceeds a strict refresh budget. Misses are estimated by rounding each interval to refresh periods and counting extra periods. These numbers measure paint starts. Neither a returned present call nor a 30 fps capture establishes physical scanout. The 120 Hz and stall checks use injected clocks.

### Matched photo browser

The [first paired run](../benchmarks/030/paired.json) used five fresh starts and 60 clicks and wheels per client, followed by [240 continuous changes each](../benchmarks/030/continuous.json). The 60-card workload disables motion and uses seven shared assets. This candidate build precedes the final invisible-row, IME and narrow-grid fixes. The final binary is measured separately below. JSON source revision fields identify the parent HEAD of the working tree. Binary and asset hashes distinguish the builds.

| App | Launch median / worst ms | Click p50 / p95 ms | Wheel p50 / p95 ms | Private / working MiB | Visible changes/s | Continuous p95 / p99 / max ms | ≥50 ms |
| --- | --- | --- | --- | --- | ---: | --- | ---: |
| 0.2.0 | 228.439 / 286.809 | 19.451 / 27.086 | 18.674 / 31.672 | 65.938 / 75.914 | 52.019 | 33.791 / 40.715 / 49.093 | 0 |
| 0.3 development | 200.080 / 274.081 | 21.372 / 29.672 | 18.950 / 25.734 | 66.281 / 76.012 | 52.712 | 33.056 / 36.279 / 51.145 | 1 |
| Rune | 231.219 / 501.976 | 22.652 / 36.201 | 21.414 / 32.894 | 92.031 / 111.992 | 40.988 | 34.634 / 46.653 / 55.573 | 2 |
| GPUI | 431.821 / 1191.263 | 37.964 / 52.728 | 19.405 / 31.598 | 87.328 / 90.668 | 29.948 | 39.275 / 50.516 / 56.812 | 4 |

Both SaltyUI builds recorded median idle CPU of 0% of one logical core in the two-second samples. Before and after handle, GDI and USER counts were stable in those five runs. Rune's 0.781% median includes a 171.824% maximum. GPUI's median was 1.562%. These are short samples and do not rule out long-session leaks.

**Wheel latency remains a release risk.** The first run favored the candidate. [Run two](../benchmarks/030/paired2.json) and [run three](../benchmarks/030/paired3.json) exceeded the investigation threshold with wheel p95 of 29.205 vs 23.511 ms and 33.072 vs 24.159 ms. Click p95 was 27.934 vs 26.936 ms and 27.273 vs 29.596 ms. [Another continuous run](../benchmarks/030/continuous2.json) produced two candidate intervals over 50 ms, up to 63.698 ms, and one baseline interval of 51.083 ms.

To locate the delay, [wheel.py](../tools/premium/wheel.py) instrumented both source trees in temporary copies. Each of [60 inputs per build](../benchmarks/030/wheel.json) produced one measured wheel paint. Candidate and baseline p95 from BLOOD dispatch to paint were 0.347 and 0.498 ms, assembly 0.153 and 0.035 ms, and presentation 14.954 and 14.684 ms. The total through present was 15.088 vs 14.763 ms while desktop observation took 34.583 vs 26.325 ms. Two candidate inputs with internal times of 2.299 and 4.104 ms took 32.679 and 36.021 ms to observe. Much of that delay lies outside the measured section. Message delivery, composition and polling remain confounded. Stationary desktop pixel reads often took a refresh. A compositor trace and repeat on other hardware are needed before declaring this resolved.

The [cache experiment](../benchmarks/030/profile-final.json) reversed order across two pairs of 180 measured frames after 20 warmups. Median caller-thread submission before EndDraw fell from 3.537 to 2.257 ms with the existing DirectWrite label cache. The warmed BLOOD draw/present loop registered zero heap allocations in all four trials. This excludes native allocations and setup. [Large-list measurements](pickers.md#large-list-measurements) count filtering and visible-row drawing separately.


The [fourth pair](../benchmarks/030/paired-rc.json) ran after the clipping, hidden-row and composition changes. Click p95 was 27.019 vs 27.542 ms and wheel p95 was 23.642 vs 22.887 ms. One click and one wheel observation exceeded 50 ms on the candidate. An initial continuous attempt stopped during round two when the 0.2.0 header failed calibration. The [complete retry](../benchmarks/030/continuous-rc.json) recorded 54.405 vs 53.050 visible changes/s with no intervals of 50 ms or longer in either run. The [10,000-item profile](../benchmarks/030/picker-rc.json) took 31.6 / 43.2 µs to filter and 1.2 / 1.4 µs to assemble visible rows at p50 / p95. Filtering allocated 48,000 bytes across 500 samples. The draw section recorded zero BLOOD allocations.

### Final packaged executable

The [last discrete measurement](../benchmarks/030/paired-package.json) used the packaged Atlas executable with SHA-256 `3b6328a5cecc12a1defb301780b8d5957bae5222c557094b11820ded67846c8c`. The fifth baseline process needed one retry after a screen-state timeout. This is a separate run from the four-client comparison. The last code change handled immediate typing in a newly opened picker.

| Measured value | 0.2.0 | Packaged 0.3.0 |
| --- | ---: | ---: |
| Startup median / worst, ms | 256.335 / 301.069 | 216.137 / 324.369 |
| Click median / p95, ms | 21.756 / 28.844 | 20.874 / 27.013 |
| Wheel median / p95, ms | 20.320 / 26.823 | 20.410 / 34.130 |
| Private / working set, MiB | 66.348 / 77.633 | 66.398 / 77.727 |
| Median idle CPU, % of one core | 0 | 0 |

Wheel p95 was 27.2% higher on this run. The change in median was 0.090 ms. Handle and GDI object counts were stable. USER counts were stable or decreased. The final continuous repeat was stopped after one pair to free the desktop. No aggregate is reported for that incomplete run. The previous complete continuous measurement and its build identity remain available above. The comparison cannot establish a latency improvement or full release readiness.

## Distribution and outstanding gates

The local candidate is in `build/rc-0.3.0`. Two packaging passes on the same build produced identical SHA-256 values. The library and starter also match the separately produced portable pair.

| File | SHA-256 |
| --- | --- |
| `SaltyUI-Demos-v0.3.0-windows-x64.zip` | `862befcad45ebf96e55028761d79e6c069b4b9203702a95b832ebcf8d0c22f8f` |
| `SaltyUI-Starter-v0.3.0.zip` | `358987a062f9be91a068c58939fcfd6a1685d55117efab22ec5f0ce4ccf563a2` |
| `SaltyUI-v0.3.0.tar` | `ab2440870b9166dba24e6f410a506d10ebd430ea7ab5283d59415e2be5bb6071` |

The packaged starter exposed a burst-input bug during review. Characters posted directly after the opening click were lost before the first field paint. The fix accepts committed text while the active window still owns the enabled trigger. Clipboard replies and row actions require live targets. [Search after the click](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/starter-search.png) and [selection at 300 DIPs](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/030/starter-narrow.png) show the extracted starter. Its external BLOOD test, release build, switch reversals, mid-entry Escape, immediate typing, selection and resize passed.

- **Windows local validation** passed all 22 integration steps, 198 BLOOD tests and 24 Python tests. The tests exercise native, GUI and forced-software paths, MSAA, surrogate input, cache eviction, recovery, early close, multiple windows, demo interaction and the Lights bridges. Lint left [five advisories](validation.md#local-030-candidate). The ZIP harness exercised all eight extracted executables with only System32 on the child PATH.
- **Upgrade** used the unmodified v0.2.0 source tag and its own packager. The [temporary mirror](../tools/release/upgrade.py) checked the historical library digest, installed the new library, tested and built the old Counter, then restored the original lock and all 39 managed files. The independent v0.1.0 pinned test also passed. A real v0.3.0 network update, public verification and rollback require publication.
- **Platform gaps** include live CJK composition, screen readers, ATK, AppKit, physical high refresh, mixed-DPI monitor changes, Linux and macOS native runs, real driver loss and multi-hour leak tests. Windows skipped both nonempty IME strings on the en-US input setup. The system preference was not changed. GTK and AppKit resample on paint. The Desktop workflow now compares portable archive manifests. Its comparison logic passed local matching and mismatch fixtures. The GitHub jobs have not run on this revision.
- **Component limits** include button roles for tabs, selected flags without full MSAA selection enumeration, a flat semantic snapshot, fixed-height choice rows, limited word wrapping, no bidirectional paragraph selection and no same-scale system font replacement event for the label cache. Desktop transitions work on explicit properties and retained exit paint. There is no general subtree compositor. Mobile and web remain limited to Lights.

## Reproduce

Use the [toolchain](toolchain.md) and [external comparison setup](../tools/premium/README.md). Use an unobstructed Windows desktop at 96 DPI and run the GUI commands one at a time. FFmpeg and ffprobe are required only for the recordings. Set the BLOOD distribution path to the directory containing bin and runtime notices.

~~~powershell
$env:BLOOD_CPU = 'x86-64'
$dist = Split-Path -Parent (Split-Path -Parent (Get-Command blood.exe).Source)
python -B tools/check_changed.py --all --plan
python -B tools/check_changed.py --all --run
python -B tools/release/package.py --windows $dist --output build/rc-0.3.0
python -B tools/release/check_demos.py build/rc-0.3.0/SaltyUI-Demos-v0.3.0-windows-x64.zip
python -B tools/release/upgrade.py
python -B tools/review.py gallery atlas workspace editor data hello prism motion
python -B tools/review.py --matrix
python -B tools/review.py --record
~~~

Use a clean external 0.2.0 checkout in the sibling reference directory for before captures and matched measurements. Skip the clone if that checkout exists at the tag. Build the starter separately using the first commands in this report. Pass its executable path to `python -B tools/review.py --starter PATH`.

~~~powershell
git clone --local --no-hardlinks --branch v0.2.0 . ../SaltyUI-references/salty-020
Push-Location ../SaltyUI-references/salty-020
./build.ps1 -Demos atlas,gallery,editor,workspace
foreach ($demo in 'atlas','gallery','editor','workspace') {
    llvm-objcopy --subsystem=windows "build/$demo.exe" "build/$demo-gui.exe"
}
Pop-Location
python -B tools/review.py --before
python -B tools/premium/animation.py
python -B tools/premium/compare.py --apps baseline adaptive rune gpui --rounds 5 --pairs 6 --idle 2
python -B tools/premium/frames/scroll.py --apps baseline adaptive rune gpui --rounds 3 --pairs 40
python -B tools/premium/wheel.py
python -B tools/premium/profile.py --pairs 2
blood build salty.picker_profile.main --release -o build/picker_profile.exe
./build/picker_profile.exe
python -B tools/comparison/animation/compare.py
python -B tools/comparison/animation/bloodui.py
~~~

For repeated pairs omit Rune and GPUI, alternate the first client and use a fresh `--output` path. The [record checker](../tools/premium/candidate.py) reads the saved samples with `python -B tools/premium/candidate.py`. Add `--zip PATH` to compare a Windows archive with the measured Atlas binary. Run `python -B tools/review_bundle.py` after capturing to create the offline review page and ZIP. Open `index.html` after extracting the review ZIP. Release assets are separate.
