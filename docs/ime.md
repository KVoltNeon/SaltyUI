# Text input verification

## Editor replay

For a headless check of the [plain-text field](form-field.md), run `blood test tests/document_tests.blood tests/text_area_tests.blood tests/render/caret_tests.blood tests/picker_tests.blood tests/binding_tests.blood --engine native` with BLOOD 0.0.30. The Linux run uses simulated composition events and measured text.

Plain fields keep tabs in pasted and committed text. A single-line field drops leading and trailing runs of CR, LF, U+2028 and U+2029. An interior run becomes one space unless it touches an ASCII space. This follows [Rune's plain input sanitization](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-edit/src/replace.rs#L210-L280). Text areas preserve lone CR and normalize CRLF to LF. Two differences remain. Both editors drop NUL because the native accessibility string table reserves it as a terminator. Text areas still convert Unicode line and paragraph separators to LF.

Double-click a word in a plain field or text area, then drag to extend the selection by words. On Windows the initial word includes following ASCII spaces and tabs. Triple-click selects the paragraph including its terminating LF. Shift-click resumes character selection. The headless tests split timed pointer downs from measured UTF-8 hit replies. SaltyUI uses its grapheme classes and caret offsets. Rune uses [dictionary word boundaries and cluster hits](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-runtime/src/runtime/selection/selectable/units.rs#L53-L125), so punctuation, dictionary languages and glyph edges still need comparison.

Preedit replaces the displayed selection, including across hard lines. A host `Text` event commits one undoable edit. Escape and focus loss clear preedit. A pointer press sends the displayed line for shaping and maps the resulting byte offset back to the original document. In Rune 4db55851, a pointer press can [finish composition](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-runtime/src/runtime/input/app_ime.rs#L684-L742) by committing preedit. SaltyUI waits for the host commit so an OS result arriving after the press cannot insert the same text twice.

During composition, the editor reserves navigation and Return. Search can receive preedit after its trigger opens and before the first popup paint. Only committed text filters the results. A held Escape cancels composition once and leaves search open. After a window `Blur`, delayed text, paste and ordinary key presses cannot edit or submit a retained form. A `Focus` event restores keyboard input. Headless callers can still assign a plain editor's focus key before the first window event. Numeric drafts require live focus.

After commit, Backspace in a field can remove the last combining mark from a decomposed letter. For example, typing `e` and a combining acute accent, then pressing Backspace, leaves `e`. Flags, keycaps, emoji with skin tones and joined emoji delete together. SaltyUI conservatively keeps all zero-width joiner sequences together. [Rune](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-edit/src/replace.rs#L12-L41) applies that rule to pictographic joins. Delete and unmodified arrows use whole graphemes. Direct `Document.edit` keeps its whole-grapheme Backspace behavior. Undo restores the caret and selection from before the edit.

The active end of a selection supplies the candidate anchor while the insertion bar is hidden. The anchor follows the clipped row during growth and scroll. A row filling its wrap width uses one DIP of right padding for the caret. A read-only editor or an offscreen row has no anchor. These checks exercise the editor and graphics backend. Windows input contexts require the desktop probe below.

For a `Composition` event, set `data.key` to one plus the UTF-8 byte offset of the preedit cursor. Zero keeps the default position at the end. The offset addresses `Event.text` before field normalization. A partial grapheme snaps to its start. Preedit still covers the whole replacement when the cursor is inside it. If preedit joins a neighboring accent or emoji, its visible range expands to the edges of the combined grapheme. Commit and undo keep the original document range.

In [Preview](authoring.md#preview), supply `--composition-at 100 3 '文🌸'` to place the cursor after the first character at 100 ms. The command uses a zero-based offset. Each sample’s `ime_bounds` is the visible insertion rectangle in DIPs as `[x,y,width,height]`, or `null` when no candidate anchor is available. The input log omits the text. Rendered images still show the field contents.

The candidate rectangle follows the live field through scaled groups and clips. Fully transparent groups, entirely masked bars and outgoing page snapshots supply no anchor. A rounded mask clips to its bounding rectangle and rejects a bar fully outside the curved region. The returned rectangle can include a partially covered corner.

Measured fields use the complete shaped line for scrolling, pointer origins and preedit decoration. A right-to-left line starts at the right edge. One DIP of padding keeps the insertion bar visible there. Left and Right follow the visible insertion positions on the active line. Shift extends the selection. Without Shift, even Ctrl+Left and Ctrl+Right first [collapse the selection](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-edit/src/input.rs#L142-L164) toward the requested side. With an empty selection they choose visual stops using the document’s word classes. In a single-line field, Up and Down move to the start and end of the text. At the start of an embedded right-to-left run the backward and forward walks can differ. This follows [Rune’s visual word movement](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-text/src/layout/cursor/selection.rs#L673-L725). Dictionary segmentation, nested isolates and platform-specific word conventions can still differ. Pure replay uses the supplied widths or estimates.

If a modal or a focus switch removes an editor, the next paint and key event must ignore its old preedit. Check this with `blood test tests/color_picker_tests.blood tests/number_field_tests.blood tests/text_area_tests.blood --engine native`. The first Escape belongs to the input method. A restored numeric draft accepts a new increment immediately.

## Editor shortcuts

On Linux and Windows, Ctrl+Insert copies, Shift+Insert requests paste and Shift+Delete requests a cut. As with Ctrl+X, the document keeps the selection until the host confirms a successful clipboard write. Ctrl+Shift+Z redoes an edit. Ctrl+Shift+A, C, V, X or Y are available to app shortcuts. During composition the editor reserves these keys for the input method.

Ctrl+Up moves to the start of the current paragraph, then the preceding paragraph. Ctrl+Down moves to the next paragraph or document end. Shift extends from the same anchor. These jumps follow hard line breaks even when a narrow editor wraps the text.

## Accessible editor selection

On GTK, route `SelectText` through the same `Field.handle` call as keyboard events. Redraw after a handled request. The host counts Unicode scalars and sends byte positions in committed UTF-8. The editor preserves selection direction and snaps each position inside a grapheme to its start. A read-only field still supports selection. The request never replaces text or adds an undo entry.

A request belongs to the focused editor and the frame that published it. A later paint, changed value or selection, disabled field, active composition or numeric draft makes it ineligible. The [editor tests](../tests/text_area_tests.blood) cover stale requests, invalid offsets, direction and multiline text. The inspector continues to omit editor contents.

## Native cursor offsets

[GTK](https://docs.gtk.org/gtk3/method.IMContext.get_preedit_string.html) supplies a character index. The [Linux probe](../tests/services/ime_linux.c) injects GTK preedit and commit signals into a private input context. It checks the resulting UTF-8 offsets, payload and candidate position at both scale settings. Run it with the [Linux native tests](../tests/services/picker.sh). It does not open an input method or verify its candidate window.

The Windows bridge converts [Unicode IMM32 composition positions](https://learn.microsoft.com/en-us/windows/win32/intl/composition-string) from UTF-16 to UTF-8. The Mac bridge uses the end of [AppKit’s selection within the inserted text](https://developer.apple.com/documentation/appkit/nstextinputclient/setmarkedtext%28_%3Aselectedrange%3Areplacementrange%3A%29). Runtime validation of those two conversions remains open.

### Shaped cursor stops

`Graphics.cursor_stops` requests the primary horizontal caret positions for a complete single line with the same size, weight and installed face as `Graphics.caret`. The C entry point is

```c
uint32_t sui_render_cursor_stops(const char *text, size_t bytes, float size,
    uint32_t weight, const uint64_t *offsets, size_t count,
    float *positions, size_t capacity);
```

The caller owns all buffers for this synchronous call. No pointer is retained. Supply valid UTF-8 without line breaks, a positive finite size and strictly increasing byte offsets from zero through the byte length. Capacity counts floats. Success returns 1 and writes one x coordinate in DIPs per offset, in the original byte order. On failure or an unsupported layout, ignore the output and use line direction. The result is 0 in that case.

BLOOD chooses complete grapheme boundaries and maps the physical arrow to a visual neighbor. The native operation only supplies geometry. At a directional boundary the primary caret is the one displayed by the renderer. A secondary caret at the same logical offset is outside this contract.

The Windows bridge compares [leading and trailing hits](https://learn.microsoft.com/en-us/windows/win32/api/dwrite/nf-dwrite-idwritetextlayout-hittesttextposition) at the start of an embedded run. It prefers the [lower bidirectional level](https://learn.microsoft.com/en-us/windows/win32/api/dwrite/ns-dwrite-dwrite_hit_test_metrics) where the two sides disagree. At the end of a single bidirectional line it also checks the outer edges, including [trailing whitespace](https://learn.microsoft.com/en-us/windows/win32/api/dwrite/ns-dwrite-dwrite_text_metrics). Run `blood test tests/render/caret_tests.blood tests/text_area_tests.blood --engine native` on each host. The Windows and macOS mixed-direction paths still need desktop verification.

The focused field keeps stops for its mixed-direction line. A focused multiline editor keeps stops for visible rows and up to one page on either side. Up and Down preserve the measured horizontal position across short lines and changes of paragraph direction, even between paints. Rows without stops use the logical grapheme column. A wrapped row can start with a run in the opposite direction from its paragraph. The shaper gets a direction mark for that row. The document, selection and clipboard keep the original bytes. A rejected paint restores the previously published stops. See the [queued movement tests](../tests/text_area_tests.blood).

Above 4,096 graphemes on one visual line the editor falls back to line direction. Pango can [walk the run list](https://github.com/GNOME/pango/blob/1.56.4/pango/pango-layout.c#L1686-L1740) and [scan the glyphs](https://github.com/GNOME/pango/blob/1.56.4/pango/glyphstring.c#L399-L489) at each requested position. This limit bounds the number of those queries. It leaves typed text, copying and wrapping intact.

## Find in a document

`Document.find(query, case_sensitive = false, whole_word = false, language = "")` returns non-overlapping, half-open UTF-8 byte ranges in `document.text()` order. The document and query use LF line endings. An empty query gives no matches. Searching leaves the selection and undo history alone.

```blood
let document = salty.Document.new("Café and cafe")
let hits = document.find("cafe")
if !hits.is_empty() {
    document.select(hits[0].0,false)
    document.select(hits[0].1,true)
}
```

By default `cafe` finds both spellings above and `café` finds only the accented one. A match for `ss` in `Straße` covers the original `ß`. As in [Rune search](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-kit-core/src/search.rs), pass a language tag such as `tr-TR` or `az` to pair `I` with `ı` and `İ` with `i`. Case-sensitive searches preserve accents and width. Both modes compare canonically decomposed characters and keep matches on whole graphemes. Whole-word mode rejects a match next to a letter, number, mark or underscore. See the [document cases](../tests/document_tests.blood) for source offsets.

The [FindRecipe example](../tests/consumer/recipes.blood.in) uses `salty.field("query", app.query, "Find", .{}, true)` to show the search icon and inset in a single-line editor. The last argument defaults to false and has no effect on multiline fields. For nonempty queries, `salty.status("matches", count_text)` publishes the Status accessibility role without adding a Tab stop. The example recomputes ranges when the committed query changes and supplies them to a paragraph as `TextMark` values. If the body can change, recompute when it changes too. Enter and Shift+Enter wrap through the results. During preedit the field gets first use of Enter and Escape.

## Static selection

Add `.selectable()` to a label or paragraph. On a container it joins visible labels in tree order, with a tab between neighbors on a row and a newline between rows. Use `.selectable(false)` to omit a subtree. A button retains its action and accessible name. To allow dragging text inside it, explicitly mark the child selectable.

```blood
let note = salty.paragraph("note","Review the change").selectable()
    .marks([salty.TextMark { first: 0, last: 6, background: 0x49c6bd77 }])
```

For a Quote or Copy action, use `salty.button("quote","Quote",Intent.Quote).keep_selection()`. You can also call `.keep_selection()` on a row of actions. A primary pointer press on an ordinary button keeps the current focus and selection. When handling the action, read `f.selected_text()`. It returns `.Some(value)` for a nonempty static selection. Fields keep their own text and composition private. Read an editor’s selected text from its `field.document.selected()`. Tab still moves focus. Disclosure buttons and explicit text selection inside a button retain their own gestures.

For a built-in Copy command on a selectable label, call `options.add_selection_copy(111)` once when creating the [context menu](pickers.md#a-context-menu). Reserve a unique command key. Pass a localized caption as the second argument if needed. Copy is disabled when the invoking label has no selection. Choosing Copy queues the clipboard command and returns `.Changed`. Other commands still return `.Run` and can read `f.selected_text()`.

Drag, double-click a word, triple-click a paragraph or extend with Shift. A triple-click includes an authored line ending and stops at the label boundary. Ctrl+A selects the group. Ctrl+C copies original bytes including hard line endings, with no extra breaks for wrapping. Static text stays out of the Tab order. The standard event dispatcher handles these gestures. Headless hosts need to answer `.Hit` with the shaped byte offset just as for fields.

To select a mounted label from code, pass its path ID to `f.select_text(path,first,last)`. Offsets clamp to UTF-8 character boundaries. Use `f.select_text_span(anchor_path,anchor_byte,focus_path,focus_byte)` to preserve direction across two members of a selectable group. Missing paths and cross-group requests leave the selection unchanged. `f.select_all_text(path)` accepts a label or group ID. `f.clear_text_selection()` clears only static selection. An already focused field keeps its keyboard shortcuts. Requests currently require mounted targets, so they cannot select an unbuilt virtual row.

For a saved quote, read `f.text_selection()` during event delivery. Its `text` contains the joined selection and `backward` records drag direction. Each entry in `texts` carries the mounted path ID, local byte range, label length and selected bytes. These ranges remain available while the context menu owns focus. Replacing a label in the group clears the active selection even when the replacement has identical text. Pass the saved `texts` to `.mark_texts(...)` on each selectable label after any `.marks(...)` call. A saved highlight uses the selection colour and appears only while the mounted path ID and bytes in range still match. Remounting a named label can assign a new path ID.

Marks use half-open UTF-8 byte ranges. `background`, `underline` and `strike` take RGBA colors and expand partial boundaries to whole graphemes. Keep the default tracking for exact range placement. The native hit and selection calls use the default spacing. The current selection covers mounted, visible labels and has no drag autoscroll or rich clipboard format.

Run `blood test tests/static_text_tests.blood --engine native` for wrapped navigation, joining, click routing, clipping, source changes and modal replacement. The tests replay shaped byte offsets. They do not exercise an operating system clipboard.

## Windows desktop probe

Run the following from the repository root on an interactive Windows desktop.

~~~powershell
& .\tests\services\ime.ps1
~~~

The [PowerShell runner](../tests/services/ime.ps1) prints the configured languages and input methods, stages the current library and native sources in a temporary directory and builds a short-lived [BLOOD application](../tests/services/ime.blood.in). Pass `-Blood` to select an installed BLOOD 0.0.30 executable. The [test-only Windows bridge](../tests/services/ime_win.cpp.in) checks the class, thread and process owning the test window before sending an allowlisted message or reading the input context. It uses no system-wide input simulation, keyboard layout changes or clipboard operations.

## What the probe observes

| Step | Observation |
| --- | --- |
| 2, 3 | Start the desktop service and open one probe window. |
| 4 | Two consecutive UTF-16 surrogate units received through WM_CHAR produce one U+1F98A text event. |
| 5 to 7 | Simulated focus loss followed by focus gain clears a pending high surrogate. The lone low surrogate becomes U+FFFD. |
| 8 | A pointer down acquires capture. Releasing the probe's own capture results in a cancellation event. |
| 9, 14 | WM_IME_CHAR for U+754C and a supplementary character are translated through the Unicode window procedure into UTF-8 text events. |
| 10, 15 | Set composition and candidate coordinates twice through Desktop.ime. Read back the form styles and physical coordinates with IMM32. Unavailable forms produce a skip. |
| 11, 16 | Try setting a composition string on a new probe-local input context. Check GCS_COMPSTR against the text actually reported by Windows. Empty or unavailable preedit is reported explicitly. |
| 12, 13 | A composition change with no GCS flags clears preedit. A separate end message also produces an empty composition event. |
| 17 | A filtered Backspace control interrupts a pending surrogate pair. |
| 18, 19 | `VK_PROCESSKEY` (0xE5) from an active IME is suppressed from `KeyDown`/`KeyUp`, while `WM_SYSKEYDOWN` delivers Alt-modified keys. |
| 20, 21 | Normal pointer press/release produces no spurious `Cancel` event, and secondary button release preserves primary capture until primary release. |
| 22 | Focus loss during an active composition emits an empty `Composition` event before `Blur`. |
| 23, 24 | Simulated `WM_DPICHANGED` (both null and valid `RECT`) survives and preserves rounded IMM32 coordinates; non-finite coordinates and invalid handles are ignored. |
| 25 | `WM_IME_COMPOSITION` with `GCS_RESULTSTR` clears preedit and emits one atomic `Text` event when available without duplicate `WM_CHAR` output. |
| 26 | Sending `WM_SYSCHAR` for a non-space Alt shortcut produces neither a `Text` nor a `Menu` event. |
| 27 | Repeated non-`SuiEvent` Win32 `WM_TIMER` messages during `next_event(80)` do not reset or starve the wait deadline. |
| 28 | A message-only window continuously posts work to itself. The same 80 ms wait must expire in 70 to 260 ms before all 80 messages have run. |
| 29 | Use the bottom left of a shaped caret after an emoji and a combining sequence. Check the available IMM32 forms against its rounded coordinates. |

The [Win32 procedure](../native/window_win.cpp) distinguishes preedit from committed text, reads `GCS_RESULTSTR` atomically when present, clears active preedit on focus loss, persists logical IME coordinates for `WM_DPICHANGED`, and suppresses `VK_PROCESSKEY`. Windows documents cancellation when WM_IME_COMPOSITION carries no GCS flags. Applications drawing their own composition text must clear it in this case. See [WM_IME_COMPOSITION](https://learn.microsoft.com/en-us/windows/win32/intl/wm-ime-composition) and [WM_IME_CHAR](https://learn.microsoft.com/en-us/windows/win32/intl/wm-ime-char). The probe checks state transitions through [next_event](../src/window.blood), without replacing the window procedure or the IMM32 API.

## Local scope

The probe passed the available checks in Windows PowerShell 5.1 and PowerShell 7.7 with BLOOD 0.0.25. It temporarily clears BLOOD_DB for the staged build and restores it afterward. The filtered-control case initially failed because the host carried a pending high surrogate across Backspace. The host now discards the pending unit at that boundary. The cancellation case checks the no-flags transition independently of the end message.

Windows 11 x86-64 build 26300 had one configured input method, US English `0409:0000409`, and one loaded keyboard layout. No Chinese, Japanese or Korean input method was configured. At 96 DPI, composition style CFS_POINT and candidate style CFS_CANDIDATEPOS use rounded physical coordinates: `(32, 48)` and `(62, 103)` for logical requests `(32, 48)` and `(61.5, 102.875)`. These are [candidate form readbacks](https://learn.microsoft.com/en-us/windows/win32/api/imm/nf-imm-immgetcandidatewindow). They do not verify a visible candidate menu, and the `WM_DPICHANGED` step is a simulated message on the current display rather than a physical multi-monitor transfer.

[ImmSetCompositionStringW](https://learn.microsoft.com/en-us/windows/win32/api/imm/nf-imm-immsetcompositionstringw) returned success on the isolated context, but the subsequent GCS_COMPSTR read returned zero bytes. The empty-string path ran. The nonempty preedit check was skipped. Further work requires an actual composing input method to check marked ranges, candidate selection, result-string commit without duplication, real cancellation on focus transfer, and positioning at multiple display scales.
