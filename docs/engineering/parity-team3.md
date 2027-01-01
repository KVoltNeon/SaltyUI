# Text and accessibility comparisons

Linux x86_64, BLOOD 0.0.27, Rune 4db55851. These are model tests against pinned source and translated fixtures. No Rust build, browser session, platform actions or rendered frames. All four capabilities remain open.

## Accessible text navigation

Use `AccessibleText.new(s)` for a snapshot of public UTF-8 text. `step` reports the byte offset and signed distance moved. `range_at_offset` uses logical boundaries. Rune's `rune-a11y/src/long_text.rs` with no drawn lines advances by scalar, whitespace-delimited word, LF line or paragraph, or document. Tests cover combining marks, NBSP, punctuation, empty lines, reversed slices and surrogate interiors. The 4,000-line `long_text_tests.rs` checkpoint fixture checks six byte offsets including 65,536. Python UTF-8 prefix decoding with incomplete tails ignored and UTF-16LE encoding independently gave byte 65,533, scalar 52,841 and UTF-16 unit 56,014 there. This implementation owns sparse checkpoints per snapshot. Shared caching, visual lines, geometry, tree selections, replacement, value actions and password masking remain open.

## Browser accessibility and HTML

`normalize_aria_keyshortcuts` converts platform hints. Tests reuse 53 assertions from `rune-runtime-a11y/src/runtime/web/a11y/tree/mirror.rs`, including modifier glyphs, chords and literal plus keys. `HtmlContainer.project` accepts resolved visible container metadata and returns tag and escaped attributes. Tests check 15 native tag mappings and 31 role-bearing divs from `rune-el/src/a11y/roles/catalog.rs`, plus anchor filtering, labels, descriptions and ordered lists against web `export.rs` and `a11y/helpers.rs`. Other node types, complete page export, DOM updates, focus, virtualization, actions and real client checks remain open.

## Rich spans and inline pills

`flatten_spans` combines authored UTF-8 byte ranges. `rich_text_runs(body,spans,pills)` resolves static chips, foreground overlays and image labels. `PillStyle.advances` returns leading and trailing point widths. Compared with `rune-text-types/src/span/mod.rs`, `rune-el/src/el/pills.rs` and `text/spans.rs`. Tests adapt the first two precedence cases from `rune-edit/src/rich_tests.rs` and static chip and image fixtures from `rune/src/el/pills/`, with multiline overlap, invalid boundaries and spacing checks. El integration, rendering, wrapping, effects, actual images, editable pills, IME, copy and accessibility tree wiring remain open.

Follow-up cases in `tests/rich_spans_pills_tests.blood` cover the shaping and layout filters, reverse chip insertion and the touching icons from `rune/src/el/pills/tests.rs`. Use `InlinePill.inline_icon(at,icon)` to attach a glyph to the non-whitespace run starting at byte `at`. The next icon or chip caps the run. Its label stays separate from the authored text. `runs.inline_boxes(body,size,scale)` prepares device-pixel advances, baseline metrics and line-break constraints as in `rune-text/src/layout/shape_styles.rs` and `shape/compose.rs`. Multiline chips retain their range and foreground but contribute no boxes. A replacement image supplies its dimensions through `image_metrics`. Pass the boxes as the last argument to `f.fit_text(bounds,body,style,theme,boxes)` to include their advances in wrapping and their baselines in measurement. Use the frame scale when preparing them. Image placeholders keep their authored offsets and take the image advance instead of the label width. Shaping around the image, chip interiors, painting and hit mapping remain open. The touching-chip fixture in `tests/design_tests.blood` covers widths at 1× and 2×. Compilation and visual comparison of the follow-up remain pending.

## Rich editing and HTML interchange

Use `RichFragment.new(text)`, `toggle_mark` on nonempty half-open byte ranges, `allow_marks` for filtering and `selected_html_range` or `to_html` for export. Compared five inline flags, partial coverage and escaping with `rune-edit/src/marks.rs`, `format.rs` and `html/serialize.rs`. Tests reproduce the long spanning mark over 20 paragraphs and slices 54..59, 55..58 and 0..5, plus whitespace and UTF-8 cases. Scope is fixed LF-delimited LTR text. Import, text mutation, pending styles, links, colors, images, lists, other blocks, bidi, multi-caret and undo remain open. Use `set_soft_breaks` for line indices that continue an existing paragraph on export.

## Reproduction

~~~sh
export PATH="$PWD/build:$PATH" BLOOD_JOBS=1
limit=../SaltyUI-references/parity-050/limited
for name in accessible_text_navigation browser_accessibility_html rich_spans_pills rich_editing_html
do
    "$limit" ./blood.sh test "tests/${name}_tests.blood"
done
~~~

All 15 tests passed in the shared workspace (3 navigation, 4 browser, 5 spans, 3 editing). Also ran `python -B tools/check_changed.py` with `--plan --brief` on the four test paths and `--run --brief --jobs 1` through the limiter in an isolated package containing these eight files, the root manifests, lint configuration and native sources. Check, lint and all 15 tests passed there.

[Combined check, lint and test results](rune-parity.md#parallel-model-comparisons) cover the integrated sources.
