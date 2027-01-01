# Scroll a measured column

Give a vertical `col()` a human-readable name and call `.scroll()`. Use it as the window root, give it a fixed `.h(...)`, or use `.grow()` to share the space left by a header and footer. Name each row by its stable data ID. Labels and buttons inside different rows can reuse names.

~~~blood
@derive(Copy, std.Json)
priv enum Action { Open(u64) }

priv fn notes() -> salty.El {
    let list = salty.col().named("Notes").gap(8.0).scroll(.{ follow_end: true })
    for id in 1..6 {
        list.push(salty.col().named("note-$id")
            .child(salty.control(salty.View.body("copy","Read the trail report for day $id.")))
            .child(salty.text("Open").h(36.0).named("open").press("Open day $id",Action.Open(id))))
    }
    move list
}
~~~

Call `f.show_actions<Action>(notes())` in `Application.view`. In `event`, handle `f.action<Action>(e)` and return `.Quiet` for unhandled input. The frame routes scrolling after application handlers. No offset, extent or drag state is needed in the model.

## Sticky section headers

Use `.sticky_top()` on a header in a scrolling column. A header in an inner column stays at the top until the bottom of its section pushes it away. A direct child of the scroll owner stays up for the rest of the list. Use a fill to hide the rows moving underneath.

~~~blood
let section = salty.col().named("day-1")
    .child(salty.text("Day 1").h(32.0).fill(0x203044ff).color(0xffffffff).sticky_top())
    .child(salty.text("Trail report").h(120.0))
let list = salty.col().named("Notes").scroll().child(move section)
    .child(salty.text("Day 2").h(240.0))
let _ = f.show(move list)
~~~

An optional inset in DIPs, such as `.sticky_top(4.0)`, leaves space above the header. Use `.sticky_top_showing(20.0)` to let the header scroll away until only its last 20 DIPs remain visible. The strip follows height changes on the same frame. Drawing, hit testing and accessible bounds move together. The header keeps its place in layout and Tab order. A covered row cannot receive a click through the header. Wheel input still scrolls the list.

Use `.sticky_bottom(6.0)` on a footer to keep its bottom edge 6 DIPs above the viewport bottom. The start of its section pushes it down. Keyboard and named row reveal reserve space above the footer.

Add `.stuck_shadow(.{ y:1.0,color:0x00000040 })` for a divider that fades in over the first 8 DIPs of shift. Multiple outer shadows stack in declaration order. Use `.stuck_reveal(8.0)` on a child to fade just that child in as its parent sticks. A shift of 4 DIPs gives half opacity.

Use one flowing header or footer per measured column. Multiple sections can each have one. A header outside a scroller has no effect. Direct virtual rows, absolute headers, horizontal pinning and inset sticky shadows are outside this scope.

## Large lists of fixed-height rows

Use `Frame.virtual_rows` inside `view` when every entry has the same height. The callback receives a zero-based index and can read application data. Return one `El` per call.

~~~blood
let notes = f.virtual_rows("Notes",1000,40.0) { i =>
    salty.text("Open day $i").named("note-$i").press("Open day $i",Action.Open(i))
}
let _ = f.show_actions<Action>(move notes)
~~~

The list owns its scroll behavior. Give it a window-unique name. Use `.grow()` or `.h(...)` inside another column. Put spacing and disclosures inside each row. The builder sets the row height and gives unnamed rows an index name.

For reorderable data, name each row by its stable data ID. At rest, a focused row keeps its key and is revealed after a move within the built range. If the item leaves that range, the list takes focus. Wheel and drag input take priority.

The range uses the window height before layout, so a shorter pane can build extra rows. At 320 DIPs tall, the example builds eight rows and one neighbor on the first paint. Spacers preserve all 40,000 DIPs of scroll travel. Wheel, thumb and page movement update the range. Only mounted rows have paths. Tab can reach an adjacent row through the extra row on each side. Use a measured column for arbitrary focus jumps, skipped runs of noninteractive rows, variable heights, keyed anchoring or following the end.

