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
| `artwork(rect, path, .{ x: 0.8, y: 0.5, zoom: 1.03, radius: 16.0 })` | Cover the mask and align within the excess width or height. Zero preserves the leading edge, one preserves the trailing edge. Animate the crop independently of target bounds. True means recorded, with file decoding deferred to presentation. |
| `pixels(rect, image, radius)` | Fill a fixed rounded mask with a complete `Raster`. Reuse the image in application state. See `tidal_print` in the [installed recipes](../tests/consumer/recipes.blood.in). |
| `image(rect: Rect, path: str, radius: f32)` | Cover the bounds while preserving aspect ratio. Crop equally from opposite sides. Draw nothing for missing, empty or unsupported input. |
| `gradient(rect: Rect, start: u32, end: u32, radius: f32, vertical: bool)` | Interpolate two colors from top to bottom when vertical, left to right otherwise. Each backend performs its own interpolation. |
| `linear_gradient(rect, start, end, stops, radius = 0.0, stroke = 0.0)` | Choose any axis using absolute start and end points. Positive stroke width paints the centered border. |
| `radial_gradient(rect, center, radii, stops, radius = 0.0, stroke = 0.0, focal = .None)` | Use horizontal and vertical radii for an ellipse. Set a focal point inside it to move the highlight independently. |
| `linear_path(path, start, end, stops, stroke = 0.0, transform = .{})` | Apply a linear gradient to a transformed vector path. Returns true when a paint command was recorded. |
| `radial_path(path, center, radii, stops, stroke = 0.0, transform = .{}, focal = .None)` | Apply a radial gradient to a transformed vector path. Returns true when a paint command was recorded. |
| `icon(rect: Rect, path: str, color: u32, stroke: f32)` | Fit a 24 × 24 view box to the bounds. A zero width fills the path. Positive widths draw its outline. |
| `vector(rect: Rect, path: str, fill: u32, stroke: u32, width: f32, view_size: f32)` | Map a square view box with origin at (0, 0) to the bounds. Transparent colors disable each paint independently. Uses even-odd fill followed by round caps and joins for positive stroke widths. |
| `shadow(rect: Rect, color: u32, radius: f32, blur: f32, offset_y: f32, isolated: bool = false)` | Sample a soft falloff on both sides of the rounded edge. For translucent shadows on dark surfaces, pass true to accumulate coverage in a separate layer and apply opacity once. Paint the panel on top. |
| `rotated_image(rect: Rect, path: str, radius: f32, angle: f32)` | Rotate a desktop image clockwise in radians inside a fixed rounded crop. A circular mask keeps the same zoom. |

Corner radii are clamped to half the shorter side. Vector coordinates scale independently along the two axes. To preserve proportions, use a square destination. A path may extend outside its view box. Call `f.scene.clip(rect)` and `f.scene.unclip()` for hard clipping. The drawing methods create no focus or accessibility nodes. Use a named control or a hit target and a corresponding semantic node for interactive artwork.

## Layering gradients

Use a diagonal wash, an off-center highlight and a thin rim for a dimensional surface. Keeping the points in window coordinates lets neighboring shapes share a continuous field of color.

~~~blood
let panel = salty.Rect.new(20.0, 20.0, 220.0, 120.0)
let colors = [salty.GradientStop.new(0.0, 0x112446ff),
              salty.GradientStop.new(0.35, 0x493cbcff),
              salty.GradientStop.new(1.0, 0xe87497ff)]
let light = [salty.GradientStop.new(0.0, 0xfff7c898),
             salty.GradientStop.new(1.0, 0xfff7c800)]
f.linear_gradient(panel, .{ x: 20.0, y: 20.0 }, .{ x: 240.0, y: 140.0 }, colors, 16.0)
f.radial_gradient(panel, panel.center(), .{ x: 128.0, y: 76.0 }, light, 16.0, 0.0,
    .Some(salty.Point { x: 82.0, y: 52.0 }))
f.linear_gradient(panel, .{ x: 20.0, y: 20.0 }, .{ x: 20.0, y: 140.0 }, light, 16.0, 1.5)
~~~

