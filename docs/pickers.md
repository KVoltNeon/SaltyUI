# Fields, selection lists and popups

Store a `Picker` in your application, one per independently interactive window. Give its trigger, field and each item a different positive key below 2⁶³. A key must keep identifying the same action across filtering, reordering and pointer presses. Use zero as the field key for a plain menu. For a single choice, `selected` is the committed ID and zero means no selection. Use `selected_ids()` to read a snapshot in either mode.

If you transfer an item to another inline list, redraw before accepting input there. A row must belong to the same list in the published frame and the current model. A press in the old list cannot complete in its new home.

## Selection or commands

For a plain selection, create `salty.Picker.new(trigger,0,selected)` and mount `salty.picker("sort",app.sort,"Sort tracks")`. The trigger paints the value and exposes its accessible name and value separately. Up and Down open a focused trigger. In an open menu, type a prefix or repeat an initial to cycle matches. Matching uses lowercase committed text, skips disabled rows and resets after one second. Use a search field for persistent filtering.

Use `section_header(id,label)` and `divider(id)` to group options in a plain picker. Both need unique keys. They occupy 24 and 9 points respectively, count toward the row limit, and skip selection and keyboard navigation. Override a row with `set_row_height(id,points)`. Negative heights collapse to zero. A nonfinite value restores the default. Reordering keeps overrides with their keys.

For a plain or searchable single selection, pass a display label when the value is outside the available options. For example, `salty.picker("scale",app.scale,"Scale","",.{},.Some("1:750"))` displays and announces `1:750` even with no selected ID. This overrides the option label for this render and leaves the selection and search results intact. Omit the last argument or pass `.None` to resume lookup by selected ID.

Set `app.sort.step_closed = true` to have Up and Down choose the previous or next enabled option without opening the plain select. The arrows stop at either end. With no current option, Down chooses the first enabled option and Up chooses the last. Alt+Down still opens the popup.

Set `app.sort.highlighted` to the option ID that should receive focus when opening a plain select. A missing or disabled highlight falls back to the selected ID and then the first enabled choice. The highlight leaves the selection unchanged.

For commands, retain one [Menu](../src/menu.blood) per window. The button keeps its original label. Give all triggers and entries unique positive keys.

~~~blood
let file = salty.Menu.new<Intent>(80)
let _ = file.add(81,"New",Intent.New,.{ shortcut: "Ctrl+N" })
let export = salty.Menu.new<Intent>(82)
let _ = export.add(83,"PDF",Intent.ExportPdf)
let _ = file.submenu("Export",move export)
let _ = file.add(84,"Wrap",Intent.Wrap,.{ checked: .Some(true) })
~~~

Place `salty.menu("file",app.file,"File")` in a row or toolbar. Route events to `app.file.handle(e,f,mut out)` first. Run the command on `.Run(action)`, redraw on `.Changed`, return `.Quiet` on `.Consumed` and continue on `.Ignored`. The app owns shortcut bindings and passes current options back with `app.file.update(84,.{ checked: .Some(app.wrap) })`. Right and Enter open the focused submenu. Left or Escape closes the menu that owns keyboard focus. Escape while a child is only previewed dismisses its focused parent too. Tab leaves the chain. See [menu tests](../tests/menu_tests.blood) for dismissal and repeated activation before repaint.

The pointer previews a branch after 200 ms. Moving to a sibling switches or closes it after 100 ms. Travel toward the submenu can extend this grace period for up to a second. Keyboard focus stays on the parent until entry. A disabled command can close a sibling and cannot run. Keep routing `.Timeout` events through the menu. Reserve the root trigger key for its timer in that window. A closing panel drops its actions immediately and blocks presses within its fading footprint.

For mutually exclusive commands, use `.{ radio:true, checked:.Some(selected == id) }` on each item and update the group after `.Run`. Omitting `checked` in this mode rejects the declaration.

Use `app.file.update(82,.{ disabled:true })` to disable the Export submenu and close its open descendants. Re-enable it with `app.file.update(82,.{})`. Submenu triggers accept only the disabled flag. A modified or repeated Escape leaves the active menu open.

### A menu bar

Move the same menus into a [MenuBar](../src/menubar.blood) when several triggers share a row and a single Tab stop. Create it once in the application model. Pass `true` to `MenuBar.new<Intent>(true)` for right-to-left arrow navigation. Set `menu.rtl = true` on a standalone menu to reverse its submenu arrows.

~~~blood
let bar = salty.MenuBar.new<Intent>()
let edit = salty.Menu.new<Intent>(100)
let _ = edit.add(101,"Undo",Intent.Undo,.{ access_key:"U" })
let _ = bar.add("file","File",move file)
let _ = bar.add("edit","Edit",move edit,false,"E")
~~~

