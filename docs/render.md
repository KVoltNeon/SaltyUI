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

## Windows graphics ABI

[The Direct2D adapter](../native/render_win.cpp) associates a target, solid brush, DirectWrite factory and 16 format slots with each HWND. Its hash buckets index a shared pool of up to 256 DirectWrite layouts for labels of up to 96 UTF-8 bytes. Exact text, weight, size, width and height identify an entry. Draw origin and brush color are supplied at replay. The least recently used layout is replaced when the pool is full. Font and settings changes invalidate the formats and layouts. Long labels fall back to direct drawing.

The adapter reads the current DPI and pixel size before a frame. The host calls `sui_render_release` on WM_DESTROY. Graphics begin and end return 0 for a fatal error and 1 for success. A begin status of 2 skips an iconic or zero-sized target without replaying the scene. An end status of 2 requests one replay after `D2DERR_RECREATE_TARGET` when recording was otherwise successful. A second such failure returns false from `Scene.present`. A resize reporting target loss recreates the target during begin. Other resize errors release the failed target and return 0.

Each Graphics call borrows its inputs synchronously. A slice is a pointer and size_t byte length. No text pointer escapes. DirectWrite receives UTF-16 from a stack buffer or a temporary process-heap allocation for longer labels. TextMetrics is three C floats in width, height, baseline order. Text hits convert UTF-16 indices back to UTF-8. The native failure sentinel is UINT64_MAX. Selection uses HitTestTextRange with multiple visual runs. A zero-length mark uses HitTestTextPosition. The adapter creates temporary native layouts for hit testing, measuring and marking.

## Windows renderer selection

The standard path creates the default Direct2D target on the window thread. Use `SALTY_D2D=default`, `software` or `adaptive` to select a path explicitly. With the variable unset, `WindowSpec.adaptive` opts in per window. Atlas opts in and requests `instant` to suppress the system's window animation with [DwmSetWindowAttribute](https://learn.microsoft.com/en-us/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute). The other demos keep their previous behavior. Neither option changes system settings.

Adaptive windows initially use software. After the first successful EndDraw, a Windows pool worker requests a hardware HWND target through an independent [multithreaded Direct2D factory](https://learn.microsoft.com/en-us/windows/win32/direct2d/multi-threaded-direct2d-apps). The worker owns one reference to the pending result, the window owns another. The worker never draws or calls into BLOOD. It signals completion and invalidates the window. Between frames the window thread adopts a successful target and brush, releases the software bitmap cache and uploads again from the asset paths. A failed setup leaves software in place. Closing a window drops its reference without waiting for the driver. The window properties `SaltyUI.Render.Pending` and `SaltyUI.Render.Upgraded` are diagnostic details.

The switch can temporarily increase memory and stall one frame for image uploads. Keep image files available for replay. A change to a source file between the two targets can change pixels. Device removal, heavily loaded GPU queues, failing drivers and lifecycle races across many windows need additional coverage. The [Atlas comparison](atlas.md) measures both startup and settled interaction, with the render settings identified separately.

## Evidence

Run `python -B tests/native/recovery.py --blood $blood` on an unobstructed 96 DPI Windows desktop to exercise [adaptive recovery](../tests/native/recovery.py). The probe delays the first hardware worker and injects target loss on a second software frame. It checks that the replacement surface can still upgrade and accept input. Physical GPU removal remains unverified.

Run blood test and build salty.probe.main with the commands in the root documentation. [The render tests](../tests/render/render_tests.blood) cover scene reset, text ownership, clip balance, bounds validation, trailing spaces, combining marks, emoji, CJK, Arabic, long lines and hit offsets. These tests ran against DirectWrite on Windows. They do not verify the raster output of each glyph, screen-reader behavior or identical metrics between platforms.

Outstanding work includes explicit family and script preference APIs, bidi-aware keyboard traversal, rich spans, wrapping, word spacing, variable fonts, direct glyph positioning, full SVG documents, asynchronous images, native blur, GPU backends and offscreen image comparison. See [Linux](linux.md) for the GTK path.
