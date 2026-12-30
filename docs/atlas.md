# Atlas

Atlas is a native photography browser built with the [SaltyUI desktop API](api.md). It uses seven original, locally stored synthetic images. The [BLOOD application](../examples/atlas.blood) draws the hero, cover crops, gradients, curved paths, shadow layers, text, keyboard focus and controls. The Windows version replaces the title bar and starts with [software drawing followed by hardware acceleration](render.md). The other desktop builds retain system window controls.

![Atlas in dark mode](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas-dark.png)

## Try it

Wheel notches use a 180 ms ease-out from the input timestamp. Sub-notch deltas track the pointer directly. This is a delta-size heuristic because the portable packet carries no device identity. Scroll limits ignore idle wheel packets. The grid keeps exact content coordinates through fractional movement. See [wheel timing and remaining uncertainty](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/wheel-latency.md).

Use the magnifier to filter by photograph or location. Try `Morocco`, press Enter, then Escape. The sort menu shares the same selection model without a field. Down moves its highlight. An outside click dismisses the menu and consumes the release. Sorting and filtering animate visible cards by photo ID. Opening a thumbnail uses its displayed bounds, including in the middle of a reorder.

Set `SALTY_REDUCED_MOTION=1` for the same six-photo client without motion. Keep `ATLAS_REDUCED=1` for [matched benchmarks](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/atlas-0.2.md) only. The latter also changes the data size, title bar and controls.

On Windows, run `./build.ps1 -Demos atlas` and then `./build/atlas.exe` from the repository root. For a console-free local ZIP use `./tools/premium/package.ps1`. Extract it and start Atlas.exe from the folder containing its assets. The binary is unsigned. On the measurement host, the executable inside the ZIP had the same SHA-256 digest as the benchmark executable. An unpacked run with only Windows system directories on PATH loaded the images and exited cleanly. The [toolchain guide](toolchain.md) lists prerequisites.

- Select the heart to save an image, or save the entire series. Open **Saved** to filter the grid. Picks last until exit.
- Choose **Curated picks** to reverse the order. Resize across the 980 and 620 DIP breakpoints. Use the moon or sun to switch appearance when the header has space.
- Use **View series**, the wheel or the navigation keys to move through the collection. Click an image, press Left or Right in the preview, then Escape to return. Ctrl+Shift+I shows hit targets.
- [Light appearance](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas.png) · [Preview overlay](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas-detail.png) · [Drawing API](premium-api.md) · [Migration notes](migration.md)

## Compare the native clients

Open [the slider](screens/compare.html) from a local checkout in a browser with internet access to load the archived images. Drag the divider or use the arrow keys. GitHub displays the source of the HTML file. The three full-size captures are also available directly.

| SaltyUI | Rune | GPUI |
| --- | --- | --- |
| [![SaltyUI](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas-adaptive.png)](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas-adaptive.png) | [![Rune](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas-rune.png)](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas-rune.png) | [![GPUI](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas-gpui.png)](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas-gpui.png) |

These are real Windows captures. The layout, photo placement and interactions under test match closely. SaltyUI uses heavier heading weights, an outline around the hero arrows and larger heart controls. Text rasterization, corner pixels and resampling differ. These are observable design differences. A claim about which looks better remains a matter of taste.

## Measurements

[Run the harnesses](../tools/premium/README.md) · [Launch and input samples](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/benchmarks/atlas-windows.json) · [Scroll intervals](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/benchmarks/atlas-scroll.json) · [Rendering traces](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/benchmarks/atlas-profile.json)

Windows 11 x64, Ryzen 9 7940HS, GeForce RTX 4060 Laptop GPU, 144 Hz, 96 DPI. Each comparison uses a 1200 × 800 client with 60 cards recycling the same six images below the hero. All programs implement save and scrolling with fixed 96 DIP steps. The two reference apps implement these benchmark interactions only. Atlas disables its custom title bar, animated scrolling, hover shading and appearance switch for this comparison. The regular six-photo demo retains them.