Place `salty.menu_bar("commands",app.bar,"Document commands")` in the layout. Call `app.bar.handle(e,f,mut out)` before other shortcuts. Use the same four replies as for a single menu. On `.Consumed`, return `.Quiet` so an ordinary pointer release can still deliver its activation. Call `app.bar.update(101,.{ disabled:!app.can_undo,access_key:"U" })` when the command changes. Use the trigger key to disable its entire menu. All triggers and nested rows need distinct positive keys below 2⁶³.

On Windows and Linux, press F10 from the page to focus the first enabled trigger. Press F10 again to close the menu chain and restore the prior focus. Escape closes one level at a time and returns to the page from a closed bar. Shift+F10 remains available for context menus.

Access keys are optional ASCII letters or digits. In this example Alt+E or F10 followed by E opens Edit, then U invokes Undo. Pass a key after the child in `menu.submenu("Share",move share,"S")` to open that branch. Repeating an Alt chord cycles enabled triggers. A shared key inside an open menu moves the cursor among matching rows. A held key can cycle those matches but cannot invoke a unique match again. A row requires a fresh key press followed by matching text. Committed text alone still uses typeahead. Composition interrupts a pending press and reported Ctrl+Alt chords, including AltGr, cannot invoke a command. The desktop host must distinguish those modifiers. The shortcut caption remains a hint for an app-owned binding. Lone Alt, underlined access cues and non-ASCII mnemonics remain open.

Left and Right move between enabled triggers. Down enters the first enabled command, Up enters the last. A focused submenu takes precedence over sibling navigation. A press opens a menu and moving onto another enabled trigger switches menus. A pointer already parked on another trigger does not steal a keyboard opening. The previous menu fades without intercepting clicks on the new one. The [bar tests](../tests/menubar_tests.blood) and the packaged `menu bar` recipe exercise these transitions.

### A context menu

Attach the menu to an existing, named focusable control after painting its tree. The primary button action stays available. Keep the menu model in the app and reserve distinct keys for its trigger and commands. The optional third argument names the menu for assistive technology. Omitting it or passing only whitespace leaves the menu root unnamed.

~~~blood
let options = salty.Menu.new<Intent>(110)
let _ = options.add(111,"Copy link",Intent.CopyLink)

// In view, after f.show_actions(...)
let _ = f.context_menu(["note"],app.options,"Note actions",theme)
~~~

Declare it on every paint and route events through `app.options.handle(e,f,mut out)` even while closed. The return values are the same as for a command menu. A matching secondary press and release opens at the release point. Disabling the control, detaching its menu, fully clipping it or covering it with a modal cancels a held press. A partially visible target uses its clipped bounds. A pending open consumes Enter and Space until the menu has focus. Menu or Shift+F10 opens below the focused target, subject to available space. Tab stays in the context menu. A command or Escape returns focus to the invoking control, including inside a dialog. A new click after dismissal reaches the page while the old menu fades. See the [independent consumer](../tests/consumer/recipes.blood.in) and [cancellation and restoration tests](../tests/menu_tests.blood).