The pane keeps spacer heights, scroll destinations and the visible origin in double precision. It subtracts the origin before drawing each row. `ScrollInfo` remains a single-precision snapshot, so a very long list can show the same numeric offset for several small moves. Use row IDs for actions. [Virtual list](../tests/element_scroll_tests.blood) and [table](../tests/table_tests.blood) tests check End, fractional clipping, precise wheel input and navigation on generated data through 4,294,967,291 rows.

## Tables and trees

Use `Frame.table` or `Frame.tree` when rows share a selection cursor. Both build visible rows through the fixed-height list. Give each collection a stable name. Each row ID must be positive and unique within its collection. Reuse the same ID across sorting and scrolling. See the [packaged outline and table](../tests/consumer/recipes.blood.in).

For a table, keep `Table.new(name,move columns)` and pass the available width and row count to `f.table`. The index callback returns a stable row ID. The cell callback receives row and column IDs. Pass the same count and index mapping to `table.handle`. Apply a `.Sort` reply to the app's order before repainting. The header stays fixed and can still sort an empty table. Row materialization is bounded by the viewport. Remapping an anchor after an arbitrary reorder can scan the ID callback, so keep it inexpensive.

Use `table.select(id)` to set a single selection and Shift anchor without scrolling. Use `table.reveal(id,count,id_at)` to select a stable ID and scroll it into view. A queued reveal follows the ID through a reorder before paint. If the ID disappears, the current scroll position is preserved within the new bounds. A missing ID returns false and leaves selection unchanged. The lookup tries the cursor index and its reverse before scanning the rows.

Use `table.clear_selection()` to keep the cursor and Shift anchor, or `table.reset_selection()` to clear all three. With `table.clear_anchor()` the next Shift gesture starts a new range. Use `table.clear_cursor()` to drop only the keyboard cursor.

Use `table.move_column(from,to)` to move between zero-based visible slots. Hidden columns keep their order among the remaining columns. Invalid slots leave the order unchanged.

Save the optional resize override with `table.column_width(id)`. Restore it with `table.set_column_width(id,width)` even while hidden. Layout clamps the override to the track bounds. Use `table.reset_column_width(id)` to return to the declared width. Divider range actions work independently of keyboard resizing. Each step transfers up to 16 DIPs between the visible neighbors while respecting both tracks.

For a tree, add parents before their children with `tree.add(id,label,parent)`. Omit the parent at the root. Use `tree.reveal(id)` to expand ancestors and bring a node into view. Mount `f.tree(tree,action,theme)`. Route events through `tree.handle(e,f,mut out)`. The owner is a single keyboard stop. Both models expose `selection.cursor` and `selection.selected`. Treat `.Open(id)` as a request to open the item.

Page Up and Page Down use the allocated body height, leaving one row of context. A clipped table or tree scrolls the cursor into the visible body. If the last row disappears before a queued End paints, the reveal stops at the new tail. Painting does not edit the app's selection. Home and End skip a lookup of the old cursor. Extending a selection or navigating from a missing ID can still scan all rows.

The cursor and accessible selection update immediately. With reduced motion, row colors and newly expanded children can fade for up to 180 ms. A [tree](../tests/tree_tests.blood) repainted at the same timestamp as its previous paint starts a new fade at zero elapsed time. A quick reversal keeps the unfinished fades. Closing children lose their actions at once.

After a keyboard collapse, the tree holds each closing gap for 150 ms. The first paint at or beyond that deadline advances the spring by the full frame interval. With reduced motion the gap closes at that paint. To compare intermediate positions, replay the same frame times as well as the same events, including any paint immediately before dispatch.

A [tree](../tests/tree_tests.blood) remembers the pressed child's ID while the branch is closed. The departing child keeps its hover wash under the pointer during the fade, with no hit target. Reopening the branch and releasing over the same live child selects it. Releasing over a replacement or while the child is absent does nothing. Explicit cancellation ends the press. A [table](../tests/table_tests.blood) cancels a press when the row disappears. Both controls cancel a press when a mounted row changes logical position.

Two clicks on a row or column divider must start within 500 ms and four DIPs on each axis. A drag outside that distance or a press lasting over 500 ms breaks the pair.

