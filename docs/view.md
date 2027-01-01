# Keyed views

[View](../src/view.blood) describes rows, columns, text, spacing and controls. Build a new description from your application state whenever the host asks for a frame. The frame assigns an ID to each named path, lays it out, paints the scene and registers visible controls for input and accessibility.

```blood
namespace salty.preferences

priv struct Preferences { show_hints: bool = true }

impl salty.Application for Preferences {
    fn view(app: Preferences, mut frame: salty.Frame) {
        let form = salty.View.column("settings", [
            salty.View.text("title", "Preferences", .{ length: 36.0, weight: 600, size: 20.0 }),
            salty.View.row("options", [
                salty.View.checkbox("hints", "Show hints", app.show_hints),
                salty.View.button("reset", "Reset", .{ length: 84.0, intent: .Secondary }),
            ], .{ length: 32.0, gap: 8.0 }),
        ], .{ padding: 16.0, gap: 10.0, clip: true, fill: 0xffffffff })
        let _ = frame.mount(form)
    }

    fn event(mut app: Preferences, e: salty.Event, frame: salty.Frame, mut _out: salty.Commands) -> salty.Update {
        if e.kind != .Activate { return .Quiet }
        if e.data.key == frame.path(["settings", "options", "hints"]) {
            app.show_hints = !app.show_hints
            return .Redraw
        }
        if e.data.key == frame.path(["settings", "options", "reset"]) {
            app.show_hints = true
            return .Redraw
        }
        .Quiet
    }
}
```

## Identity and ownership

- The local name is required, nonempty and unique among siblings. A matching parent and name preserve identity across sibling reorder and caption changes. Repeating names under different parents is valid. A path omitted at commit expires. Reintroducing it later assigns a fresh ID.
- Frame.path reads the last committed tree. It returns zero for a missing path. The framework reserves the high bit of each u64 for automatic keys. Use small positive integers with manually positioned controls.
- Frame.mount uses the full frame. Frame.mount_at accepts an explicit rectangle. Both accept an optional WidgetTheme and return false on invalid names, duplicate siblings or a key collision. Duplicate names and embedded NUL in names or captions are rejected before painting. Keep state outside the description.
- A View owns its labels and child vector. Pass an inline list or transfer a prebuilt vector with move. Static trees can be retained between paints. In headless tests use Frame.begin, mount and Frame.commit in order.

Keep the same Frame across draws of a given window. Recreating it drops the path history. The current [browser bridge](../web/bridge.blood.in) rebuilds the Lights frame with a compact state word and accepts only 32-bit input keys. A general browser consumer needs persistent frame identity and a 64-bit activation key before using Frame.path with browser-supplied events.

## Style

| Fields | Meaning |
| --- | --- |
| length, grow, min_size, max_size | Nonnegative length fixes the main-axis extent. Flexible children begin at min_size and share extra space by grow up to max_size. Cross-axis size stretches to the parent. |
| padding, gap | Uniform internal inset and space between neighboring main-axis tracks, in logical pixels. |
| fill, border, border_width, radius | Paint behind a node and draw its outline. A nonnegative radius also updates the theme radius for nested controls. |
| clip | Clip to the outer rectangle and intersect input and accessibility bounds. Fully clipped controls retain their path without a live hit target. |
| color, size, weight | Zero inherits. Color and size flow into labels and controls. Weight flows into text nodes. Built-in controls use their own weight. |
| disabled | A disabled ancestor disables all its descendants. Disabled controls remain accessible and leave the hit and focus lists. |
| intent | Choose `.Primary`, `.Secondary`, `.Quiet` or `.Destructive` on each button. A plain button is primary for compatibility. |
| animate_layout | Interpolate the rectangle of a surviving named element. The painted rectangle also supplies its pointer target and semantic bounds. |

Use `View.space` for a named spacer. Fixed children may overflow their parent. Set `clip` to constrain paint, input and accessible bounds. Automatic content sizing currently applies to toolbars. Custom child callbacks and a full style cascade remain open. Use direct frame and scene methods for custom drawing and the [layout functions](layout.md) for virtualized content.

## Appearance and motion

Pass a [WidgetTheme](../src/widgets.blood) to `mount`, `mount_at` or a direct control's `WidgetStyle`. Start with `salty.WidgetTheme.light()` or `salty.WidgetTheme.dark()`. Both use 13 DIP text, 24 DIP buttons, 28 DIP fields and an 8 DIP gap. Calling `.compact()` gives fields and buttons a 24 DIP height and a 6 DIP gap. Calling `.comfortable()` gives controls a 36 DIP height, 14 DIP text and an 8 DIP gap. A literal `WidgetTheme {}` keeps the older sizes and button weight. Direct controls use the rectangles you supply.

