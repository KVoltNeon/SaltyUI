# Images, gradients, paths and shadows

[Frame methods](../src/premium.blood) record commands in the same [scene](../src/render.blood) as text and controls. Calls inside `Application.view` are pure. The scene owns the path bytes through presentation. Bounds and stroke widths use logical DIPs. Colors use `0xRRGGBBAA`. Earlier commands appear underneath later commands, and scene clips apply to all of them.

~~~blood
let card = salty.Rect.new(24.0, 24.0, 280.0, 168.0)
f.shadow(card, 0x10182550, 18.0, 14.0, 5.0)
f.gradient(card, 0x315c89ff, 0x122032ff, 18.0, true)
f.image(card, "assets/atlas/0.jpg", 18.0)
f.gradient(card, 0x00000000, 0x00000099, 18.0, true)
let arrow = salty.Rect.new(260.0, 148.0, 22.0, 22.0)
f.icon(arrow, "M4 12H20M13 5L20 12L13 19", 0xffffffff, 1.8)
~~~

| Method on a mutable frame | Behavior |
| --- | --- |
| `image(rect: Rect, path: str, radius: f32)` | Cover the bounds while preserving aspect ratio. Crop equally from opposite sides. Draw nothing for missing, empty or unsupported input. |
| `gradient(rect: Rect, start: u32, end: u32, radius: f32, vertical: bool)` | Interpolate two colors from top to bottom when vertical, left to right otherwise. Each backend performs its own interpolation. |
| `icon(rect: Rect, path: str, color: u32, stroke: f32)` | Fit a 24 × 24 view box to the bounds. A zero width fills the path. Positive widths draw its outline. |
| `vector(rect: Rect, path: str, fill: u32, stroke: u32, width: f32, view_size: f32)` | Map a square view box with origin at (0, 0) to the bounds. Transparent colors disable each paint independently. Uses even-odd fill followed by round caps and joins for positive stroke widths. |
| `shadow(rect: Rect, color: u32, radius: f32, blur: f32, offset_y: f32)` | Draw up to 24 expanded fills with a smooth opacity falloff. Paint the panel on top. The blur argument controls the falloff extent. This approximation has no Gaussian filter. |

Corner radii are clamped to half the shorter side. Vector coordinates scale independently along the two axes. To preserve proportions, use a square destination. A path may extend outside its view box. Call `f.scene.clip(rect)` and `f.scene.unclip()` for hard clipping. The drawing methods create no focus or accessibility nodes. Use a named control or a hit target and a corresponding semantic node for interactive artwork.

## Path syntax

Pass the contents of an SVG path's `d` attribute. The parser accepts absolute and relative M, L, H, V, C, S, Q, T, A and Z commands, repeated operands, decimals, compact signed numbers and exponents. Quadratics become cubic curves. Elliptical arcs follow [SVG endpoint-to-center conversion](https://www.w3.org/TR/SVG2/implnote.html#ArcImplementationNotes) and are approximated by cubic sections of about 90 degrees or less. Commas and whitespace act as separators. The parser accepts repeated separators.

The parser rejects paths longer than 65,536 UTF-8 bytes, numeric tokens longer than 64 bytes, unsupported command letters, invalid arc flags, incomplete operands and non-finite mapped coordinates. A rejected path appends no command or path bytes. XML documents, CSS, external references, animation and SVG transforms have no interpretation here.

## Images and ownership

Image requests are resolved synchronously on the window thread at presentation. Relative paths use the process working directory. Use application-controlled asset paths and keep that directory stable. The graphics provider can read a supplied path through the OS decoder. A scene contains that path, so replay on another machine requires the same assets.

On [Windows](../native/premium_win.inc), WIC decodes the first PNG or JPEG frame into premultiplied BGRA pixels. Direct2D uploads them at 96 DPI and maps pixels to logical bounds with a centered cover transform. The decoder and temporary pixel buffer are released after upload. The original file can be renamed while the window remains open. There is no EXIF orientation pass.

