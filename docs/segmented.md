# Segmented choices, radio groups and tabs

Use `segmented` for a short row of equally sized options. Use `radio_group` when choices need descriptions, a group label or an initially empty selection. Both accept the same typed items. The application owns the value.

~~~blood
@derive(std.Json, Copy, Eq)
enum Period { Day, Week, Month }

fn period_choice(active: Period, detailed: bool) -> El {
    let items: Vec<Segment<Period>> = [
        .{ name: "day", label: "Day", selected: active == .Day, message: Period.Day },
        .{ name: "week", label: "Week", selected: active == .Week, message: Period.Week },
        .{ name: "month", label: "Month", selected: active == .Month,
            description: "Last 30 days", message: Period.Month }
    ]
    if detailed { return radio_group<Period>("period", "Report period", items) }
    segmented<Period>("period", items).w(288.0)
}
~~~

Show the control with `f.show_actions<Period>(col().child(period_choice(app.period, true)), theme)`. Handle `if f.action<Period>(e) is .Some(value) { app.period = value; return .Redraw }` in the event handler. Return `.Quiet` for unhandled raw events so dispatch can synthesize activation. Click, Enter, Space and accessible activation take the same route.

## Layout and semantics

- Pass `.{ segment_rtl: true }` as the style for a right-to-left segmented row. Left advances to the next enabled item. Home and End keep the original item order.
- Set `active_fill`, `active_border` and `active_ink` on a typed segment to customize its selected marker and caption. Zero keeps the theme color. Hover on an unselected segment still uses the theme. Radio groups ignore these overrides.
- A segmented row needs exactly one selected item. The selection marker travels in cell units and preserves spring velocity on reversal. Hover and press affect the unselected cell while targets stay fixed. The stock indicator uses the Snap spring. A nondefault `theme.motion.tabs` duration requests the timed slide instead.
- A radio group accepts zero or one selected item. Supply a nonempty group label. The default layout stacks rows with a 12 DIP gap. Pass `true` for the fourth argument to lay them out horizontally and wrap to the available width. A custom `Style` replaces the default style. Use `.{ gap: 12.0, hide_label: true }` to keep the group name for accessibility without drawing the heading.
- The same `Segment.description` is a secondary line on a radio and a tooltip on a segment. Shortened captions retain their full accessible names. Both typed controls publish radio-button children with checked, disabled and focused states. A disabled selection stays visible and cannot activate.
- The group contributes one Tab stop, preferring the checked enabled item and falling back to the first enabled one. Left and Right move through enabled choices and wrap at the ends. Up and Down also navigate radio groups and the older `View.segmented` control. They leave the typed `segmented` row unchanged. Home and End reach the first and last enabled choices. Handle a raw key to consume it before navigation.
- In a scrolling column, moving focus to another radio requests reveal. A clipped item has no live pointer target outside the viewport. A fully hidden option cannot be activated directly. Reduced motion settles selection and disclosure immediately.

## Document tabs

Use `TabStrip` when a choice names a panel and can move or close. Give the strip a window-unique name. Give each document a stable, nonzero key and a nonempty label. Put pinned items first.

~~~blood
let tabs = salty.TabStrip.new("pages",[
    .{ key:1,label:"Overview",pinned:true },
    .{ key:2,label:"Report",closable:true }
])
~~~

Store `tabs` in app state. Use a stable message such as `Documents.Tabs` and give the strip the width available inside its parent. Mount just the selected content.

~~~blood
let strip = f.tab_strip(s.tabs,f.bounds.w,Documents.Tabs,t)
let body = if s.tabs.selected == 2 { "Report" } else { "Overview" }
let panel = s.tabs.panel(salty.text(body))
let _ = f.show_actions<Documents>(salty.col().child(move strip).child(move panel),t)
~~~

