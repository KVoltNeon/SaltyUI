# Authoring apps with SaltyUI

## Compose a screen

Start with a function returning `salty.El`. Give each item a stable name, then reuse local names for its controls. This pin button has one keyboard and pointer target, built-in press feedback and an animated fill.

~~~blood
@derive(Copy, std.Json)
priv enum NoteAction { Pin(u64), Open(u64) }

priv fn note_row(id: u64, title: str, pinned: bool) -> salty.El {
    salty.row().named("note-$id").h(44.0).gap(8.0)
        .child(salty.row().named("pin").press("Pin $title",NoteAction.Pin(id)).checked(pinned)
            .size(36.0,36.0).center().radius(9.0).hover_scale(1.05)
            .fill(if pinned { 0xd5f4e5ff } else { 0xf5f5f5ff })
            .child(salty.icon(salty.Icon.pin())))
        .child(salty.control(salty.View.button("open",title).on(NoteAction.Open(id))).grow())
}
~~~

In `Application.view`, pass the composed tree to `f.show_actions<NoteAction>(move notes)`. In `event`, handle any open picker and active editor first. Read `f.action<NoteAction>(e)` once. Match `.Pin(id)` or `.Open(id)`, update the model and return `.Redraw`. Return `.Quiet` for unhandled input so dispatch can turn a click, Enter or Space into a single activation. In the extracted starter, restore with `blood run salty.blood -- offline` and run `blood test -k "named rows"` for the recipe.

- A name scopes layers and embedded View roots to their nearest named ancestor. After commit, `f.path(["note-42","pin"])` returns that pin's key. With inspection enabled, `f.locate("pin","note-42")` also finds it. Sorting or relabeling preserves identity. Rebinding the message or role cancels an unfinished press. Moving to another named parent creates a new identity.
- `show_actions<T>` checks each binding by decoding its JSON as `T` before paint, including hidden and disabled controls. Two enums with identical encodings cannot be distinguished. Give every button a binding, including `.on(...)` on an embedded View button. Field and picker bindings are optional.
- A closed `.shown(false)` drawer still checks names, labels and control declarations. Descendants have no live paths, targets or animation tracks. Inside a button, a wrapped `salty.control(salty.View.body(...))` shares the button's accessible name. A nested button keeps its own name and action.
- For numeric IDs, keep `.on_press(41,"Import")` and handle `.Activate` by key. Use `f.show(tree)` or `f.place(rect,tree)` to mix numeric and typed controls without a tree-wide type check. Choose one name or one numeric key per layer. The frame rejects duplicate names in one scope. Check `f.issue()` after failure. Commit restores previous controls, focus and revision.
- `salty.row()` vertically centers its children. `salty.col()` stretches them to the available width. `salty.el()` overlays layers back to front. Use `.center()` or `.align(.End,.Center)` for intrinsic children. Use `.absolute(x,y)` inside a parent for a freely positioned child. Use `.w(w)`, `.h(h)`, `.size(w,h)`, `.pad(all)`, `.padding(x,y)` and `.gap(d)` in DIPs. `.grow()` and `salty.spacer()` share remaining main-axis space. Build lists with `items.push(move child)`. Chain temporary expressions directly.
- Use `salty.col().named("Notes").grow().scroll()` for [scrolling rows of different heights](element-scroll.md). Name rows by stable ID to preserve reading position through edits. Use `.scroll(.{ follow_end: true })` to follow new entries while at the bottom.
- `salty.text(value).font(18.0,600,.Serif).line_height(28.0)` inherits ink. Other families are `.System` and `.Mono`. Tracking is in DIPs on a single line. Use `salty.control(salty.View.body("copy",value))` for wrapped paragraphs. Use this same bridge for sliders, fields, switches, pickers and measured toolbars. Give controls in rows an explicit width or grow share.
- `salty.icon(salty.Icon.search(),18.0)` takes its color from the parent. See `icons.builtins` in components.json for the complete set. Use `salty.Icon.outline(path)` or `salty.Icon.filled(path)` for custom 24-unit SVG paths. Layer gradients with `.gradient(top,bottom)`, use `.clip().radius(16.0)` around children, and add `.shadow(color,blur,y)` outside the clip.
- `.on_press(41,"Import")` gives any layer a stable numeric identity, hit area, focus ring, semantics and spring feedback. Add `.checked(on)` to a press binding for checkbox semantics. `.hover_scale(1.03)` zooms the paint. A child with `.group_opacity(0.0,1.0)` fades in over a hovered parent button. Use `.selected(on)`, `.disabled(off)` and meaningful names. Children without their own actions stay decorative.
- `.key(42)` automatically moves the layer and animates changes to its size, fill, radius, opacity, border color, scale and explicit ink. Use a unique ID from 1 through `0x7fffffffffffffff` per layer. The upper half of `u64` is reserved for automatic keys. A button already has its key. Keep keys tied to items through sorting. Pick `.motion(.Snap)`, `.Settle`, `.Reflow`, `.Glide`, `.Morph`, `.Pop` or `.Drift`. Use `.motion(.Still)` when following a pointer, scrolling or driving a value from a timeline.
- `salty.symbol(43,on,salty.Icon.play(),salty.Icon.pause(),20.0)` morphs at the same optical center. A keyed, centered text layer rolls through short caption changes. `salty.page(44,tab,move content).grow()` dissolves between panels. Change the revision, keep the panel key. `.transition(45,photo_id)` does the same on any layer. For a custom painting, remember `let first = f.scene.len()` before drawing and call `f.transition_from(first,46,tab,rect)` afterwards. Set the fifth argument true for an opaque background. By default the new content owns input immediately. Replacing a panel at a different rectangle settles directly. Snapshots are bounded to 4096 commands, 8 MiB and four consecutive interruptions. Prefer stable keys for continuous changes.

