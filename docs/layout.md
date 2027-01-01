# Layout and interaction

Use logical pixels and nonzero stable IDs. Build child rectangles from the parent on
each paint. A rectangle contains its left and top boundaries and excludes the far edges.
Keep application state and pointer state outside the transient layout.

```blood
let content = salty.inset(frame.bounds, 12.0)
let items: Vec<salty.FlexItem> = [
    salty.FlexItem.fixed(160.0),
    salty.FlexItem.new(320.0, 1.0, 120.0, 2048.0),
]
let panes = salty.flex_row(content, 8.0, items)
let table = panes[1]
// Keep the application scroll position in f64.
let range = salty.visible_rows_at(1000000, 24.0, scroll, table.h, 1)
frame.scene.clip(table)
for row in range.first..range.end {
    let y = table.y + (row.to_f64() * 24.0 - range.origin).to_f32()
    let box = salty.Rect.new(table.x, y, table.w, 24.0)
    frame.scene.text(box, "Row $row", 14.0, 0x172635ff, 400)
}
frame.scene.unclip()
```

## Sizing

* `inset` consumes equal padding on all edges and clamps it to half the dimension.
  `grid_cell` divides the bounds into equal tracks. Indices start at zero.
* `flex_row` and `flex_column` take a gap and a vector of items. Positive free space
  uses grow weights. Shrink weights multiply the original basis. Items at a limit freeze
  and remaining space is redistributed. Minimums can overflow. Apply an explicit clip.
  Each call handles a single line stretched across the cross axis. For wrapping
  measured children, use `wrap_rows` below.
* `visible_rows` returns a half-open range, clamped offset and symmetric overscan.
  Use `visible_rows_at` and retain the returned `origin` as f64 to preserve single
  pixels in large documents. Subtract it before narrowing a relative coordinate
  to f32. A zero-sized viewport or nonpositive row height draws no rows.
  Both functions accept a final optional gap between rows. A viewport wholly
  inside a gap has an empty range before overscan. The last row has no trailing gap.
  [RowHeights](row_heights.md) indexes variable measurements in fixed row order.
* To nest scrolling containers, pass `scroll_axis` the current offset, signed movement,
  content extent and viewport extent. Store the returned offset, then pass its
  `remainder` to the parent.

## Responsive cards and tracks

[Composition helpers](../src/composition.blood) are pure and work in logical pixels.
Use `ResponsiveGrid` to fit equal cards without allocating per item. It chooses the
largest column count that fits a target minimum width, accounting for gaps. The
count never exceeds the item count or an optional nonzero column cap. A narrow
parent still gets a single column. Zero items or an empty parent yield no cells.
A nonpositive or nonfinite minimum removes the width constraint.

```blood
let cards = salty.ResponsiveGrid.new(content, 7, 152.0, 12.0, 4)
for i in 0..7u64 {
    let cell = cards.cell(i)
    frame.scene.fill(cell, 0x20232cff, 12.0)
}
```

The public `columns` and `rows` describe equal tracks filling the parent.
Indices run left to right, then down. A partial final row leaves unused cells
empty. An out-of-range index returns an empty rectangle.

For mixed sizes, give `Grid.new` independent column and row tracks followed by
horizontal and vertical gaps. Both gaps default to zero. Each axis supports three
track constructors.

| Constructor | Size rule |
| --- | --- |
| `Track.fixed(length)` | Reserve this many DIPs. |
| `Track.fr(weight)` | Take a weighted fraction of the available space. |
| `Track.minmax(minimum, maximum, weight = 1.0)` | Constrain the entire fraction to a lower and upper size. |

```blood
let grid = salty.Grid.new(content,
    [salty.Track.fixed(72.0), salty.Track.fr(2.0), salty.Track.minmax(140.0, 300.0)],
    [salty.Track.fixed(48.0), salty.Track.fr(1.0)], 12.0, 8.0)
let toolbar = grid.cell(0, 0, 3)
let preview = grid.cell(1, 1)
let inspector = grid.cell(2, 1)
```