The four custom gradient methods take a slice of 1 to 32 `GradientStop` values with finite, nondecreasing offsets in [0, 1]. Equal offsets place two colors at the same boundary. The first and last colors extend beyond their offsets. A single stop, coincident linear endpoints or a zero radial axis yields a solid shape in the last color. Fully transparent ramps and invalid inputs leave the display list unchanged.

All points and distances use DIPs. `radius` rounds the corners of the destination. `radii` is a `Point` of nonnegative lengths along x and y. For nondegenerate ellipses `focal` must be strictly inside the ellipse and defaults to its center. `stroke` must be nonnegative. A positive width extends half its distance outside the destination on each edge. The graphics backend interpolates colors and alpha, so pixels can vary between platforms.

For a reusable ramp, [Gradient](../src/gradient.blood) accepts linear endpoints, a CSS angle in radians, or a radial center and positive radii. It drops nonfinite offsets, clamps and stably sorts the rest, and retains the first 64. A single stop expands to both endpoints. Use `sample(t)` for a premultiplied linear-light sample, `with_alpha(factor)` to scale opacity, or `rotated(radians, pivot)` to move the geometry. Use `transformed(matrix)` for reflections, skew or nonuniform scale. A transform that collapses a gradient direction or a radial axis yields an empty ramp. Pass `stops()` to the Frame methods only when the normalized count fits their 32-stop limit.

### Gradient paths

Draw custom curves with [VectorPath](../src/path.blood). Positive stroke widths draw round caps and joins. Zero fills the interior with the even-odd rule, so a second nested contour cuts a hole. The transform applies to the path. The gradient stays in window coordinates and the stroke width stays in DIPs. Apply the same transform to the gradient points with `Transform2D.map` when the colors should move with the geometry.

Use `Transform2D.forward_bounds` for the upright rectangle covering all four transformed corners. Map a window clip back with `inverse_bounds` and a pointer with `unmap`. Both reject unstable inverses. For distant paths, `unmap` subtracts the origin before rounding so small pointer movements survive large translations.

For a quad already expanded to include its paint effects, `Transform2D.pixel_bounds(quad, clip, width, height)` returns half-open integer edges in left, top, right, bottom order. Supply a transform into device pixels, a device-space clip and the integer target dimensions. The quad uses pixel centers while the antialiased clip can reach another half pixel. Empty coverage returns four zeros.

~~~blood
let wave = salty.VectorPath.new()
wave.move_to(20.0, 60.0)
wave.cubic_to(.{ x: 80.0, y: 0.0 }, .{ x: 160.0, y: 120.0 }, .{ x: 220.0, y: 60.0 })
let ink = [salty.GradientStop.new(0.0, 0x2244ddff), salty.GradientStop.new(1.0, 0xee3388ff)]
let _ = f.linear_path(wave, .{ x: 20.0, y: 60.0 }, .{ x: 220.0, y: 60.0 }, ink, 4.0)
~~~

### Testing path containment

Build an [Area](../src/area.blood) once from a path and call `contains(point)` in the same coordinates. Open contours close implicitly. Use `.EvenOdd` for nested holes regardless of winding, or `.NonZero` for holes wound in the opposite direction. Inverse rules include points outside the contour bounds. Apply `transformed(matrix)` to test points in the destination coordinate space.

`Area.from_rounded_rect(rect, radii, rule)` takes four radii clockwise from the top left. When adjacent corners overlap, all four shrink in proportion. `rounded_rect()` returns the original rectangle and sanitized radii before that adjustment. A nonidentity transform discards this metadata and keeps the mapped contour. These queries compute geometry only. Painting, event routing and accessibility clipping still use the element tree.

## Path syntax

Pass the contents of an SVG path's `d` attribute. The parser accepts absolute and relative M, L, H, V, C, S, Q, T, A and Z commands, repeated operands, decimals, compact signed numbers and exponents. Quadratics become cubic curves. Elliptical arcs follow [SVG endpoint-to-center conversion](https://www.w3.org/TR/SVG2/implnote.html#ArcImplementationNotes) and are approximated by cubic sections of about 90 degrees or less. Commas and whitespace act as separators. `Frame.vector` accepts repeated separators. Icons and `VectorPath.from_svg` follow Rune shape syntax, allowing one comma between operands and whitespace after a command letter.