Call `let reply = s.tabs.handle(e,f,mut out)` before window shortcuts. Return `.Quiet` on `.Ignored` and `.Redraw` for other replies. Selection and reorder are already reflected in the model. For `.Close(key)`, call `s.tabs.close(key)` when the app accepts the request. A pinned item cannot close. Closing the current item selects an enabled successor or, failing that, a predecessor.

- A panel takes its inspection name from the strip and the zero-based slot, such as `Documents-panel-0`. Children with the same local name in separate panels have separate control IDs.
- The default `.Fit` shares available width. `.Scroll` uses measured labels. `.Vertical(height)` stacks rows inside the specified viewport. Oversized lists scroll on wheel input. Give a tab an `icon` for narrow layouts or a `mark` color to signal a change.
- Set `status: .Some(.Unread)`, `.Some(.Attention)` or `.Some(.Failed)` for a dot with a spoken description. Use `.Some(.Busy)` for a spinner or `.Some(.Saved)` for a check. Both replace the avatar in icon-only tabs. The spinner rests under reduced motion. These statuses override the mark color. Use `description: .Some("Three unread messages")` to replace the status description while keeping the tab title as its accessible name.
- For a custom lead, use `salty.Tab { key:1,label:"Overview",pinned:true }.avatar(salty.image("team.png").size(16.0,16.0).radius(8.0))`. The avatar replaces the icon in a centered 16 DIP slot. Compose it with text, image, icon and layout layers. The tab supplies the accessible name and owns activation. A nested control rejects the frame.
- Tab enters the selected enabled item. Arrow keys select along the strip by default. Set `tabs.activation = .Manual` to move focus with arrows, Home and End while keeping the current panel open until Enter or Space. Set `tabs.wrap = false` to stop arrows at the ends. Home and End reach the first and last enabled items. Page Up and Page Down move ten positions and skip unavailable tabs. Alt and an arrow move a document within its partition. A drag crosses a neighbour's midpoint to reorder. Escape cancels it. Set `tabs.reorder = false` for fixed order.
- The close button and middle click request closure. On a compact icon-only tab, a pointer selects the document first. Its close action stays available to assistive technology. After a pointer close, the remaining tabs keep their width until the pointer leaves.
- To group documents, set `tabs.groups = [.{ key:8,label:"Draft",color:0x5aa3ceff }]` and give contiguous unpinned items `group:8`. The header collapses or expands the group. Drag the header to move the entire group, including hidden members. A member dragged on its own stays inside the group. A group move reports the first member's key.

Run `blood test tests/tab_strip_tests.blood tests/tab_motion_tests.blood` in this repository. The [starter recipe](../tests/consumer/recipes.blood.in) also works in a separate app. `Frame.tabs`, `tab_change` and `Frame.tab_panel` use the direct interface with numeric keys.

## View compatibility

`View.segmented(name, items, style)` keeps named buttons and icon actions, their selected states and the slide duration from `theme.motion.tabs`. Use `View.button` for text, `View.icon_label` for a caption that yields to its icon, or `View.icon_action` for an icon at every width. Use the group's `fill` and `radius` to style the track. A toolbar gives every cell room for the widest item and wraps the group as one unit. Set `length` to request a specific width in a toolbar. Supply exactly one selected button. Unsupported child kinds and invalid selection counts reject the paint.

## Comparison

Run `blood test tests/segmented_tests.blood` with [BLOOD 0.0.27](toolchain.md). The [tests](../tests/segmented_tests.blood) cover focus, pointer feedback, interruption, identity, rollback, compact rendering, hidden choices and reduced motion. The study follows [SegmentedControl](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-kit-core/src/controls/segmented/control.rs) and [RadioGroup](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-kit-core/src/controls/radio.rs) at the [study pin](../upstream.lock.json). See [the capability matrix](engineering/rune-parity.md#themes-actions-and-choice-controls) for frame measurements and open differences. Native screen readers, RTL navigation, scrollable segments and per-choice trailing content still need comparison.
