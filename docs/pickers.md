# Fields, selection lists and popups

Store a `Picker` in your application, one per independently interactive window. Give its trigger, field and each item a different, nonzero key. A key must keep identifying the same action across filtering, reordering and pointer presses. Use zero as the field key for a plain menu. The key of the currently committed item is `selected`. Zero means no selection.

If you transfer an item to another inline list, redraw before accepting input there. A row must belong to the same list in the published frame and the current model. A press in the old list cannot complete in its new home.

## A searchable choice

The [independent starter](../tests/consumer/starter.blood.in) includes the complete application. In its constructor, the first argument identifies the button and the second identifies the search editor.

~~~blood
let photos = salty.Picker.new(10,11,101)
let _ = photos.add(101,"Alpine lake")
let _ = photos.add(102,"Forest trail")
let _ = photos.add(103,"Coastal path",true)
~~~

`add` returns false on a duplicate or reserved key. The third argument disables a row. Pass an optional image path as the fourth argument to draw leading artwork. Draw the trigger with your other controls. Call `picker` after the background, including while closed, so that a closing panel can finish moving.

~~~blood
let anchor = salty.Rect.new(20.0,60.0,220.0,36.0)
let _ = f.dropdown(app.photos,anchor,"Photo",salty.WidgetTheme.light(),"Find a photo",280.0)
~~~

`Frame.dropdown` draws a labelled trigger, the current choice, an animated chevron and the popup. Omit the last argument to use the trigger width. Declare it after the rest of the form. For a custom trigger, paint your own action with the picker trigger key and call `f.picker(app.photos,anchor,280.0,"Find a photo")` last. Filtering keeps the original selected label available until a new choice is committed.

The keyboard highlight, hover and selection check have separate feedback. Page Up and Page Down cross a viewport and skip disabled choices. Wheel movement preserves fractional offsets. An inline list at a boundary returns `.Ignored` so the page may scroll. A popup returns `.Consumed` and leaves the page still. Inline and popup lists show scroll affordances only on overflow. For an invalid field, set `field.invalid = true` and provide a useful nearby explanation. Composition underlines use measured prefix widths. Complex bidirectional selection remains outside the tested subset.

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
- Filter with `search(query)`, inspect `query()` and read the match count with `len()`. Search uses a substring match in insertion order, folding ASCII letter case. Other UTF-8 text matches exactly. `reorder(ids)` accepts a complete permutation. `remove(id)` clears the selection when the selected ID disappears. A filter can hide a selected ID without changing the commitment.
- `max_rows` defaults to six. The picker uses fixed 41 DIP rows and zero overscan. It builds visual, target and semantic records for the visible range only. The model keeps the source choices, search labels and matching indices. A zero-height list mounts no rows. Scrolling adjusts the offset, while keyboard navigation brings the active row into view.
- For a permanently visible list use `f.selection_list(picker, rect, label, theme)` and `picker.handle_list(e, f)`. It has one Tab stop and shares the same selection and partial-row clipping rules. A separate field can feed `search`.
- A picker aligns to the right edge of the trigger unless `anchor_left` is true. The [layout helper](layout.md) shrinks it when space is limited. For a custom menu that should retain its requested size and can overlap the anchor, `attached_popover` chooses the side with less overflow and applies a margin only on an overflowing edge. A panel larger than the window shrinks to the available extent.

## Text and composition

Use `Field.new(key, initial_text)`, `f.text_field(field, rect, label, style, search)` and `field.handle(e, f, mut out)`. The optional search flag draws the magnifying glass. Route the field before shortcuts and request a redraw for consumed events. Access the committed text through `field.document.text()`. Keep programmatic replacements on a single line. Field input converts CRLF, CR, LF, tabs and Unicode line or paragraph separators into spaces.

The [Document](../src/document.blood) owns selection, undo, redo and clipboard transactions. The field keeps the preedit separate and draws it over the current selection. A commit replaces the selection in one edit. Cancellation leaves the selection intact. The test sends simulated composition events with a combining mark and Japanese text. A live CJK input method and bidirectional selection remain unverified.

The field uses a measured prefix for horizontal reveal, full-line shaping for the painted caret and host hit testing for pointer and drag selection. Ligatures or bidirectional runs can make a shaped prefix differ from a complete line. The current field does not expose a marked subrange inside a preedit. Disabled, obscured and absent fields reject stale replies.

## Focus, capture and animation

`Frame.begin_popup(trigger, bounds, initial, modal)` clears earlier hit regions, tab stops, IME placement and semantic nodes while leaving paint in the scene. Use `f.dialog(trigger, initial, width, height, theme)` for a centered modal surface, draw its controls in the returned rectangle and check `f.dismiss_popup(trigger, e)` first in its handler. On dismissal close only the layer named by `f.popup_trigger()`. The application still owns its model and routes its commands. A custom keymap should receive blur and cancellation or call `Keymap.cancel` before routing the popup.

The framework consumes the matching release of an outside press even if a paint exposed new controls between the two events. A trigger normally regains focus. An explicit focus command can choose the next visible control. If the trigger disappears, focus falls forward to its previous successor, then the first enabled stop or the window.

Picker entry moves six DIPs over 160 ms, exit over 110 ms. The first closing frame restores the background Tab order and accessibility tree. While the panel remains visible, its moving rectangle blocks pointer presses on the controls underneath and consumes the matching release. Controls outside it stay reachable. A reopen reverses the motion from the displayed pose. Reduced motion settles immediately.

## Reproduction and scope

The Windows 11 x64 build 26200 checks used BLOOD 0.0.25. The first two commands are headless. The separate-process MSAA check requires a built Gallery. Run desktop tests serially at 96 DPI.

~~~powershell
blood test tests/picker_tests.blood examples/atlas.blood
python -B tools/check_changed.py --paths tests/picker_tests.blood --run
.\tests\services\picker.ps1 -Executable .\build\gallery.exe
~~~

The [headless fixtures](../tests/picker_tests.blood) cover 100 open/filter/choose-or-cancel cycles each with motion on and reduced. Each run produces 50 commits, zero commits on cancel, three background targets after dismissal and no outstanding animation deadline after settling. The [Atlas traces](../examples/atlas.blood) reproduced both baseline faults before the fix. The Down key produced a 96 DIP page target and the dismissing heart press saved the item. Both traces now pass. The [native harness](../tools/premium/interaction.py) also checks these interactions.

The [MSAA probe](../tests/services/picker.ps1) passed on Windows for the collapsed button, expanded list, editor and six list items, a disabled item without a default action and a choice committed via the default action and still selected on reopening.

Separate [AppKit](../tests/services/picker_appkit.m) and [ATK](../tests/services/picker_atk.c) probes passed in [desktop CI](validation.md#published-v030). Both exercise native roles, state, activation and rejection of stale actions after collapse. These checks cover the [semantic ABI](services.md#native-boundary). Screen-reader sessions remain unverified.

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