- `on_press`, `key`, `transition` and `symbol` share a single positive ID on a layer. Repeating it is safe. Different IDs, duplicate IDs across layers, blank press labels and labels containing NUL reject the frame.
- By default, a moving child follows its keyed parent. Add `.matched()` to the same keyed child in both layouts for window-space motion across parents. It still paints under the destination clip and in sibling order.
- For a panel that should accept input only once visible, use `salty.page(44,tab,move content).guarded()` in every state. It reserves the panel bounds until the dissolve settles. Reduced motion settles immediately. On a rounded `.clip()`, `.guarded()` requires a descendant's target to share visible area with all guarded clips at once. Partly visible targets keep rectangular hit areas. An embedded `View` is checked as a unit.

Use direct drawing for custom artwork, plots or dense surfaces. All layers share the frame clock and reduced motion preference.

This guide targets the **SaltyUI 0.4.0** and BLOOD 0.0.26. For a published v0.3.0 starter, [update the workspace pin](toolchain.md#upgrading-a-workspace) before running `blood run salty.blood -- update v0.4.0` in the app workspace. [Workspace setup](updates.md#switch-between-releases-and-local-development) · [Migration](migration.md) · [Release notes](notes-0.4.0.md)

Start with the [transport recipe](../tests/consumer/recipes.blood.in) for a single working screen. The [photo counter](../tests/consumer/starter.blood.in) shows a complete desktop app with events, themes, a searchable picker and a headless test.

For a drawer, use `.expanded(open)` on its button and keep `details.named("details").shown(open)` in the row or column. The button reports the expanded or collapsed state immediately. Closing removes the drawer controls from input while the size, gap and paint animate together. Use `.shown(open,.{ x: 16.0,restore: "toggle" })` for a horizontal offset and focus return to a named sibling. See [drawer motion](motion.md#open-a-drawer) and the `print_row` starter recipe.

## Look up a control offline

Extract the [0.4.0 starter ZIP](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.4.0/SaltyUI-Starter-v0.4.0.zip). Match the SHA-256 in `salty.lock` to `runtime_sha256` in `components.json`. Run `blood run salty.blood -- offline`, then `blood test`. Look in `elements` for constructor and modifier contracts, or `controls` for the 31 View constructors, child rules and action payloads. Follow a recipe to its test and open its `source` path under `salty/` for the implementation. Use the matching starter after changing versions. [Starter guide](../tools/release/starter.md) · [Package checks](validation.md#local-040-checks)

Run `blood test -k "preview a typed card"` for the `elements.preview` example. [CardPreview](../tests/consumer/recipes.blood.in) wraps a `View.visual_button(...).on(...).identified(...)` in `salty.control`. The layer key drives motion and the button owns the single action. Its test clicks by logical name, compares snapshots at 0 and 80 ms, edits the title, rejects the stale click and reverses in flight. `f.show` validates embedded View structure. Use `show_actions<T>` on an El root or `mount_actions<T>` on a View root to precheck the bindings.

## Typed actions

Define an owned message for each app operation. Bind it where you declare the control. Use `f.mount_actions<T>(root, theme)` to check the entire tree against the app message type before publishing it.

~~~blood
@derive(std.Json)
priv enum Intent { Save(u64), Queue }

priv fn mount_tools(mut f: salty.Frame, id: u64, saved: bool) -> bool {
    let tools = salty.View.toolbar("tools",[
        salty.View.icon_toggle("save",if saved { "Unsave" } else { "Save" },saved,
            salty.Icon.heart(),salty.Icon.heart_filled())
            .on(Intent.Save(id)).identified("save-$id"),
        salty.View.button("queue","Queue").on(Intent.Queue)
    ])
    f.mount_actions<Intent>(tools)
}
~~~

Typed mounting requires messages for buttons, checkboxes, switches and sliders. Fields and pickers can use their own handlers. The mount checks whether each supplied message decodes as `Intent`. An unbound button or incompatible payload yields a diagnostic on the `action` property. Use ordinary `f.mount` for a tree that also routes unbound controls by key. Direct `Frame` controls use numeric keys. [Bindings](../src/actions.blood) · [Mount and routing tests](../tests/binding_tests.blood)

In `Application.event`, give open pickers and active fields first access to the event. For the controls above, resolve the message once against the window's committed frame.

~~~blood
let .Some(intent) = f.action<Intent>(e) else { return .Quiet }
match intent {
    .Save(id) => app.saved[id] = !app.saved[id]
    .Queue => app.open = !app.open
}
.Redraw
~~~

The app supplies the `saved` collection and `open` flag. `Frame.action` handles semantic activation. For controls with values, use `Frame.change<Intent>(e)` instead. Each result includes the message, control key and one of the following changes.

| Change | Meaning |
| --- | --- |
| `.Press` | A command was activated. An icon toggle uses this route with app-owned selection. |
| `.Checked(bool)` | The proposed checkbox or switch state. |
| `.Range(f32)` | The slider value based on its committed geometry. |
| `.Text(str)` | A focused single-line editor received committed text or paste. Keep selection, replacement, undo and input-method composition with `Field.handle`. |

`Frame.change` reads the last committed value. If several events can arrive before repainting, call `f.change_from(e,PanelAction.Gain,.Range(app.gain))` for a slider or `f.change_from(e,PanelAction.Toggle,.Checked(app.muted))` for a switch. Pass the latest value the app accepted, even if it rejected an earlier edit. Bind a distinct action for each item. The frame still supplies focus, capture, enabled state and geometry. A drag at the same value or an arrow at the limit returns `.None`.

## Buttons and layout

For one interactive row, give `View.visual_button` a name that describes its action. Its decorative child can combine a cover, glyph, title and badge. The whole row gets one tab stop. Put independent actions such as Save beside the row. Use `View.icon_action` for a glyph, `View.icon_label` for a glyph with a responsive caption and `View.icon_toggle` for two states. The [Atlas card](../examples/atlas.blood) uses the direct `Frame.icon_toggle` equivalent. The [controls guide](controls.md) covers custom artwork, inherited foreground and tooltips.

Start with `View.stack` for vertical content and `View.toolbar` for controls that wrap. Use `View.actions` for an end-aligned group with one primary action. Measure a custom region with `Frame.content_height` and fit its text with `Frame.fit_text` or paint with `Frame.label`. Read the estimate flag when comparing headless and desktop measurements. [Fit controls and text](flow.md) · [Archive log](../examples/console.blood)

## Build a settings form

Start with `settings_form` in the [offline recipes](../tests/consumer/recipes.blood.in#L112). The [Reading preferences app](../examples/preferences.blood) connects the controls to a live preview and tests edits at a width of 360 DIPs.

- Use [`View.segmented`](segmented.md) for a few mutually exclusive choices. Bind each child button with `.on(...)` and derive exactly one `selected` flag from app state. Tab enters the selected enabled choice, falling back to the first enabled choice. Return `.Quiet` for unhandled key events. This lets dispatch send `.Activate` when arrows change focus or Enter or Space activates the focused button. Accept the action by updating the model and returning `.Redraw`.
- Wrap a `View.field` or `View.picker` in [`View.form_field`](form-field.md). Give the wrapper a persistent label and the child its own name and prompt. The path `f.path(["settings","host","input"])` resolves to the editor key. Put any `.on(...)` binding on the child. The app validates the value and decides whether Save is available. `required` marks the label. A nonblank `error` replaces `help` until cleared.
- Keep the `Picker` and `Field` in the app across paints. Call `app.edition.handle(e,f,mut out)` first. Redraw on `.Chosen(_)` or `.Changed`, return `.Quiet` on `.Consumed` and continue on `.Ignored`. When `app.heading.handle(e,f,mut out)` returns true, redraw so selection and validation feedback follow the edit. Route remaining events to `f.action<Intent>(e)`. [Event handler](../examples/preferences.blood#L169) · [Picker and editor behavior](pickers.md)

## Keys and moving controls

A local name is unique among siblings. `f.path(["tools","save"])` follows its parents. For a control that moves at a breakpoint, use `.identified("save-$id")` and resolve its key with `f.identified("save-$id")`. Include the component instance, item and part if several copies can appear in the same window. Reserve each ID once per paint, including closed reveal content.

Moving the same role and bound message preserves the identified control's key and focus. Changing the role or encoded message of an ordinary button retires its old key and cancels a captured press. Removing it for a committed paint also retires the key. Fields and pickers keep app-owned state. Give their editor, trigger and choice slots distinct positive keys below `2^63`. [Reparenting tests](../tests/authoring_tests.blood#L52) · [Field and picker guide](pickers.md)

## Last good screen and pre-commit validation

Use `View.issue()` to check a declaration before mounting. Inspect `f.issue()` for the first failure during the paint. Its `path`, `property` and `reason` identify what to repair. Typical failures include duplicate IDs, blank accessible labels, invalid icon paths, nested actions and invalid geometry. An artwork path check validates its spelling. Image loading occurs during presentation.

A rejected keyed paint restores the previous display list, accessible controls, hit targets and action routes. The revision stays fixed. On the first failed mount, the frame discards provisional controls. This rollback covers keyed publication. The app owns any changes it made to its model. [Validation](../src/view_check.blood) · [Publication](../src/transaction.blood) · [Rollback tests](../tests/authoring_tests.blood#L104)

For an app that accepts layout suggestions while running, expose a small [edit surface](edits.md). Register the allowed icon and message choices in app code. Apply a batch against its base revision and redraw on acceptance.

## Motion, reduced motion and reveal management

Set control state in the app and let the window schedule its own wakes. Use `Frame.transition` for selection, feedback, disclosure or pulse. Request each property once per key per paint. Use `Style.animate_layout` for keyed movement. Reserve custom property IDs from 1000 upward for lower-level tracks. [Motion guide](motion.md) · [Managed properties](../src/transitions.blood)

Keep declaring `View.reveal` and its child in both states. Pass the trigger's explicit ID as the last argument to restore focus. Closing removes input and accessibility immediately, then paints the exit. A measured stack or column shrinks the child's visible height and adjacent gap together. Use a fixed `length` in a row for a horizontal drawer. Reopening reverses from the current pose. [Measured reveals](reflow.md) · [Vesper queue](../examples/library.blood#L211) · [Reversal tests](../tests/reflow_tests.blood)

In direct drawing, use `Frame.reveal` and check `live` for input and `draw` for painting.

For a custom paint loop, call `f.recheck_hover()` once after layout. If it returns true, repeat the view immediately at the same timestamp, then commit. The managed runner and `draw_at` handle this retry. In tests, switch on `f.set_reduced_motion(true)` during a reversal and check for rest with `!f.animating()` and `f.animation_deadline().is_none()`. [Custom host test](../tests/authoring_tests.blood#L269) · [Reduced motion tests](../tests/binding_tests.blood)

## Inspection and deterministic replay

1. Enable `f.enable_inspection(true)` before drawing. After commit, call `f.snapshot()` to capture a `UiSnapshot` for that window and revision. Compare presented bounds, destinations, clipped targets, focus, state and the next animation deadline. Use `ControlInfo.explain()` to compare intrinsic and available text widths.
2. Resolve a unique name with `snapshot.locate("save-42")`. Supply an ancestor name as the second argument to narrow a repeated local name. Use `snapshot.subtree(key)` for that branch.
3. Call `salty.interact(mut app, mut f, mut out, snapshot, "save-42", .Click)` for a center hit through normal dispatch. Use `.Activate` for the accessible action or `.Focus` for focus. Inspect the returned outcome. A stale revision requires a fresh snapshot.
4. Redraw at a chosen timestamp with `salty.draw_at`, then compare `f.snapshot().changed(before)`. `snapshot.json()` emits keys as strings. For keyboard, text or wheel sequences use `Tape.record` and `Tape.run`. [Snapshot source](../src/inspection.blood) · [Interaction rules](../src/interaction.blood) · [Replay](../src/replay.blood)

Snapshots omit editor contents, picker queries and IME preedit. Direct dropdowns can expose their accessible names and current selections. Visible choices, captions and app-supplied names can also appear. Preview images record visible content. Use fixture data when sharing reports.

## Preview

Build [Reading preferences](../examples/preferences.blood), the [Vesper library](../examples/library.blood) and [Archive log](../examples/console.blood) from the checkout root. For the library, keep `assets/atlas` next to the executable. [Demo list](../README.md)

~~~powershell
.\build.ps1 -Demos preferences,library,console
~~~

On Windows with BLOOD 0.0.26, LLVM and FFmpeg on PATH, sample a reveal at fixed times and require target 42 to move and settle.

~~~powershell
python -B tools/premium/offscreen.py --app tools/premium/reveal.blood.in --scene reveal --width 280 --height 80 --times-ms 0 16 56 96 136 176 216 316 --click 16 35 32 --watch 42
~~~

Open `build/offscreen/reveal-280x80-strip.png` alongside its JSON report. The driver pairs 96 DPI Windows software bitmaps with sampled layout and host details. Use the [layout recipes](flow.md#reproduce) for narrow and wide windows and the [playback fixture](controls.md) for icon and queue changes. Live pacing, display scaling and assistive technology require separate desktop checks. [Preview driver](../tools/premium/offscreen.py) · [Report tests](../tests/tools/test_offscreen.py) · [Validation](validation.md#replay-a-packaged-application-on-windows)

## Focused local checks

Use the [quick performance checks](quick-perf.md) for allocation counts, scheduling, motion and list scaling. The [inspection benchmark](inspection-cost.md) measures recording and snapshot capture separately.

Run from the checkout root with BLOOD 0.0.26 and LLVM on PATH.

~~~powershell
blood test tests/authoring_tests.blood tests/binding_tests.blood tests/flow_tests.blood tests/services/button_content_tests.blood tests/edits_tests.blood examples/console.blood examples/library.blood
blood test tests/segmented_tests.blood tests/form_field_tests.blood tests/reflow_tests.blood examples/preferences.blood
python -B -m unittest discover -s tests/tools -p "test_*.py" -v
python -B tools/check_changed.py --plan
~~~

The [integration suite](validation.md) covers the release checks and host-specific limits.
