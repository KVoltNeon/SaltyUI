# Variable-height lists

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
individual `f32` values. Rebuild the index and remap selection by application
key when inserting, deleting or reordering rows. This implementation does not
schedule measurement, own row entities, splice a sequence or infer padding.

[Source](../src/row_heights.blood) and [tests](../tests/layout/row_heights_tests.blood)
cover exact edges, a linear reference scan after repeated updates, rejection
of invalid measurements, overscan, scroll anchoring and a million rows.

```sh
blood test tests/layout/row_heights_tests.blood --engine native --release
```
