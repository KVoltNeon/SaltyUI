# Buttons with artwork

Use `salty.icon_button`, `salty.icon_toggle` or `salty.icon_label` for standard controls. For a composite target use `salty.visual_button("play","Play track",Intent.Play,move content,.Quiet)` with decorative `El` children. Put other actions beside the button. See [Library](../examples/library.blood) for both patterns. The following examples also cover the compatible `View` and `Frame` APIs.

Keep the same button key when switching its icon between `Icon.play()` and `Icon.pause()`. The two shapes morph in place, including when the user reverses during playback. Update the action name at the same time. The theme's `motion.playback` curve controls the timing. For a custom transport, `f.playback_glyph(key, rect, playing, color)` draws just the glyph. Pair it with `f.control_target(key, rect, name)` and `f.focus_ring(key, rect)`. Handle `.Activate` once for that key.

With `WidgetTheme.light()` or `WidgetTheme.dark()`, stock text and icon buttons keep their size during a press. Use `.Secondary` for a raised surface, `.Quiet` for a transparent one, `.Outline` for a transparent face with a 1 DIP border and `.Primary` for contrast. Use `.Warning` for cautionary text on a neutral face and `.Destructive` for a filled destructive action. Override `theme.warning` to change the warning ink. A hover lights the face immediately. Pressure builds and releases independently, so dragging off and back keeps the current motion. Disabled buttons dim the face, ink and icon together. An explicit palette of state colors takes precedence.

Switch to `.Loading` while a submission is pending. Supply a status label such as Saving. The button remains legible and disabled, even with `.disabled(false)`. This intent draws a quiet inset border and leaves any progress artwork to the content. A single loading button can occupy the primary slot in `View.actions`. Keep the same key when returning to the enabled action.

For a Copy button that reports success, see `CopyExcerpt` in the [starter recipes](../tests/consumer/recipes.blood.in). It copies the selected static text or falls back to the supplied excerpt. A host with `salty.Services` can pass the result of `salty.clipboard_write(f.handle,value)` to `finish_excerpt` together with the matching attempt ID. A failed write offers Retry. A successful write shows Copied for two seconds. Repeated attempts ignore earlier replies and timers. Reserve a distinct timer range when combining this example with other timed controls.

Run `blood test -k "copy feedback"` in the starter to inject success and failure without touching the clipboard. The normal application command `.Copy` reports a failure via `.Error`. It provides no positive acknowledgment. The `.Copied` event belongs to a cut. Use plain `.Copy` when a positive confirmation is unnecessary.

Use `.press_scale(0.965)` for a small contraction, or `.hover_scale(1.05)` to enlarge a button on hover. `Style.press_scale` defaults to automatic (`-1`). Direct `WidgetStyle` calls, literal themes, custom artwork and selected buttons retain the original 0.965 press scale. Scaling leaves the hit region, accessible bounds, focus outline and neighboring controls fixed. Reduced motion skips scaling and settles colors immediately.

For built-in button feedback on a custom surface, unwrap `f.begin_button(key, bounds, name, style)`. Use `pose.hover` and `pose.pressure` to draw the surface, then call `pose.finish(mut f)` exactly once. This takes care of semantics, hit testing, scaling and focus. Clamp spring values before using them as opacity. Keep clips balanced within the group.

For custom motion, call `f.control_target` once per live control. It pairs input and accessibility without painting. It returns false on a blank name, empty bounds or an occupied key and adds nothing. For a slider, use `f.control_target(key, bounds, name, .Slider, .{}, readout, .Some(hit))` and handle range changes in the app. An empty hit keeps the tab stop. A disabled control exposes only semantics.

Short button captions roll automatically on the same key. For an immediate replacement, use `.motion(.Still)` on `salty.button` or `salty.icon_label`. Loading captions also replace immediately. Use `View.toolbar(...).reflow()` so the neighbors follow the new width. For a custom label use `f.changing_label`. Use `View.icon_toggle` or `f.symbol(key, bounds, selected, a, b)` to morph compatible paths. Different path structures blend around a common center. A fill change on the same silhouette can use the selection pulse.

