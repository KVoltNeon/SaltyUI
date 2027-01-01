# Moving a desktop feature to SaltyUI

Start with one model and one deterministic event trace. Port the model and interaction tests first. Confirm identity across reorder and removal, then compare rendering, accessibility and platform behavior. Use the [source matrix](../inventory/README.md) to track omitted contracts. The pinned frameworks are comparison inputs only.

See the [app authoring guide](authoring.md) and [starter and upgrades](updates.md).

## Working with 0.5.1

Install [BLOOD 0.0.30](toolchain.md#upgrading-a-workspace). Commit the current workspace and lock. Set `toolchain: "0.0.30"` in the root `workspace.blood`, then test the existing app before updating SaltyUI. The updater leaves that field alone. On macOS ARM64 use Apple Clang 17 or later. On Linux ARM64 use Clang 18 or later.

~~~sh
blood check
blood test
blood run salty.blood -- update v0.5.1
blood check
blood test
~~~

Review `git diff -- workspace.blood salty.lock`, rebuild and test the app. If it uses custom previews, check the Close button and return focus with both keyboard and pointer. [Updates and rollback](updates.md#upgrade-and-roll-back) explains how to restore the library. Restore the old workspace pin and compiler too when reproducing an older build.

## Working with 0.5.0

[Upgrade the workspace to BLOOD 0.0.27](toolchain.md#upgrading-a-workspace) and test the existing app. To upgrade, run `blood run salty.blood -- update v0.5.0`, review `salty.lock`, then run `blood check`, `blood test` and rebuild. To try a checkout without changing the lock, use `blood run salty.blood -- local /path/to/SaltyUI`. Use `blood run salty.blood -- offline` to return to your cached release. See [upgrade and rollback](updates.md#upgrade-and-roll-back).

Review exhaustive matches in your app. [Kind](../src/window.blood) adds `SelectText`, `Adjust`, `DropText`, `CustomAction` and `Placement`. Route the new events to the controls that handle them. Check [AccessibleRole](../src/services.blood) for new roles including tables and trees, [ButtonIntent](../src/widgets.blood) for additional styles, and [Easing](../src/motion.blood) for `CubicBezier` and `Steps`.

The named light and dark palettes now use neutral desktop colors and [smaller controls](view.md). Check layouts that assume 36 DIP controls. Use `.comfortable()` to keep that height, and use `theme.button_weight` when injecting label measurements. A literal theme retains the previous sizes. A plain picker displays the selected value. Use `.prompt(...)` for a persistent label.

Keep existing `View` code and migrate one component at a time. Pass `salty.control(move existing_view)` into any `El` tree. Preserve names and action payloads when replacing it. Apps that use runtime `ViewEdit` can keep the editable subtree in that form.

| Existing call | El equivalent |
| --- | --- |
| `View.button("save","Save").on(Intent.Save)` | `salty.button("save","Save",Intent.Save)` |
| `View.switch_control("mute","Mute",on).on(Intent.Mute)` | `salty.toggle("mute","Mute",on,Intent.Mute)` |
| `View.stack("settings",move items)` | `salty.col().named("settings").gap(t.gap).children(move items)` with `Vec<salty.El>` |
| `View.toolbar` and `View.actions` | `salty.toolbar()` and `salty.toolbar(.End)` with an explicit gap |
| `View.grid` | `salty.grid(minimum).gap(t.gap)` |
| `View.form_field` | `salty.field("input",model,"Host").prompt("host","Server")` |
| `View.reveal` | `.named("drawer").shown(open,.{ timed: true, restore_id: "trigger" })` |
| `f.mount_actions<Intent>(root,t)` | `f.show_actions<Intent>(move root,t)` |

Check layout at narrow and wide widths. Use `.w()` and `.h()` for fixed dimensions and `.grow()` for flexible tracks. A row centers its children vertically. The [authoring guide](authoring.md) covers action routing, sizing and keyboard focus.

## Upgrading from v0.3.0 to v0.4.0

First [upgrade the workspace to BLOOD 0.0.26](toolchain.md#upgrading-a-workspace) and test the existing app. Then run `blood run salty.blood -- update v0.4.0`, review `salty.lock`, run `blood test` and rebuild. The steps below cover the application changes.

1. **Managed motion and reveals first** ([motion.md](motion.md), [authoring.md](authoring.md#motion-reduced-motion-and-reveal-management))
   - Move routine control and layout motion off standalone `Motion.to`/`Motion.tick` plus `Commands.After` timers and onto per-window managed `Frame` motion. Stock controls (`button`, `checkbox`, `switch_control`, `slider`, `tabs`, `picker`, `icon_toggle`) schedule transitions from `WidgetTheme.motion` and stop waking at rest.
   - For named scalar states, use `Frame.transition(key, Transition, target, theme)` (`.Selection`, `.Feedback`, `.Disclosure`, `.Pulse`), which rejects duplicate slots in a pass. Use `Frame.animate`, `Frame.animate_since`, `Frame.animate_rect`, `Frame.animate_color`, `Frame.scroll_offset`, `Frame.presence`, and `Frame.play` (with property IDs `>= 1000`) for custom tracks, or `Style { animate_layout: true }` on keyed views.
   - Replace hand-wired enter/exit wrappers with `View.reveal(name, open, move child, style, restore)` or `Frame.reveal(key, open, bounds, theme)` (`RevealPose`). Keep the wrapper declared while closing: input and semantics turn off immediately, focus restores to the named `.identified(...)` trigger, reopening reverses from the current pose, and wakes stop once exit finishes.
   - In custom `begin_at`/`view`/`commit` loops, call `Frame.recheck_hover()` before `commit()` so hover follows targets moving under a stationary pointer. Keep standalone `Motion` only when an independent simulation owns its own playback rules.
2. **Typed local actions** ([authoring.md](authoring.md#typed-actions))
   - Add `RevealRow(key)` to exhaustive matches on `Command`. Headless `dispatch` now applies newly appended `Focus`, `ReduceMotion` and `RevealRow` commands. Stop applying those entries a second time. Calling `app.event` directly leaves command execution to the caller. Check [host reply timing](api.md#inspection-and-tests) when replaying paste or file operations.
   - Replace `e.data.key == f.path([...])` branches with an app enum deriving `std.Json`, `.on(Intent.Variant)` on interactive `View` nodes, and `f.action<Intent>(e)` or `f.change<Intent>(e)` (`ActionEvent<T>`, `Change`) in `Application.event`. Keep `Picker.handle` and `Field.handle` before action resolution. Existing `Frame.path` handling remains supported.
3. **Composable controls, validated icons, flow layout and contrast** ([controls.md](controls.md), [flow.md](flow.md))
   - Replace raw stroked path strings (`View.icon_button`, `Frame.icon_button`) with `Icon.new`/`Icon.outline`/`Icon.filled` or built-in `Icon.*` values paired with `View.icon_action`, `View.icon_label`, and `View.icon_toggle` (or the `Frame.*` equivalents).
   - Replace hand-assembled clickable rows with `View.visual_button` or `Frame.visual_button` around decorative `View.artwork`, `View.poster`, `View.glyph`, `View.badge`, and text children. Place sibling actions beside the button in a `View.row`, never nested inside it.
   - Replace manual toolbar height and form spacing code with `View.stack`, `View.section`, `View.grid`, `View.actions` (one `.Primary` button), `View.field`, `View.picker`, `Frame.content_height`, and `Frame.label` / `Frame.fit_text`.
   - `Style.color` no longer overwrites `theme.on_accent`; pass `Style.on_accent` only when explicitly overriding primary button foreground ink.
4. **Stable keys and safer replacements** ([authoring.md](authoring.md#keys-and-moving-controls))
   - Add `.identified("item-part")` (resolved via `f.identified("item-part")`) on controls that move between parents across breakpoints (see [Vesper](../examples/library.blood)).
   - Audit any code that swaps one control kind or `.on(...)` action for another at the same path/ID: incompatible replacements now allocate a fresh runtime key, clear focus, cancel `f.pressed` capture, and reject stale `.Activate` events.
5. **Last good screen and pre-commit validation** ([authoring.md](authoring.md#last-good-screen-and-pre-commit-validation))
   - Invalid trees (`View.issue()`, duplicate sibling names or `.identified` IDs, blank control labels, invalid `Icon` paths, nested actions inside `visual_button`, wrong `View.actions` primary count, colliding editor keys) now fail before painting and restore the previously committed keyed frame instead of publishing partial siblings. Check `f.issue()` in tests.
6. **Inspection, offscreen preview and optional runtime edits** ([authoring.md](authoring.md#inspection-and-deterministic-replay), [edits.md](edits.md))
   - Replace brittle scene-command assertions with `f.enable_inspection(true)`, `f.snapshot()` (`UiSnapshot`, `ControlInfo`, `locate`, `subtree`, `changed`, `json`), and `interact(...)` (`Interaction`, `Outcome`).
   - Preview scenes and verify motion on Linux and Windows with [offscreen.py](../tools/premium/offscreen.py) (`--app`, `--sizes`, `--times-ms`, `--tap`, `--watch`, see [validation.md](validation.md#replay-a-packaged-application-on-windows-or-linux)).
   - For bounded data-only layout edits against an app-approved subtree, see [EditSurface](edits.md).

## From Rune

The upstream [switch](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/examples/hello/src/main.rs#L1) combines a builder, an interaction and a moving child. Compare [Lights](../examples/hello.blood) for explicit drawing or [Gallery](../examples/gallery.blood) for a keyed hierarchy, theme, spring and reduced motion.

| Rune concept | BLOOD entry | Migration detail |
| --- | --- | --- |
| AppSpec, State, view, Cx | Application, run, WindowSpec, Frame | Keep state owned by the caller. Emit descriptions in view and updates in event. |
| El, row, col, text and keys | row, col, grid, text, El.identified, Frame.show_actions | Supply distinct sibling names; add `.identified` (local 0.4.0) for controls that move across parents. Native clipping and hit clipping must agree. |
| on_press and live values | El.press, Frame.action, Frame.change, Activate, Store, Watch | Bind owned `std.Json` actions locally with `.on` (local 0.4.0) or match the target ID on `.Activate`. Schedule redraw explicitly and port observed dependencies by hand. |
| Role, label, checked | visual_button, icon_button, checkbox, toggle, AccessibilityTree.add | Register a single semantic node per control (local 0.4.0 adds composable `visual_button` and `Icon` controls). Cross-platform roles and actions need independent testing. |
| Spring or tween | Frame.transition, Frame.animate*, View.reveal, Frame.reveal (fallback: Motion.to, Motion.tick) | Start with managed per-window `Frame` transitions and `View.reveal` ([motion.md](motion.md)), which handle interruption, reduced motion and zero wakes at rest without app timers. Use standalone `Motion` only for custom playback loops. Geometry matching and detached subtree retention remain open. |
| ImageCache, pixels_fit, linear_gradient and canvas | Frame.image, gradient and vector | Pass stable local paths. The current cache decodes at presentation. There is no asynchronous loader, arbitrary SVG document support or shader equivalence. See the [matched fixture](../tools/premium/rune/README.md). |
| Runtime scene tests | Frame.snapshot, interact, Tape.run, draw_at, offscreen.py | Use `Frame.enable_inspection(true)` with `Frame.snapshot()` and `interact(...)` (local 0.4.0) alongside `Tape.run` and [offscreen.py](../tools/premium/offscreen.py) stills/strips before introducing a live platform window. |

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
