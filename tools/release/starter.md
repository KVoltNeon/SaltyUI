# Build a SaltyUI app

Open a terminal in this folder. You need BLOOD 0.0.27 on PATH and the [native tools for your platform](https://github.com/KVoltNeon/SaltyUI#build-from-source). The starter privately loads Inter Regular, Medium and SemiBold from `assets/Inter.ttc` on Windows and Linux. macOS uses system fonts. Keep the [Inter license](assets/Inter-LICENSE.txt) with the collection. The photo counter uses a measured toolbar, an animated appearance switch and a searchable picker. Resize to see wrapping, reverse the switch mid-slide or type "coast" and press Enter. Its headless test uses a controlled clock.

~~~sh
blood run salty.blood -- offline
blood test
blood build desk.main -o counter.exe
~~~

Run `./counter.exe` here. On Linux and macOS use `-o counter` and run `./counter`. In [desk/main.blood](desk/main.blood), keep state in `Library`, render it in `view` and handle `Intent` in `event`. Both methods are pure. Send host requests through `out`.

Run `python -B tools/recipes.py mixer slider` to find tests by name, symbol or component. Every word must match, in any order and ignoring ASCII case. Omit the words to list all examples. Use `python -B tools/recipes.py --run mixer slider` to run a single match with BLOOD. If several tests match, add another term.

Copy the declarations you need from [desk/recipes.blood](desk/recipes.blood) under `namespace desk` in `desk/main.blood`. Recipes live in `desk.recipes`, so names can overlap. Look up parameters in [components.json](components.json) and follow `source` under `salty/`.

Captions need owned strings. Clone borrowed slices as in `salty.text(item.day[0..3].clone())` for ASCII weekdays. Use `Vec<salty.El>` for growing lists since `[move child]` infers a fixed array. Separate `match` arms with commas or newlines. Parenthesize struct literals in conditions like `if value == (Selection {}) { ... }`.

## Preview

After the offline restore, run the following command here on Windows or little-endian Linux with Python 3.10+, BLOOD, LLVM and FFmpeg on PATH.

~~~sh
python -B tools/premium/offscreen.py --sizes 300x540 480x458 800x560 --times-ms 0 18 80 380 --tap 18 theme
~~~

Check the heading and switch in all four frames. The root uses `.motion(.Still)` so the canvas changes with the text at 18 ms. The switch thumb uses the text color for contrast and keeps moving until it settles.

For a different font, pass `--font path/to/font.ttf` and use the same file in `salty.install_font` before window creation. Omit the flag if your scene factory installs its own font and supply that factory with an explicit `--app`. Open the strips and JSON in `build/offscreen`. Each size starts with a fresh `library()`. Pass `--factory "my_app()"` to use a different constructor. Use `--tap 18 add` for the counter or `--reduced` to check reduced motion. Use unique visible names. Reports flag shortened text and show the measured font size, line height and available space. Inspect the frames for contrast and balance as well. A controlled clock cannot measure live smoothness.

## Compose a screen

Build each component as a function returning `salty.El`. Use `salty.toolbar().gap(8.0)` to wrap controls at their measured widths, or `salty.grid(240.0).gap(12.0)` to fit as many equal columns as the available width allows. Both take `.child(...)`, `.children(move items)` or `.push(...)`.

Call `f.show_actions<Intent>(move root,t)` for a window, `f.place_actions<Intent>(bounds,move root,t)` for an exact region, or `f.fit_actions<Intent>(bounds,move root,t)` to draw at the supplied width and get the measured height. The last call returns `.None` on failure. Try `blood test -k "typed mixer"` in the 0.5.0 starter for a working slider and switch. For two handles on the same rail, keep a `SliderRange` in app state and call `clip.handle(e,f,Trim.Start,Trim.End)` so each edit respects the latest opposite endpoint. Run `blood test -k "interval handles"` to try it.

For dates, colors and virtual collections, start with the schedule and outline examples in [desk/recipes.blood](desk/recipes.blood). Run `blood test -k "scheduled entry"` or `blood test -k "virtual outline"`. Keep row IDs stable across sorting. The app owns the current values and selection.

For a typed number, keep a `NumberField` in app state and mount it with `salty.number_field`. Run `blood test -k "decimal drafts"` to try editing, rejecting and rounding a gain value.

See `print_shelf` in [the recipes](desk/recipes.blood) for a square photo, gradient overlay and fitted heading. Run `blood test -k "responsive print shelf"` to check its two widths.

Give each item a stable name and reuse local control names. The frame animates named layers automatically. For expandable rows, see [Drawers](#drawers).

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

In `Application.view`, pass the composed tree to `f.show_actions<NoteAction>(move notes)`. In `event`, handle any open picker and active editor first. Read `f.action<NoteAction>(e)` once. Match `.Pin(id)` or `.Open(id)`, update the model and return `.Redraw`. Return `.Quiet` for unhandled input so dispatch can turn a click, Enter or Space into a single activation. Run `blood test -k "named rows"` for the recipe.

- For a scrolling root, use `let notes = salty.col().named("Notes").scroll()` and `notes.push(note_row(42,"Walk",false))`. Stable row names preserve reading position. In `event`, use `out.send(.RevealRow(f.path(["Notes","note-42"])))` for a jump. See `elements.modifiers.scroll` and `defaults.scroll` in components.json.
- After commit, `f.path(["Notes","note-42","pin"])` returns the key under those named ancestors. With inspection enabled, `f.locate("pin","note-42")` also finds it. Sorting preserves identity. Look up the key again after removing a control and bringing it back, or moving it to another named parent.
- Include the record ID in actions such as `NoteAction.Pin(id)`. If the selection changes while a button is held, rebinding the message cancels the unfinished press. Changing only the label keeps the same action.
- `show_actions<T>` checks each binding by decoding its JSON as `T` before paint, including hidden and disabled controls. Two enums with identical encodings cannot be distinguished. Give every button a binding, including `.on(...)` on an embedded View button. Field and picker bindings are optional.
- A closed `.shown(false)` drawer still checks names, labels and control declarations. Descendants have no live paths, targets or animation tracks. Inside a button, a `salty.paragraph(...)` shares the button's accessible name. A nested button keeps its own name and action.
- For numeric IDs, keep `.on_press(41,"Import")` and handle `.Activate` by key. Use `f.show(tree)` or `f.place(rect,tree)` to mix numeric and typed controls without a tree-wide type check. Choose one name or one numeric key per layer. The frame rejects duplicate names in one scope. Check `f.issue()` after failure. Commit restores previous controls, focus and revision.
- `salty.row()` vertically centers its children. `salty.col()` stretches them to the available width. `salty.el()` overlays layers back to front. Use `.center()` or `.align(.End,.Center)` for intrinsic children. Use `.absolute(x,y)` inside a parent for a freely positioned child. Use `.w(w)`, `.h(h)`, `.size(w,h)`, `.pad(all)`, `.padding(x,y)` and `.gap(d)` in DIPs. `.grow()` and `salty.spacer()` share remaining main-axis space. Build lists with `items.push(move child)`. Chain temporary expressions directly.
- `salty.text(value).font(18.0,600,.Serif).line_height(28.0)` inherits ink. Other families are `.System` and `.Mono`. Tracking is in DIPs on a single line. Use `salty.paragraph("copy",value)` for wrapping or `salty.label("copy",value)` for a single fitted line.
- `salty.icon(salty.Icon.search(),18.0)` takes its color from the parent. Check `icons.builtins` in components.json before drawing a new path. Some icons have both outline and solid forms, such as `Icon.star()` and `Icon.star_filled()`. Use `salty.Icon.outline(path)` or `salty.Icon.filled(path)` for custom 24-unit SVG paths.
- Layer gradients with `.gradient(top,bottom)`, use `.clip().radius(16.0)` around children, and add `.shadow(color,blur,y)` outside the clip.
- `.on_press(41,"Import")` gives any layer a stable numeric identity, hit area, focus ring, semantics and spring feedback. Add `.checked(on)` to a press binding for checkbox semantics. `.hover_scale(1.03)` zooms the paint. A child with `.group_opacity(0.0,1.0)` fades in over a hovered parent button. Use `.selected(on)`, `.disabled(off)` and meaningful names. Children without their own actions stay decorative.
- `.named("tile")` or `.key(42)` animates position, size, fill, radius, opacity, border color, scale and explicit ink. A button already has its key. Choose stable, unique numeric IDs from `1` through `0x7fffffffffffffff`. The upper half of `u64` is reserved. Motion retargets in flight and defaults to `.Settle`. `.Snap` is a short spring. Other springs include `.Reflow`, `.Glide`, `.Morph`, `.Pop` and `.Drift`. Use `.motion(.Still)` for immediate changes, pointer tracking, scrolling or a timeline.
- `salty.symbol(43,on,salty.Icon.play(),salty.Icon.pause(),20.0)` morphs at the same optical center. A keyed, centered text layer rolls through short caption changes. `salty.page(44,tab,move content).grow()` dissolves between panels. Change the revision, keep the panel key. `.transition(45,photo_id)` does the same on any layer. For a custom painting, remember `let first = f.scene.len()` before drawing and call `f.transition_from(first,46,tab,rect)` afterwards. Set the fifth argument true for an opaque background. By default the new content owns input immediately. Replacing a panel at a different rectangle settles directly. Snapshots are bounded to 4096 commands, 8 MiB and four consecutive interruptions. Prefer stable keys for continuous changes.

- `on_press`, `key`, `transition` and `symbol` share a single positive ID on a layer. Repeating it is safe. Different IDs, duplicate IDs across layers, blank press labels and labels containing NUL reject the frame.
- By default, a moving child follows its keyed parent. Add `.matched()` to the same keyed child in both layouts for window-space motion across parents. It still paints under the destination clip and in sibling order.
- For a panel that should accept input only once visible, use `salty.page(44,tab,move content).guarded()` in every state. It reserves the panel bounds until the dissolve settles. Reduced motion settles immediately. On a rounded `.clip()`, `.guarded()` requires a descendant's target to share visible area with all guarded clips at once. Partly visible targets keep rectangular hit areas. An embedded `View` is checked as a unit.

Use direct drawing for custom artwork, plots or dense surfaces. All layers share the frame clock and reduced motion preference.

For a hand-painted button, call `f.control_target(key,rect,name)` once per frame to register pointer, keyboard and accessibility together. Check the result before drawing. Call `f.focus_ring(key,rect)` after painting and handle `.Activate` once. If you already use `.press` on an element, it registers the control for you.

## Command menus

Keep a `salty.Menu<Intent>` in the model and use `salty.menu("file",app.file,"File")` inside a row. These commands use the starter's existing actions.

~~~blood
let file = salty.Menu.new<Intent>(80)
let _ = file.add(81,"Reset",Intent.Clear,.{ shortcut: "Ctrl+R" })
let _ = file.add(82,"Dark appearance",Intent.Theme,.{ checked: .Some(false) })
~~~

Call `app.file.handle(e,f,mut out)` before handling page shortcuts. Apply `.Run(action)` once, redraw for `.Changed`, return `.Quiet` on `.Consumed` and continue on `.Ignored`. Update the check with `app.file.update(82,.{ checked: .Some(app.dark) })` after a theme change. Each update replaces the options. The defaults are an empty shortcut hint, no check and `disabled: false`. Bind actual shortcuts in the app. For submenus, pass another menu to `file.submenu("Export",move export)` with unique keys throughout.

## Drawers

Keep the drawer declared in both states. Use one boolean for `.expanded(open)` on the trigger and `.named("details").shown(open)` on the drawer. The next paint updates the trigger. Drawer input and accessible text wait for entry to finish and disappear on close. See `print_row` for `.shown(open,.{ x: 16.0,restore: "toggle" })` and focus return to a named sibling. Run `blood test -k "print inspector"`.

Rows animate width, columns animate height and both animate gaps. Size fixed parents for full expansion. Two 44-DIP rows and this 40-DIP slot need 128 DIPs plus gaps and padding. The centered 20-DIP line fades in once the slot opens past 30 DIPs. Adjust `fade_after` (0 to less than 1) for your font and focus ring. See `defaults.presence` in `components.json`.

~~~blood
let line = salty.row().named("detail").h(40.0).center()
    .child(salty.text(description).h(20.0))
    .shown(open,.{ y: -20.0,exit: .Settle,fade_after: 0.75 })
~~~

## Component catalog and recipes

Inspect [the seven bundled scenes](assets/atlas/README.md) and the image transition in `desk/main.blood`. Choose a subject and position the crop at compact and wide sizes. For an original illustration, `tidal_print` in `desk/recipes.blood` builds a two-ink print from scratch. Keep it in app state and reuse it with `f.pixels`. Large static assets are cheaper as local PNGs or JPEGs. Inspect `artwork.helpers` for the available methods.

1. Match the runtime SHA-256 in `salty.lock` to `runtime_sha256` in `components.json`. Use the matching app files when you change versions.
2. Look up `elements.constructors` or `elements.modifiers` for behavior and defaults. For `View` controls, read `controls` for properties, child rules, validation and named recipe tests. After offline restore, open each `source` path under `salty/` for implementation details.
3. Follow `elements.preview` to `CardPreview` in `desk/recipes.blood`. Run `blood test -k "preview a typed card"` to click the named card, sample its motion at 80 ms, edit its title and reverse it. Inspect `before.json()` and `during.json()` for the two trees. The test checks that an old snapshot cannot click the edited card.

For custom button content use `salty.visual_button("play","Play track",Intent.Play,move content)`. Use `.identified("play")` to keep focus across named parents. The existing `salty.control(move view)` bridge keeps older subtrees usable.

With a separate caption, `salty.toggle("mute","Mute alerts",on,PanelAction.Toggle,.{ hide_label: true })` keeps the accessible name without repeating the text.

For rapid slider or switch changes, pass the latest accepted value to `f.change_from(e,PanelAction.Gain,.Range(app.gain))` or `f.change_from(e,PanelAction.Toggle,.Checked(app.muted))`. `f.change<PanelAction>(e)` uses the last committed value until repaint. Use a distinct action per item.

Run `blood test` for all examples. Remove `desk/recipes.blood` when you no longer need its tests.

Start with `reading_tools` for an animated screen. Keep the same control name across changes. A button already responds to quick clicks and animates its caption. Use `View.toolbar(...).reflow()` to move the neighbors with it. Use `View.icon_toggle` for two silhouettes and `Icon.play()` and `Icon.pause()` for playback.

For original artwork, draw between `f.begin_button` and `pose.finish(mut f)`. Use the returned hover and pressure values for the surface and `f.symbol` for a reversible glyph. Give a title its own type treatment with `.{ family: .Serif, size: 22.0, line_height: 32.0 }`. Compute `salty.contrast_ink` against the current opaque background during a theme transition.

See `motion.helpers` and `typography.helpers` in the catalog. Use `Frame.animated_label_width` for manual layout, `Frame.page_transition` for navigation with an outgoing passive page and `Frame.animate_rect_since` for one item moving between layouts. Check at least one interrupted transition and reduced motion with the controlled clock.

When a replay depends on text width, wrap, or baseline, call `salty.draw_measured(app,mut f,packet,time_ns)` inside `provide { salty.Graphics }`. This uses the desktop text measurement loop without opening a window. Keep `draw_at` for pure tests and seed exact values with `f.set_label_metrics` when needed.

Start with `settings_form` in `desk/recipes.blood` for a settings screen. For a radio group, a wrapping note and several tags, see `annotation` and run `blood test -k "annotate a selection"`. Look up `Field.multiline`, `Picker.select_many` and `Picker.selected_ids` under `elements.editors` in `components.json`. Choose stable, unique keys for the note, trigger, search and options. Keep both editors in app state across paints.

- In `View.segmented`, bind each button with `.on(...)` and derive exactly one `selected` flag from app state. Tab enters the selected enabled button. Return `.Quiet` for unhandled key events so dispatch can send `.Activate` after an arrow key, Enter or Space. Read `f.action<SettingsIntent>(e)` on activation, update the selection and return `.Redraw`.
- In `View.form_field`, keep the `Picker` and `Field` in the app. Route events through `Picker.handle` first, then `Field.handle`, then button actions. See the picker match in `desk/main.blood`. The app validates input and sets `error` to replace `help`. The `required` flag labels the field.

## Test input before the next paint

Add this test to `desk/main.blood`. A `.Focus` event gives the window focus. Dispatch applies `.Focus` commands to controls before returning. Repaint before reading updated accessibility flags. Keep `out` for inspection and inject host replies separately.

Use client DIPs and left button 1. Return `.Quiet` on unhandled input so dispatch activates the pressed button on matching release or the focused one on Space (32) or Enter (13). Tab is 9.

~~~blood
test "click then use Space and Enter before the next paint" {
    let app = library()
    let f = salty.Frame.new(0,0,salty.Rect.new(0.0,0.0,480.0,458.0))
    let out = salty.Commands.new()
    let size = salty.Packet { width: 480.0,height: 458.0 }
    salty.draw_at(app,mut f,size,0)
    let _ = salty.dispatch(mut app,mut f,.{ kind: .Focus,data: .{} },mut out)
    let add = f.path(["add"])
    let .Some(box) = f.target_bounds(add) else { assert false; return }
    let left = salty.Packet { key: 1,x: box.center().x,y: box.center().y }
    for kind in [salty.Kind.Down,salty.Kind.Up] {
        let _ = salty.dispatch(mut app,mut f,.{ kind,data: left },mut out)
    }
    assert f.focus == add && app.count == 1
    for key in [32u64,13] {
        let _ = salty.dispatch(mut app,mut f,.{ kind: .KeyDown,data: .{ key } },mut out)
    }
    assert app.count == 3 && f.revision() == 1
    salty.draw_at(app,mut f,size,0)
    assert f.access.find(add,.Button,.{ focused: true }).is_some()
}
~~~

Mark repeated `.KeyDown` events with `delta: 1.0`. Default activation ignores repeats. Custom handlers can check `e.key_repeat()`. Unmarked downs count as fresh presses.

`f.access.find(key,.CheckBox,.{ checked: true })` matches the exact role and flags. Add `focused: true` for a focused toggle. Omitted flags must be false. For geometry alone use `f.access.entry(key)`. Compare fractional DIPs with a tolerance such as `(actual-expected).abs() < 0.001`. Check state exactly. Reflow can restart hover under a stationary pointer. Allow another sample before asserting idle.

## Manage the runtime

For a local checkout, use `blood run salty.blood -- local ../SaltyUI` before rebuilding. Run it again after editing the checkout. `blood run salty.blood -- sync` restores the locked version. Edit framework code in the checkout. The helper protects the generated salty folder against accidental replacement if you edit it directly.

Commit `salty.lock` and `salty.blood`. Git ignores `.salty-cache`. For unpublished pins, keep the matching SaltyUI ZIP to restore the cache. For published pins, `blood run salty.blood -- sync` can fetch the release via curl.

To change versions, choose a [published tag](https://github.com/KVoltNeon/SaltyUI/releases) and replace `TAG` in `blood run salty.blood -- update TAG`. Review the lock change and retest your app. See [updates and rollback](https://github.com/KVoltNeon/SaltyUI/blob/main/docs/updates.md). Native FFI runs trusted code. Review the source and lock before use.

The example is licensed under MIT. Keep relevant licenses and runtime notices when distributing your app. See [attribution](https://github.com/KVoltNeon/SaltyUI/blob/main/NOTICE.md).
