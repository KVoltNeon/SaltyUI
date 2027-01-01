# Scene and text

[Scene](../src/render.blood) owns an ordered sequence of commands and a UTF-8 byte arena. A view records the frame without access to native services. A host with Graphics replays it on the window thread. Reuse the same scene across frames with clear(). Clearing retains vector capacity and discards commands, text and clip state. No OS handles live in the scene.

```blood
namespace salty

pub fn paint_field(mut scene: Scene, rect: Rect, value: str, anchor: u64, cursor: u64) {
    scene.fill(rect, 0xf4f6fcff, 6.0)
    scene.stroke(rect, 0x465a92ff, 6.0, 1.0)
    scene.clip(rect)
    scene.selection(rect, value, anchor, cursor, 16.0, 0x638cfe66, 400)
    scene.text(rect, value, 16.0, 0x102042ff, 400)
    scene.caret(rect, value, cursor, 16.0, 0x102042ff, 400)
    scene.unclip()
}
```

Coordinates and line thickness are logical device-independent pixels. A packed color has red in the high byte and alpha in the low byte. Strokes center on the edge. Radii clamp to half the shorter side. Empty paint rectangles and fully transparent fills, strokes, lines and labels emit no command. Clip rectangles nest. A missing or unmatched pop invalidates presentation until the scene is balanced or cleared.

Text begins at the left edge and centers vertically in its rectangle. Labels clip at the bounds. Call measure_text(value, size, weight) for width including trailing spaces, height and baseline. text_hit(value, size, weight, x) accepts a horizontal distance from the left edge and returns the nearest shaped cluster edge as a UTF-8 byte offset. Both operations need Graphics and return None on native failure. The line APIs expect one line. Caret and selection commands accept UTF-8 byte positions in either drag direction and ignore invalid boundaries. Use the same text, rectangle, size and weight for each layer. Avoid splitting grapheme clusters when choosing offsets programmatically.

For file-backed bitmaps, vector paths, multi-stop linear and radial gradients, gradient outlines and soft shadows, see [drawing primitives](premium-api.md). Atlas uses the same display list on all three desktop targets.

## Linux slider coverage

At device scales from 1 through 4 the single slider uses [analytic rounded boxes](../src/box_coverage.blood) in BLOOD. The renderer samples physical pixel centers and combines the fill and rim before quantization. A translucent thumb cuts a hole in its shadow. The grain moves with the thumb. Resolving a mixed value fades the entering shapes separately. A disabled slider fades the completed group.

The fill endpoint and thumb edges can land on different device pixels. Snap them separately when the radius spans a fractional pixel. Derive the focus offset from the snapped stroke and keep pointer travel in logical units. A disabled slider prompt uses muted text. For private grayscale fonts on Linux, BLOOD retains two 256-byte coverage curves per window and applies the pinned Rune luminance rule to prompt text up to 4,096 UTF-8 bytes. Longer runs use ordinary text drawing. For a single scalable run Cairo draws Pango's shaped glyphs with horizontal pen locations rounded to quarter pixels. The advance to the next glyph stays unrounded. Keep the original rectangle corner for shadow grain so fractional centers cannot move a sample into another cell. See the [scale comparison](engineering/rune-parity.md#slider-density-and-live-input).

The existing pixel drawing call accepts premultiplied BGRA tiles. Each frame's backdrop retains up to 16 tiles of at most 4,096 pixels apiece across paints. Integer device translations can reuse a tile. Scale, subpixel position, dimensions, shape, color and opacity participate in the key. Larger tiles render without retention. A request above 262,144 pixels or outside the scale range falls back to host drawing. The [measured comparison](engineering/rune-parity.md#slider-rendering-and-gpu-cost) covers 1× only.

## Windows graphics ABI