| Use | Theme fields |
| --- | --- |
| Page, card, quiet backgrounds | `canvas`, `surface`, `subtle`, `divider`, `shadow` |
| Reading and hierarchy | `text`, `muted`, `caption`, `size`, `heading`, `title` |
| Principal action and feedback | `accent`, `on_accent`, `hovered`, `pressed`, `focus`, `disabled` |
| Selection and status | `selection`, `success`, `danger`, `on_danger` |
| Sizing | `gap`, `padding`, `height`, `radius`, `card_radius` |

Reserve one primary action per group. Pair the accent and danger fills with their own foreground colors. Use `Frame.icon_button` or `View.icon_button` with an accessible name and a stroked 24-unit SVG path. Both require nonempty names. Use `Frame.focus_ring` to give custom controls the same clipped, two-tone keyboard cue.

The [Gallery](../examples/gallery.blood) combines direct controls with keyed checkboxes and switches. Supply a boolean, respond to `.Activate` and return `.Redraw`. The semantic state changes with the value, while the checkmark or thumb follows the theme's `motion` settings. [Frame scheduling](motion.md) also applies to button tints, slider emphasis and tab selection. Use property IDs of 1000 or higher for custom tracks.

For a keyed slider, mount `View.slider("gain", "Gain", app.gain)`. In the event handler, call `f.slider_change(f.path(["gain"]), e, app.gain)` and store any returned value. The keyed version retains its last painted range and rectangle. In direct mode, call `Slider.change` with the same configuration used for drawing. [Prism](../examples/prism.blood) uses `Frame.slider_value` for formatted accessible values such as percentages and seconds.

`Frame.card` and `Frame.badge` are [decorative](../src/surfaces.blood). Include their meaning in a nearby accessible label. `Frame.progress` publishes a read-only percentage and animates the visible value. [Frame.notice and Frame.tooltip](../src/feedback.blood) support a read-only status message and a noninteractive hover or focus hint. The application determines when to dismiss a notice.