`cell(column, row, column_span = 1, row_span = 1)` includes internal gaps.
Oversized spans stop at the last track. Missing indices and zero spans yield
empty rectangles. Solve the axes once per layout, then query cells in constant
time. Each axis needs linear storage and up to quadratic time when successive
constraints bind. Use `ResponsiveGrid` for large uniform grids.

When tracks reach their limits, the others share the remaining length by weight.
If every track reaches a maximum, extra room stays at the trailing edge.
When a parent becomes too narrow, gaps collapse first, then minimums (including
fixed tracks) shrink proportionally. Invalid or negative track inputs and gaps
become zero. A maximum below its minimum is raised to the minimum. Zero weight
keeps the minimum. These rules assume known sizes. Intrinsic content measurement,
baseline alignment and a full CSS grid algorithm remain outside this API.

## Wrapping and floating controls

Measure chips or buttons in advance, then pass `wrap_rows` the available rectangle
and a slice of `WrapItem.new(width, height)`. Items pack in order. An oversized
item shrinks to a single full-width line. Nonpositive or nonfinite item sizes
leave an empty slot at the same index without consuming space.

```blood
let chips = salty.wrap_rows(content,
    [salty.WrapItem.new(110.0, 26.0), salty.WrapItem.new(85.0, 32.0),
     salty.WrapItem.new(136.0, 30.0)], 8.0, 6.0, .Between, .Center)
let menu = salty.popover(frame.bounds, chips.items[0], 190.0, 140.0, .Below, 6.0, .Start)
```

The optional horizontal and vertical gaps default to zero. Horizontal justification
supports `.Start`, `.Center`, `.End` and `.Between`. A single child with `.Between`
stays at the start. Vertical alignment within a line supports `.Start`, `.Center`
and `.End`. Both alignments default to `.Start`. The result carries `items`, `rows`
and the complete content `height`, even when rows extend beyond the parent.
Clip the drawing and pointer targets to the viewport when scrolling.

`popover` returns the chosen `side` and a visible `rect`. Its preferred side can
be `.Above`, `.Below` (default), `.Left` or `.Right`. The default gap is zero
and the default cross-axis alignment is `.Start`. The overlay flips if the
requested side is too small and the opposite side has more room. It clamps the
aligned edge and shrinks to fit the remaining space. A fully occupied side can
produce an empty rectangle. The caller owns paint order, dismissal and focus.

The [composition tests](../tests/layout/composition_tests.blood) cover exact width
thresholds, opposed min/max constraints, narrow bounds, span overflow, wrapping
and flipped overlays. Run `blood test tests/layout/composition_tests.blood --engine native --release`.

## Input

The built-in frame dispatcher uses `Frame.target` and `focus_next` for a flat set of
controls. For nested input use `InputTree.new()` and register a parent before its children
with `tree.add(key, parent, bounds, role)`. Parent zero denotes a root. The call rejects
duplicate, zero or orphaned keys. A disabled subtree does not receive input. A passive
node receives pointer events. A focusable node participates in tab traversal as well.

Hit testing walks in reverse paint order and intersects ancestor clips.
`tree.route(target)` yields the capture path from the root and the bubble path back.
The caller decides when to stop. `tree.action(bindings, focus, key, modifiers)` searches
inside out. The most recent binding at each scope wins. Scope zero means global,
action zero masks the key. Use [Keymap](keymap.md) for chords. Keep IME input separate.

Keep one `PointerState` per pointer. Call `press` with the hit ID and initial position.
`motion` latches a drag once movement reaches the threshold. `release` returns a
clicked ID only when both endpoints match and no drag occurred. Call `cancel` on
focus or capture loss. This helper does not synthesize long press or momentum.

The [layout tests](../tests/layout/layout_tests.blood) include a brute-force range
comparison. The [interaction tests](../tests/layout/input_tests.blood) exercise clipping,
keyboard precedence, focus wrapping, capture, bubbling, cancellation and nested scroll.
Run `blood test tests/layout --engine native --release` with the pinned compiler.