[The Direct2D adapter](../native/render_win.cpp) associates a target, solid brush, DirectWrite factory and 16 format slots with each HWND. Its hash buckets index a shared pool of up to 256 DirectWrite layouts for labels of up to 96 UTF-8 bytes. Exact text, weight, size, width and height identify an entry. Draw origin and brush color are supplied at replay. The least recently used layout is replaced when the pool is full. Font and settings changes invalidate the formats and layouts. Long labels fall back to direct drawing.

The adapter reads the current DPI and pixel size before a frame. The host calls `sui_render_release` on WM_DESTROY. Graphics begin and end return 0 for a fatal error and 1 for success. A begin status of 2 skips an iconic or zero-sized target without replaying the scene. An end status of 2 requests one replay after `D2DERR_RECREATE_TARGET` when recording was otherwise successful. A second such failure returns false from `Scene.present`. A resize reporting target loss recreates the target during begin. Other resize errors release the failed target and return 0.

Each Graphics call borrows its inputs synchronously. A slice is a pointer and size_t byte length. No text pointer escapes. DirectWrite receives UTF-16 from a stack buffer or a temporary process-heap allocation for longer labels. TextMetrics is three C floats in width, height, baseline order. Text hits convert UTF-16 indices back to UTF-8. The native failure sentinel is UINT64_MAX. Selection uses HitTestTextRange with multiple visual runs. A zero-length mark uses HitTestTextPosition. The adapter creates temporary native layouts for hit testing, measuring and marking.

DirectWrite shapes private fonts. The adapter accumulates the original advances, rounds each horizontal pen to a quarter device pixel and retains vertical motion to 1/64 pixel. The starter loads Regular, Medium and SemiBold from `assets/Inter.ttc`. Sona keeps its own variable font and display spacing.

At integer pixel sizes the Windows adapter can use hinted outlines from a private static TrueType face. It maps the font read-only, registers a process-private GDI copy and immediately unmaps the file. Two reusable slots each own a memory DC, selected font and DirectWrite face reference. Replacing a slot releases all three. The font resource and interop object live with the process-private collection. The adapter compares the selected face's outline and hint tables with DirectWrite before using any glyph IDs.

Each eligible cache miss reads a hinted outline at normal scale and an unhinted outline at 64 times scale. The second supplies fractional component offsets and design coordinates. Where flat endpoints and every intervening point agree with native interpolation, the adapter uses Rune's 16.16 interpolation slope. It integrates lines and quadratic curves over each pixel. Atlas masks round coverage to eight bits before applying the Windfoil Chromium ink curve. Fractional vertical pens and retained translations preserve floating coverage, including whole-pixel landings while the virtual window refills. Unsupported outlines, fractional sizes and masks outside the scratch buffer use DirectWrite grayscale analysis.

Stock table and tree labels retain fractional neutral sRGB through the coverage multiply. Ordinary scene text keeps its specified RGBA. The low byte of the Windows command identifies operation 16. It borrows the same text bytes as a label, with size and group opacity in the float arguments. Bits 8 through 19 of the command hold the system weight. The upper 24 bits of the first integer hold RGB. The second integer, the remaining byte of the first and command bits 20 through 29 carry a 50-bit value in that order, least significant first. It holds three 16-bit fractional channels in BGR order, biased by 32768, followed by the direct outline and isolated layer flags.

