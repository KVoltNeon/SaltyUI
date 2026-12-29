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

## Reading position

- By default, `anchor` is true. Away from the top, inserting or resizing rows above the first visible keyed row preserves its inset in DIPs. If the row disappears, the next surviving visible key keeps its screen position where possible. The top stays at zero on prepends. Use `.scroll(.{ anchor: false })` to keep the numeric offset instead.
- `follow_end` defaults to false. Setting it to true starts at the bottom and follows appends while at the end. Scrolling up detaches. Returning to the end resumes following. Direct input wins over automatic repositioning.
- For an initial position or a newly added row, set `.scroll(.{ reveal: "note-4" })`. Changing this name reveals the row once. A wheel or drag takes priority over this layout option.
- For a toolbar action or shortcut in `event`, call `out.send(.RevealRow(f.path(["Notes","note-4"])))`. Each command reveals a mounted direct row using the next paint's measurements. Repeating the same command works. A missing row or active thumb drag ignores the command.
- To focus a control in a clipped row, send `out.send(.Focus(f.path(["Notes","note-4","open"])))` in `event` or call `f.request_focus(key)` before drawing the list. Requesting an already focused live control returns false.
- A wheel, navigation key, pointer press or focus change can supersede an earlier jump in the same list before paint. Commands run in order. Sending `Focus` after `RevealRow` shows the focused control. In the reverse order, the list takes focus if the jump hides that control.
- After commit, `f.scroll_info(f.path(["Notes"]))` returns optional `ScrollInfo`. Read `viewport`, `content`, `offset`, the thumb hit rectangle `thumb` and the maximum `limit()` in DIPs. The viewport excludes padding and includes a reserved 12 DIP scrollbar gutter. A rejected paint preserves the previous committed geometry.

## Input and limits

A wheel notch moves 80 DIPs with the existing scroll easing. Fractional deltas below one notch and thumb drags move directly. Reduced motion settles immediately. Click the track to page. Release a drag outside the list or press Escape to stop dragging.

Tab and Shift Tab reveal the next eligible control, including rows outside the viewport. A control inside the viewport rectangle but entirely hidden by a guarded corner is skipped. Inset small targets from rounded edges so keyboard access stays consistent as the list moves.

An enabled editor reached by Tab or `request_focus` accepts text, paste and composition before the next paint. During composition, Tab leaves the pending text with its editor. Press Tab after committing to move on. Only visible controls receive pointer hits and accessible actions. Give `Field.handle` the event before handling shortcuts.

With focus inside a list, arrows move 40 DIPs, Page Up and Page Down move 90% of the viewport, and Home and End jump to the edges. Space pages when the list itself has focus. Button activation, editors, sliders and segmented choices keep their own keys. An open modal shields background lists.

Children keep their measured heights. A direct child's grow share does not stretch it vertically. Use `control(View.body(...))` for wrapped text. Keep gaps nonnegative. Put fixed layers outside the list, bind actions to children, and use sibling lists for independent panes. Nested scroll owners and absolute direct children reject the paint. This path lays out every row. Use [RowHeights](row_heights.md) for virtualized data.

[Source](../src/element_scroll.blood) · [Headless tests](../tests/element_scroll_tests.blood)

~~~sh
blood test tests/element_scroll_tests.blood --engine vm
~~~