During tree collapse, `Frame.hit` and hover follow live rows at their displayed positions. A row displaced by more than half a DIP still blocks new presses. Inspection reports `blocked` and a scripted click returns `Occluded`. Closing rows have no target. With normal motion, reopening a row mid-fade preserves its opacity and velocity. Wheel input still reaches the tree over closing and displaced rows.

When a moving sibling crosses a stationary pointer, the [tree highlight](../tests/tree_tests.blood) stays on the previous live row for that paint. The next paint shows the transition from the crossing time. Hit testing already uses the new position. A [table header](../tests/table_tests.blood) can fade when a divider hits its resize limit, including with reduced motion. Reentering the header interrupts the fade.

After a pointer click, navigating rows keeps the focus on the pane and moves the row cursor. Tab restores the outer keyboard outline. Wheel coordinates route the scroll without moving the last observed pointer or starting hover. After a wheel scroll, a stationary pointer waits 100 ms before lighting a different row. Moving the pointer or clicking uses the current row immediately. See the [row interaction tests](../tests/row_paint_tests.blood).

At a fractional scroll offset the accessible bounds of a partially visible row or cell can be slightly smaller than its painted area. The [accessibility clip](../tests/table_tests.blood) rounds the viewport in content coordinates to 1/32 DIP. Painting and hit testing keep their displayed positions.

## Reading position

- By default, `anchor` is true. Away from the top, inserting or resizing rows above the first visible keyed row preserves its inset in DIPs. If the row disappears, the next surviving visible key keeps its screen position where possible. The top stays at zero on prepends. Use `.scroll(.{ anchor: false })` to keep the numeric offset instead.
- Use `.scroll(.{ maintain_visible_content_position: .Some(.{ autoscroll_to_bottom_threshold: .Some(20.0),animated: true }) })` to preserve prepends even at zero and follow new content within 20 DIPs of the end. The default `animate_above` threshold is 120 DIPs. Apply `.no_scroll_anchor()` to exclude a row or disable anchoring on the viewport.
- `follow_end` defaults to false. Setting it to true starts at the bottom and follows appends while at the end. Scrolling up detaches. Returning to the end resumes following. Direct input wins over automatic repositioning.
- For an initial position or a newly added row, set `.scroll(.{ reveal: "note-4" })`. Changing this name reveals the row once. A wheel or drag takes priority over this layout option.
- For a toolbar action or shortcut in `event`, call `out.send(.RevealRow(f.path(["Notes","note-4"])))`. Each command reveals a mounted direct row using the next paint's measurements. Repeating the same command works. A missing row or active thumb drag ignores the command.
- To focus a control in a clipped row, send `out.send(.Focus(f.path(["Notes","note-4","open"])))` in `event` or call `f.request_focus(key)` before drawing the list. Requesting an already focused live control returns false.
- A wheel, navigation key, pointer press or focus change can supersede an earlier jump in the same list before paint. Commands run in order. Sending `Focus` after `RevealRow` shows the focused control. In the reverse order, the list takes focus if the jump hides that control.
- After commit, `f.scroll_info(f.path(["Notes"]))` returns optional `ScrollInfo`. Read `viewport`, `content`, `offset`, the thumb hit rectangle `thumb` and the maximum `limit()` in DIPs. The viewport excludes padding and includes a reserved 12 DIP scrollbar gutter. A rejected paint preserves the previous committed geometry.
- Use `.scroll(.{ min_thumb: 30.0, device_pixels: 2.0 })` for a 30 DIP minimum thumb and snapping at 2×. By default the minimum is 22 DIPs and snapping is off. A positive scale rounds the length and truncates the position in device pixels, advancing the first fractional movement to one pixel. A press on either end of the thumb starts a drag.
- A track click pages 90% of the viewport toward the pointer. Holding repeats after 300 ms and every 60 ms thereafter while the pointer stays beyond the thumb in the original direction. Hold Shift on Windows or Alt elsewhere to center the thumb at the pointer and drag. When the track shrinks below the minimum thumb length or overflow falls to half a DIP or less, the pane hides the thumb and releases capture.
- For a custom track with a known row pitch, `page_step(600.0,276.0)` returns `.Some(621.0)`. `page_offset` clamps the result and falls back to linear paging when one row cannot fit. `steer_drag` takes elapsed seconds and preserves fine nudges after a 100 ms pause. These headless helpers do not infer pitch from the rows of a measured column.
- For a table or tree clipped at the bottom, `viewport` keeps the allocated geometry. Use `limit()` to get the reachable offset. For example, eight 28 DIP rows in a 300 DIP body with only its top 100 DIPs visible have 224 DIPs of content and a 124 DIP limit. A remounted row can have a new input key. Resolve it again from its data ID before checking hits or focus.