`Frame.vector` and `Frame.icon` reject paths longer than 65,536 UTF-8 bytes. Parsing stops on numeric tokens longer than 64 bytes, unsupported command letters, invalid arc flags, incomplete operands and non-finite mapped coordinates. `Frame.vector` keeps complete drawing segments before the error. `Frame.icon` discards the entire invalid path. These path methods do not load XML documents, CSS, external references or animation.

For a reusable shape, `VectorPath.from_svg(d)` keeps complete commands up to the first syntax error. Parse the SVG `viewBox` attribute separately using `parse_view_box`. It returns a rectangle for four finite numbers with positive width and height. Pass the result to `view_box_transform(box, viewport, preserve)` and use that transform with `Frame.draw_path`. The optional `preserve` string takes the SVG `preserveAspectRatio` attribute and defaults to `xMidYMid meet`. Apply a viewport clip separately for `slice`. Invalid transform geometry yields the identity.

When the destination size comes from an SVG root, `resolve_root_viewport(width, height, parse_view_box(view_box))` accepts the raw width and height strings. Pass an empty string for a missing side. With a viewBox, a single absolute dimension determines the other by aspect ratio. Explicit percentages use the corresponding viewBox dimension, falling back to 100 CSS pixels without a viewBox. Nonpositive dimensions return `.None`.

Use `Transform2D.from_svg` for a separate SVG transform attribute. It supports matrix, translation, scaling, rotation around an optional pivot and both skew axes. For a path within a viewport, pass `local.then(view_box_transform(box, viewport))` to `Frame.draw_path`. A malformed numeric argument or non-finite composition resets the transform to identity. An unterminated operation preserves preceding operations.

## Images and ownership

Image requests are resolved synchronously on the window thread at presentation. Relative paths use the process working directory. Use application-controlled asset paths and keep that directory stable. The graphics provider can read a supplied path through the OS decoder. A scene contains that path, so replay on another machine requires the same assets.

On [Windows](../native/premium_win.inc), WIC decodes the first PNG or JPEG frame into premultiplied BGRA pixels. Direct2D uploads them at 96 DPI and maps pixels to logical bounds with a centered cover transform. The decoder and temporary pixel buffer are released after upload. The original file can be renamed while the window remains open. There is no EXIF orientation pass.

Each Windows render target caches decoded bitmap brushes by exact UTF-8 path in a dynamic table starting at 32 slots and growing up to 1,024 entries while keeping decoded pixels within a 96 MiB budget. Least recently used entries are evicted before allocating decoded pixels or uploading a replacement bitmap, so resident cached bitmaps stay within 96 MiB (excluding temporary decoding buffers and driver allocations). An individual frame must fit this budget and the render target's maximum bitmap dimensions.

A target tracks up to 16 image directories. Each slot uses at most two `FindFirstChangeNotificationW` handles, for the files and for renames of the directory in its parent. Each handle is polled once per active frame at most. The cache rechecks directory identity on parent notifications and every 500 ms during drawing, or each active frame when a parent watch is unavailable. Replacing the directory triggers a reload even if a replacement file has the same timestamps and size.

Changed directories trigger checks of last-write time, creation time and byte size on the next draw of each image. Unwatched entries fall back to checking once per active frame. A missing or unreadable file retains the cached bitmap and retries on later draws. When a changed file can be inspected, its old bitmap is evicted before decoding the replacement. Removing the last entry for a directory frees its watch slot. Hardware handoff drops bitmaps and their watches while keeping the WIC factory. Target teardown releases all remaining handles, brushes, cache keys, the factory and the window property.

[Linux](../native/premium_linux.inc) uses GdkPixbuf and Cairo, and [macOS](../native/premium_mac.inc) uses NSImage and Core Graphics. The decoder limits and cache policies differ. The Windows pixel test below covers Windows only.