Each row below reports medians from five fresh processes with warm caches, 60 posted clicks, 60 wheel changes and five two-second idle samples. Launch ends when one desktop capture contains the header and all seven expected photo regions. Input ends at the expected color change in desktop pixels. Zero CPU is below the process timer's resolution. SaltyUI rows are separate settings of one binary.

| Windows app | Launch ms | Click ms | Scroll ms | Private MiB | Working set MiB | Idle CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SaltyUI adaptive | 95.18 | 6.78 | 7.41 | 86.98 | 66.99 | 0.00% |
| Rune | 97.37 | 9.20 | 8.28 | 190.61 | 137.62 | 0.00% |
| GPUI | 384.99 | 14.03 | 13.33 | 93.09 | 66.84 | 1.56% |
| SaltyUI default target | 268.15 | 6.11 | 7.36 | 71.51 | 53.68 | 0.00% |
| SaltyUI software | 93.78 | 8.64 | 6.99 | 28.47 | 42.18 | 0.00% |

The adaptive configuration showed the full image set 173 ms sooner than the default Direct2D configuration on this machine. It used about 15.5 MiB more private memory after settling. Its hardware handoff was observed at a median of 264 ms from launch, well after the first visible pictures. Atlas also requests instant Windows transitions in all three configurations. The references keep their own platform choices. The launch ranges of Rune and adaptive SaltyUI overlap. Five runs cannot establish a reliable lead between them.

Private memory was about 54% lower than Rune and 7% lower than GPUI in the adaptive configuration. The working set was close to GPUI's. The software option had the smallest memory footprint. Its single-step results do not establish sustained animation performance.

## Response under repeated input

The first two columns use the same discrete samples as above. The remaining columns come from a separate run of three rounds per framework with 80 alternating scroll steps per round. After confirming the expected three-column translation, the probe posted the next wheel message as soon as it saw the expected desktop pixel. Rates are medians of trial rates. Percentiles pool individual observations.

| App | Save p95 ms | Wheel p95 ms | Scroll changes/s | Interval p95 ms | Intervals at least 50 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| SaltyUI adaptive | 9.84 | 10.35 | 143.99 | 7.46 | 0 |
| Rune | 14.08 | 12.39 | 143.87 | 7.42 | 0 |
| GPUI | 18.31 | 15.46 | 130.94 | 13.95 | 0 |

SaltyUI and Rune were effectively tied on this 144 Hz monitor. GPUI had a longer tail in this trace. These measurements include the observer and desktop compositor. They cannot establish per-present GPU time, actual scanout, physical input latency or a refresh-rate guarantee.

An earlier attempt at the five-configuration comparison stopped when the expected scroll position changed before a sample. Desktop interference was possible. The recorded run restarted from the beginning, saved every completed trial and needed no retries. The earlier interrupted run contributes no values to these tables.

## What improved in the renderer

The [paired profile](../tools/premium/profile.py) varied the DirectWrite layout cache while keeping the rendered scene and regular Direct2D target fixed. Each variant ran four times. Each process warmed up for 20 frames and recorded 180. Recording is the interval from immediately before BeginDraw to immediately before EndDraw. Whole-frame timing includes BLOOD view assembly, native submission, EndDraw and accessibility publication. Times are medians of per-process statistics.

| DirectWrite layouts | Recording ms | Whole frame p50 ms | Whole frame p95 ms | BLOOD blocks |
| --- | ---: | ---: | ---: | ---: |
| Uncached | 1.057 | 6.920 | 7.307 | 0 |
| Cached | 0.404 | 6.922 | 7.327 | 0 |

Retaining short layouts reduced median recording time by about 62%. The whole-frame medians stayed near one refresh period. BLOOD recorded zero heap blocks on the measured thread across these warmed draws in both variants. Native allocations, other threads and event polling are outside those counters. No equivalent Rune or GPUI allocation counts are available.

## Remaining limits

The same small image set fits in the caches. Decoding and uploading many unique images, transferring a busy scene from software to hardware, device loss, screen readers, fractional DPI, multi-hour resource stability and other GPUs all need follow-up. Rendering on macOS and Linux received [native smoke coverage](validation.md). The timings and visual review apply to Windows only. This is a general-purpose demo and includes no consumer integration.
