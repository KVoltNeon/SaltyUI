# Windows measurements

The [wheel follow-up](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/wheel-latency.md) separates hosted desktop pixels, local timing through EndDraw, CPU replay and deterministic first-paint movement. The [release record](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/release-candidate-0.3.0.md) covers native frame intervals and the limits of the measurements.

The [0.3.0 candidate report](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/candidate-0.3.md#performance) compares the tagged 0.2.0 build, local changes and pinned clients on one 60 Hz laptop. It separates native paint intervals from desktop pixel observations, renderer submission, memory and [large-list filtering](pickers.md#large-list-measurements).

For the native photography browser, see [Atlas results, comparison images and limits](atlas.md). The [reproduction guide](../tools/premium/README.md) covers whole-frame startup checks, input, process resources, repeated wheel steps and the paired DirectWrite experiment.

## Lights workload

The earlier measurements below cover a small Lights window on one Windows machine. They are a starting point for regressions. They cannot establish parity, performance on another GPU, or suitability for a large application.

## Switch comparison at 78db819

The [second run](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/benchmarks/windows-lights-78db819.json) used the console-subsystem Lights executable from `./build.ps1` and the same two upstream binaries as the first run. The SaltyUI digest starts with `08f26953`. Each application had five fresh processes with warm OS caches, six posted clicks per process and a three-second idle sample per launch. The harness rotated launch order. The table shows medians on this one machine.

| Application | Launch to observed switch | Posted click to first color change | Click to white knob | Private memory | Working set | Idle CPU, one core |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SaltyUI Lights | 330.09 ms | 6.30 ms | 6.30 ms | 53.03 MiB | 41.88 MiB | 0.00% |
| Rune hello | 68.90 ms | 25.01 ms | 95.82 ms | 160.30 MiB | 112.52 MiB | 0.00% |
| GPUI Lights fixture | 453.36 ms | 12.07 ms | 12.07 ms | 63.98 MiB | 49.50 MiB | 1.04% |

Rune animated the switch while the other two changed immediately. Launch, input and memory results describe these specific applications. The sampling interval and process accounting precision limit interpretation of the idle CPU medians. In particular one Rune sample reached 9.895% of one core. SaltyUI startup ranged from 284.021 to 350.591 ms in this run. The two runs include background activity and do not isolate causes of changes over time.

## Initial switch comparison

The [raw trials](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/benchmarks/windows-lights.json) contain 15 fresh processes and 90 toggles. Each app had five launches and six clicks per launch. The harness rotated the order across rounds. Each cell below gives the median across the relevant samples. Memory is measured after the initial settling period.

| Application | Launch to observed switch | Posted click to first color change | Click to white knob | Private memory | Working set | Idle CPU, one core |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SaltyUI Lights | 305.37 ms | 6.99 ms | 6.99 ms | 52.43 MiB | 41.07 MiB | 0.00% |
| Rune hello | 77.23 ms | 25.50 ms | 94.57 ms | 161.73 MiB | 112.32 MiB | 0.00% |
| GPUI Lights fixture | 406.79 ms | 13.03 ms | 13.03 ms | 63.92 MiB | 49.40 MiB | 1.04% |

The machine ran Windows 11 build 26300 on a Ryzen 9 7940HS, 16 logical processors, with a GeForce RTX 4060 Laptop GPU driving a 2560 by 1440 display at 144 Hz and 96 DPI. The JSON records the display driver, source pins, binary digests, process cycles, handle counts, before and after memory, individual observations and ranges. The SaltyUI executable was a pre-optimization development snapshot built with BLOOD 0.0.25 in release mode. Its exact binary digest starts with `21622b26`. A new build of the current checkout measures the updated application.

- The [SaltyUI demo](../examples/hello.blood) and [GPUI fixture](../benchmarks/fixtures/gpui.rs.in) change state immediately. GPUI uses [the pinned standalone repository](https://github.com/zed-industries/gpui/tree/ae352876787d0f3ec39592b7ba8fc6186eb4700e) with Rust 1.100.0. The fixture replaces the static workload of its hello-world example for this comparison.
- [Rune hello](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/examples/hello/src/main.rs) was built unmodified with Rust 1.99.1. It deliberately animates the knob on a spring. Motion, control sizes and text styles differ. The visual response includes the transition design.
- Each process starts with the OS, driver and filesystem caches already in use. The harness reads each executable to hash it. Launch time starts immediately before creating the process. It includes finding the visible window and fitting the client to 320 by 200. The observed starting sizes were 320 by 200, 420 by 400 and 318 by 168 respectively. Normalizing the client can add a resize to startup. Launch ends after observing the expected track and knob colors on the desktop.
- The [sampler](../tools/bench/windows_lights.py) posts mouse down and up at client coordinates (160, 117) and reads a pixel on the exposed end of the track. A channel change of at least 8 counts as a response. Knob arrival requires all channels to reach 240. Timestamping happens after each desktop GetPixel call. The display period was about 6.94 ms, so phase, polling and composition affect the results. This leaves hardware input, physical scanout and presentation timestamps unmeasured.
- Memory uses GetProcessMemoryInfo. CPU is the difference in process kernel plus user time across a three-second idle interval after two seconds of settling. A zero indicates no reported increment at the available timer resolution. Median process cycle deltas for those intervals were 8.57 million, 17.67 million and 204.98 million respectively. The whole machine was 18.85% to 54.52% busy across samples. The GPUI series includes one 224.10 ms response. No comparison samples were dropped.

## Measured allocation change

The [BLOOD frame probe](../benchmarks/frame_profile.blood) warms up a window for 12 frames, then repeats 180 frames with a label, a switch and accessibility publication. It times view assembly, Direct2D submission and semantic publication together. BLOOD's per-thread heap counters cover this drawing function. They exclude event polling, native renderer allocations, COM allocations and work on other threads.

The [controlled comparison](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/benchmarks/windows-frames.json) built two variants from SaltyUI revision `28de8d1ee797e8b5a2ba6e01143be083733fbe33`. Recreating the semantic tree every frame allocated seven blocks and 512 bytes per frame in all three trials. Clearing and reusing its buffers reduced these counts to zero for this workload. All reported buffer copy counts were zero. The change is in [Frame.begin](../src/app.blood) and [AccessibilityTree.clear](../src/services.blood).

| Semantic storage | BLOOD blocks per 180 frames | BLOOD bytes per 180 frames | Median of frame p50 | Median of frame p95 |
| --- | ---: | ---: | ---: | ---: |
| Recreate | 1,260 | 92,160 | 6.913 ms | 7.344 ms |
| Reuse | 0 | 0 | 6.934 ms | 7.237 ms |

The measured benefit is reduced allocation. The p50 frame time remained close to one refresh period. A growing scene can still allocate when its previous capacity is exceeded. The retained capacity remains available until window teardown.

## Direct2D target experiment

The [separate target trials](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/benchmarks/windows-targets.json) used that same pinned SaltyUI revision, alternating the Direct2D default target and an explicit software target. There were five starts and ten clicks per target. The software variant had a lower median launch time in this small-window run, 119.59 ms against 347.91 ms, and lower median private memory, 7.02 MiB against 51.85 MiB. Median click-to-change was 6.55 ms for software and 6.10 ms for the default target. The initial launches took 741.79 and 941.88 ms. System load varied substantially and approached saturation in one sample. Treat this as exploratory.

The Windows host now honors `SALTY_D2D=software` as an opt-in setting. The default target remains unchanged. The comparison used a compile-time target change before that setting existed. It does not predict throughput for large frames, animation or complex text.

## Bounded window lifetime test

The [resource trace](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/benchmarks/windows-soak.json) covers a later SaltyUI Lights build, using the default Direct2D target at 96 DPI. After 32 warmup toggles and two resizes, the [driver](../tools/bench/soak.py) ran for 75.18 seconds. It posted 1,056 clicks and 1,056 Space key presses, checked the expected switch pixel after every activation, and resized the client 66 times between 320 by 200 and 560 by 360. Counts were sampled after each complete group of 64 transitions, at the original size and state. The final reading followed a one-second cooldown.

| Resource | Warm baseline | Observed range | After cooldown |
| --- | ---: | ---: | ---: |
| Process handles | 374 | 374 to 380 | 379 |
| GDI objects | 9 | 9 | 9 |
| USER objects | 15 | 15 to 16 | 16 |
| Private bytes | 56,221,696 | 55,967,744 to 56,242,176 | 56,242,176 |
| Working set bytes | 46,465,024 | 46,350,336 to 46,481,408 | 46,465,024 |

The process exited with status zero 35.28 ms after the close request. The original HWND was gone. Five extra handles, one extra USER object and 20 KiB of additional private memory remained at the final live sample. The trace does not identify their owners. Longer runs and resource attribution are still needed.

An earlier attempt with the window sent to the bottom of the desktop and no pacing timed out while waiting for a pixel change. The completed test keeps the original window order and pauses 25 ms after each verified transition. Input delivery and presentation during heavy occlusion remain open questions.

## Reproduce

Run in a PowerShell terminal at the checkout root. The framework and its own frame probe require the [BLOOD toolchain](toolchain.md). The comparison scripts use Python 3.11 or later with its standard library. Only the separate reference builds use Rust and Cargo. The [reference build script](../tools/bench/build_references.ps1) requires Git, clean pinned upstream checkouts or a fresh sibling directory, and their respective native toolchains. It adds the GPUI fixture temporarily and removes only the unchanged copy it created.

~~~powershell
& .\build.ps1 -Demos hello
$blood = & .\tools\toolchain\install.ps1
& $blood build salty.frame_profile.main -o build/frame_profile.exe
& .\build\frame_profile.exe
& .\tools\bench\build_references.ps1
python tools/bench/windows_lights.py
python tools/bench/compare_frames.py
python tools/bench/targets.py
python tools/bench/soak.py --seconds 75
~~~

The [frame comparison](../tools/bench/compare_frames.py) and [target comparison](../tools/bench/targets.py) need the pinned revision in local Git history. Both use temporary copies and leave the working tree untouched. Output defaults to the build directory. The cross-framework script also accepts `--salty`, `--rune`, `--gpui`, `--rounds`, `--clicks`, `--idle` and `--output`. Use an unlocked 96 DPI Windows desktop. The harness briefly places its own windows above other applications. Stop competing builds and leave the test windows unobstructed.

Still needed are disk-cold launches, comparable allocation counts and per-present frame times in all three frameworks, physical input latency, high DPI, long runs, stress workloads and measurements on the other platforms. Private bytes and page faults cannot substitute for allocation counts.
