# Reproducing the Atlas comparison

The [0.3.0 release measurements](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/wheel-latency.md) and [review tools](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/release-candidate-0.3.0.md) are archived. The timing reports read the matching data and compiler pins from Git history. For a shallow clone, run `git fetch origin tag v0.3.0` first. Use `python -B tools/premium/report.py --directory build/measurements` to check fresh Atlas runs against the current pins.

For fresh measurements the [Desktop workflow](../../.github/workflows/desktop.yml) runs the paired pixel tests serially on a disposable Windows runner when dispatched manually. It checks the desktop size and DPI and requires both builds to have the same render target status. Keep each JSON printed after `Atlas run` in the job log. Source and executable digests belong to that run. Do not combine samples from different jobs.

For local testing on Windows with pywin32, [isolated_windows.py](../isolated_windows.py) verifies a private desktop and child inheritance without switching desktops. The following commands run independently with BLOOD 0.0.26 and LLVM on PATH and the v0.2.0 checkout in the sibling reference directory.

~~~powershell
python -B tools/isolated_windows.py --timeout 300 python -B -u tools/premium/private_suite.py
python -B tools/isolated_windows.py --timeout 165 python -B -u tools/premium/private_suite.py --reduce --parts prism motion hello workspace gallery
python -B tools/isolated_windows.py --timeout 155 python -B tools/premium/private_latency.py
python -B tools/isolated_windows.py --timeout 250 python -B tools/premium/private_latency.py --rounds 12 --output build/private-extended.json
python -B tools/isolated_windows.py --timeout 155 python -B tools/premium/animation.py --output build/animation-release.json
~~~

The suite instruments a scratch copy to read HWND pixels through Direct2D before presentation. The reduction option replaces the OS preference query in that copy. Both latency commands time posted messages without polling pixels. The last command records live paint and draw timestamps. These methods cannot measure the delay until scanout. A hidden desktop cannot supply meaningful desktop GetPixel observations.

For window-free checks use `python -B tools/premium/wheel_report.py` for saved samples and `python -B tools/premium/headless_wheel.py` for the Atlas CPU path. See the [method and results](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/wheel-latency.md). On Windows, `python -B tools/premium/offscreen.py` renders Gallery into a WIC bitmap with the Direct2D and DirectWrite operations from this checkout. Supply `--width 360`, `--width 768`, or `--width 1280`. Use `--atlas` for the fixed wheel markers, or add `--movie` to either demo for 195 synthetic frames at 60 fps. FFmpeg is required. Output goes to `build/offscreen`.

The following diagnostics **open real windows**. `python -B tools/premium/wheel_phase.py` requests a single nonactivating Atlas window, checks the foreground and alternates four blocks of posted wheels. For full fresh-process measurements, `--diagnose-wheel` on `compare.py` or `wheel.py` changes the position of the precondition pixel read relative to sleep. Diagnostic outputs use a separate name by default. The usual serial, unobstructed desktop requirements apply.