## Native contract

Save `let start = f.scene.len()` before drawing a group and call `f.scene.fade_from(start, alpha)` afterward. Balance clips inside the group. The group composites once, preserving occlusion between its children. Hit regions stay active, so draw outgoing controls on a detached frame. For geometry driven by an input, use `f.animate_rect_since(key, property, target, curve, event.time_ns)` to retarget all four components from one timestamp.

Use `f.scene.clip_rounded_from(start, bounds, radius)` after painting a card's background and children. It applies one rounded mask to the whole group, including strokes, glows and shadows. Draw any exterior shadow before saving the start index. The radius clamps to half the shorter side. A nested mask or fade must close within the same group. The operation changes paint only.

To scale a card and its contents together, use `f.scene.fade_from(start, alpha, scale, card.center())`. The transform changes paint only. To retire controls during a fade, call `let layer = f.begin_passive()`, paint through `layer` and finish with `f.end_passive(mut layer)` before using the original frame again. The pair transfers the display list and resolved label metrics back to the window. Targets, accessibility nodes and motion declarations in the temporary frame stay separate.

`f.scene.tracked_text(rect, text, size, color, weight, spacing)` sets absolute letter spacing in DIPs on a single display line. Use a box wide enough for the result. Editable text and fitted labels still use the window font's metrics.

Kind 14 borrows exactly `4*a*b` bytes of premultiplied BGRA8, top row first, for one call. The dimensions `a,b` are each 1 through 4096. `Raster.push` accepts straight `0xRRGGBBAA` samples. The scene copies the completed raster for each draw. Each host owns and releases any resources it creates. For large repeated images prefer the cached file path. Kind 15 uses the same UTF-8 file and ownership rules as kind 1. Arguments `a,b` hold f32 position bits from 0 through 1 and `width` holds zoom from 1 through 64. The mask stays fixed. File paths are for the desktop hosts.

Kind 1 uses `width` for the rotation in radians. Arguments `a` and `b` hold the f32 bits of the crop footprint width and height in DIPs. Zero values use the original rectangle. Kinds 9 and 10 begin and end a nested opacity group with no byte payload. The scene passes the same unit opacity in `width`, pivot in `x,y` and positive scale in `w` at each end. Hosts own the temporary layers and restore the parent transform on pop. These groups share the current clip. Kind 11 borrows UTF-8 text for one call, with RGBA in `a`, weight in `b`, font size in `radius` and signed spacing in `width`. The desktop and Canvas hosts draw the line synchronously.

Kinds 12 and 13 delimit a rounded mask. Both carry identical bounds in `x,y,w,h` and a corner radius in DIPs, with unit opacity, no bytes and no transfer of ownership. The host owns the temporary graphics resources and restores the previous clip at the end of the group. On Windows, Direct2D retains its geometric mask through the layer operation. The host releases its geometry and layer references after pushing the layer.

`sui_render_premium(hwnd, kind, x, y, w, h, bytes, n, a, b, radius, width)` receives a borrowed byte slice for one call on the window thread. Kinds 1, 2, 3 and 4 select an image, a horizontal gradient, a vertical gradient and a vector respectively. Images carry the UTF-8 path. Gradients use colors a and b. Vectors use a for fill, b for stroke and width for stroke width. [The shared reader](../native/path_stream.h) consumes a one-byte M, L, C or Z tag followed by 2, 2, 6 or 0 little-endian, unaligned f32 values in absolute DIPs. No native callback retains the borrowed slice. Shadows use existing rounded fills.

Kinds 5 and 6 select custom linear and radial gradients. The scene copies six little-endian unaligned f32 values for start, end and a reserved point (linear) or center, radii and focus (radial). Each point uses x then y. The remaining bytes contain 2 to 34 pairs of f32 offset and u32 RGBA in little-endian order. BLOOD inserts missing endpoints at 0 and 1 before dispatch. The slice length implies the count. The total ranges from 40 to 296 bytes. `a` and `b` are unused. The command stores the clamped corner radius and centered stroke width. Direct2D, Cairo and Core Graphics release their brushes and gradients after use. [Canvas](../web/canvas.mjs) decodes the stream immediately. Mobile hosts still reject premium paint commands.