Small single-line text in an unhinted private variable font can use vertical grid fitting. From 6 to 14 device pixels per em the round top of “o” sets the initial scale, limited to one eighth of extra height. Individual glyphs can grow by up to 20% to reach a grid line. When the cap height and x-height are at least three pixels apart after rounding, the adapter can fit both ends of a tall mark and size a detached dot to its stem. Tight lines skip this fitting. Layout measurements, caret geometry and clips stay fixed. See the [glyph and tree guide replay](engineering/authoring-0.5.0.md#windows-glyph-hinting-and-tree-guides) for the measured limits.

Each surface allocates up to 512 glyph cache entries on demand. Each entry owns a font face reference and, for visible ink, a premultiplied Direct2D bitmap. The key includes the face, glyph, device size, both phases, scale, precise ink, rasterization mode and baked group opacity. Ordinary label alpha is applied at draw time. Replacement, text invalidation, hardware handoff and surface teardown release those references. The process keeps the private collection, analysis factory and eligible unhinted face. No borrowed run or text pointer survives the call.

Small rounded strokes and translucent fills use distance-based coverage, including fractional top and bottom edges. Command 18 passes the four fractional premultiplied channels in the second integer, each biased by 128. The surface owns up to two 35 by 35 pixel bitmaps. Only the constant center texels stretch. Color or geometry changes refresh the tile. Both tiles leave with the vector cache.

Fading tree labels can apply opacity directly when their contents are disjoint. Overlapping washes, strokes, guides and labels need the group opacity once. On aligned 96 DPI surfaces, commands 19 and 20 bracket a temporary buffer of up to 262,144 pixels. Each blend truncates to binary16 precision before the group is composited into BGRA8. The buffer includes space to roll back a failed glyph run. It is released at group end or surface destruction. Other surfaces retain Direct2D layers.

The adapter uses whole-layout drawing for multiple runs, right-to-left or color text, fallback faces, runs over 96 glyphs, large masks, transformed targets, system families and fonts installed with display overrides. If any callback declines a run, the adapter discards the entire pending draw. See the [Windows comparison](engineering/authoring-0.5.0.md#windows-glyph-masks-and-tree-edges).

## Windows renderer selection

The standard path creates the default Direct2D target on the window thread. Use `SALTY_D2D=default`, `software` or `adaptive` to select a path explicitly. With the variable unset, `WindowSpec.adaptive` opts in per window. Atlas opts in and requests `instant` to suppress the system's window animation with [DwmSetWindowAttribute](https://learn.microsoft.com/en-us/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute). The other demos keep their previous behavior. Neither option changes system settings.

Adaptive windows initially use software. After the first successful EndDraw, a Windows pool worker requests a hardware HWND target through an independent [multithreaded Direct2D factory](https://learn.microsoft.com/en-us/windows/win32/direct2d/multi-threaded-direct2d-apps). The worker owns one reference to the pending result, the window owns another. The worker never draws or calls into BLOOD. It signals completion and invalidates the window. Between frames the window thread adopts a successful target and brush, releases the software bitmap cache and uploads again from the asset paths. A failed setup leaves software in place. Closing a window drops its reference without waiting for the driver. The window properties `SaltyUI.Render.Pending` and `SaltyUI.Render.Upgraded` are diagnostic details.

The switch can temporarily increase memory and stall one frame for image uploads. Keep image files available for replay. A change to a source file between the two targets can change pixels. Device removal, heavily loaded GPU queues, failing drivers and lifecycle races across many windows need additional coverage. The [Atlas comparison](atlas.md) measures both startup and settled interaction, with the render settings identified separately.

## Evidence

Run `python -B tests/native/recovery.py --blood $blood` on an unobstructed 96 DPI Windows desktop to exercise [adaptive recovery](../tests/native/recovery.py). The probe delays the first hardware worker and injects target loss on a second software frame. It checks that the replacement surface can still upgrade and accept input. Physical GPU removal remains unverified.

Run blood test and build salty.probe.main with the commands in the root documentation. [The render tests](../tests/render/render_tests.blood) cover scene reset, text ownership, clip balance, bounds validation, trailing spaces, combining marks, emoji, CJK, Arabic, long lines and hit offsets. These tests ran against DirectWrite on Windows. They do not verify the raster output of each glyph, screen-reader behavior or identical metrics between platforms.

Outstanding work includes explicit family and script preference APIs, bidi-aware keyboard traversal, rich spans, wrapping, word spacing, variable fonts, direct glyph positioning, full SVG documents, asynchronous images, native blur, GPU backends and offscreen image comparison. See [Linux](linux.md) for the GTK path.