For captions that change width, call `let fit = f.animated_label_width(key, caption, .{ padding: 16.0, leading: 24.0 }, changed_ns)`. Padding is per side and leading includes the icon and its gap. Use `fit.width` for layout, target and sibling placement. Use `fit.text` for the natural text advance. Set size and weight to match the painted font. Minimum and maximum constrain every sampled outer width. The parent decides how to fit long captions. The default property is reserved for one measured width per key. Give the glyph the same input timestamp. See the [Copy test](../tests/render/animation_tests.blood) and [Sona](../examples/sona.blood).

Use one accessible name that describes the action. The icon inherits the resolved foreground, including the contrasting foreground on a primary button. Its default tooltip repeats the name. Add `.tooltip("Save this preset for all workspaces")` to a button, slider or pressable layer for a separate hint. Icon controls also accept a final `hint` argument.

Keep essential instructions visible. A tooltip leaves the control's accessible name and hit area unchanged. It wraps inside the window and flips above a trigger near the bottom edge. Stock hints open after 600 ms of rest. Moving more than two DIPs restarts the wait. Keyboard focus opens a hint immediately when the pointer is away from other hints. Moving to a neighbor within 300 ms skips the wait. Escape, a click or scrolling dismisses the hint. Reduced motion keeps the initial delay and skips both fades. Direct calls to `Frame.tooltip` retain the 500 ms default and accept a final delay in milliseconds.

~~~blood
let transport = View.toolbar("bar", [
    View.icon_action("previous", "Previous", Icon.previous(), .{ intent: .Quiet }),
    View.icon_action("play", if playing { "Pause" } else { "Play" },
        if playing { Icon.pause() } else { Icon.play() }),
    View.icon_action("next", "Next", Icon.next(), .{ intent: .Quiet }),
    View.icon_toggle("save", if saved { "Unsave" } else { "Save" }, saved,
        Icon.heart(), Icon.heart_filled(), .{ intent: .Quiet, length: 38.0 }),
    View.icon_label("list", "Queue", Icon.queue(), .{ intent: .Secondary })
])
~~~

`icon_label` keeps the icon and moves the caption to a tooltip when the available width shrinks. `icon_toggle` takes both states and the app's selection flag. Mount starts at rest. A state change immediately swaps artwork and semantic selection. The pulse changes only the glyph size, reverses from the sampled pose and finishes immediately with reduced motion. Set `theme.motion.pulse` in seconds. Give a keyed action a local binding with `.on(Intent.Save(id))` and a window-unique logical ID with `.identified("save-$id")` when moving it between parents.

## One action for an entire row

~~~blood
let content = View.row("content", [
    View.artwork("cover", "assets/atlas/3.jpg", .{ length: 48.0, radius: 6.0 }),
    View.column("copy", [
        View.text("title", "Evergreen", .{ weight: 600 }),
        View.caption("artist", "Mori")
    ]),
    View.badge("time", "3:08", .{ length: 54.0 })
], .{ gap: 8.0, padding: 6.0 })
let track = View.visual_button("track", "Play Evergreen by Mori", move content,
    .{ length: 60.0, intent: .Quiet })
~~~

The parent owns the accessible name, selected state, hit area, focus ring and activation. Keep the name synchronized with the visible content. Put independent controls beside it using `View.row`. A nested action fails validation. Visual content can contain text, glyphs, artwork, badges, spacing and layout containers. It clips to the pressed content area. The inherited ink applies to text and glyphs. A badge supplies its own background and foreground pair.

Direct buttons take a numeric key and rectangle in place of the local name. For example, the [Atlas card](../examples/atlas.blood) uses `Frame.icon_toggle` with a 38 DIP square, an app-specific palette and the same pair of hearts. Direct registration returns a boolean. Dispatch sends one `.Activate` event to the parent key. Use `Frame.visual_button` with an ordinary visual child, or draw a decorative icon with `Frame.glyph`.

## Use the app's paths

Check for supplied assets first. `Icon.new(path, options)` parses the supported SVG path commands once into owned geometry. Reuse the value for repeated rows. `Icon.valid()` checks syntax, geometry and paint settings. Mounting a bad icon fails validation. The original `Frame.icon`, `icon_button` and `button_with_icon` path APIs remain available.

