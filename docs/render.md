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

## Windows graphics ABI

[The Direct2D adapter](../native/render_win.cpp) attaches a single-threaded render target, solid brush, DirectWrite factory and eight text format slots to each HWND. It reads the current DPI and pixel size before a frame. The host calls sui_render_release on WM_DESTROY. Failed EndDraw or resize releases the affected resources. Scene.present returns false and a subsequent call creates fresh resources. Direct2D chooses the default device. On Windows set SALTY_D2D=software before launch to explicitly request the software target. This is an optional setting for measurement and compatibility. No specific GPU or acceleration mode is guaranteed.

Each Graphics call borrows its inputs synchronously. A slice is a pointer and size_t byte length. No text pointer escapes. DirectWrite receives UTF-16 from a stack buffer or a temporary process-heap allocation for longer labels. TextMetrics is three C floats in width, height, baseline order. Text hits convert UTF-16 indices back to UTF-8. The native failure sentinel is UINT64_MAX. Selection uses HitTestTextRange with multiple visual runs. A zero-length mark uses HitTestTextPosition. The adapter creates temporary native layouts for hit testing, measuring and marking.

## Evidence

Run blood test and build salty.probe.main with the commands in the root documentation. [The render tests](../tests/render/render_tests.blood) cover scene reset, text ownership, clip balance, bounds validation, trailing spaces, combining marks, emoji, CJK, Arabic, long lines and hit offsets. These tests ran against DirectWrite on Windows. They do not verify the raster output of each glyph, screen-reader behavior or identical metrics between platforms.

Outstanding work includes explicit family and script preference APIs, bidi-aware keyboard traversal, rich spans, wrapping, word spacing, variable fonts, direct glyph positioning, cached shaped runs, paths, images, gradients, effects, GPU backends and offscreen image comparison. See [Linux](linux.md) for the GTK path.
