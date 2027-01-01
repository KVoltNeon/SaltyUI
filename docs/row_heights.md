# Variable-height lists

For a measured column of controls with built-in wheel, keyboard, anchoring and a scrollbar, see [El.scroll](element-scroll.md). Use this lower-level index when painting a subset of a large collection.

For a large El list with known heights, retain the index in your application and
pass it to `f.virtual_row_heights("Events", rows) { i => salty.text("Event $i") }`.
Give the column a height or use `.grow()`. Include section headers in the index
and return their elements at the corresponding indices. Use stable names when
items can move. Construction covers the window height plus neighboring rows,
so short panes may build extra rows. Zero-height entries skip the builder.
The supplied heights control layout. The application must update them when
content changes. Automatic measurement and sticky section headers are pending.

Use `RowHeights.from_estimates(count, uniform, estimate)` to seed the index from
an optional height per row. Missing values and values outside (0, 1000000]
use the uniform fallback. Finite uniform estimates and grid dimensions have a
minimum of one DIP. Nonfinite grid dimensions also use one DIP. A valid fractional per-item estimate keeps its supplied value.
Keep the index across frames to preserve measurements.

Keep a `salty.RowHeights` index next to the application's scroll position.
Use one index per stable row order. Initialize it with the row count and an
estimated logical height. Replace estimates as the application measures rows.

```blood
let rows = salty.RowHeights.new(1000000, 36.0)
let origin: f64 = 32400000.375
let viewport: f32 = 480.0
let saved = rows.anchor(origin, viewport)
let changed = rows.set(42, 40.5)
if changed {
    if saved is .Some(anchor) {
        origin = rows.restore(anchor, viewport, .Absolute)
    }
}
let range = rows.visible(origin, viewport, 1, 64.0)
```

The query expands the viewport by 64 logical pixels at each end, finds the rows
intersecting that interval, then adds one row on each side where available.
The last argument is optional. Pass zero for both margins to find just the
visible interval. The returned `RowRange` uses an exclusive end. The clamped
`origin` stays at the viewport top regardless of these margins.

For painting, compute the first local position in double precision and advance by
each row's measured height. Use stable application keys for identity. Clip and
intersect hit targets with the viewport before registering them.

```blood
frame.scene.clip(bounds)
let y = rows.top(range.first) - range.origin
for index in range.first..range.end {
    let h = rows.height(index)
    if h > 0.0 {
        let rect = salty.Rect.new(bounds.x, bounds.y + y.to_f32(), bounds.w, h)
        frame.scene.text(rect, "Row $index", 14.0, 0x172635ff, 400)
        y += h.to_f64()
    }
}
frame.scene.unclip()
```

## Scrolling and updates

* `RowHeights.from_heights(heights)` builds an index in O(n) time from measured
  heights. Nonpositive or nonfinite values become zero.
* `splice(start, remove, insert)` replaces `[start..start+remove)` with `insert`.
  Replacing k heights without changing the row count takes O(k + log n) time
  and reuses the tree. A change in length rebuilds the index in O(n) time,
  retaining unchanged measurements. An invalid range returns false without
  modifying the index.
* `reorder(source_indices)` rebuilds the index by mapping each new position `i`
  to old index `source_indices[i]` in O(n) time. Out-of-range source indices
  return false without modifying the index.
* `RowAnchor.remap(index, preserve_end)` relocates a captured anchor to its new
  index after a splice or reorder. It clears tail-follow state by default so a
  reordered tail item stays tracked; pass `preserve_end = true` to keep tail
  anchoring across appends.
* `set(index, height)` returns false for a missing row, negative value, infinity
  or NaN and leaves the index unchanged. A height of zero collapses a row.
  Nonpositive or nonfinite initial estimates become zero.
* `anchor(origin, viewport)` returns the top row and its inset, or `.None` if
  the viewport or content is empty. Capture it before a batch of updates and
  call `restore` once after the batch. `.Absolute` keeps the pixel inset up to
  the new row height. `.Proportional` preserves the fraction of the row scrolled
  past. `.FollowEnd` preserves the tail when previously at the bottom and uses
  absolute anchoring elsewhere. If the anchored row collapses, the following
  row occupies its position, subject to the scroll limit.
* `reveal(index, origin, viewport)` returns a new origin that exposes the row.
  A row taller than the viewport aligns its top. Missing or collapsed rows
  keep the old origin clamped to the current extent.
* A nonfinite offset resets to zero. An empty, collapsed or invalid viewport
  gives an empty range. Zero-height rows may occur inside a range. Skip them
  during painting. `top(len())` and `total()` both give the full content height.

## Cost and scope

Construction takes O(n) time. The dense sum tree holds two double-precision
values per leaf, rounded up to a power of two leaves. One million rows use
16 MiB of numeric storage. No row elements are allocated by this index.
Updates, prefix lookups, range queries, anchor operations and reveal take
O(log n) time. Individual heights and total height take O(1). Rendering a range
using the incremental position above takes O(log n + k) for k row indices.
Long runs of collapsed rows inside an interval still count toward k.

Keep absolute offsets in `f64` and convert only local differences to `f32`.
The `RowRange.offset` field is a lower-precision projection. Row dimensions are
individual `f32` values. Use `splice`, `reorder` and `RowAnchor.remap` together
with stable application keys when inserting, deleting or reordering rows. This
implementation does not schedule measurement, own row entities or infer padding.

[Source](../src/row_heights.blood) and [tests](../tests/layout/row_heights_tests.blood)
cover exact edges, a linear reference scan after repeated updates, rejection
of invalid measurements, overscan, scroll anchoring, splice, reorder and a
million rows.

```sh
blood test tests/layout/row_heights_tests.blood --engine native --release
```

## Sectioned grids

Use `f.virtual_grid_sections("Catalog", sections, .{ cell_w: 96.0 }, 48.0)` with a builder
taking `GridSectionItem`. Return a full-width element for `.Header(section)`
and a cell for `.Tile { section, index }`. Each `GridSection` supplies a tile
`count` and optional `header_height`. An empty section keeps its header.
The last partial row retains its column widths. Each new section begins on a
fresh line. The grid scans sections and builds only the window plus one cell
height of overscan on each side. Set `cols` to lock the count, or let the available width
and optional horizontal `gap` determine it. Set `viewport_width` for a narrower
pane. Sticky section headers remain open.
