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
  The algorithm handles a single line stretched across the cross axis. It does not
  implement wrapping, intrinsic measurement, baselines or full CSS track sizing.
* `visible_rows` returns a half-open range, clamped offset and symmetric overscan.
  Use `visible_rows_at` and retain the returned `origin` as f64 to preserve single
  pixels in large documents. Subtract it before narrowing a relative coordinate
  to f32. A zero-sized viewport or nonpositive row height draws no rows.
  [RowHeights](row_heights.md) indexes variable measurements in fixed row order.
* To nest scrolling containers, pass `scroll_axis` the current offset, signed movement,
  content extent and viewport extent. Store the returned offset, then pass its
  `remainder` to the parent.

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