For a selection menu, attach the context menu to a named [selectable label](ime.md#static-selection). Add `options.add_selection_copy(112)` once with an unused command key. The built-in Copy row stays disabled without a selection. Choosing it sends the selected text to the clipboard and returns `.Changed`. A queued Copy is discarded if the selected range or bytes have changed.

The selection stays highlighted while the menu is open. Custom commands can read `f.selected_text()` in their `.Run` handler. Escape returns to the label without copying. Changing the selected source cancels the pending menu. See the [selection tests](../tests/static_text_tests.blood) and [Copy tests](../tests/menu_tests.blood). Editor selections remain in the app's field model.

On Windows, a secondary press outside a dismissible command menu can open a different context menu on release. Both points must hit the same target after dismissal. Moving across controls, cancelling or opening another modal prevents this transfer. Other hosts consume an outside press. The macOS binding maps Control-click to the secondary button through release. Windows and AppKit behavior needs live desktop validation.

An offscreen row keeps its logical name and bounds. Its native clip is empty and it has no default action until revealed. Use the separate [native menu](services.md) command for a host-owned flat list.

## Wheel choices

Keep `salty.Wheel.new()` beside a plain picker. Set `wheel.looping` for a circular list or `wheel.glide` for a spring after release. Both default to false. Give the picker a unique trigger and select an enabled option. Show the five rows in 220 DIP of height.

~~~blood
let duration = f.wheel_picker("duration",app.duration,app.wheel,"Duration",Intent.Duration,160.0,t)
~~~

Route `app.wheel.handle(mut app.duration,e,f,mut out)` before page shortcuts and scrolling. Redraw on any reply except `.Ignored`. A `.Chosen(id)` reply has already updated `selected`. By default a column is one spin button. Its `.Adjust` events step through enabled choices with a delta of +1 or -1. With zero delta, `x` specifies a zero-based row index and the wheel snaps to the nearest enabled row. Pass `.ListBox` after the theme in `f.wheel_picker` to expose the visible options as list items with selected and disabled states. Both modes use one tab stop. Up and Down skip disabled choices, Page Up and Page Down move five rows, and Home and End find the ends. Typing a prefix searches the labels. The prefix expires after 750 ms without typing. Navigation keys leave it intact. Dragging, clicking a row and scrolling use the same choices. Forward timeout events for precise scrolling.

For civil columns initialize a `DateTimeField` with a complete value. Use `f.date_time_wheel(app.field,app.wheel,"Departure",Intent.Departure,width,t)` in place of the segmented field and route `app.wheel.handle_date(mut app.field,e,f,mut out)`. Pass the same custom `DateLabels` to both calls. Left and Right move between columns. Each column keeps its own 750 ms typing history. A date wheel defaults to January 1, 1900 through December 31, 2100. Set explicit bounds for a different range. Standalone date and time wheels sort reversed endpoints and display the nearest endpoint for an out-of-range initial value. Drawing leaves the field and its original limits unchanged. The next selection starts from that visible endpoint. Minute steps snap to the nearest choice with earlier ties. Set `loop_years`, `loop_months`, `loop_days`, `loop_hours` and `loop_minutes` on `Wheel` to choose which columns wrap. Years stop at their endpoints by default. The other four columns wrap. By default the minute column wraps within the same hour. For a time wheel, pass `true` after the labels in `app.wheel.handle_date(mut app.field,e,f,mut out,labels,true)` to carry the hour when crossing between the last step and zero. This also updates AM and PM.

## A searchable choice

The [independent starter](../tests/consumer/starter.blood.in) includes the complete application. In its constructor, the first argument identifies the button and the second identifies the search editor.

~~~blood
let photos = salty.Picker.new(10,11,101)
let _ = photos.add(101,"Alpine lake")
let _ = photos.add(102,"Forest trail")
let _ = photos.add(103,"Coastal path",true)
~~~

`add` returns false on a duplicate or reserved key. The third argument disables a row. Pass an optional image path as the fourth argument to draw leading artwork. Place the control among your other elements. SaltyUI paints its popup after the form.

~~~blood
let choice = salty.picker("photo",app.photos,"Photo","Find a photo")
~~~

The closed trigger shows the current value. It exposes the label and value separately to assistive clients. Up and Down open a focused trigger. When open, the editor keeps focus while the list announces the highlighted match. The check indicates the committed value. Pointing at a searchable result leaves the keyboard cursor in place. A plain selection menu moves focus to the enabled row under the pointer.

The search field trims surrounding spaces and matches characters in sequence. It favors contiguous runs and word starts, then source order for ties. For example, `ft` finds Forest trail. Pass secondary text with `app.photos.add(104,"River bend",false,"","Oregon")` to show the location beside the label. Ranked search takes the better match across the two strings. Each edit starts at the highest-ranked enabled result. Up and Down wrap between enabled results. Ctrl+P and Ctrl+N move in the same directions. Home and End edit a nonempty query.

Use `app.photos.external_filter(true)` when the app supplies results already ranked for `app.photos.query()`. All supplied choices remain in source order. Pass `false` to apply the built-in filter to the current query again.

Searchable El popups close after a single choice and stay open for multiple choices. Set `app.photos.close_on_choose = .Some(false)` to keep the query and popup open after a choice, or `.Some(true)` to close. Enter with no enabled match follows the same closing rule without committing a value.

For custom drawing, use the existing `Frame` path. Declare the popup last, including while closed, so that its exit can finish.

~~~blood
let anchor = salty.Rect.new(20.0,60.0,220.0,36.0)
let _ = f.dropdown(app.photos,anchor,"Photo",salty.WidgetTheme.light(),"Find a photo",280.0)
~~~

`Frame.dropdown` draws a labelled trigger, the current choice, a chevron and the popup. Omit the last argument to use the trigger width. Declare it after the rest of the form. For a custom trigger, paint your own action with the picker trigger key and call `f.picker(app.photos,anchor,280.0,"Find a photo")` last. Filtering keeps the original selected label available until a new choice is committed.

Page Up and Page Down skip disabled choices. Wheel movement preserves fractional offsets. An inline list at a boundary returns `.Ignored` so the page may scroll. A popup returns `.Consumed` and leaves the page still. Inline and popup lists show scroll affordances only on overflow. For an invalid field, set `field.invalid = true` and provide a useful nearby explanation. Composition underlines use measured prefix widths. Complex bidirectional selection remains outside the tested subset.

Handle the active popup before other shortcuts, wheel handlers and background actions. For multiple layers, process the top layer first. The return value distinguishes a committed choice from a visual change or consumed input.

~~~blood
match app.photos.handle(e,f,mut out) {
    .Chosen(id) => { app.photo_id = id; return .Redraw }
    .Changed => return .Redraw
    .Consumed => return .Quiet
    .Ignored => {}
}
~~~

- Trigger activation calls `show()`. This clears the previous query and starts at the committed choice if enabled, otherwise the first enabled choice.
- Typing can reach the picker before the opening paint when the window and enabled trigger still hold focus. Only committed text takes that path. Clipboard replies and row activations require mounted targets. Enter cannot commit a choice with no visible row viewport.
- Up, Down, Home and End move `active()` among enabled rows. Enter chooses. Space also chooses in a plain menu. A searchable picker accepts spaces in the field. Escape cancels the preedit first when composing. Otherwise it closes without committing. Tab or Shift+Tab closes and advances from the trigger. A modal dialog instead contains Tab.
- Filter with `search(query)`, inspect `query()` and read the match count with `len()`. A standalone single-choice model and the original `Frame` and `View` search paths use a lowercase substring match in source order. Routing events to the mounted `El` control enables ranked search. `reorder(ids)` accepts a complete permutation. `remove(id)` also removes that ID from the selection. Filtering preserves all committed IDs.
- `max_rows` defaults to six. Searchable `El` popups use a 28 DIP pitch. Plain selections use 30 DIPs. When more results are available, both show part of the next row. Inline lists and the original single-choice `Frame` and `View` search paths use 41 DIPs. The model keeps source choices, search labels and matching indices. It builds row visuals, hit targets and semantics only for the visible range. A zero-height list mounts no rows.
- For a permanently visible list use `f.selection_list(picker, rect, label, theme)` and `picker.handle_list(e, f)`. It has one Tab stop and shares the same selection and partial-row clipping rules. A separate field can feed `search`.
- For custom floating geometry, `FloatingPlacement.compute_in(anchor,width,height,bounds)` returns the resolved side, alignment, rectangle and collision flags. It keeps the requested size, including when neither side fits. Use `compute(anchor,width,height,window_width,window_height)` for a window at the origin. The defaults use a four-point gap and eight-point margin.
- A picker aligns to the right edge of the trigger unless `anchor_left` is true. The [layout helper](layout.md) shrinks it when space is limited. For a custom menu that should retain its requested size and can overlap the anchor, `attached_popover` chooses the side with less overflow and applies a margin only on an overflowing edge. A panel larger than the window shrinks to the available extent.

## Multiple choices

Call `select_many` after adding the available choices. An empty slice enables multiple selection with no initial picks. A plain menu or an unknown ID returns false and leaves the model unchanged. Duplicate IDs keep their first position. Reserve the trigger's child names `chip-<id>` and `remove-<id>` for the framework.

~~~blood
let tags = salty.Picker.new(10,11)
assert tags.add(101,"Audio")
assert tags.add(102,"Design")
assert tags.add(103,"Video")
assert tags.select_many([101,102])
~~~

Mount `salty.picker("tags",app.tags,"Tags","Search tags")` in a column so the trigger can grow as chips wrap. Use the same `handle` route as above. Each `.Chosen(id)` identifies the item just added or removed. Read `app.tags.selected_ids()` for the current order. The single-choice `selected` stays zero. Choosing leaves the popup and its query in place. Escape dismisses without undoing earlier changes.

The same ranked search and keyboard navigation apply to multiple choices.

- Left from a focused trigger or the beginning of the search field moves to the last chip. Left, Right, Home and End move among chips. Right from the last chip returns to search or the trigger. The group uses one Tab stop.
- Backspace or Delete removes the focused chip. A single Backspace in empty search removes the last choice. Key repeat and active composition suppress removal. Ctrl+C copies the focused chip label or all labels from the closed trigger.
- A closed chip's remove button deletes just that choice. While open, a pointer press outside the popup dismisses it. An inline `selection_list` uses the same ordered selection and `handle_list` without a trigger or chips.

The [multi-selection tests](../tests/multiselect_tests.blood) cover identity, ordering, refresh between press and repaint, filtering, focus, simulated composition, clipping and interrupted motion. The reference is Rune [combobox chips](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-kit-core/src/overlays/combobox/chips.rs), [search](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-headless/src/combobox/mod.rs) and [glyphs](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-kit-core/src/tokens/glyphs.rs), credited in [NOTICE](../NOTICE.md). The active SaltyUI popup exposes a list, editor, visible items and chip actions. Rune also exposes a dialog, an editable combobox and an active descendant relationship. Native screen-reader announcements, right-to-left chip navigation and custom chip renderers remain outside this coverage.

## Dates, times and colors

Keep editor models with the window. Pass each model the same theme used by the root when it accepts a theme argument. Give each a distinct name. The [schedule recipe](../tests/consumer/recipes.blood.in) applies a calendar selection to a date and time field without replacing the time.

- Construct `CivilDate.new(year,month,day)` and `ClockTime.new(hour,minute,second)` as checked local values. Invalid input returns `.None`. Gregorian years run from 1 through 9999. The app supplies today, the locale and any time-zone conversion.
- Keep `Calendar.new("dates",day,true)` for range selection. Use `salty.calendar(dates,Intent.Dates,theme)` and forward events to `dates.handle(e,f,mut out)`. Preview the current range with `dates.preview()`. Commit on `.Picked(range)`. Endpoints are inclusive. Use `min`, `max` and `blocked` to limit available dates. Set `min_span` and `max_span` in inclusive days. Set `allow_disabled_in_range` to false to exclude blocked interiors. With a nonempty block list this also limits strict ranges to 3,660 days. Invalid endpoints leave the first pick available for correction.
- Use `DateLabels.range_start`, `range_middle`, `range_end` and `range_single` for accessible day descriptions. The corresponding `_preview` fields apply before commit. Use `{start}` in `range_anchor_status_pattern` and `range_selected_single_pattern`. Include both `{start}` and `{end}` in `range_selected_pattern`.
- Keep `DateTimeField.new("due",.Both,value)` for a date and clock. Use `.Date` or `.Time` for one part. Build `f.date_time_field(field,"Due",Intent.Due,theme)` during view. Its `handle` reports `.Changed`, `.Committed`, `.Invalid` or `.Ignored`. Read `value()` for the last accepted edit. Set `format` from `DateTimeFormat.locale(tag)` or provide explicit numeric preferences. An optional final `DateLabels` argument supplies translated month names, Sunday-first weekday lists and segment labels independently of the numeric order.
- Reserve four consecutive positive field keys for `ColorPicker.new(first,rgba,swatches)`. Use straight `0xRRGGBBAA` bytes. Mount `salty.color_picker("accent",model,Intent.Accent,"Accent")`. Call `model.handle(e,f,mut out)` before app shortcuts. Preview `model.value().rgba()` on `.Live`, persist on `.Commit`, and restore the preview on `.Cancel`. A swatch changes the RGB channels while retaining the current alpha. Set `show_alpha` for the opacity strip.

## Text and composition

Use `Field.new(key, initial_text)`, `f.text_field(field, rect, label, style, search)` and `field.handle(e, f, mut out)`. The optional search flag draws the magnifying glass. Route the field before shortcuts and request a redraw for consumed events. Access the committed text through `field.document.text()`. Keep programmatic replacements on a single line. Field input keeps tabs and [folds interior line breaks](ime.md#editor-replay) between words.

The [Document](../src/document.blood) owns selection, undo, redo and clipboard transactions. The field keeps the preedit separate and draws it over the current selection. A commit replaces the selection in one edit. Cancellation leaves the selection intact. The test sends simulated composition events with a combining mark and Japanese text. A live CJK input method and bidirectional selection remain unverified.

The field uses a measured prefix for horizontal reveal, full-line shaping for the painted caret and host hit testing for pointer and drag selection. Ligatures or bidirectional runs can make a shaped prefix differ from a complete line. The current field does not expose a marked subrange inside a preedit. Disabled, obscured and absent fields reject stale replies.

## Popovers, dialogs and drawers

Declare an overlay after the tree that paints its named trigger. Keep declaring it while closed so an interrupted fade can reverse from the current frame. The app owns the open state. A trigger and its body share a path, so the action below is available at `f.path(["filters","done"])`.

```blood
let t = salty.WidgetTheme.light()
let tools = salty.row()
    .child(salty.button("filters","Filters",SurfaceAction.Filters))
assert f.show_actions<SurfaceAction>(salty.col().pad(16.0).child(move tools),t)
assert f.popover_actions<SurfaceAction>(["filters"],app.current == .Filters,"Filters",
    salty.button("done","Apply",SurfaceAction.Close),t,.{ align:.Start })
```

Route dismissal before ordinary actions. The [starter recipe](../tests/consumer/recipes.blood.in) uses one action enum and one current surface. For a nested layer, ask about each trigger from the top down and close just the one that accepted the event.

```blood
if f.dismiss_popup(f.popup_trigger(),e) {
    app.current = .Close
    return .Redraw
}
let .Some(action) = f.action<SurfaceAction>(e) else { return .Quiet }
app.current = action
.Redraw
```

- A popover shares the background Tab order. Escape restores the trigger if focus was in the popover. Use `close_on_escape:false` to keep the surface open on Escape or `focus_return:false` to disable focus restoration on close.
- Outside primary and secondary clicks dismiss on release and consume the click. Set `pass_through:true` to dismiss on press and let the underlying control receive the click. This also accepts the middle button. The trigger handles its own press unless you set `exclude_anchor_press:false`.
- Set `anchor_rect` to a window-space rectangle to position the panel independently of the trigger. A zero-size rectangle anchors at a point. Set `boundary` to a mounted target key to constrain placement to its intersection with the window. If that key disappears, placement uses the window again. A zero width fits content between 200 and 320 DIP. The panel keeps an 8 DIP viewport margin, flips around its trigger and clips excess content. Across the attachment axis, a size that fits keeps its fractional DIPs. A larger size rounds down to the available whole DIPs. Use a scrolling child for a long body.
- For a centered modal use `f.dialog_actions<SurfaceAction>(["options"],app.current == .Options,"Options",move body,SurfaceAction.Close,t,.{ width:320.0,height:160.0 })`. The default size is 480 by 368 DIP with a 16 DIP viewport margin. The first enabled control receives focus. Tab stays inside. The close button at `["options","header","close"]` uses the supplied action. Reserve `header` for the title and close button. Set `alert:true` for the alert dialog role and a scrim that ignores outside presses. Override that behavior with `outside_dismiss:.Some(true)`. A centered dialog with `close_on_escape:false` keeps the Tab cycle and leaves Escape to the app.
- Use `close_disabled:true` while an action is pending. Escape and outside presses leave the panel open. The dialog keeps its disabled close button and the drawer hides it. Body actions remain available. Set `focus_return` to a committed background control key such as `f.path(["other"])` to choose where focus goes on close. A missing or disabled target leaves focus unset.
- Use `.placement` of `.Left` or `.Right` for a full-height drawer. Its default width is 300 DIP, capped at 85 percent of the viewport. Supply a close action in the body or set `close_button:.Some(true)`. Set `edge_drag:true` on an ordinary drawer with a visible button trigger to open from the outer 24 DIP. The gesture waits for more than 8 DIP of horizontal travel. A click still activates the original control. Drag back toward the edge to dismiss. Set `max_fraction` to cap the width between 10 and 100 percent of the viewport and `edge_width` to choose the activation strip in DIP. For a drawer that must travel more than halfway regardless of speed, use `fling:.{ velocity_threshold:0.0,fraction:0.5 }`.

All three surfaces release actions and semantics when closing. Escape dismisses only the top layer. While the focused editor has an IME preedit it handles Escape first. A held Escape cannot dismiss a second layer. In a dialog, drawer or modal sheet, a pointer dismissal returns focus without a keyboard ring. Navigating by Tab and then dismissing with Escape keeps the ring visible.

Reduced motion settles immediately, including color fades. During entry a simple popover scales its hits with its painted content. Editors, scrolling regions, sliders and embedded pickers keep their layout throughout the fade. See the [interaction tests](../tests/element_popup_tests.blood) and the pinned [Rune overlays](https://github.com/anomalyco/rune/tree/4db55851f18452a370df9d319540199819501983/crates/rune-kit-core/src/overlays) credited in [NOTICE](../NOTICE.md).

### Responsive sheets

Keep a `salty.Sheet.new()` in app state. After the button named
`details`, declare the sheet even when it is closed.

```blood
assert f.sheet_actions<SurfaceAction>(["details"],app.details,"Details",
    salty.button("done","Done",SurfaceAction.Close).h(28.0),SurfaceAction.Close,t)
```

Handle `if app.details.handle(e,f,["details"]) { return .Redraw }` before
matching typed actions. Set `app.details.open` to true for the trigger
and false for Close. The [starter](../tests/consumer/recipes.blood.in)
keeps the same `["details","body","done"]` path across sizes.

A compact sheet starts at half height. Press the Resize sheet button,
or drag it or the header vertically, to move between half height and
92 percent of the viewport. A downward pull can dismiss an ordinary
sheet. Escape during a drag cancels the drag. Tab remains in the modal.
The body scrolls when needed. A body with its own scrolling column
retains control of scrolling.

Set `medium_fraction` and `large_fraction` on the sheet to change the two
heights. Set `allow_medium` or `allow_large` to false to keep a single height
while retaining drag dismissal. Setting both false restores both choices.
`snap_velocity` and `dismiss_velocity` use DIPs per second. A slow pull
dismisses after crossing `dismiss_fraction` of the lowest enabled height
below its resting position.

At 640 DIP wide the sheet becomes a fitted dialog. Set
`app.details.desktop` to `.Popover` or `.Sheet` for a different wide layout,
or change `app.details.desktop_breakpoint`. The final `DialogStyle` argument
accepts a desktop width, padding, a header close button and alert behavior.
Alerts remain modal and ignore outside presses by default and swipe dismissal.
Set `outside_dismiss:.Some(false)` to ignore outside presses on an ordinary
sheet. Set `close_disabled:true` to block interactive dismissal while a task
runs. The grip can still change the height.

When the host supplies insets, update `safe_top`, `safe_right`, `safe_bottom`,
`safe_left` and `keyboard_inset` in DIPs. The sheet reserves `top_margin` below
the top safe edge, 12 DIP by default. Only the portion of the bottom safe area above the
keyboard adds content padding.

### Hover cards

Use an ordinary tooltip for a short hint. Give an interactive preview a
`salty.HoverCard.new(62)` in app state and reserve that timer token for it.
Declare it after its trigger, as in the [starter](../tests/consumer/recipes.blood.in).

```blood
assert f.hover_card_actions<SurfaceAction>(["inspect"],app.preview,"Preview",
    salty.button("done","Done",SurfaceAction.Close).h(28.0),t)
```

Before matching typed actions, call
`if app.preview.handle(e,f,["inspect"],mut out) { return .Redraw }`.
Call `app.preview.dismiss()` for the Done action. The trigger keeps its
own press action. Other controls accept outside presses immediately.
Change placement on `app.preview.style`, for example
`app.preview.style.width = 160.0`.

The pointer waits 300 ms on the trigger. Leaving starts a 200 ms grace
period so it can cross the gap into the card. Escape cancels a pending
opening or closes the card. Keyboard users should have a direct way to
reach the same content. With `HoverCard.new(62,300,200,true)`, focusing
the trigger opens it immediately and Tab into the card keeps it open.
While the card is open, `f.access.description(key)` uses its label for the
trigger. Set `card.described_by = false` to leave the trigger description
alone. Native publication of this description remains pending.
Set `card.skip_ms = 300` to reopen immediately on reentry within 300 ms
of a natural close. The default is zero. Escape dismissal and `dismiss()` clear this window.
Keep `card.style.close_on_escape` enabled for keyboard dismissal. With
`card.dismiss_on_press = true`, activating the trigger closes the preview
and still runs the trigger action. Set `card.interactive = false` to let
the grace period expire even while the pointer is over the card.

Automatic sizing uses `card.min_width` and `card.max_width`, initially
200 and 320 DIPs. A positive `card.style.width` overrides both limits.
The available space can still constrain the final width.

When focus is inside a closing card it returns to the last preceding
Tab stop. A menu in the preview handles its own dismissal first.

## Focus, capture and animation

`Frame.begin_popup(trigger, bounds, initial, modal)` clears earlier hit regions, tab stops, IME placement and semantic nodes while leaving paint in the scene. Use `f.dialog(trigger, initial, width, height, theme)` for a centered modal surface, draw its controls in the returned rectangle and check `f.dismiss_popup(trigger, e)` first in its handler. On dismissal close only the layer named by `f.popup_trigger()`. The application still owns its model and routes its commands. A custom keymap should receive blur and cancellation or call `Keymap.cancel` before routing the popup.

The framework consumes the matching release of an outside press even if a paint exposed new controls between the two events. A trigger normally regains focus. An explicit focus command can choose the next visible control. If the trigger disappears, focus falls forward to its previous successor, then the first enabled stop or the window.

Single-choice search enters over 160 ms and exits over 110 ms with six DIPs of travel. A plain menu opens in place. Multiple-choice search fades from 96% scale at the attached edge. Trigger height and chip positions use the Snap spring. The popup follows with the Settle spring and keeps stable hit bounds during scaling. The first closing frame restores the background Tab order and accessibility tree. While the panel remains visible, its rectangle blocks pointer presses on the controls underneath and consumes the matching release. Controls outside it stay reachable. Reopening reverses from the displayed pose. Reduced motion settles immediately.

## Reproduction and scope

The Windows 11 x64 build 26200 checks used BLOOD 0.0.25. The first two commands are headless. The separate-process MSAA check requires a built Gallery. Run desktop tests serially at 96 DPI.

~~~powershell
blood test tests/picker_tests.blood examples/atlas.blood
python -B tools/check_changed.py --paths tests/picker_tests.blood --run
.\tests\services\picker.ps1 -Executable .\build\gallery.exe
~~~

The [headless fixtures](../tests/picker_tests.blood) cover 100 open/filter/choose-or-cancel cycles each with motion on and reduced. Each run produces 50 commits, zero commits on cancel, three background targets after dismissal and no outstanding animation deadline after settling. The [Atlas traces](../examples/atlas.blood) reproduced both baseline faults before the fix. The Down key produced a 96 DIP page target and the dismissing heart press saved the item. Both traces now pass. The [native harness](../tools/premium/interaction.py) also checks these interactions.

The [MSAA probe](../tests/services/picker.ps1) passed on Windows for the collapsed button, expanded list, editor and six list items, a disabled item without a default action and a choice committed via the default action and still selected on reopening.

Separate [AppKit](../tests/services/picker_appkit.m) and [ATK](../tests/services/picker_atk.c) probes passed in [desktop CI](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/validation.md#published-v030). Both exercise native roles, state, activation and rejection of stale actions after collapse. These checks cover the [semantic ABI](services.md#native-boundary). Screen-reader sessions remain unverified.

### Reference cases

These are independent SaltyUI test runs against expected values read from pinned source. No upstream executable was run for these fixtures. They do not establish subsystem parity.

| Source | Input and observed SaltyUI result | Difference or limit |
| --- | --- | --- |
| [Rune select](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/overlays/select_tests.rs#L303) | Disabled Legacy, enabled Alpha, disabled Beta, enabled Berry, disabled Retired. Arrow navigation moved from Alpha to Berry and back. Disabled rows exposed a disabled bit and produced no actions in either theme. | The test checks reachable IDs and semantic state. Compositing layers and stepping a closed control are outside this case. |
| [Rune dialog](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/overlays/dialog_parity_tests.rs#L182) and [focus machine](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-runtime/src/runtime/input/modal_focus.rs) | Start at Other and open a dialog with Launch as the return trigger. Focus reached Save, traversed an inner dialog and returned through its trigger. Escape restored Launch. The next Tab reached Other. | SaltyUI rebuilds the scope from the current frame. Rune tracks modal paths and pointer versus keyboard focus origin. Focus-ring suppression on pointer dismissal was not matched. |
| [GPUI anchored element](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/anchored.rs#L538) | A 200 by 300 panel in an 800 by 600 viewport, offset (-2, 4) and snap margin 8. All eight origins matched the fixture in order. (352,104), (98,96), (596,104), (592,104), (8,104), (592,104), (592,124), (48,96). | The public `attached_popover` checks integral horizontal and vertical attachment only. GPUI prepaint priority, arbitrary corners, fractional rounding and platform insets are untested. |
| [GPUI scrolling](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/interactivity.rs#L4633) | For heights 10, 30, 20, 45 and 25 with viewport 40, the `RowHeights` reveal, alignment and truncation offsets were 20, 20, 40, 10, 65, 65 and 20 DIPs. Final visible range was [1, 3). | GPUI uses negative content translation and resolves the active item at prepaint. SaltyUI here computes positive viewport offsets directly. |
| [BloodUI virtual rows](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/showcase_tests.blood#L80), [press identity](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/interactive_tests.blood#L90) and [preedit](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/gpui_conformance_tests.blood#L201) | Six visible rows from 10,000 choices, stable press identity after reorder and removal, and preedit cancellation and commit over a grapheme selection. | Source study only. These fixtures use SaltyUI IDs, row heights and display lists. No GPU lane comparison or inventory coverage change. |

### Large-list measurements

~~~powershell
blood build salty.picker_profile.main --release -o build/picker_profile.exe
.\build\picker_profile.exe
~~~

The [headless benchmark](../benchmarks/picker_profile.blood) stores 10,000 choices, warms up 50 times and records 500 alternating queries, `row 999` and `ROW 1`. It checks 11 and 1,111 matches, eight visible semantic entries, the active ID at a fixed hit point and no live animation. Drawing includes scene construction, hit regions and semantic entries. It excludes native text resolution, GPU presentation and display intervals. The Windows host used an Intel Core i5-1335U. Other host activity was uncontrolled.

| Run | Operation | p50 µs | p95 µs | p99 µs | Maximum µs |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | Filter | 140.5 | 190.3 | 398.3 | 1275.7 |
| Development | Draw | 4.4 | 11.5 | 49.7 | 251.5 |
| Final build 1 | Filter | 36.8 | 83.0 | 149.6 | 196.8 |
| Final build 1 | Draw | 1.3 | 3.4 | 6.4 | 16.9 |
| Final build 2 | Filter | 41.0 | 137.5 | 245.6 | 402.8 |
| Final build 2 | Draw | 1.4 | 5.8 | 12.0 | 109.6 |

Across each 500-sample run the BLOOD heap counters reported 1,000 allocations and 48,000 bytes during filtering and zero allocations in the draw section. These counters exclude initialization and native resources. Variation between runs prevents attributing a speed change to the intervening edits.
