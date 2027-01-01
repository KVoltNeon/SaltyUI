# Authoring apps with SaltyUI

## Compose a screen

Start with the primary task and an existing visual reference. Keep controls close to their content. Give artwork and titles space before adding outlines or more panels. Inspect the first working screen with [Preview](#preview) and test the longest title and smallest window early.

Build each component as a function returning `salty.El`. Use `salty.toolbar().gap(8.0)` to wrap controls at their measured widths, or `salty.grid(240.0).gap(12.0)` to fit as many equal columns as the available width allows. Both take `.child(...)`, `.children(move items)` or `.push(...)`.

Call `f.show_actions<Intent>(move root,t)` for a window, `f.place_actions<Intent>(bounds,move root,t)` for an exact region, or `f.fit_actions<Intent>(bounds,move root,t)` to draw at the supplied width and get the measured height. The last call returns `.None` on failure. Try `blood test -k "typed mixer"` in the 0.5.1 starter for a working slider and switch. For two handles on the same rail, keep a `SliderRange` in app state and call `clip.handle(e,f,Trim.Start,Trim.End)` so each edit respects the latest opposite endpoint. Run `blood test -k "interval handles"` to try it.

For a typed number, keep a `NumberField` in app state and mount it with `salty.number_field`. Run `blood test -k "decimal drafts"` to try editing, rejecting and rounding a gain value.

Use [the print shelf](../tests/consumer/recipes.blood.in) as a compact example of a responsive image and title.

- Use `.w_fraction(0.23,276.0,345.0)` directly inside a row for a bounded sidebar. It uses the padded width before gaps. Fixed siblings and gaps take priority. Fractions shrink together below preferred minimums if needed. A growth share on the same child overrides the fraction. Switch to a compact layout before the main content runs out of space.
- In a grid, use `.aspect_ratio(1.0)` on square artwork. Explicit height, growth in a column and the root viewport take precedence. A `.scrim([...])` adds a gradient above the photo and below the title. Its stops stay fixed as the layer moves.
- Try `.font(36.0,700).tracking(-0.6).fit_font(22.0)` on a single-line title. It uses measured widths and keeps the overflow policy at the floor. Let text determine height. In a scroll column, give the panel a preferred height using an overlay with a spacer such as `salty.el().child(salty.el().h(180.0)).child(move content)` so taller content can still set the height.
- For a row with independent actions, use `.named("track").hover_fill(t.subtle)` and `.color(t.muted).group_color(t.text)` on a child. Hover follows the active child controls. Blank padding adds no action. Use stable names and `.motion(.Settle)` on measured controls to animate rearrangements.

Give each item a stable name, then reuse local names for its controls. This pin button has one keyboard and pointer target, built-in press feedback and an animated fill.

~~~blood
@derive(Copy, std.Json)
priv enum NoteAction { Pin(u64), Open(u64) }

priv fn note_row(id: u64, title: str, pinned: bool) -> salty.El {
    salty.row().named("note-$id").h(44.0).gap(8.0)
        .child(salty.row().named("pin").press("Pin $title",NoteAction.Pin(id)).checked(pinned)
            .size(36.0,36.0).center().radius(9.0).hover_scale(1.05)
            .fill(if pinned { 0xd5f4e5ff } else { 0xf5f5f5ff })
            .child(salty.icon(salty.Icon.pin())))
        .child(salty.button("open",title,NoteAction.Open(id)).grow())
}
~~~

In `Application.view`, pass the composed tree to `f.show_actions<NoteAction>(move notes)`. In `event`, handle any open picker and active editor first. Read `f.action<NoteAction>(e)` once. Match `.Pin(id)` or `.Open(id)`, update the model and return `.Redraw`. Return `.Quiet` for unhandled input so dispatch can turn a click, Enter or Space into a single activation. In the extracted `App` directory, restore with `blood run salty.blood -- offline` and run `blood test -k "named rows"` for the recipe.

- A name scopes layers and embedded View roots to their nearest named ancestor. After commit, `f.path(["note-42","pin"])` returns that pin's key. With inspection enabled, `f.locate("pin","note-42")` also finds it. Sorting or relabeling preserves identity. Rebinding the message or role cancels an unfinished press. Moving to another named parent creates a new identity.
- `show_actions<T>` checks each binding by decoding its JSON as `T` before paint, including hidden and disabled controls. Two enums with identical encodings cannot be distinguished. Give every button a binding, including `.on(...)` on an embedded View button. Field and picker bindings are optional.
- On a named button, `.press("Open",NoteAction.Open(id)).long_press(NoteAction.Pin(id))` adds a second action after 500 ms. Pass a positive delay in milliseconds as the second argument to `.long_press` to override it. A short primary click, Space or Enter activates on release. A completed hold consumes that release. A mouse or pen hold cancels beyond 4 DIPs on either axis. GTK touchscreen presses identified by the host use an 8 DIP radius. A small drift across the button edge preserves the hold while capture remains live. Keep the second action available on a separate accessible control too. The desktop loop, `Tape.run` and scene preview advance the hold clock.
- A closed `.shown(false)` drawer still checks names, labels and control declarations. Descendants have no live paths, targets or animation tracks. Inside a button, a `salty.paragraph(...)` shares the button's accessible name. A nested button keeps its own name and action.
- For numeric IDs, keep `.on_press(41,"Import")` and handle `.Activate` by key. Use `f.show(tree)` or `f.place(rect,tree)` to mix numeric and typed controls without a tree-wide type check. Choose one name or one numeric key per layer. The frame rejects duplicate names in one scope. Check `f.issue()` after failure. Commit restores previous controls, focus and revision.
- `salty.row()` vertically centers its children. `salty.col()` stretches them to the available width. `salty.el()` overlays layers back to front. Use `.center()` or `.align(.End,.Center)` for intrinsic children. Use `.absolute(x,y)` inside a parent for a freely positioned child. Use `.w(w)`, `.h(h)`, `.size(w,h)`, `.pad(all)`, `.padding(x,y)` and `.gap(d)` in DIPs. `.grow()` and `salty.spacer()` share remaining main-axis space. Build lists with `items.push(move child)`. Chain temporary expressions directly.
- Use `salty.col().named("Notes").grow().scroll()` for [scrolling rows of different heights](element-scroll.md). Name rows by stable ID to preserve reading position through edits. Use `.scroll(.{ follow_end: true })` to follow new entries while at the bottom.
- `salty.text(value).font(18.0,600,.Serif).line_height(28.0)` inherits ink. Other families are `.System` and `.Mono`. Tracking is in DIPs on a single line. Use `salty.paragraph("copy",value)` for wrapping or `salty.label("copy",value)` for a single fitted line.
- `salty.icon(salty.Icon.search(),18.0)` takes its color from the parent. See `icons.builtins` in components.json for the complete set. Use `salty.Icon.outline(path)` or `salty.Icon.filled(path)` for custom 24-unit SVG paths. Layer gradients with `.gradient(top,bottom)`, use `.clip().radius(16.0)` around children, and add `.shadow(color,blur,y)` outside the clip.
- `.on_press(41,"Import")` gives any layer a stable numeric identity, hit area, focus ring, semantics and spring feedback. Add `.checked(on)` to a press binding for checkbox semantics. `.hover_scale(1.03)` zooms the paint. A child with `.group_opacity(0.0,1.0)` fades in over a hovered parent button. Use `.selected(on)`, `.disabled(off)` and meaningful names. If a custom layer already paints its unavailable state, `.disabled(off,false)` skips automatic dimming. Built-in View controls retain their themed disabled appearance. Children without their own actions stay decorative.
- `.key(42)` automatically moves the layer and animates changes to its size, fill, radius, opacity, border color, scale and explicit ink. Use a unique ID from 1 through `0x7fffffffffffffff` per layer. The upper half of `u64` is reserved for automatic keys. A button already has its key. Keep keys tied to items through sorting. Pick `.motion(.Snap)`, `.Settle`, `.Reflow`, `.Glide`, `.Morph`, `.Pop` or `.Drift`. Use `.motion(.Still)` when following a pointer, scrolling or driving a value from a timeline.
- `salty.symbol(43,on,salty.Icon.play(),salty.Icon.pause(),20.0)` morphs at the same optical center. A keyed, centered text layer rolls through short caption changes. `salty.page(44,tab,move content).grow()` dissolves between panels. Change the revision, keep the panel key. `.transition(45,photo_id)` does the same on any layer. For a custom painting, remember `let first = f.scene.len()` before drawing and call `f.transition_from(first,46,tab,rect)` afterwards. Set the fifth argument true for an opaque background. By default the new content owns input immediately. Replacing a panel at a different rectangle settles directly. Snapshots are bounded to 4096 commands, 8 MiB and four consecutive interruptions. Prefer stable keys for continuous changes.

- `on_press`, `key`, `transition` and `symbol` share a single positive ID on a layer. Repeating it is safe. Different IDs, duplicate IDs across layers, blank press labels and labels containing NUL reject the frame.
- By default, a moving child follows its keyed parent. Add `.matched()` to the same keyed child in both layouts for window-space motion across parents. It still paints under the destination clip and in sibling order.
- For a panel that should accept input only once visible, use `salty.page(44,tab,move content).guarded()` in every state. It reserves the panel bounds until the dissolve settles. Reduced motion settles immediately. On a rounded `.clip()`, `.guarded()` requires a descendant's target to share visible area with all guarded clips at once. Partly visible targets keep rectangular hit areas. An embedded `View` is checked as a unit.

Use direct drawing for custom artwork, plots or dense surfaces. All layers share the frame clock and reduced motion preference.

This guide targets SaltyUI 0.5.1 with BLOOD 0.0.30. Start with the [photo counter](../tests/consumer/starter.blood.in) or [upgrade an existing app](migration.md#working-with-051).

For a modal or edge drawer, see [popovers, dialogs and drawers](pickers.md#popovers-dialogs-and-drawers). For an inline disclosure, use `.expanded(open)` on its button and keep `details.named("details").shown(open)` in the row or column. The button reports the expanded or collapsed state immediately. Closing removes the drawer controls from input while the size, gap and paint animate together. Use `.shown(open,.{ x: 16.0,restore: "toggle" })` for a horizontal offset and focus return to a named sibling. Use `restore_id` for a window-wide `.identified(...)` trigger in another group. Set `timed: true` to follow the theme’s enter and exit durations. See [drawer motion](motion.md#open-a-drawer) and the `print_row` starter recipe.

## Look up a control offline

Run `python -B tools/release/package.py` from this checkout, extract `build/portable/App.zip` and open its directory. Match the SHA-256 in `salty.lock` to `runtime_sha256` in `components.json`. Run `blood run salty.blood -- offline`, then `blood test`. Look in `elements` for constructor and modifier contracts, or `controls` for the 31 View constructors, child rules and action payloads. Follow a recipe to its test and open its `source` path under `salty/` for the implementation. Use the matching app files after changing versions. [App guide](../tools/release/starter.md) · [Package checks](validation.md#local-040-checks)

Run `blood test -k "preview a typed card"` for the `elements.preview` example. [CardPreview](../tests/consumer/recipes.blood.in) wraps a `View.visual_button(...).on(...).identified(...)` in `salty.control`. The layer key drives motion and the button owns the single action. Its test clicks by logical name, compares snapshots at 0 and 80 ms, edits the title, rejects the stale click and reverses in flight. `f.show` validates embedded View structure. Use `show_actions<T>` on an El root or `mount_actions<T>` on a View root to precheck the bindings.

## Typed actions

Define an owned message for each app operation. The [mixer recipe](../tests/consumer/recipes.blood.in) fits controls to the available width.

~~~blood
@derive(Copy, std.Json)
priv enum Audio { Mute, Gain, Reset }

priv fn mixer(muted: bool, gain: f32) -> salty.El {
    salty.col().named("audio").gap(12.0)
        .child(salty.toolbar().gap(8.0)
            .child(salty.toggle("mute","Mute",muted,Audio.Mute))
            .child(salty.button("reset","Reset",Audio.Reset)))
        .child(salty.slider("gain","Gain",gain,Audio.Gain).disabled(muted))
}
~~~

Render with `f.show_actions<Audio>(mixer(app.muted,app.gain))`. Handle open pickers and active fields before actions. `Frame.action` handles semantic activation. For controls with values, use `Frame.change<Audio>(e)` instead. Each result includes the message, control key and one of the following changes.

| Change | Meaning |
| --- | --- |
| `.Press` | A command was activated. An icon toggle uses this route with app-owned selection. |
| `.Checked(bool)` | The proposed checkbox or switch state. |
| `.Range(f32)` | The slider value based on its committed geometry. |
| `.Text(str)` | A focused single-line editor received committed text or paste. Keep selection, replacement, undo and input-method composition with `Field.handle`. |

`Frame.change` reads the last committed value. If several events can arrive before repainting, call `f.change_from(e,Audio.Gain,.Range(app.gain))` for a slider or `f.change_from(e,Audio.Mute,.Checked(app.muted))` for a switch. Pass the latest value the app accepted, even if it rejected an earlier edit. Bind a distinct action for each item. The frame still supplies focus, capture, enabled state and geometry. A drag at the same value or an arrow at the limit returns `.None`.

## Buttons and layout

For one interactive row, give `salty.visual_button` a name that describes its action. Its decorative child can combine a cover, glyph, title and badge. The whole row gets one tab stop. Put independent actions such as Save beside the row. Use `salty.icon_button` for a glyph, `salty.icon_label` for a glyph with a responsive caption and `salty.icon_toggle` for two states. The [Atlas card](../examples/atlas.blood) uses the direct `Frame.icon_toggle` equivalent. The [controls guide](controls.md) covers custom artwork, inherited foreground and tooltips.

For a pending save, keep the button name and typed message stable. Pass `salty.button("save",if saving { "Saving" } else { "Save" },Intent.Save,.{ intent: if saving { .Loading } else { .Primary } })`. While loading, the caption stays legible and the button leaves the tab order. Reject additional submissions in your event handler until the operation completes, including events queued before the next paint. Use `.motion(.Still)` when a new action label should appear immediately.

Use `salty.col()` for vertical content and `salty.toolbar(.End)` for end-aligned actions. See [Editor](../examples/editor.blood) for a wrapping header above a custom drawing region. [Fit controls and text](flow.md) · [Archive log](../examples/console.blood)

For a one-line window header, pass the leading and trailing controls to `salty.window_toolbar("header","Document actions",move add,move actions,.Some(salty.text("Release plans")))`. Group adjacent buttons in `salty.row().gap(4.0)`. The title centers in the window when possible and gives way to the controls on narrower screens. Omit the final argument for a two-sided bar. If both sides cannot fit, the bar clips actions at its edges. Use the wrapping `salty.toolbar()` when every action needs to stay visible. Run `blood test -k "window toolbar"` in the starter for the [complete example](../tests/consumer/recipes.blood.in).

For a client-drawn titlebar, use `salty.window_titlebar("bar","Roadmap",move menu,move actions,.{ height:38.0,left:78.0 })`. Supply actual native control insets in DIPs. The left and right reservations remain on their physical sides when `rtl` swaps the controls. The default band is 44 DIPs tall. `TitlebarSpacing` adds 14 leading and 12 trailing DIPs inside those reservations and a 6 DIP gap beside the middle slot. These logical paddings swap sides in RTL. A custom center replaces the title text, and `tabs` takes the entire space between the controls when supplied. The title remains the accessible toolbar name. See the [titlebar fixture](../tests/window_toolbar_tests.blood).

On Windows, [Caption](api.md) still defines the native drag strip separately. Keep interactive controls outside that strip, including after a resize. Automatic exclusions for buttons and tabs inside the strip remain open.

Add `.keep_selection()` to a group of Quote and Copy buttons so a pointer press leaves the [selected text](ime.md#static-selection) available to the action. Read `f.selected_text()` in the handler. See the [Copy example](controls.md) for a host that can confirm clipboard writes.

## Pick a control

Use a [command menu](pickers.md#selection-or-commands) for actions and a [picker](pickers.md) for one or several values. A [radio group](segmented.md) can start empty and show descriptions. A segmented control keeps one choice selected. Mount `Field.multiline` with the same `salty.field` and `.prompt` as a single-line field. The [annotation recipe](../tests/consumer/recipes.blood.in) combines the three controls. Use [virtual_rows](element-scroll.md) for long, fixed-height lists. Default to `WidgetTheme.light()` or `WidgetTheme.dark()` for desktop controls. Choose the palette once per tree.

Use a [toast stack](controls.md#notifications) for a timed update with an optional action such as Undo. The stack owns its timer and returns a typed message to the app.

## Draw a chart

Build a [line chart](../src/line_chart.blood) or [bar chart](../src/bar_chart.blood) as an El. A finite range overrides automatic scaling. Nonfinite values leave gaps and read as a dash. A formatter receives only finite values and must be a noncapturing function.

~~~blood
let chart = salty.LineChart.new("usage").label("CPU and memory")
    .labels(["Mon","Tue","Wed"])
    .series("CPU",[12.0,30.0,22.0])
    .series("Memory",[40.0,42.0,45.0])
    .hovered(a.hover,true).build(t)
let files = salty.BarChart.new("files").label("Files by language")
    .bar("Rust",412.0).bar("Markdown",64.0).horizontal().build(t)
~~~

Keep `hover: Option<u64>` in app state. In event handling use `if f.chart_hover(["usage"],e,mut a.hover) { return .Redraw }`. Include named ancestors in the path. The second argument of `hovered` reserves a readout row during tracking so the pointer stays over the same plot. For a static readout pass `.hovered(.Some(1))`. The line axis fits up to 12 labels by default. `.max_x_labels(0)` hides that strip while preserving the band names.

## Workspace and timeline geometry

- Pass ordered visible `(pane, Rect)` pairs to [resolve_drop_target](../src/dock.blood) with the workspace rectangle, pointer and `DockZoneConfig`. For a maximized pane pass only that pane covering the workspace. Use `preview_rect` with the chosen target and split share.
- In [NodeGraphState](../src/node_graph.blood), add nodes in drawing order, call `measure_viewport` with the current pane size, and pass pane-local points to the camera. `visible_node_ids` takes overscan in world units.
- [Clip timeline](../src/clip_timeline.blood) positions use signed 64-bit whole frames. Keep scroll and zoom in double precision. Pass lane-local x to `zoom_around_x` and each moving edge's raw and original frame to `find_best_snap`. The snap threshold stays in screen points.

## Headless permission fixtures

Use [Credentials.memory()](../src/credentials_privacy.blood) for disposable test data only. A service write replaces all its accounts. Use `write_account` to preserve siblings. Wipe owned read results and delete entries before teardown. No persistent OS store or guaranteed erasure on drop is available here.

Create one `HeadlessPrivacy {}` per fixture. Set the initial status with `set_headless_status` and the next simulated response with `set_headless_request_result`. The override persists until cleared. `request` calls back synchronously. Inspect `take_open_settings_requests()` to drain the ordered requests without opening settings.

## Image and media coordinates

Keep one [ImageZoom](../src/image_zoom.blood) per image. Call `measure(window,natural,band)` after a size change. It returns the preview body and fitted image size. Subtract the body origin before passing pointer positions to `hits_image`, `zoom_at`, `wheel` or `magnify`. Scale 1 fits the image. Call `actual_size()` for its original size. This camera applies changes immediately.

For a modal preview, draw the page first. While open, call `f.image_preview(zoom,move body,out,fit,into,close)` with your full-window content and four action messages. Close receives focus. The optional seventh argument is a page key for focus return. A missing or disabled target falls back to the live opener. To place just the bar in a custom surface, use `zoom.controls(out,fit,into,close)`.

Handle a child popup first. For Escape, check `f.dismiss_popup(f.path(["image-preview"]),e)` before calling `zoom.key(e)`. For other keys call `zoom.key(e)` directly. On `.Some(false)` redraw, on `.Some(true)` close, and on `.None` continue routing input. This lets a zoomed image fit on the first Escape even if a zoom command has just arrived. See the [preview focus example](../tests/image_zoom_tests.blood).

For [media comparison](../src/media_viewer.blood), pass a single `ViewerCamera` to `compute_viewer_layout`. Choose the pane with `pane_at_point` and store annotation points in normalized media coordinates. Convert to export pixels only when exporting. `evaluate_ghost_visibility` takes an authored frame, hold length, playhead frame and ghost configuration.

Call `f.media_annotations(key,origin,state,layout,frame,ghost)` after drawing the media. Route events through `state.handle(e,f,key,layout,frame,brush)`, including moves, releases outside the viewer, and cancellation. Use the same layout and secondary frame in both calls. The viewer tracks the pressed pane and handles focused undo and redo. For input already in viewport coordinates, use `state.annotate` with your own capture logic. See the [two-up and wipe tests](../tests/media_viewer_tests.blood).

## Code selections and highlighting

Convert a [GutterEvent](../src/line_selection.blood) with `to_line_event()` and feed it to `LineSelection.step` with a visible row lookup. Report the selection on `.Ended`. Send `.Cancel` on capture loss. Source offsets are zero-based and displayed line numbers start at one by default.

[Syntax](../src/syntax.blood) maps lexer captures to styled byte ranges. Supply an explicit palette in enum order. For a synchronous callback lex only the prefix ending at `Syntax.coloured_len(source)`. Pass each ordered UTF-8 byte range and capture name to `Syntax.push_highlight(mut runs,start,end,name)` and stop on false. `theme.spans(runs,offset)` shifts the ranges into the containing text. `Syntax.known(tag)` includes automatic fallback tags. The caller supplies the lexer.

## Read a unified patch

Use [parse_diff](../src/diff.blood) with a complete Git or unified patch. It strips ANSI formatting and returns one `FileDiff` per file, including binary and mode-only entries.

~~~blood
let files = salty.parse_diff("--- a/x\n+++ b/x\n@@ -1 +1 @@\n-old\n+new\n")
let text = files[0].line_text(.{side:.New,line:1})
let rows = files[0].hunks[0].split_rows()
let normalized = files[0].patch()
~~~

Line numbers start at one. A lookup outside the patch returns `.None`. A split row contains one zero-based hunk line index or a pair of removed and added indices. Each paired line's `changes` holds at most one half-open UTF-8 byte range enclosing the edits. If either line exceeds 1,000 UTF-16 units, the pair has no word marks. Export normalizes headers and quoting. See the [tested scope](engineering/rune-parity.md#diff-patch-comparison).

## Decode a streaming ANSI log

Keep one [AnsiLog](../src/ansi_log.blood) per input stream. Pass raw chunks to `push_bytes` when a read can split a UTF-8 scalar, or use `push` for complete UTF-8 chunks. Call `finish()` at end of input. For a complete string use `salty.AnsiLog.parse(text)`.

~~~blood
let log = salty.AnsiLog.new(.Some(2000))
log.push("[12:34:57] \u{1b}[33mWARN\u{1b}[0m slow query\n")
log.finish()
let warnings = log.matching_lines(.Some(.Warn),"query")
let matches = log.find_matches("slow")
~~~

The optional limit counts retained lines, including an open last line. A single long line can still consume memory. Use `line(index)` to snapshot one retained row and `row_key(index)` for its stable identity across evictions. Search, style and hyperlink ranges count UTF-8 bytes in decoded text. Use `slice_lines` to copy a clean range or `plain_text()` to join all retained lines. An OSC 8 URI is metadata. The decoder never opens it. See the [tested scope](engineering/rune-parity.md#ansi-log-comparison).

## Feedback and details

The [transfer recipe](../tests/consumer/recipes.blood.in) combines a removable tag, an avatar, progress and a disclosure. Run `blood test -k "transfer feedback"` in the starter.

- Use `salty.progress("copy","Copy",.Some(0.4))` for a fraction between zero and one. Use `.None` for an unknown total. In a column the track stretches to the available width. Give it a width or a grow share in a row. Use `salty.progress_circle("backup","Backup",0.4)` for a compact readout. Both accept localized `value_text`.
- Use `salty.loader("busy")` for a rotating ring or `salty.spinner("scan")` for dots. Give each indicator a stable name and pass a localized label for assistive technology. Remove it when work finishes. Reduced motion holds a still pose by default. Use `salty.LoaderMode.Paused` to keep the current angle. Reserve `salty.LoaderMode.Essential` for work where the motion itself conveys necessary information. Pause it with `salty.LoaderMode.EssentialPaused` to retain the visible angle even under reduced motion.
- To avoid flashing a loader for short tasks, send `out.send(.After { token, ms: 150 })` when work starts. Give each task a distinct token. On `e.kind == .Timeout && e.data.key == token`, show the loader and return `.Redraw` only if that task is still busy. This delay also works with reduced motion.
- A decorative `salty.skeleton()` reserves a 14 DIP line. For a paragraph, use `salty.skeleton(14.0,.None,30.0,.Some(3)).named("summary")`. The three bars share a pulse, leave 8 DIP between lines and shorten the last line to 60% width. Name sibling paragraphs separately so each has its own line keys. Use `.w(200.0)` on the paragraph for a fixed width or place it in a column to fill the available width.
- Group related content with `salty.card("files","Files","Available offline",t)`. Pass body children and actions after the accent and leading icon. A title indents the actions by 24 DIPs. An action named `open` has the path `["files","body","actions","open"]`. Apply fill and shadow to the returned element when needed. For custom drawing, `Frame.card` paints a raised surface.
- For a notification that stays in the layout, use `salty.callout("sync","Saved","Available offline",t)`. It defaults to an informational note. Set `alert` to `true` only for urgent changes. The variant controls color and icon independently. Supply `a11y_label` to override the accessible name and `description_style` to change the description typography. Body children live under `sync/body`. Add a trailing button with `.child(...)`.
- Use `salty.description_list("info","File",[("Owner","Alex Jones")],narrow,t)` to stack terms above their values when space is tight. Selection copies the values by default. Enable `selectable_labels` to include terms. Use `dividers` to separate rows and `label_align` to align the terms.
- Add `salty.accordion_item("details","Details",open,Intent.Details,move content,false,t)` to `salty.accordion("files","Transfers")`. Handle the typed message in the app. Keep one open key for exclusive expansion or a set for independent panels. Place sibling items directly in the same named group. Give nested groups distinct names. The nearest named scope determines which headers share arrow navigation. Enter and Space activate the focused header. Up and Down cycle through enabled sibling headers. Home and End jump to the first and last enabled header. These keys move focus without expanding a panel. Keep focus on the header during opening. Tab reaches the children once entry finishes. Closing a panel restores focus to its enabled trigger when focus was inside. The `disabled` argument disables the trigger. Apply `.disabled()` to the whole item to exclude the subtree from keyboard and accessibility navigation. The panel in this example reserves the sibling name `panel-details`.
- For initials behind a photo, place centered text before `salty.image(path)` inside a square `salty.el()` and apply half the side as the radius to both the background and image. Supply the initials and status in app state. Give a group with one action a single named press target and include its current status in the accessible label. Keep a removable tag on its own target. Use `Style.fill` on `salty.badge` for the compact pill and `.fill(...)` on the enclosing layer for a larger background.

## Build a settings form

Start with `settings_form` in the [offline recipes](../tests/consumer/recipes.blood.in). The [Reading preferences app](../examples/preferences.blood) connects the controls to a live preview and tests edits at a width of 360 DIPs.

- Use `salty.segmented<Intent>("mode",items)` for a few mutually exclusive choices. Give each item a name, label and message and derive exactly one `selected` flag from app state. Tab enters the selected enabled choice, falling back to the first enabled choice. Return `.Quiet` for unhandled key events. This lets dispatch send `.Activate` when arrows change focus or Enter or Space activates the focused button. Accept the action by updating the model and returning `.Redraw`.
- For [document tabs](segmented.md#document-tabs), keep a `salty.TabStrip` in app state. Use `f.tab_strip` for the headings and `tabs.panel` for the selected content. A close request leaves the tab open until the app accepts it. Try `blood test -k "document tabs"` in the starter.
- Call `.prompt("host","Host",.{ required: true })` on `salty.field`, `salty.picker` or `salty.slider`. Give the wrapper a persistent label and the child its own name and prompt. The path `f.path(["settings","host","input"])` resolves to the editor key. The app validates the value and decides whether Save is available. `required` marks the label. A nonblank `error` replaces `help` until cleared. Pass `.{ hide_label:true }` as the prompt style to omit the visible label and keep its accessible name. Use `prefix` for wrapping guidance above the control that remains visible during validation. Use `description` for guidance that stays in the accessible name before either message and takes no extra space.
- Keep the `Picker` and `Field` in the app across paints. Call `app.edition.handle(e,f,mut out)` first. Redraw on `.Chosen(_)` or `.Changed`, return `.Quiet` on `.Consumed` and continue on `.Ignored`. When `app.heading.handle(e,f,mut out)` returns true, redraw so selection and validation feedback follow the edit. Route remaining events to `f.action<Intent>(e)`. [Event handler](../examples/preferences.blood) · [Picker and editor behavior](pickers.md)

## Keys and moving controls

A local name is unique among siblings. `f.path(["tools","save"])` follows its parents. For a control that moves at a breakpoint, use `.identified("save-$id")` and resolve its key with `f.identified("save-$id")`. Include the component instance, item and part if several copies can appear in the same window. Reserve each ID once per paint, including closed reveal content.

Moving the same role and bound message preserves the identified control's key and focus. Changing the role or encoded message of an ordinary button retires its old key and cancels a captured press. Removing it for a committed paint also retires the key. Fields and pickers keep app-owned state. Give their editor, trigger and choice slots distinct positive keys below `2^63`. [Reparenting tests](../tests/authoring_tests.blood#L52) · [Field and picker guide](pickers.md)

## Last good screen and pre-commit validation

Use `View.issue()` to check a declaration before mounting. Inspect `f.issue()` for the first failure during the paint. Its `path`, `property` and `reason` identify what to repair. Typical failures include duplicate IDs, blank accessible labels, invalid icon paths, nested actions and invalid geometry. An artwork path check validates its spelling. Image loading occurs during presentation.

A rejected keyed paint restores the previous display list, accessible controls, hit targets and action routes. The revision stays fixed. On the first failed mount, the frame discards provisional controls. This rollback covers keyed publication. The app owns any changes it made to its model. [Validation](../src/view_check.blood) · [Publication](../src/transaction.blood) · [Rollback tests](../tests/authoring_tests.blood#L104)

For an app that accepts layout suggestions while running, expose a small [edit surface](edits.md). Register the allowed icon and message choices in app code. Apply a batch against its base revision and redraw on acceptance.

## Motion, reduced motion and reveal management

Set control state in the app and let the window schedule its own wakes. Use `Frame.transition` for selection, feedback, disclosure or pulse. Request each property once per key per paint. Use `Style.animate_layout` for keyed movement. Reserve custom property IDs from 1000 upward for lower-level tracks. [Motion guide](motion.md) · [Managed properties](../src/transitions.blood)

Keep the drawer and its children declared with `.shown(open,.{ restore_id: "queue" })` in both states. Mark the trigger with `.identified("queue").expanded(open)`. Closing removes input and accessibility immediately, then paints the exit. A measured stack or column shrinks the child's visible height and adjacent gap together. Use `.w(width)` in a row for a horizontal drawer. Reopening reverses from the current pose. [Measured reveals](reflow.md) · [Vesper queue](../examples/library.blood) · [Reversal tests](../tests/reflow_tests.blood)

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

On Windows or little-endian Linux, install BLOOD 0.0.30, LLVM, Python 3.10+ and FFmpeg. Replay a named action across three window sizes and check a moving control.

~~~powershell
python -B tools/premium/offscreen.py --app examples/library.blood --factory 'Library {}' --scene queue --sizes 360x800 768x585 1120x800 --times-ms 0 18 65 180 550 --tap 18 queue
python -B tools/premium/offscreen.py --app tools/premium/reveal.blood.in --scene reveal --width 280 --height 80 --times-ms 0 16 56 96 136 176 216 316 --tap 16 Next --watch 42
~~~

Use `--font assets/Inter.ttc` when previewing neutral controls from this checkout. The packaged starter loads the same Inter Regular, Medium and SemiBold faces with default spacing on Windows and Linux. Its default preview selects the collection automatically. If your factory already installs a font, omit the flag.

Use up to 64 increasing sample times starting at zero. A sample first handles due timers, then coordinate clicks, moves, presses, releases, wheel input, named taps, keys, preedit and committed text in that order. Use separate samples to inspect a held press or a drag. For example, `--move 20 42 30 --down 40 42 30 --move 90 80 30 --up 120 80 30` selects text in a field. The renderer answers the same shaped text hits as the desktop. Use `--key 150 ctrl+35 --key 180 shift+13 --composition 220 に --text 260 日本` to exercise editing. For a held Space, use `--key 50 down+32 --key 300 repeat+32 --key 600 up+32` and include each time in `--times-ms`. The JSON records text event times and kinds only. Captures can show the entered text. File, clipboard and native dialog commands are not executed.

Open `build/offscreen/reveal-280x80-strip.png` alongside its JSON report. Compare the queue strips before, during and after the toggle. In each sample, `tree.nodes` reports layout, targets and resolved font settings. The separate `semantics` array lists the roles, bounds and [state bits](services.md#native-boundary) ready for native publication. An open menu can reuse the key of its blocked trigger. Values and editor labels are omitted from this array. Repeat with `--reduced`. Use the [layout recipes](flow.md#reproduce) for narrow and wide windows and the [playback fixture](controls.md) for icon and queue changes. Live pacing, display scaling and assistive technology require separate desktop checks. [Preview driver](../tools/premium/offscreen.py) · [Report tests](../tests/tools/test_offscreen.py) · [Validation](validation.md#replay-a-packaged-application-on-windows-or-linux)

## Focused local checks

Use the [quick performance checks](quick-perf.md) for allocation counts, scheduling, motion and list scaling. The [inspection benchmark](inspection-cost.md) measures recording and snapshot capture separately.

Run from the checkout root with BLOOD 0.0.30 and LLVM on PATH.

~~~powershell
blood test tests/element_controls_tests.blood tests/authoring_tests.blood tests/binding_tests.blood tests/flow_tests.blood tests/services/button_content_tests.blood tests/edits_tests.blood examples/console.blood examples/library.blood
blood test tests/segmented_tests.blood tests/form_field_tests.blood tests/reflow_tests.blood examples/preferences.blood
python -B -m unittest discover -s tests/tools -p "test_*.py" -v
python -B tools/check_changed.py --plan
~~~

The [integration suite](validation.md) covers the release checks and host-specific limits.