Each Windows render target caches decoded bitmap brushes by exact UTF-8 path in a dynamic table starting at 32 slots and growing up to 1,024 entries while keeping decoded pixels within a 96 MiB budget. Least recently used entries are evicted before allocating decoded pixels or uploading a replacement bitmap, so resident cached bitmaps stay within 96 MiB (excluding temporary decoding buffers and driver allocations). An individual frame must fit this budget and the render target's maximum bitmap dimensions. To avoid per-frame filesystem stat overhead during draw recording, the cache maintains up to 16 per-directory `FindFirstChangeNotificationW` watches polled at most once per directory per frame with a zero-timeout `WaitForSingleObject`; `GetFileAttributesExW` runs only when a watched directory signals a change (or once per frame for entries beyond the 16-directory watch limit). If the file still exists and its last-write time, creation time or byte size changed, the cached entry is discarded and reloaded (or left evicted if decoding fails). If a previously cached file disappears or is renamed away, its cached bitmap remains available until LRU eviction or target teardown. Failed reads are retried on later draws. Hardware handoff resets target-dependent bitmaps while keeping the per-window WIC factory and directory watches, and `sui_render_release` calls `sui_premium_release` on teardown to close all change-notification handles (`FindCloseChangeNotification`) and release the WIC factory, brushes, cache keys and window property together.

[Linux](../native/premium_linux.inc) uses GdkPixbuf and Cairo, and [macOS](../native/premium_mac.inc) uses NSImage and Core Graphics. The decoder limits and cache policies differ. The Windows pixel test below covers Windows only.

## Native contract

`sui_render_premium(hwnd, kind, x, y, w, h, bytes, n, a, b, radius, width)` receives a borrowed byte slice for one call on the window thread. Kinds 1, 2, 3 and 4 select an image, a horizontal gradient, a vertical gradient and a vector respectively. Images carry the UTF-8 path. Gradients use colors a and b. Vectors use a for fill, b for stroke and width for stroke width. [The shared reader](../native/path_stream.h) consumes a one-byte M, L, C or Z tag followed by 2, 2, 6 or 0 little-endian, unaligned f32 values in absolute DIPs. No native callback retains the borrowed slice. Shadows use existing rounded fills.

## Reproduce the checks

From the repository root on Windows x64, use the [verified compiler](toolchain.md), Python 3 and Windows PowerShell with System.Drawing.

~~~powershell
$blood = & .\tools\toolchain\install.ps1
& $blood test
python -B .\tests\premium\verify.py --compiler $blood
~~~

[Headless cases](../tests/premium_tests.blood) cover transformed coordinates, arcs, smooth control reflection, signed and unsigned operands, malformed input rollback, color direction, radius clamping and bounded shadow commands. The [isolated verifier](../tests/premium/verify.py) builds temporary packages. Use `--mode pixels` for the [window probe](../tests/premium/windows.py) or `--mode timings` for headless measurements alone.

On Windows 11 build 26300 at 1×, both default and software Direct2D run the pixel and cache probes. `paint_probe` checks a Unicode PNG path and a JPEG, rounded corners, centered crops, both gradient directions, a filled triangle, a stroked line, shadow falloff, a missing image, replay after renaming both sources and a clean process exit. `cache_probe` checks in-place overwrite reload, retention when a cached path disappears, holding 48 unique images within budget without 32-slot thrashing, cycling 128 MiB of unique 2048x2048 images through the 96 MiB LRU budget across three rounds, text-cache invalidation messages and minimize/restore survival without fatal exit. Color management, every DPI and multi-hour driver soak remain unverified.

### Recording cost

The [profile](../tests/premium/profile.blood.in) draws the Atlas logo, back arrow, forward arrow and six cubic hearts into a cleared scene. Each process warms 128 frames before timing 10,000 frames with `std.perf.now_ns()`. The verifier alternates the order of the two binaries over eight pairs. The general variant removes the one- and two-digit unsigned integer shortcut from a temporary source copy. All other number forms use the general parser in both variants.

The [raw per-run counters and percentiles](../tests/premium/path-timings.tsv) were collected on an AMD Ryzen 9 7940HS under Windows 11 build 26300 with BLOOD 0.0.25 and Clang 23.1.6. The first sample used an isolated checkout copy. The second repeated the measurement with the verifier. Each cell gives the median of eight per-process percentiles in microseconds for nine recorded paths.

| Sample | General p50 | Digits p50 | General p95 | Digits p95 |
| --- | ---: | ---: | ---: | ---: |
| Initial | 3.50 | 3.00 | 4.20 | 3.60 |
| Recheck | 2.30 | 1.60 | 4.20 | 3.00 |

Both variants recorded zero BLOOD heap allocations, allocated bytes and buffer copies after warmup across this workload. Process timing varied and one recheck pair had a higher median with the shortcut. The measurement excludes the OS, Direct2D allocations, native path construction, decoding, presentation and event handling. It supports only the decision to keep the numeric shortcut for this path workload.
