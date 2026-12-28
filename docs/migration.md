# Moving a desktop feature to SaltyUI

Start with one model and one deterministic event trace. Port the model and interaction tests first. Confirm identity across reorder and removal, then compare rendering, accessibility and platform behavior. Use the [source matrix](../inventory/README.md) to track omitted contracts. The pinned frameworks are comparison inputs only.

## From Rune

The upstream [switch](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/examples/hello/src/main.rs#L1) combines a builder, an interaction and a moving child. Compare [Lights](../examples/hello.blood) for explicit drawing or [Gallery](../examples/gallery.blood) for a keyed hierarchy, theme, spring and reduced motion.

| Rune concept | BLOOD entry | Migration detail |
| --- | --- | --- |
| AppSpec, State, view, Cx | Application, run, WindowSpec, Frame | Keep state owned by the caller. Emit descriptions in view and updates in event. |
| El, row, col, text and keys | View.row, View.column, View.text, Frame.mount | Supply distinct sibling names. Resolve a full path in the event handler. Native clipping and hit clipping must agree. |
| on_press and live values | Activate, Store, Watch | Match the target ID. Schedule redraw explicitly. Port observed dependencies by hand. |
| Role, label, checked | Frame.checkbox, Frame.switch_control or AccessibilityTree.add | Register a single semantic node per control. Cross-platform roles and actions need independent testing. |
| Spring or tween | Motion.to, Motion.tick, After | Pass a monotonic timestamp and handle interruption. Geometry matching, animation groups and exit presence remain open. |
| ImageCache, pixels_fit, linear_gradient and canvas | Frame.image, gradient and vector | Pass stable local paths. The current cache decodes at presentation. There is no asynchronous loader, arbitrary SVG document support or shader equivalence. See the [matched fixture](../tools/premium/rune/README.md). |
| Runtime scene tests | Tape.run and draw | Record paints and replies. Compare your model, target and trace assertions before introducing a platform window. |

## From GPUI

The pinned [Zed dependency](https://github.com/zed-industries/zed/blob/653d9b9fb1201edc55902db5996e190e260f720c/Cargo.toml#L505-L515) resolves to a [separate repository](https://github.com/zed-industries/gpui/tree/ae352876787d0f3ec39592b7ba8fc6186eb4700e). Treat its core, scheduler, renderers, platform crates and Zed-level controls as separate contracts.

| GPUI concept | BLOOD entry | Migration detail |
| --- | --- | --- |
| Render, Element, IntoElement | Application.view, View, Frame, Scene | The current pass emits layout, targets and painting together. Separate prepaint and retained layer caches need a new mapping. |
| Entity, WeakEntity, Subscription | Store, Entity, Watch | Choose one explicit owner per store. Remove on disposal. A copied key cannot keep its item alive. Watch polls revisions. |
| App, Window, WindowHandle | run, WindowSpec, Frame.index | Supply initial windows or request more with OpenWindow. Share the model and use All for cross-window changes. No automatic entity transfer. |
| div, Style and layout helpers | View.row, View.column, Style, grid_cell, flex_row | Map dimensions in DIPs and use RRGGBBAA. Verify text sizing, shrink rules and clipping before migrating complex layouts. |
| FocusHandle, actions, key contexts | Frame.target, dispatch, InputTree, KeyBinding | Flat Tab traversal is automatic. Build nested routing explicitly. Use [Keymap](keymap.md) for timed chords. Predicate evaluation and text replay integration remain open. |
| img, ObjectFit::Cover, PathBuilder, shadow | Frame.image, vector and shadow | Give the image a logical rectangle and corner radius. Preload large content separately. Use SVG path data for shapes. [Atlas in GPUI](../tools/premium/gpui/README.md) covers the comparison scene. |
| uniform_list | visible_rows_at | Retain stable data keys. Render only the half-open interval. Use [RowHeights](row_heights.md) for measurements and anchors in a fixed order. Splices need an index rebuild. |
| TextInput and native input handler | Document, Command.Hit, Kind.Text, Kind.Composition | Convert positions to UTF-8 offsets at the boundary. Validate each input method's preedit and selection behavior. |
| BackgroundExecutor and Task | with_work, Work.poll, Work.cancel | The consumer owns cancellation inside a structured scope. Use a timer to check completion while a window is idle. |

Use [the external consumer](../tests/consumer/README.md) to establish the dependency before moving application code. Unmapped items remain visible in [the queue](../BOARD.md). Do not copy third-party fonts, icons or GPL companion implementations under an unrelated license.
