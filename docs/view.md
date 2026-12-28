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
                salty.View.button("reset", "Reset", .{ length: 84.0 }),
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

View.space inserts a named spacer. View.switch_control has the same parameters as View.checkbox. Fixed children may overflow their parent and can be clipped. The current layout lacks intrinsic content sizing, wrapping, custom child callbacks, retained layout caches and a full style cascade. Use direct frame and scene methods for custom drawing and the [layout functions](layout.md) for virtualized content.

Text controls use single-line native shaping. [Document](../src/document.blood) retains a logical grapheme column during vertical navigation. Variable-width text and mixed-direction text may land at a different horizontal pixel. The Core Text and Canvas selection paths draw one horizontal span, so a selection crossing multiple visual runs can highlight the wrong characters.

[Tests](../tests/view_tests.blood) exercise nested tracks, focus and identity lifetime, clipping, duplicate validation, inherited state and text style without a display server.