## Input and limits

A wheel notch moves 80 DIPs. Tables and trees ease a notch over 200 ms at scale 1. Longer moves shorten the duration down to 100 ms at 480 device pixels. A second notch starts from the current position and velocity, even when the direction changes. Ordinary scrolling columns keep their existing easing.

Table and tree captions align their baseline within each line before the row moves. During fast notched scrolling, captions and the cursor outline align to whole device pixels. Alignment starts at 320 pixels per second and returns to fractional positions below 200 pixels per second. Row boundaries, pointer hits and accessible bounds retain their original positions.

For snapping, set `.scroll_snap_type(.Mandatory)` or `.scroll_snap_type(.Proximity)` on a measured column. Mark direct rows with `.scroll_snap_align(.Start)`, `.Center` or `.End`. Add `.scroll_snap_stop(.Always)` to stop a step at that row. Mandatory snapping accumulates partial notches. Precise input settles from its last position on paint because wheel packets carry no gesture end phase.

Without snapping, precise input, fractional deltas below one notch and thumb drags move directly. Before a paint, successive precise events accumulate from the last direct position. A precise event cancels a pending glide without jumping to its destination. Reduced motion settles immediately.

A timed wheel gesture near a shared edge stays with its first scrolling pane while the pointer remains less than 10 DIPs from the start and events arrive at most 500 ms apart. Once the pane has moved, reaching its edge keeps the same owner until the gesture ends. An initial wheel event that cannot move the pane never claims it. Changing focus, swapping panes or opening a popup ends that gesture. Untimed events use the current hit.

Click the track to page. Hold Shift on Windows or Alt elsewhere while clicking the track to jump to the pointer. Release a drag outside the list or press Escape to stop dragging.

Tab and Shift Tab reveal the next eligible control, including rows outside the viewport. A control inside the viewport rectangle but entirely hidden by a guarded corner is skipped. Inset small targets from rounded edges so keyboard access stays consistent as the list moves.

An enabled editor reached by Tab or `request_focus` accepts text, paste and composition before the next paint. During composition, Tab leaves the pending text with its editor. Press Tab after committing to move on. Only visible controls receive pointer hits and accessible actions. Give `Field.handle` the event before handling shortcuts.

Use `.key_scroll(salty.KeyScroll.new().line(24.0).page_overlap(32.0))` on a scrolling column to move 24 DIPs per arrow press and keep 32 DIPs visible between pages. Add `.glide(.Some(.Tween { seconds:0.15,easing:.EaseOut }))` to the key settings for animated steps on a measured list. Repeated presses accumulate at the destination. Reduced motion jumps immediately. The last call to `.page_fraction(...)` or `.page_overlap(...)` wins.

By default, with focus inside a list, arrows move 40 DIPs, Page Up and Page Down move 90% of the viewport, and Home and End jump to the edges. Space pages when the list itself has focus. Page Up, Page Down, Home and End prefer the overflowing list that contains focus, then the list under the pointer, then the first overflowing list. A keyboard step interrupts wheel motion at its current position. Button activation, editors, sliders and segmented choices keep their own keys. An open modal shields background lists.

Children keep their measured heights. A direct child's grow share does not stretch it vertically. Use `control(View.body(...))` for wrapped text. Keep gaps nonnegative. Put fixed layers outside the list, bind actions to children, and use sibling lists for independent panes. Nested scroll owners and absolute direct children reject the paint. A measured column lays out every row. [RowHeights](row_heights.md) supports custom variable-height virtualization.

[Source](../src/element_scroll.blood) · [Headless tests](../tests/element_scroll_tests.blood)

~~~sh
blood test tests/element_scroll_tests.blood --engine vm
~~~