For 0.3.0 see the [paired results and commands](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/candidate-0.3.md#performance). The explicit `baseline` client requires a v0.2.0 Atlas executable in the sibling reference directory. The diagnostic [wheel trace](wheel.py) measures dispatch through presentation and records the corresponding desktop pixel time. The separate [animation trace](animation.py) keeps the normal six-photo client, exercising the same input sequence with and without reduced motion.

The three native Windows clients draw the same seven JPEGs, hero, collection, pinned navigation and save control. Each comparison view has 60 cards backed by six unique images. They paint only visible rows. The [BLOOD demo](../../examples/atlas.blood) normally shows six photographs and supports additional controls. With `ATLAS_REDUCED=1` it repeats the cards ten times, uses native title bars, removes motion and excludes the appearance switch. The other builds implement save and scroll, with the rest of the controls drawn for visual comparison.

The [Rune](rune/README.md) and [GPUI](gpui/README.md) fixtures are independent release builds in clean, pinned checkouts. Only those two comparisons require Rust. Use Python 3.11 or later, LLVM, the [compiler prerequisites](../../docs/toolchain.md) and PowerShell from this checkout. The [setup script](../bench/build_references.ps1) can create both checkouts outside this repository and build the older Lights workload if needed.

~~~powershell
./build.ps1
./tools/windows_gui.ps1
./tools/premium/rune/build.ps1
python -B tools/premium/gpui/build.py
python -B tools/premium/interaction.py
python -B tools/premium/screens.py
python -B tools/premium/lifetime.py
python -B tools/premium/compare.py --capture
python -B tools/premium/frames/scroll.py
python -B tools/premium/profile.py
~~~

The app checks use an unlocked primary display of at least 1280 by 900 at 96 DPI. The harnesses move only their own test windows and post messages to those handles. Keep the pointer and other windows away from them. Run the commands sequentially. Captures and JSON default to the ignored build directory. The profile uses the sibling compiler by default. Set `--blood` to a different path or add LLVM to PATH when necessary. Use a clean worktree and leave graphics overrides unset.

## Startup, resources and discrete input

[compare.py](compare.py) rotates five configurations across five fresh launches each. The SaltyUI names in JSON refer to a single executable.

| Key | Target selection |
| --- | --- |
| adaptive | Atlas as shipped. First software frame, followed by a hardware target. The probe requires an observed upgrade before measuring idle and input. |
| salty | Explicit default Direct2D target, with adaptive disabled. |
| software | Explicit Direct2D software target for the entire run. |
| rune | Pinned Rune, automatic renderer policy. |
| gpui | Pinned GPUI, native platform default. |

Each run checks an initial client size of 1200 by 800. Launch starts before process creation and ends after one desktop BitBlt reports the expected header and contrasting pixels in all seven photo regions. This includes window detection, positioning, polling and the cost of copying a client-sized surface. It can include system transition animations. Atlas requests an immediate window for both interactive and comparison modes. Rune and GPUI keep their own policies. The OS and file caches are warm, including reads for SHA-256. An accepted frame can still contain differences in cropping, rasterization or later content.

Once the window settles, the probe reads private memory and working set, samples CPU for two seconds and posts 12 button clicks and 12 alternating wheel changes. Every action has a 61 to 67 ms pause before timing. Input timing includes message dispatch and desktop GetPixel polling. The click sample at (1059,36) accepts a dark or lime button. The scroll sample at (580,656) alternates between arch and paper. The wheel trace includes a one-pixel horizontal pointer movement and return before every notch for all three applications. This was necessary for repeated messages in Rune. Hover styles may change. A final readiness check precedes close.

Completed trials are saved progressively. A failed precondition or timeout stops that trial. The harness records its reason in `aborts` and retries a fresh process at most twice. The data from an aborted trial is excluded from the summaries. The [report checker](report.py) recalculates the tables with `python tools/premium/report.py --check`. Use the default counts for all three probes and run `python tools/premium/report.py --directory build` to summarize new output without checking against the published text.

The JSON contains every discrete observation, per-launch counters, binary and asset digests and host details. CPU measures kernel and user time as a percentage of one logical processor. Zero can mean below accounting resolution. Window and application startup values are separate. The optional capture adds work after idle and before the input trace of the first round only.

## Continuous scroll and rendering

The [scroll probe](frames/README.md) requires three image landmarks to move 96 pixels during warmup, then uses a single high-contrast landmark for each successive transition. It measures closed-loop throughput and stalls. It does not record presentation timestamps.

[profile.py](profile.py) stages temporary BLOOD builds using the same source revision and assets. Only the short-label layout cache changes between variants. The probe inserts a performance counter around each Direct2D recording interval and writes 180 intervals at the last frame. This small one-time trace write can affect the last whole-frame sample. The [BLOOD workload](../../benchmarks/atlas_profile.blood) uses the regular Direct2D target, warms 20 frames and alternates a 96 DIP offset. BLOOD allocation counters cover assembly, presentation and semantic publication on that thread. They exclude native allocations, polling, process initialization and other threads.

No claim about physical input delay, scanout, all-application allocation counts, disk-cold startup, or performance on a second machine follows from these samples.