For a timed message or an Undo button, paint a [notification stack](controls.md#notifications) after the page.

## Measured toolbars

Use `View.button_with_icon(name, label, path, style)` in a toolbar or `Frame.button_with_icon(key, rect, label, path, style)` in a direct layout. The icon and measured label center as one group. A narrow action keeps its key and accessible name and displays the icon alone. Set `selected` for a persistent button state or `hide_label` to center a switch or checkbox in the available box. Both style types support these options. `Frame.slider_value` accepts a formatted accessible value such as a percentage. Page Up and Page Down move ten steps.

Enabled icon actions automatically show a hint. To customize it, call `f.tooltip(key, rect, label, theme, delay_ms)` after the action. A pointer waits 500 ms by default. Subsequent hints within 300 ms of closing appear without that wait. Tab focus skips the delay. Press or Escape dismisses the hint. Reduction keeps the hover delay and removes the fade. The hint paints at commit, after sibling controls, with no separate Tab stop or pointer target.

Changing the theme surface switches foreground and background colors together so a midway blend cannot wash out the text. The thumb, checkmark and indicator keep their own movement. The tab indicator follows the strip during reflow. For custom controls use `f.has_focus(key)` to omit the background focus ring under a popup. The standard runner and `draw_at` check the last pointer position against the new layout and rebuild once on a target crossing. Keep geometry independent of hover and keep the view free of effects.

```blood
let bar = salty.View.toolbar("actions", [
    salty.View.button("open", "Open", .{ intent: .Secondary }),
    salty.View.button("save", "Save as"),
    salty.View.button("undo", "Undo", .{ intent: .Quiet, disabled: !app.doc.can_undo() }),
    salty.View.button("redo", "Redo", .{ intent: .Quiet, disabled: !app.doc.can_redo() })
], .{ padding: 12.0 })
let root = salty.View.column("editor", [move bar, salty.View.space("document")])
let _ = f.mount(root, salty.WidgetTheme.light())
```

A toolbar inside a column reserves the height of all rows unless you set its length. Its child names and Tab order stay fixed when [wrap_rows](layout.md) moves controls. A child's explicit length sets its width. A positive gap overrides the theme gap. The [Editor](../examples/editor.blood) instead uses `f.toolbar_height(bar, width, theme)` to position a directly drawn document. Pointer handling reads its actual bounds with `f.target_bounds(10)`.

The desktop host measures labels after the pure view requests their widths. If widths change, the host rebuilds the scene once at the same paint timestamp before presentation. Initial layout estimates never start a transition. A per-window [cache](../src/label_metrics.blood) keys text by content, size and weight, resets on a scale change and evicts labels after a paint without a request. It has no explicit notification for a same-scale system font replacement. Headless replay uses estimated widths unless the fixture calls `f.set_label_width(label, size, weight, width)` before layout.

`f.wrap_text(text, width, size, weight)` returns lines for a read-only caption. It measures words independently, collapses spaces and tabs, and preserves explicit line endings. An oversized word stays intact. Clip long strings at the destination. This helper does not implement language-specific line breaking, paragraph shaping or a wrapped editor.

## Sidebar width

Keep [PaneState](../src/pane.blood) in application state. For example, `PaneState.new(248.0).with_width(saved).range(160.0,640.0)` restores a saved width while retaining 248 points for `reset_width()`. Persist `width()` and `is_open()` separately. Use `shown_width()` for layout and omit closed controls from focus traversal.

Use `split_view(width, sidebar, move list, move content, inspector, move details, 380.0)` to reserve 380 points for the main content. When space runs short, the inspector disappears first, then the sidebar. Widening the view restores open panes. Each suppressed or closed side leaves an eight-point inset by default.

Call `peek()` on a closed sidebar to float it over the content. Supply a background on the sidebar itself. Call `end_peek()` on Escape, pointer exit or window blur. Calling `toggle()` during a peek docks the pane.

Pass the proposed width in points to `drag_to`. Dragging below half the minimum closes the pane and keeps its last width. Dragging back to the threshold reopens it. Optional `snap` and `detents` affect dragging only. The application still supplies the grip and routes events.

After resizing a docked pane, call `apply_main_min_resize(mut sidebar, mut inspector, width, 380.0, inspector_visible)` with the inspector visibility from before the resize. A true result means cancellation should reopen the inspector. Pass `sidebar_peek:true` to float the sidebar when space runs short and leave the inspector in place.

## Tabs and selection

Declare a stable strip ID, a list of `salty.Tab { key, label, disabled }` and an enabled selected ID. Paint with `f.tabs(strip, bounds, tabs, selected, theme)`. Call `salty.tab_change(f, e, tabs, selected)` before application shortcuts, store the returned selection and redraw. [Workspace](../examples/workspace.blood) uses `.All` to synchronize its inspectors.

One enabled tab participates in Tab traversal. Left and Right wrap. Home and End choose the first and last enabled items. Page Up and Page Down move ten positions and stop at the ends. The [strip](../src/tabs.blood) exposes tabs with selected state and moves a single rounded background between selected tabs. Call `f.tab_panel(key, bounds, label)` for a named tab panel. Mount only the selected content. Pass a final label argument to `f.tabs` to name the tab list. Programmatic relationships between tabs and panels remain open.

Text controls use single-line native shaping. [Document](../src/document.blood) retains a logical grapheme column during vertical navigation. The [multiline editor](ime.md) also uses the measured horizontal position when both rows have shaped cursor stops. The Core Text and Canvas selection paths draw one horizontal span, so a selection crossing multiple visual runs can highlight the wrong characters.

## Evidence and references

Run `blood test tests/design_tests.blood tests/view_tests.blood tests/services/widgets_tests.blood tests/editor_caret_tests.blood examples/workspace.blood` with BLOOD 0.0.27. The [design cases](../tests/design_tests.blood) inspect color pairs, icon hit areas, press cancellation, measured labels, disabled tabs, reordering and slider geometry. [Editor tests](../tests/editor_caret_tests.blood) inject original and doubled label widths at 360, 768 and 1280 DIPs. The caret case also uses native text metrics. Window-level checks are separate in [Windows smoke](../tools/windows_smoke.py).

The implementation study covered [Rune switch construction](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/switch.rs), [Rune tab keyboard tests](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/shell/tab_strip/keyboard_and_metrics_tests.rs), [GPUI text measurement reuse](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/text.rs), [GPUI line wrapping](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/text_system/line_wrapper.rs), [BloodUI button tests](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/registry/default/button/button_tests.blood) and [BloodUI tab tests](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/registry/default/tabs/tabs_tests.blood). These are design references. Local tests do not establish upstream parity.