Kinds 7 and 8 fill or stroke a vector path with the corresponding linear or radial gradient. `a` contains the gradient prefix length in bytes (40 to 296), `b` is unused, and the remaining bytes follow the kind 4 vector format. All bytes belong to the scene through presentation. The decoder validates the prefix before submitting paint. Only the Canvas host uses an extra window-sized temporary surface for elliptically shaded path strokes, preserving uniform stroke thickness.

The Windows surface owns one round stroke style and one compiled geometry for repeated paths of up to 256 encoded bytes. It copies the key, compares all bytes, and releases both resources before changing factories or destroying the surface. Longer contours are compiled and released within the call.

## Reproduce the checks

From the repository root on Windows x64, use the [verified compiler](toolchain.md), Python 3 and Windows PowerShell with System.Drawing.

~~~powershell
$blood = & .\tools\toolchain\install.ps1
& $blood test
python -B .\tests\premium\verify.py --compiler $blood
~~~

[Headless cases](../tests/premium_tests.blood) cover transformed coordinates, arcs, smooth control reflection, signed and unsigned operands, malformed input rollback, color direction, radius clamping and bounded shadow commands. The [isolated verifier](../tests/premium/verify.py) builds temporary packages. Use `--mode pixels` for the [window probe](../tests/premium/windows.py) or `--mode timings` for headless measurements alone.

Additional gradient tests check arena ownership, position order, endpoint padding, duplicate offsets, the stop limit, transform rollback and solid fallbacks. The Windows probe samples a diagonal ramp, an ellipse, an offset focal point, a rounded outline, a gradient polygon with a cutout and a gradient line before and after a repaint. The [browser probe](../web/browser_test.mjs) checks a separate Canvas for focal position, clipping and uniform stroke thickness. Linux and macOS gradient pixels remain unverified.

On Windows 11 build 26300 at 1×, both default and software Direct2D run the pixel and cache probes. `paint_probe` checks a Unicode PNG path and a JPEG, rounded corners, centered crops, both gradient directions, a filled triangle, a stroked line, shadow falloff, a missing image, replay after renaming both sources and a clean process exit. `cache_probe` checks in-place overwrite reload, directory replacement and subsequent edits, retention when a cached path disappears, holding 48 unique images within budget without 32-slot thrashing, cycling 128 MiB of unique 2048x2048 images through the 96 MiB LRU budget across three rounds, the exact six remaining residents after the eight sources are moved, text-cache invalidation messages and minimize/restore survival without fatal exit. Color management, every DPI and multi-hour driver soak remain unverified.

### Recording cost

The [profile](../tests/premium/profile.blood.in) draws the Atlas logo, back arrow, forward arrow and six cubic hearts into a cleared scene. Each process warms 128 frames before timing 10,000 frames with `std.perf.now_ns()`. The verifier alternates the order of the two binaries over eight pairs. The general variant removes the one- and two-digit unsigned integer shortcut from a temporary source copy. All other number forms use the general parser in both variants.

The [raw per-run counters and percentiles](../tests/premium/path-timings.tsv) were collected on an AMD Ryzen 9 7940HS under Windows 11 build 26300 with BLOOD 0.0.25 and Clang 23.1.6. The first sample used an isolated checkout copy. The second repeated the measurement with the verifier. Each cell gives the median of eight per-process percentiles in microseconds for nine recorded paths.

| Sample | General p50 | Digits p50 | General p95 | Digits p95 |
| --- | ---: | ---: | ---: | ---: |
| Initial | 3.50 | 3.00 | 4.20 | 3.60 |
| Recheck | 2.30 | 1.60 | 4.20 | 3.00 |

Both variants recorded zero BLOOD heap allocations, allocated bytes and buffer copies after warmup across this workload. Process timing varied and one recheck pair had a higher median with the shortcut. The measurement excludes the OS, Direct2D allocations, native path construction, decoding, presentation and event handling. It supports only the decision to keep the numeric shortcut for this path workload.
