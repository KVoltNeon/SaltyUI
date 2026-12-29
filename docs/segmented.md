# Segmented choices

Use a segmented group for one choice among a few alternatives. Each child is an ordinary keyed button. Bind the message to the child and derive its selected flag from the app's value on each paint.

~~~blood
@derive(std.Json, Copy, Eq)
enum Period { Day, Week, Month }

fn period_control(value: Period) -> View {
    View.segmented("period", [
        View.button("day", "Day", .{ selected: value == .Day }).on(Period.Day),
        View.button("week", "Week", .{ selected: value == .Week }).on(Period.Week),
        View.button("month", "Month", .{ selected: value == .Month }).on(Period.Month)
    ], .{ length: 42.0 })
}
~~~

Mount with `f.mount_actions<Period>(period_control(app.period))`. In the event handler, use `if f.action<Period>(e) is .Some(value) { app.period = value; return .Redraw }`. Return `.Quiet` for unhandled raw events so dispatch can synthesize activation. A click, Enter, Space and accessible activation all take this route.

## Sizing and input

- `View.segmented(name, items, style)` divides its inner width equally. The group owns the track, cell sizing and one raised highlight. Use the group's `fill` to tint the track and `radius` to shape the corners. A stack or toolbar reserves space for the theme control height, larger glyphs and type, plus six DIPs and any outer padding.
- A toolbar gives every cell room for the widest choice, including the icon, caption and spacing. The group wraps as a single item and shrinks to the row width. Set `length` on the group to request a specific width in a toolbar.
- Choose `View.button` for short text, `View.icon_label` for a caption that yields to its icon when space runs out, or `View.icon_action` for an icon at every width. Shortened text and hidden captions keep their full button names. The entire cell is the pointer target.
- Supply exactly one child with `selected: true`. The group reports `selected` on a missing or multiple selection and `children` on an unsupported child. A disabled selection remains visible. Disabled choices have no hit target or activation.
- Tab enters the selected enabled choice, or the first enabled choice if selection is unavailable. An explicit focus request can target another enabled choice. Tab leaves the group from that cell and returns to the selection from the latest paint.
- Left and Up move backward. Right and Down move forward. Arrows wrap and skip disabled choices. Home and End reach the first and last enabled cells. Return `.Quiet` on the raw `.KeyDown` to move focus and request activation. If the app handles the key, focus stays put. The app's next paint determines selection.
- The highlight animates in cell units on the frame clock using `theme.motion.tabs`. Hit targets stay fixed during a slide. Reduced motion settles at the selected slot immediately. Inspection reports the parent role `segmented` and each named child button.

## Scope and comparison

The design draws on [Rune's SegmentedControl](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/segmented.rs) and its [keyboard, accessibility and appearance tests](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/segmented_tests.rs) at the [source pin](../upstream.lock.json). SaltyUI exposes one button per choice with selected, disabled and focus state. Radio-group semantics, RTL navigation, scrollable segments, optional selection and per-choice trailing content remain outside this comparison.

Run `blood test tests/segmented_tests.blood` with [BLOOD 0.0.26](toolchain.md). The [headless tests](../tests/segmented_tests.blood) cover typed actions, focus, compact rendering, selection validation, rollback, resize and reduced motion. The checks inspect scene commands and semantic entries. Live screen-reader behavior remains unverified.