~~~blood
let mark = Icon.new("M0 0 L32 8 L0 16 Z", .{
    view_box: Rect.new(0.0, 0.0, 32.0, 16.0),
    fill: true, stroke: 1.5, size: 24.0, offset_x: 0.04, color: .Foreground
})
~~~

The view box fits uniformly into a centered square. Stroke width and optional size use DIPs. A zero size follows the theme. Optical offsets use fractions of the square from -0.5 to 0.5. A narrow target limits the glyph. Fill and stroke share the resolved color. Choose `.Foreground`, `.Muted`, `.Accent`, `.Danger` or `.Custom(ink)`. Disabled ink takes precedence over all roles. `Icon.filled(path)` and `Icon.outline(path)` are convenience constructors for 24-unit art.

## Choosing controls

Use `salty.link("guide","Read the guide",Intent.Guide)` for navigation. Click, Enter, Space and accessible activation send the same message through `Frame.action`. The app chooses the destination and can apply `.color(visited_ink)` after a visit. The link uses the theme accent, falling back to the focus color when the accent matches ordinary text. Hover or keyboard focus underlines the label. Shortened labels keep their full accessible name and show a tooltip. Use `.disabled()` to remove the link from navigation and block activation.

Use `salty.radio("week","Week",app.week,RangeChoice.Week)` for a standalone radio. Each enabled radio has its own Tab stop. Space, Enter or a click sends a press even when the radio is already checked. Update the app's selection in the handler. With `.{ hide_label:true }`, keep a meaningful label for accessibility. The optional description can still wrap beside the circle.

Use `salty.radio_group` for one Tab stop and arrow navigation among enabled choices. If a focused option disappears, the group tries the next surviving enabled sibling, then the previous one. Moving focus this way leaves the selection with the app. See the [choice regressions](../tests/segmented_tests.blood).

Use [a picker or command menu](pickers.md) for a popup. For a small set of mutually exclusive choices, `salty.segmented` draws a shared selection background and skips disabled choices. Fully rounded secondary buttons use a single selection outline when the border is visible. If the theme removes the border, the selected button keeps a short lower mark. Keyboard focus remains separate.

Use `salty.checkbox("all","All tracks",false,Intent.All,.{ mixed: partial })` when some items are checked. Mixed takes precedence over the boolean value. `f.change<Intent>(e)` proposes `.Checked(true)` for a mixed box. Clear the mixed flag when committing the change.

Use `salty.toggle("audio","Sound",enabled,Intent.Sound)` for an on/off setting. The entire row accepts a press. With a named desktop palette, the switch follows the measured caption and only the track gets a keyboard focus ring. The checkbox ring surrounds the square. Set `hide_label` to center either control and keep its accessible name. The low-level `Frame.switch_control` retains its original checkbox role and trailing track. A switch mounted through El or View reports the switch role. Custom `motion.check` and `motion.toggle` timings override the stock spring.

A slider's label supplies the accessible name. For a visible title use `salty.slider("level","",0.65,Intent.Level).prompt("audio","Volume").w(180.0)`. It adds a wrapping caption above a single editable range. The [tests](../tests/element_controls_tests.blood) cover keyboard editing and labelled bounds.

The thumb keeps its grab point. Pressing elsewhere on the rail jumps to that value. Dragging follows the pointer continuously through release, including beyond the rail. Escape, lost capture and window blur propose the value painted before the drag. Arrow keys move one step, Page Up and Page Down move ten, and Home and End reach the limits. Keyboard changes and track presses animate unless reduced motion is active.

Use the final `scrub` argument when a playhead must always coincide with a clock. For example, `salty.slider("seek","Position",seconds,Intent.Seek,0.0,duration,1.0,.{},true)` seeks to the pointer even when pressed beside the current position. It follows updates immediately using an 8 DIP inset. The compatible `View.slider` and direct `Frame.slider` APIs keep this behavior. The regular El thumb travels between centers 9 DIPs inside each end.

For an optional value hint use `salty.slider("gain","Gain",gain,Intent.Gain,0.0,100.0,5.0).tooltip("$gain%")`. The hint follows the moving thumb on keyboard focus and appears after hovering. Add `.tooltip(...)` before `.prompt(...)`. The accessible name and numeric value stay separate from the hint. See the [slider interaction tests](../tests/slider_tests.blood).

## Resizing panes

Keep a preferred ratio in app state. Pass the width to a horizontal split or the allocated height to a vertical one. Horizontal splits use the final row allocation after `.grow()` or `.w_fraction(...)`. Set the cross-axis height when the row has no intrinsic height. Allow one DIP for the divider. Nest a second split as either child, with its own name and action. The [starter recipe](../tests/consumer/recipes.blood.in) combines a split with a [navigation stack](motion.md#page-changes) and a keyboard reorder handle.

~~~blood
let split = salty.SplitPane { ratio:app.ratio,min_first:120.0,min_second:150.0 }
let body = split.element("panes","Resize sidebar",f.bounds.w,move sidebar,move detail,Intent.Resize,theme)
let _ = f.show_actions<Intent>(move body,theme)
~~~

In the event handler use `f.change_from(e,Intent.Resize,.Range(app.ratio))`. Accept the returned `.Range(next)` and request a redraw. Persist the accepted ratio when saving the layout. A narrow window can clamp the drawing without changing that preference. When the minima cannot fit, each pane gets its proportion of the combined minimum.

Tab focuses the grip. Arrows along its axis move by two percentage points, or ten with Shift. Home and End reach the limits. Escape, Cancel and Blur restore the preference from the last paint before the drag. Removing the grip, disabling it or switching the split axis ends capture without a callback. Set `disabled:true` on the split to lock the divider and leave its contents interactive. The grip exposes its label and constrained target ratio as a slider. Keyboard changes ease into place. For nested splits on the same axis, pass the constrained child allocation and use `.motion(.Still)` on the parent to keep that allocation accurate during a key step. See [nested split tests](../tests/split_pane_tests.blood).

## Reordering and revealing rows

Give each handle an [identified](authoring.md) button and keep one `salty.Sortable.new()` per set of connected lists. Build a `SortGroup` for each destination, including empty ones. Supply a unique group ID, its window bounds, and all rows in reading order. Each `SortRow` pairs the button key from `f.identified(...)` with the whole row rectangle before clipping. The first paint can return key zero until the handle mounts. Use a separate handle when pressing the row opens it.

Call `sort.handle(e,f,groups)` before normal activation. On `.Ignored`, continue routing. On `.Changed`, redraw. On `.Move(m)`, remove `m.handle` from its old list, insert it at `m.index` in `m.group`, then redraw. The index already accounts for removal. Draw `sort.indicator(groups)` over the rows, clipped to the viewport. For app-controlled scrolling, call `sort.auto_scroll(viewport,y,offset,limit,dt)` with elapsed seconds on drag frames. Apply the proposed offset, update the row bounds and resend `.Move` at the current pointer position. This keeps the destination current even when the pointer stays still at the edge.

For a moving preview, call `sort.displacement(mut f,group,index)` once per row. Apply the returned vertical offset to the original bounds with `.motion(.Still)`. Draw the lifted row last. For keyboard moves, the [test fixture](../tests/sortable_tests.blood) uses `animate_rect_since` to ease the insertion line toward the new gap. Keep the handle in view while dragging so clipping cannot end capture.

A drag checks both group and row rectangles, including rows that extend past the group bounds. Between groups or beyond their edges, it targets the nearest available group or row. A locked group under the pointer blocks the drop and pauses scrolling. An empty group with zero height still accepts a keyboard move. After changing the rows externally, resend the current pointer move with fresh bounds before computing the next scroll step.

Space or Enter lifts and drops. Up and Down step across available groups in reading order. Home and End select the first and last available positions. Left and Right jump between groups while retaining the index where it fits. Locked groups are skipped. Escape cancels. Alt with Up or Down moves a row directly. See [group and input tests](../tests/sortable_tests.blood).

For swipe actions, keep one `salty.SwipeRows.new()` per list. Give each `SwipeRow` its identified foreground key, leading and trailing tray widths and reading direction. Call `position(mut f,key)` once per paint for the foreground's absolute x offset inside a clipped row. Use `.motion(.Still)` on that layer so the drag and settling spring control it directly. Use `offset(key)` for the target displacement. Clip tray buttons to the visible strip and enable them only within `exposed(key,x)` after release. A foreground press in any row suspends the list’s tray actions. If a held or open row disappears, the next press can start a swipe on another row immediately. Recheck the live row, open side and exposure on activation in case a dismissal or removal is awaiting paint. Route `handle(e,f,rows)` before normal activation and redraw on any reply except `.Ignored`. A reveal never invokes a destructive action. Provide a keyboard-accessible way to reach the same commands. The [starter recipe](../tests/consumer/recipes.blood.in) lets a user pin a message with Tab and Enter while its tray is closed. See the [interrupted swipe test](../tests/swipe_row_tests.blood).

## Notifications

Store a `salty.ToastStack<SaveAction>` in app state. Reserve a positive control key and the same timer token for it, for example `salty.ToastStack.new<SaveAction>(61)`. After `f.show_actions<SaveAction>(...)`, call `f.toasts(app.updates,t)` on every paint, including the dismissal frame. Show a message when the app accepts a change.

```blood
app.last = app.updates.show("save","Changes saved",e.time_ns,mut out,
    .{ description:"Your updates are available.",countdown:true },
    .Some(("Undo",SaveAction.Undo)))
```

Call `app.updates.handle(e,f,mut out)` before the page's own shortcuts. Continue on `.Ignored`. Apply `.Action(.Undo)` once, then redraw. Redraw on `.Changed`, `.Closed(id)` or `.Expired(ids)` too. A front key refreshes the message and its deadline with the same ID. A buried key gets a new ID when it returns to the front. Use `app.updates.dismiss(app.last,e.time_ns,mut out)` to withdraw a specific ID. The [starter recipe](../tests/consumer/recipes.blood.in) shows the full handler.

The default timeout is four seconds. Set `timeout_ms:0` for a persistent notice. `progress:.Some(0.5)` displays a fixed fraction. `alert:true` requests an urgent [announcement](services.md). Keep sensitive data out of visible titles. Details go to the native accessibility service but stay out of inspection dumps.

Set `countdown:true` to show the remaining lifetime. A fixed progress value wins if both are present. Reduced motion hides the running fill and shows the remaining fraction on pause. The dismissal deadline stays the same.

The three newest cards stack at the lower right. Hover or press Alt+T to expand and pause. Alt+T focuses the newest card's close button, or its action when the close button is hidden. Only these buttons enter the Tab order. Enter or Space activates the focused button. Escape collapses the stack and restores the previous page focus. The [remaining timers](../tests/toast_tests.blood) resume when focus returns to the page and the pointer is outside the stack. Moving keyboard focus to another toast keeps them paused. Removing a card with the pointer moves focus to the previous available target without a keyboard ring.

A held press pauses until release, including outside the card. Call `set_visible(false,e.time_ns,mut out)` while the page is hidden and pass true when it returns. For a vertical list of all visible messages use `f.toasts(app.updates,t,false)`. Entering that list by Tab leaves Escape available to the app. Alt+T from a page control saves a return target for Escape. While a popup owns input, the stack yields the surface to it.

The message body blocks presses on controls beneath it, including edge swipes. Leave enough room for essential controls on a compact screen. The close button has a 24 DIP hit area.

## Two handles on one rail

Keep both endpoints together in the app. Bind a distinct action to each thumb. Each range needs a unique ordered pair of actions. For repeated rows, include the row ID in the messages. Rebinding either action ends a drag on the old pair.

~~~blood
let clip = salty.SliderRange { low:25.0,high:75.0,max:100.0,step:5.0,gap:10.0 }
let control = salty.range_slider("clip","Clip",clip,Intent.Start,Intent.End)
~~~

In the event handler use `if app.clip.handle(e,f,Intent.Start,Intent.End) { return .Redraw }` before generic actions. It applies one edit to the latest accepted pair. Leave both actions out of other handlers, including when an edit stops at a limit and returns false. For custom validation, try the edit on a copy of `app.clip` and keep that copy only if valid.

The `low` and `high` children keep independent tab stops even at the same position. Their accessible names default to Minimum and Maximum. Pass localized names after the style argument. The midpoint between the thumbs divides the two hit areas. Once pressed, a thumb owns its drag until release or cancellation. A positive `step` snaps to a grid starting at `min`. Zero gives continuous dragging and a keyboard step of one twentieth of the span. The `gap` is in value units and caps at the full span.

After a disabled or removed range is committed, neither handle accepts edits. Geometry and actions stay tied to the last successful paint. A scalar `f.change_from` proposal for one handle sees the other handle at its last painted value. When both can change between paints, use `SliderRange.handle`. See the [range tests](../tests/range_slider_tests.blood) and the [starter recipe](../tests/consumer/recipes.blood.in).

## Editable numbers

Keep the editor in app state. `value()` returns the last accepted number, `text()` returns the draft and `invalid()` tells you when to show an error. Give each editor a separate positive key.

~~~blood
let gain = salty.NumberField.new(51,.Some(1.25),.{
    min:.Some(-5.0),max:.Some(10.0),step:0.25,decimals:.Some(2),fixed_decimals:true
})
let input = salty.number_field("value",gain,"Gain").prompt("gain","Gain in dB")
~~~

Call `app.gain.handle(e,f,mut out)` before shortcuts. Redraw when it returns true. If there are several editors, call each one so a field losing focus can commit while its neighbor receives the event. Up and Down step the value. Page Up and Page Down use `page_step` or ten ordinary steps. Left and Right move the caret. Escape discards an incomplete or invalid edit and clears focus. During composition the first Escape cancels the preedit.

Valid text updates the accepted value immediately. Typing a sign or a trailing point can leave the previous value in place. Enter and focus loss round and clamp a numeric draft or restore the last accepted number for malformed text. Set `preserve_invalid:true` to keep the draft for correction. Empty text gives `.None` unless `allow_empty:false`. Use `decimals:.Some(0)` for integer entry and `read_only:true` to allow selection and copy without edits.

Input uses an ASCII decimal point and optional sign. The editor stores finite `f64` values with up to twelve configured decimal places. For exact currency, locale-dependent grouping or integers beyond the exact range of `f64`, keep the source text and validate it separately. See the [number field tests](../tests/number_field_tests.blood) and the [starter recipe](../tests/consumer/recipes.blood.in).

### Number pad

Place `number_pad` below a numeric editor. Each button sends a typed message. A pointer press keeps the editor focused and preserves the selection. The keypad stays out of the Tab order so keyboard users can continue typing in the field.

~~~blood
@derive(Copy, std.Json)
enum Intent { Enter(salty.PadKey) }

fn amount_entry(amount: salty.NumberField) -> salty.El {
    let pad = salty.number_pad<Intent>("pad",.{ decimal:true, negative:true }) { key => Intent.Enter(key) }
    salty.col().gap(8.0)
        .child(salty.number_field("amount",amount,"Amount"))
        .child(move pad)
}
~~~

Use `show_actions<Intent>` and handle the editor first. When `f.action<Intent>(e)` matches `.Some(.Enter(key))`, call `app.amount.apply(key)`. This edits the draft and shares its undo history. A live composition or a read-only field rejects keypad edits. Set `disabled:true` on the pad when the field is disabled. Set bit `d` of `disabled_digits` to block digit `d` for an app-defined constraint.

For a standalone keypad, set `focusable:true` to include each enabled key in the Tab order. Arrows move focus within the grid. Enter or Space activates the focused key. Typing a digit, a decimal point or a minus sign activates the matching enabled key. Backspace deletes, and Delete or Escape activates Clear when present.

For a segmented date or time, pass `app.date.pad(f)` as the options and route each key through `app.date.apply(key,f,mut out)`. Keep focus in the field. The pad limits digits using the active segment, its partial input and the inclusive bounds. See the [date and time tests](../tests/date_field_tests.blood).

For long presses, store `salty.NumberPadHold.new()` beside the field. Before dispatching editor actions, return `.Redraw` if `app.hold.handle(mut app.amount,f.path(["pad"]),e,f,mut out)` returns true. This suppresses the release tap after a hold. The default clears after 550 ms. With `salty.NumberPadHold.new(true)`, deletion starts after 400 ms and repeats every 80 ms. Reserve the pad's `backspace` key as the timer token. See the [input and timer examples](../tests/number_field_tests.blood).

## Values between paints

Use `f.change_from` when a slider, checkbox or switch can receive multiple edits between paints. Supply the same message used by `.on(...)` and the latest value accepted by the app. For example, route Vesper's slider before checking global keyboard shortcuts.

~~~blood
if f.change_from(e,Intent.Seek(app.current),.Range(app.elapsed.to_f32())) is .Some(edit) && edit.change is .Range(value) {
    app.elapsed = value.to_u64()
    return .Redraw
}
~~~

For a checkbox, pass `f.change_from(e,Intent.Pin,.Checked(app.pinned))`. Include the item ID in the message for repeated controls. The committed frame supplies focus, capture, geometry and enabled state. A repeated drag to the same value or a step past a limit returns `.None`. Reject an edit by keeping the old model value. The next event will use that value. Use `f.change<Intent>(e)` to propose edits from the last painted values. See the [binding tests](../tests/binding_tests.blood) for both paths.

## Library example

[The Vesper example](../examples/library.blood) uses the Atlas project's [original local artwork](atlas.md) and a silent transport model. The narrow layout moves Save into the masthead. Activate any part of a track to select it, press K to toggle the transport, or use Tab and Space on each control. The queue button and Escape close the list. The sun or moon switches palettes. Choose Saved and remove the last heart to see the empty state. F2, F3 and F4 show loading, failure and the loaded fixture. Retry transitions through loading. The app owns its clock for elapsed seconds. The controls own their animation clocks.

Focus Position to seek with the arrow keys in one-second steps or Page Up and Page Down in ten-second steps. Home and End jump to the track boundaries.

The [cover](../examples/library.blood) uses `salty.image(...).child(...)` to compose a local image and decorative overlay. To restyle the example, change the color tokens, corner radius and motion in `ink`, the title scale in `player` and row spacing in `track`. Artwork and track names live with the app.

~~~powershell
blood test examples/library.blood
blood build salty.library.main --release -o build/library.exe
python -B tools/premium/offscreen.py --app examples/library.blood --factory 'Library {}' --width 360 --height 800 --scene vesper-closed --times-ms 0 18 98 250 600 --tap 18 queue
~~~

Run from the checkout root. The Windows and Linux offscreen command uses FFmpeg and BLOOD on PATH. The third captured frame shows the exiting tracks while the transport retains its original geometry. Use `--factory 'Library { light: true, playing: true }'` to compare a paused triangle and playing bars at the same window size.

## Design comparisons and reproduction

The heart reuses Atlas's original cubic silhouette in stroked and filled states. The other transport paths are original. The play triangle has its mass shifted right. The two pause bars share its optical axis. Previous and Next use mirrored stroked contours with a separate end bar.

The pinned Rune comparison covers [button content and state](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/actions.rs#L294-L332) and [centering an icon in a rectangular target](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/actions/icon_button_tests.rs#L608-L622). SaltyUI's shared face and registration live in [widgets](../src/widgets.blood). The [content constructors](../src/button_content.blood) and [icon values](../src/icons.blood) use the existing scene and path protocol.

On Windows x64, run the window-free checks with BLOOD 0.0.27 and LLVM on PATH.

~~~powershell
blood test tests/services/button_content_tests.blood tests/design_tests.blood tests/services/widgets_tests.blood examples/atlas.blood
~~~

The checks exercise geometry, paint commands, accessible state and event counts. They sample interrupted motion at 60 and 120 Hz with a controlled clock. Native pixels, monitor timing and screen reader interaction require separate review.
