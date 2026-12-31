# El authoring in 0.5.0

The 0.4.0 starter mixed layers with a second tree for standard controls. The same screen now returns one `El`. The new [control constructors](../../src/controls.blood) reuse the existing widgets, action routes, keyboard handling and accessibility. Custom surfaces can still draw directly into a `Frame`. See [migration](../migration.md#working-with-050) for the compatibility boundary.

## What changed

Compared with tag v0.4.0, the five desktop demos that constructed `salty.View` now use `El`. Direct `salty.View.` calls under `examples/` went from 146 to zero. The twelve Studio apps share geometry, playback and drawing helpers in [one module](../../examples/studio/shared.blood). The unused Counter disk helper was removed. No public 0.4.0 widget was removed based on local usage alone.

| BLOOD source including in-file tests | v0.4.0 | First 0.5.0 comparison |
| --- | ---: | ---: |
| Framework | 11,079 | 12,084 |
| Examples including Studio | 9,859 | 9,615 |
| Studio subset | 3,328 | 3,083 |

These are physical lines across `*.blood` files in each directory. The combined framework and examples grew by 761 lines. Framework growth includes typed El controls, menu navigation, virtual rows, responsive measurement and validation. Commands reuse the picker input and popup routing. Plain and searchable choices share checkmark drawing. The starter uses the existing Inter asset and OFL. No Rust runtime dependency was added. A private function name scan found no unreferenced functions in `src/`. This check cannot establish runtime reachability.

## What the migration caught

- Preferences exposed a timing difference when replacing a timed reveal with a spring. `timed: true` shares the theme's enter and exit curves. Existing spring disclosures keep their defaults.
- Console exposed stale targets during resize. Responsive containers now snap their layout on resize. Fixed panels use `.motion(.Still)`.
- The offline catalog used to find only View controls in recipes. It now indexes El calls and checks constructor arguments and style literals through the same validation code.
- Independent review found two missing contracts. Visual buttons now reject nested controls, even in hidden content. Modifiers such as press scale and radius now style the measured control. The review also prompted an Escape and focus regression test in [Library](../../examples/library.blood). No user correction was required during this pass. Review time was not measured separately.

The fresh [mixer recipe](../../tests/consumer/recipes.blood.in) exercises the public API outside the framework package. The initial migration check matched all 489 original test declarations by file and name and found seven additions. This comparison catches substitutions with equal counts. It does not prove equivalent assertions. Keep the old starter and this independent client in future upgrade checks.

## Follow-up from downstream use

A seven-package player exposed manual sidebar, artwork and title calculations. The [print shelf](../../tests/consumer/recipes.blood.in) now tests the same constraints through one El tree at two widths. A fractional sidebar yields to fixed siblings, and a grid reserves the tallest cell in each row. The earlier packing code could accept a click on the following action while the pointer was still on row two.

The starter includes the existing preview driver and a short agent guide. A scratch build keeps the bitmap binding out of the runtime. Linux uses the production Cairo and Pango paths. The [native probe](../../tests/services/font_linux.c) compares tracked measurement and painting with private Inter. In one 42 DIP sample the previous spacing estimate was 311.96 DIPs against a painted 324.61. Measuring with the same spacing override removed the difference. Replay estimates without a graphics provider remain approximate.

Vesper previously animated two gutters independently of the drawer. At 1080 × 720, reversing the queue left 107 DIPs for the player at 110 ms. Using the available row width left 453 DIPs. The sampled run went from nine frames with blocked controls to zero. The open and closed endpoint images matched the original. Reproduce with the following command, then repeat with `--reduced`.

~~~sh
python -B tools/premium/offscreen.py --app examples/library.blood --factory 'Library {}' --scene reverse --sizes 360x800 768x720 1080x720 --times-ms 0 16 32 48 64 77 78 79 94 110 126 142 158 250 600 1400 --tap 16 queue --tap 78 queue
~~~

These are targeted regression checks. A blind comparison with Rune and live frame pacing remain separate work.

## Rune control comparison

Linux, 1×, local 0.5.0 against [Rune Kit at the study pin](https://github.com/anomalyco/rune/tree/4db55851f18452a370df9d319540199819501983). See `../SaltyUI-references/duel/Review.html` from the checkout root for paired frames, `README.md` beside it for commands and `fixtures.sha256` (digest prefix `5dbe8d6c`) for inputs. Each library used its own dark theme, typography and renderer. This compares existing controls and construction costs. No blind authoring score or frame-rate ranking follows.

| Baseline check | SaltyUI before this pass | Rune |
| --- | --- | --- |
| Five choices, 198 DIP trigger, 16 DIP inset | [Picker](../../src/picker.blood) repeats the label, truncates Original order and reports no shortening. At 260 × 180, two full rows and part of a third show. | Select displays the complete value and keeps the label accessible. Four full rows show. |
| Tap, Down twice, Enter, reopen | Artist retained at 260 × 180, 360 × 320 and 780 × 420. | Same at all three sizes. |
| Focus closed trigger with Tab | Enter opens. Down leaves it closed. Space, L, Enter retains Original order with search disabled. | Down opens. Enter after Escape left it closed. Space, L, Enter selects Longest. |
| First 360 × 320 frame of 1,000 fixed 40 DIP rows | The eager El.scroll loop built 1,000. [visible_rows_at](../../src/layout.blood) with one extra row and a spacer built nine. The caller must maintain that range. | [virtual_rows](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-el/src/el/virtual_rows/builders.rs#L98) built nine automatically. All three runs reported a 40,000 DIP extent. |
| Three passes over 17 JPEG paths | [Linux cache](../../native/premium_linux.inc) decoded 17, 17, 17. With 16 paths the counts were 16, 0, 0. | With handles retained, file opens were 17, 0, 0 and warm pixel buffers were reused. Dropping handles produced 17 opens each pass. |

### Rerun after the control changes

Use `../SaltyUI-references/duel/parity/index.html` for both comparison modes. The original review is preserved. On Linux run `python -B ../SaltyUI-references/duel/parity/compare.py` to score the retained inputs and `bash ../SaltyUI-references/duel/parity/verify` to check report views. The data files `results.js` and `fonts.js` have SHA-256 prefixes `4667c15c` and `4117f956`. The report records foreground mean absolute RGB channel error on a 0 to 255 scale. Each comparison uses the same union of foreground pixels for its before and after images. Results from different modes have different pixel sets.

| Linux fixture | Result after changes |
| --- | --- |
| [Picker](../../tests/picker_tests.blood) | All 15 recorded states match on open state, focus and selection while open. Both versions already passed those state checks. Four full 28 DIP rows now fit at 260 × 180. Trigger error fell from 36.99 to 4.60 and menu error from 27.85 to 3.27. Down and prefix input now work. Enter still opens the closed SaltyUI trigger after Escape. |
| Buttons, checkbox, switch, field, slider | Error across both themes fell from 59.42 to 21.92. The original fixture gives SaltyUI a 280 DIP unlabelled track and Rune a 180 DIP labelled track. A separately authored 180 DIP pair scored 14.44 with Noto Sans and 4.10 with Inter for the slider region. |
| Font choice | On 13 labels at the reference sizes and weights the mean width difference was 1.166 DIP with Noto Sans and 0.007 DIP with Inter. Disabling hinting improved the picker but worsened switches and the slider. Keep platform hinting. See `parity/font-pair/README.md`. |
| [Segments](../../src/segmented.blood), [tabs](../../src/tabs.blood), badges | All 18 segmented option bounds matched. Short labels sometimes fit more fully. SaltyUI tabs retain uninterrupted compact captions where Rune reserves an avatar slot. Badge bounds differed by at most 0.017 DIP with Inter. |
| [Action menus](../../tests/menu_tests.blood) | File → Export opens beside the parent at 260 and 480 DIP widths. The reference is static. Local tests exercise restoration, disabling a command, nested Escape, repeated Enter and cancellation between input and repaint. Native roles still use buttons and checkboxes. |
| [Fixed-height lists](../element-scroll.md) | `f.virtual_rows` and Rune each built nine rows with the same 40,000 DIP extent. The SaltyUI builder uses the window height before layout and can overbuild for shorter panes. Focus survives reordering inside the mounted range. |
| [Linux images](../../tests/services/image_linux.c) | The 17-image probe now decodes 17, 0, 0. The per-window cache is limited to 96 MiB of decoded data and 1,024 entries. Replacement, deletion and eviction are tested. A cold load remains synchronous. |

The portable starter uses the named palettes and a private Inter font on supported hosts. Literal themes retain previous dimensions. Glyph rasterization, border contrast, tooltip wrapping and some motion differed in this first comparison. The original evidence remains intact.

## Measured control follow-up

The [matrix](rune-parity.md) uses `rune_study` at `4db55851`. Its separate working folder is `../SaltyUI-references/parity-050/`. The initial uncommitted source, checksums and logs are in `baseline/`. The first integrated menu and radio run used `series/s01/source.sha256` (SHA-256 prefix `0f1dd058`). Other rows have their own captures. Use the fixture scripts and README files there. All counts below refer to sampled paths on Linux x86-64, BLOOD 0.0.26, Cairo and Pango versus Rune’s headless renderer at 1x. A matching sample does not certify a component.

Each side uses the same content, logical bounds, theme and input times. Matched text runs load Rune’s Inter Regular file with a private Fontconfig setup. Variable runs explicitly load the shipped InterVariable file. They show the cost of changing the font bytes. The metric is absolute RGB channel error on the union of non-background pixels across the compared images. Lower is closer. Masks differ between fixtures. Keep the compared inputs and masks fixed within a series.

| Case and evidence folder | Observations | Still visible or unmeasured |
| --- | --- | --- |
| [Grouped radio options](../../tests/segmented_tests.blood), `radio/` | At 220, 360 and 720 DIP widths in both themes, 630 group and option samples agreed on role, name, enabled, checked and focus. Maximum bounds error was 0.0102 DIP. Indicator foreground error fell from 11.14 on the first working group to 2.07. | Across all foreground pixels error was 3.15 with matched Inter and 22.02 with packaged Inter. The first working group is distinct from the original checkout, which lacked this control. |
| [Commands](../../tests/menu_tests.blood), `menu/` | At 260, 400 and 720 DIP widths, visible command sets and focus agreed in 276 of 276 samples. 1,608 shared rows agreed on names, roles and compared flags. Foreground error fell from 6.02 to 1.37 with matched Inter. Packaged Inter scored 2.74. | In 76 compact samples the bottom row exposed 11 DIP of a 28 DIP slot. SaltyUI reports the clipped bounds to the host, while Rune reports the slot. Keep out-of-popup clicks blocked when changing these bounds. |
| Direct input, `selection/menu-review-action/` | An independent replay found a press on a submenu item without prior motion retained the previous cursor. After correcting the press route, 192 of 192 samples matched on focus and open branch across direct presses, ancestor clicks and hover at 400 × 260. | A single viewport and a fixed 50 ms sample interval do not verify every aim threshold. |
| [Multiline fields](../../tests/text_area_tests.blood), `multiline/` | 72 editing steps matched on text, selection and focus. Across 90 frames the 180 field boxes and multiline states matched within 0.00351 DIP. The common mask covered 838,409 pixels. Error fell from 20.20 on the first multiline implementation to 13.22 with matched Inter and 13.25 with packaged Inter. | Insertion bar, glyphs, edge contrast and shadows differ. Native composition and candidate windows require host tests. |
| [Segmented controls](../../tests/segmented_tests.blood), `audit/segmented/` | Across 444 frames, 1,332 option samples agreed on role, label, enabled, checked and focus. Maximum box error was below 0.034 DIP. Comparing both revisions with the same renderer brought keyboard error from 14.90 to 1.09 and pointer error from 5.02 to 1.34. | The sample includes reversal and pointer capture. Other fonts, independent custom tabs and high DPI need separate runs. |

The original 12,084 framework BLOOD lines became 13,356 in `s01`. Native source grew by 106 lines and the independent consumer by 32. The changes add wrapping editor state and input, multiple selection, radio layout, submenu timing, new host roles and the controlled preview path. Groups share the segmented action and arrow machinery. Menus and choices share the popup, scroll thumb and presence code. The old segmented marker and duplicate hover paths were removed. The temporary preview host stays outside the runtime. No new Rust runtime dependency was added.

For the neutral fixtures the complete radio sources were 18 lines / 1,202 bytes in Rune and 31 / 1,455 in SaltyUI. The menu sources were 20 / 1,438 and 35 / 1,523. Formatting, enum dispatch and entry points differ. These measurements expose boilerplate but cannot measure authoring speed. The starter’s `annotation` test exercises all three editors in one typed tree. A single branch path can share a key between trigger and popup, so the preview now records the published semantics separately from the layout tree. This change caught an otherwise invisible root-bounds mismatch. It excludes editor contents.

### Interaction and host follow-up

The later snapshots have separate source manifests. `series/v02` is the [validated package](../validation.md#local-050-checks). The `s03` and `bar5` manifests start with `91286313` and `72190630`. The fixtures, scripts and SHA-256 files are under the same sibling evidence directory. Earlier scores above retain their original foreground masks.

- At `s03` the [menu](../../tests/menu_tests.blood) preserves 28 DIP logical rows and clips input and native bounds to the viewport. The native bridge is flat, so it cannot use a clipping ancestor. The preview now reports both bounds. All 1,608 shared command rows matched on logical geometry and compared states. On the common eight-run mask the initial 6.01 RGB error became 0.866 with matched Inter and 0.912 with packaged Inter. The independent direct input replay again matched all 192 samples.
- The [bar](../../tests/menubar_tests.blood) replay in `bar/` has 64 samples per keyboard, moving pointer and stationary pointer script, at 276 × 184, 440 × 270 and 780 × 360 in each theme. All 1,152 focus, expansion and result samples matched. All 9,102 shared entries agreed on compared flags, roles and names. Maximum control bound error was 0.034 DIP. Foreground RGB error across four attempts fell from 3.946 to 1.516. Independent review caught missing hover under capture. Departing panels now fade over live commands without intercepting their presses. Rune still publishes the background After action in 606 open samples. SaltyUI keeps background commands out of its modal action scope. Custom triggers, native menu integration and RTL navigation remain open.
- On the seven-run radio mask, packaged family foreground error changed from 21.95 to 3.95, matched static Inter scored 3.14. The private map keeps the requested variable face when the host also offers static Inter. `type/stage2/README.md` records the mixed-script, fallback, FreeType setting and competing family probes. The six-way, 635-pair control comparison measured 4.754 to 3.215 on variable Inter. The matched static caption sample moved from 2.40% to 2.59% normalized error. The glyph differences remain visible.
- We rejected disabling hinting below Inter’s default optical size. In the 22 held-out fr-CA date frames at 416 × 438, that change reduced mean RGB error from 3.17 to 1.11 when both apps loaded the same variable font. With each app’s shipped face the same 268 × 400 region worsened from 1.50 to 3.43. The 635 control pairs also worsened from 3.21 to 4.78. `type/stage3/README.md` records both replays. The [Linux probe](../../tests/services/font_linux.c) retains the extra 13 DIP baseline and tracking checks.
- The [calendar values](../../tests/date_time_tests.blood) use the proleptic Gregorian calendar. In `integration/civil-oracle/`, Python datetime and calendar produced expected aggregate checks for 3,652,059 ordinal dates and weekdays, plus six positive and negative month shifts at all 119,988 month ends. Both BLOOD probes passed. These checks cover civil arithmetic only.

Between the starting checkout and `v02`, framework BLOOD grew from 12,084 to 14,230 physical lines, native code from 4,707 to 4,902 and the independent consumer from 675 to 707. The examples held at 9,615. The additional code includes picker and editor state, component motion, submenu and bar navigation, new semantic roles, date arithmetic and the private font path. The menu bar uses the existing Menu and the same picker overlay queue. The single pending popup slot was removed. A bar fixture was 29 lines / 2,516 bytes in Rune and 54 / 2,345 in SaltyUI, including each entry point. Constructor discovery now follows shared private factories so maintaining the public catalog does not require duplicate constructors.

### Context menus

The neutral button and menu in `parity-050/context/` use the same Inter Regular file, shortcut text, disabled item and nested commands in both implementations. The three input traces contain 64 samples at 50 ms intervals, in two themes at 236 × 174, 400 × 300 and 720 × 384 DIPs. Results are Linux headless at 1×.

- The first trace set had 120 focus mismatches on secondary press and 102 missing offscreen commands. At `series/context4` all 1,152 samples agree on focus and resulting command. All 4,338 shared entries agree on geometry, with no missing or additional entries. The explicit accessible label "Actions" remains on the 564 menu roots that Rune leaves unnamed. [Native clips](../services.md) prevent a fully hidden command from accepting activation.
- The retained hover and focus cue dropped the mean absolute RGB difference on the common foreground mask from 4.34 to 1.51 between `access` and `cues`. On a 42 DIP submenu, SaltyUI can show just the ellipsis where Rune fits the initial M and a clipped ellipsis. The [context tests](../../tests/menu_tests.blood) check release cancellation and restoring focus inside dialogs.
- In a separate 384-frame replay a second gesture interrupts the exit. At `series/context5`, animating the anchor with the existing Reflow curve reduced maximum geometry error from 68 to 0.053 DIP and foreground error from 2.52 to 1.40. Focus and command outcomes agreed throughout. The comparator resolves both buttons by stable layout ID when the command gives them the same label. The reference images and inputs are unchanged.

- The joint `series/context6` replay kept all 1,536 focus and command results. The standard set had 4,338 common bounds with zero error and foreground error 1.53. The interrupted set had 1,254 common bounds, up to 0.0521 DIP error and foreground error 1.40. The supplied menu name remains different in 564 and 162 frames respectively. The later native BLOOD tests reproduce three independent hazards on the earlier code, including a fully clipped tab opening with Shift+F10, a stale press after a disabled paint and Enter reaching the invoking button before the first menu paint. Synthetic Windows repost packets exercise 12 combinations of same-frame and cross-frame dismissal. Live Windows and macOS input still need verification.

### Windows comparison of existing controls

The Windows study uses [Rune at 4db55851](rune-parity.md), Windows 11 x64 at 96 DPI, BLOOD 0.0.26 and LLVM 22.1.8. The external workspace is `../SaltyUI-references/parity-050-windows/`. Candidate 3 applies `candidate-3.patch` (SHA-256 `272347c01d8938445d0cda00bbcb51473903d658e402ad45a773336dd99ca7b2`) to `933bc0f`. The tests and comparisons below use this intermediate snapshot. Newer changes need their own runs.

The focused run in `evidence-3/snapshot-3.txt` passed 450 of 453 native cases. Escape on a pressed button, a standalone radio with a hidden label and a toolbar painted after its page failed. The target list is in `evidence-3/snapshot-3-targets.txt`. In a separate Rune Kit integration run with Studio enabled, 59 selected tests passed and two benchmarks were ignored. These checks cover the implementations separately.

**Editor replay.** In `text-replay/`, `compare.py` drives the two implementations with the same events at widths of 42, 140 and 390 DIPs. Both load Segoe UI Regular at 13 DIPs. At each step compare committed text, displayed text, both UTF-8 selection endpoints, row starts, the active row and caret x within 0.5 DIP. All 693 committed and displayed strings agreed. All checked fields agreed on 659 steps. Eighteen steps differed on vertical movement across hard lines with different directions. The other 16 were at width 42, with nine word and space breaks, five steps on a long token and two combining-mark preedit steps. See `evidence-3/comparison.tsv` (SHA-256 `0e420fbf362ca1b909599290140ef822fa79425de71f6940dc5b8dda7da20eae`). This probe does not exercise an installed input method.

**Activity indicators.** In `loading/`, `meters.rs` renders Rune's CPU scene and `salty.ps1` renders [the offscreen scene](../../tools/premium/offscreen.py) from `meters.blood.in`. The fixtures use the same colors and sizes at 200, 440 and 780 DIPs wide by 144 high. Both mount at a clock reading of one second. Advance to each event before changing progress from 20% to 85% at 100 ms, then to 35% at 200 ms. Each size has 24 sample times through 1,800 ms. `measure.py` checks sample identity and computes mean absolute RGB channel differences on a 0 to 255 scale. The frame column includes the background. The other columns use fixed control rectangles. Each row averages 72 frame pairs.

| Theme and motion | Frame | Progress | Sweep | Spinner | Loader | Circle | Skeleton |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dark | 0.130 | 0.164 | 0.115 | 0.883 | 1.375 | 2.583 | 0.246 |
| Light | 0.142 | 0.210 | 0.144 | 1.032 | 1.646 | 3.064 | 0.116 |
| Dark, reduced | 0.094 | 0.153 | 0.119 | 0.409 | 0.748 | 2.583 | 0.058 |
| Light, reduced | 0.111 | 0.194 | 0.145 | 0.469 | 0.894 | 3.064 | 0.067 |

All 288 pairs have differing pixels. The circle's error persists with reduced motion. The animated spinner and loader need closer inspection over time. The matched palette leaves default colors untested. See `evidence-3/frames.csv` (SHA-256 `be6d9b6aa9f66af8e8867f4385801858de2088335a5b788628d87caf924815ca`). Earlier trials in `loading/update-before-delta.zip` and `loading/different-wall-origins.zip` used unequal event times and clock origins respectively. Both were excluded. Keep the event boundary and the clock origin explicit when adding a control.

### Windows retest for the Linux handoff

Candidate 7 uses the same checkout and host. Its patch digest is `22423f3f44d652b5640b9f1c6c050641c6c368eedbc99046a822aca4d58a385a`. Reusing the same 693 editor events after the text-area wrap change gave 668 matches. All nine space-break differences closed. The 18 hard-line moves, five long-token steps and two preedit steps remain. Committed and displayed strings still agree throughout. See `text-replay/comparison.tsv` (SHA-256 `b74b05495b3fc01875c0e42195a3acbbce2a86c8c0f5b69764c2291bc3886e04`).

The menu and toast replay in `menu-check/` used 72 cases and 1,050 samples. The candidate 6 run differed at 996 samples with either Rune's defaults or the shared sizing profile. The comparator includes element membership, geometry, keyboard focus, cue visibility, command delivery and timer state. The probes use different host accessibility representations. Check the raw and modal-blocked keys before interpreting an absent element. Investigate activation and pause independently from geometry. Never infer complete control coverage from matching one column.

The full pinned reference also has Windows failures. From the external Rune checkout, `cargo test --locked -p rune-kit --test integration -- --test-threads=1` with Rust 1.99.1 passed 590 tests, failed nine and ignored four. The failing cases cover combobox focus, diff labels, hover, right-to-left shortcuts, popup list motion, virtual columns, table fades and word selection. The Studio-only run without default features passed 590, failed eight and ignored four. Keep these logs (`logs/rune-default.txt` and `logs/rune-kit-serial.txt`) separate from the SaltyUI checks. An upstream assertion failure alone cannot establish expected behavior.

### Windows editor and pointer follow-up

Windows x64, 96 DPI, BLOOD 0.0.27, Rune study pin `4db55851`. The earlier text replay used the default rich layout. Rune Kit's `controls/text_input/area.rs` enables `wrap_anywhere()` on TextArea. Enabling that option on the reference and holding the SaltyUI trace fixed changed the result from 677 to 683 matches in 693 steps. Five long-token steps and one preedit step account for that fixture correction. Preserve the original comparison separately.

Using the same corrected Rune trace, the [multiline editor](../../src/text_area.blood) now follows the first paragraph's direction when an arrow crosses a hard break. The [regression](../../tests/text_area_tests.blood) checks selection reversal and an offscreen first paragraph. The original 693 steps now have 692 matches. At width 42, a combining acute after a space during preedit still places the caret at 35.896 DIPs instead of Rune's 39.381. In a separate 345-step replay, matches rose from 257 to 314. Sixteen of the remaining 31 differences involve combining marks. The other 15 follow an arrow at the end of the last opposite-direction paragraph. Document-end clamping remains covered by the queued-input test.

Both runs use the 13 DIP Segoe UI and 0.5 DIP caret tolerance of the [editor replay](#windows-comparison-of-existing-controls). Under `../SaltyUI-references/parity-050-windows/`, run `python -B area-replay-win027/compare.py` and `python -B hard-lines-win027/compare.py` with Cargo and the pinned compiler on PATH. The local baseline files are in `area-replay-base027/` and `hard-lines-before027/`. These measurements cover model state and caret geometry. Live IME and cross-host rendering remain open.

The reference traces were byte-identical before and after the edit. The two final `comparison.tsv` files have SHA-256 prefixes `23bb6d241e251b98` and `29cf1c1bf5b672e3`, respectively. At 540 and 148 DIPs, the local offscreen replay in `area-replay-win027/samples/` shows Down, Shift+Left, Right and Up on three lines containing English, Hebrew and English. The selection covered the last Hebrew letter and reversed on the same row.

The [table](../../tests/table_tests.blood) and [tree](../../tests/tree_tests.blood) tests cover spatially separated clicks on one stable ID and release over a replacement sibling. The mouse distance limit follows Rune runtime `input/press_run.rs` on each axis. The [toast tests](../../tests/toast_tests.blood) also exercise a queued close and action after the stack changes before repaint. Retain shielding of page controls behind a compact stack even where Rune allows click-through.

### Windows final paragraph and preedit replay

The same Rune pin, wrapping, case order, sizes, selection checks and 0.5 DIP caret tolerance apply. On Windows x64 with BLOOD 0.0.27 and Segoe UI Regular at 13 DIPs, the [editor](../../src/field.blood) uses the document's base direction at the last visual stop. A queued vertical move to a row of the opposite direction keeps its local stop until paint. The [tests](../../tests/text_area_tests.blood) exercise Shift selection and reversal in both directions and retain the queued arrow cases.

The [Windows renderer](../../native/render_win.cpp) uses the font's design advances for a space with a nonspacing accent. Measurement, drawing, selection, hit testing and the IME anchor share the same cluster width. The mark stays attached and the UTF-8 offsets stay intact. At width 42 the preedit caret now measures 39.381 DIPs. At widths 42, 140 and 390, the replays matched all 693 original and 345 additional steps. These samples use synthetic preedit. Other shapers and live input methods remain open.

The local replays under `../SaltyUI-references/parity-050-windows/` are `area-repeat-027` and `hard-repeat-027`. Run `python -B compare.py` in each folder with Cargo and BLOOD 0.0.27 on PATH. Both runs rebuilt both probes. Each reference trace matched its previous SHA-256 byte for byte. The comparison file prefixes are `68400ce82d2f6259` and `f12c9533f0219418`. The largest reported x difference was 0.00005 DIP. The samples verify state and geometry, with no pixel comparison.

### Table and tree wheel replay

On the same Windows host, `table-check/schedule.py` drives seven scenarios at 264 × 142, 456 × 254 and 756 × 366 DIPs. The table has 10,000 rows. The tree has 29 nodes. The fixtures sample both before and after interrupted motion. Each sample checks focus, cursor, selection, expansion, activation, scroll ownership, viewport, offset, visible IDs and the target, visible bounds and hit result of each shared row. Numeric geometry uses a 0.01 DIP tolerance. A missing row or a different hit fails the sample.

The initial Rune adapter omitted the notch flag. Discard that comparison. The corrected adapter passes `notch(true)` and the signed tick count for wheel notches and marks precise input separately. Both runs below use the same Rune trace at `4db55851` (SHA-256 `bc6371105d9a3b1397e75a6f8a1282fc00f23f01a7eb9ce306dfb3b746cc3c25`).

| Scenario | Samples | Matched before | Matched after |
| --- | ---: | ---: | ---: |
| Table and tree wheel input | 126 | 18 | 126 |
| Table and tree keyboard navigation | 90 | 78 | 78 |
| Tree reversal, exit and held press | 222 | 123 | 123 |
| All scenarios | 438 | 219 | 327 |

The wheel sequence focuses the control, moves down one row, scrolls two notches at 48 and 96 ms, reverses at 144 ms, then sends precise deltas at 176 and 192 ms. After settling, it presses and releases at 564 and 580 ms. The [native regressions](../../tests/table_tests.blood) also check intermediate offsets, speed changes, reduced motion and interrupted layout. A growing table could omit the first visible row. Shrinking both the data and body could omit the last. The tests check actual pointer hits, the row construction bound and the final destination.

The remaining 111 differences include 12 table samples after End then Home, 51 during a tree reversal, 33 during collapse and pointer input, and 15 with a held press. Rune reported the previous end offset after Home. In the held-press trace Rune selected row 3 on release while SaltyUI kept row 2. Preserve the guard against activating a moving row. All 4,332 shared target rectangles agreed within tolerance, but 230 visible rectangles and 660 hit probes differed. These measurements do not establish pixel parity or Linux behavior.

The local comparison outputs are `table-check/before-wheel/comparison.json` (SHA-256 `48efa75731b5864228b96a10430b12814d50af540630005afc8ca59ef25e59e3`) and `table-check/comparison.json` (SHA-256 `8918ae6eec592f2edd6e61162f2642eac1b311207ab9d1a180f91c94fd45e9d8`). Replaying a clean `a0b2a5c` reproduced the first digest. To run the in-repository controls on Linux, use `blood test tests/table_tests.blood tests/tree_tests.blood tests/element_scroll_tests.blood tests/split_pane_tests.blood --engine native`.

**End then Home.** A separate replay varied launch, idle time, selection, paging and repeated Home at all three sizes. Cursor and selection matched on all 228 samples. Offsets differed on 117. For a minimal case, use a 264 × 142 table with a 30 DIP header and 10,000 rows of 28 DIPs. Send Tab at 16 ms, End at 32 ms and Home at 80 ms. At both 80 and 1,096 ms, both selected row 1. Rune still showed rows 9,997 through 10,000 at offset 279,888. SaltyUI showed rows 1 through 4 at offset zero. Keep the selected row visible while investigating the reference. See `table-home/comparison.json` (SHA-256 `9ef92bb2cd2c433eb6a3f893c96d44aaa557b05e395c6c1e8781867bf2076ba5`).

**Column ID collision.** Changing only the Rune column IDs from `1`, `2`, `3` to `c1`, `c2`, `c3` while preserving the displayed cell strings removed all 117 discrepancies in the separate Home replay. All 228 samples matched. With those IDs, the larger comparison matched 339 of 438 samples. All 99 remaining differences were in the three tree scenarios. This isolates the navigation discrepancy to the reference fixture's overlapping keys. Retain the original results above for before-and-after comparisons. The separate runs are in `home-distinct/` and `distinct/`.

**Held tree press.** Expand node 1 and then node 2. Press row 3 at (34, 58) at 496 ms, collapse with Left at 512 ms, reopen with Right at 528 ms and release at 544 ms. Check that the old press cannot select the remounted child. The [tree tests](../../tests/tree_tests.blood) cover cancellation and stationary rows separately.

**Frame timing.** In `tree-clock/`, collapse at 496 ms, reopen at 544 ms and collapse again at 576 ms. With a single step from 704 to 800 ms, row 5 at 264 × 142 reached y = 73.78125 DIPs in Rune and 75.347084 in SaltyUI. Inserting frames at 720 and 736 ms changed Rune's value at 800 ms to 78.546875 and left SaltyUI unchanged. Recheck how each implementation advances the spring across the 150 ms hold before changing easing or hit testing.

### Windows table and tree follow-up

On Windows x64 with BLOOD 0.0.27, Rune `4db55851` at 1× and distinct column IDs, rebuilding the three headless Rune probes reproduced their archived traces byte for byte. The starting checkout already advanced the spring over the full frame crossing the hold. All visible bounds were within 0.007752 DIP. All 661 failed hit checks in the combined replay were on displaced live rows.

| Schedule | Before | After | Final comparison SHA-256 prefix |
| --- | ---: | ---: | --- |
| Seven scenarios at three sizes | 339/438 | 426/438 | `d8daf46e705f4bb0` |
| Sparse, dense, hold deadline and steady collapse | 168/396 | 396/396 | `e62e88abb9651b36` |
| End and Home with distinct keys | 228/228 | 228/228 | `0c8db3015010b8e8` |
| New table and tree double-click cases | Unmeasured | 144/144 | `09a6f39b5c2ef226` |

The [scroll path](../../src/element_scroll.blood) rounds the shared row translation to 1/64 device pixel and keeps the precise offset and spring state. The maximum visible bounds error fell to 0.00001 DIP. All 4,429 combined and 3,987 timing probes matched at the visible row centers. The comparator still uses the original 0.01 DIP tolerance. The [regression](../../tests/tree_tests.blood) also checks exact partial-row clipping for accessibility after sparse and dense frames.

The additional `access/check.py` compares Rune's transformed accessibility rectangles clipped by ancestors and viewport against the [native snapshot](../../src/services.blood) for the same 438 samples. All 4,429 visible row IDs matched, as did their bounds at the existing 0.02 DIP accessibility tolerance. At 0.01 DIP, 72 samples differ on the first partially visible row during wheel input. The largest difference is 0.015625 DIP. For example, at 128 ms the compact table starts row 2 at y = 30 in SaltyUI, aligned with its painted clip, and 30.015625 in Rune's accessibility tree. This measures provider input before publication to Windows.

`Frame.hit` follows live siblings during collapse. A closing row remains inert. A displaced row can hover while [press dispatch](../../src/app.blood) and scripted clicks remain blocked. Rune's primary target probe alone cannot verify click delivery. The 12 remaining failures are cursor and selection at 544, 576, 640 and 840 ms in the held-press case at each size. Rune selects the remounted child 3 on release. SaltyUI cancels the press when the child disappears and keeps parent 2 selected. Preserve this input safety difference.

Independent review found that a [context menu](../../src/menu.blood) could still open on a displaced sibling. The regression failed on secondary release over Reports at (34,108) after Projects collapsed. The menu now checks press eligibility and drops the old binding during motion, including when Projects reopens before release. The test also verifies that a stationary row still opens its menu. This adds a check to the existing binding and uses the same pointer barriers as primary input. No new public API or dependency was needed.

The [table tests](../../tests/table_tests.blood) cover Escape after removal, Ctrl+Shift with a missing anchor, and click timing. The shared recognizer pairs downs on one target within 500 ms and four DIPs per axis. It rejects long holds and drags that return. The extra replay uses 450, 500 and 501 ms between downs and a 501 ms second hold. This uses Rune's headless interval. Hosted Rune reads the Windows setting, 480 ms here.

With BLOOD 0.0.27 and LLVM on PATH, run `../SaltyUI-references/parity-050-windows/rows-next-win027/replay.ps1 fresh` from the checkout root with an unused output name. The original and current outputs are in `baseline/` and `confirmed/` beside the script. Each schedule has its own `compare.py`, which exits nonzero on any mismatch. The rebuilt reference probes are in `trial/`, the additional schedule in `clicks/` and the compact and wide offscreen previews in `frames/`. At End the fixed 70 DIP ID column shortens `1/10000` at both widths. Home returns to row 1. These are state and geometry checks. Cross-host accessibility and pixel parity remain open.

### Windows row accessibility and visual comparison

On Windows x64 at 1×, BLOOD 0.0.27 and LLVM 22.1.8, rerunning the five Rune probes at `4db55851` reproduced their archived traces byte for byte. The schedules above still match 426/438, 396/396, 228/228 and 144/144 samples. The same 12 releases after a child disappears and reappears remain canceled. All 4,429 combined row center hits matched.

Rune rounds the accessibility viewport in content space to 1/32 DIP before applying the inverse scroll transform. The [scroll path](../../src/element_scroll.blood) now narrows the existing clipped entries where that viewport cuts into a visible row. The [table test](../../tests/table_tests.blood) checks both sides of the rounding boundary, including cells and pointer hits. This reuses the private clipping helper with an optional entry index. Paint and input retain the original translation.

The earlier supplemental checker still fails its internal `rows == live` assertion. It requires paint and provider bounds to be identical, even where Rune clips them differently. We preserved that result in `confirmed/access/original.log` and checked each set against its own Rune trace. Across 438 samples all 4,429 visible keys matched, with maximum errors of 0.00001 DIP for paint and 0.000005 DIP for provider bounds. Every provider rectangle stayed inside its painted row. The same 72 rows in both implementations differ between paint and accessibility by more than 0.01 DIP. This checks the snapshot before Windows publication.

The [table](../../src/table.blood) now puts each cell's role and complete accessible label on the text itself, removing one wrapper per cell. Table sort and [tree disclosure](../../src/tree.blood) share the pinned chevron geometry. Two private cursor colors keep focus cues in the control's palette. [Wheel input](../../src/feedback.blood) no longer invents a hover position or moves the pointer. The [row tests](../../tests/row_paint_tests.blood) cover clipped text, local colors and wheel input with and without a prior pointer. No new public API or dependency was needed.

We compared the previous Windows follow-up with these changes using Rune CPU paint and the SaltyUI offscreen renderer. Both sides advanced the clock before each event and repainted at the same timestamp. Captures use light and dark palettes, Inter at the named theme sizes, generic tree items without file icons, normal and reduced motion, and 264 × 142 and 756 × 366 windows. Each condition covers 21 table frames including wheel reversal, End/Home and divider drag, and 23 tree frames including interrupted collapse and hover.

| Mean absolute RGB channel difference on a 0 to 255 scale | Before | After |
| --- | ---: | ---: |
| All 352 frames | 1.46772 | 1.28104 |
| Union of foreground pixels across the three captures | 12.25685 | 10.69788 |
| Table, 168 frames | 2.73272 | 2.34540 |
| Tree, 184 frames | 0.31273 | 0.30924 |
| First disclosure, 16 × 24 pixels | 1.09835 | 0.41235 |

Error fell in 224 frames and stayed unchanged in 128. Table text near row 10,000 and hover during tree motion still differ. In a separate 176-frame compact comparison excluding the table header, substituting Rune's static Inter Regular for variable Inter changed table error from 5.22671 to 5.22721. DirectWrite pixel snapping raised it to 5.91205 with either grid fitting setting. We retained the renderer.

The local study is under `../SaltyUI-references/parity-050-windows/rows-visual-win027/`. From the checkout root with the tools above on PATH, run the study's `run.ps1 fresh` for the replays, then `python -B <study>/paired/capture.py fresh` and `python -B <study>/paired/measure.py fresh` with a new output name. The archived Rune inputs are in `reference/` and `paired/rune/`. See `confirmed.log`, `paired/cases.json`, `paired/final.csv` and `font-study.log`. The separate editor runs under `visual-area-repeat-027/` and `visual-hard-repeat-027/` beside the study reproduced the earlier comparison files byte for byte.

### Windows table text and interrupted hover

We repeated the 352-frame study above on Windows x64 at 1× with BLOOD 0.0.27 and LLVM 22.1.8. The baseline is the preceding study's final image set. Rerunning the pinned Rune `4db55851` executable reproduced all 352 raw buffers byte for byte. We kept the same sizes, events, frame times, themes and motion settings. The primary comparison still uses SaltyUI's variable Inter and Rune's bundled static fonts.

The digit advances already agreed. At 13 DIP the reference rounds ascent and descent separately, puts the smaller half of odd leading above the text and rounds line height to device pixels. See Rune's `rune-text/src/engine/spans.rs` and `breaker/mod.rs`. The [layout pass](../../src/element_layout.blood) stores the resulting baseline shift in one optional private field for table headers and cells. It reuses measured font metrics. Only the caption moves, so the row, hit target and accessible clip keep their fractional translation. [Deterministic tests](../../tests/row_paint_tests.blood) check the baseline and row boundary at 1×, 1.25× and 2×. The previous baseline missed by 0.725 DIP at 1× in that test.

The earlier font trial varied the face and grid fitting separately. Testing them together with the corrected baseline exposed the effect of the static face's hints. The [Windows renderer](../../native/render_win.cpp) now enables DirectWrite grid fitting for installed fonts while retaining fractional origins, grayscale antialiasing and the existing contrast. This is an application rendering parameter. The shipped variable face showed no change from toggling grid fitting in the compact probe. We kept the font assets and avoided a second renderer or font-specific placement constants.

The [header](../../tests/table_tests.blood) now uses the existing reduced-motion hover transition even during a direct resize. Reentering during the fade restores the highlight. Rune's `rune-runtime-paint/src/runtime/paint/build/finish/frame.rs` rechecks a stationary pointer after paint. During [interrupted collapse](../../tests/tree_tests.blood), the scroll pane tracks the previous live sibling for the crossing paint and starts its exit from that paint's time. Two private row IDs preserve the visual transition. Hit tests still follow current geometry and the held-press guard remains in place. All three new tests failed against the preceding source and all 82 targeted tests passed after these changes.

| Mean absolute RGB channel difference on a 0 to 255 scale | Previous | Current |
| --- | ---: | ---: |
| All 352 frames | 1.28104 | 0.76558 |
| Table, 168 frames | 2.34540 | 1.33300 |
| Table bodies at End, 8 frames | 5.83935 | 3.24214 |
| Tree, 184 frames | 0.30924 | 0.24749 |

All 168 table frames and 16 tree frames improved. The remaining 168 were unchanged. At 800 through 1,500 ms the 34-pixel header strip at x = 30 through 63, y = 14 matched all 1,904 pixels across 56 frames, up from 1,700. At 592 through 1,328 ms the tree strip at x = 100, y = 48 through 141 matched 5,240 of 5,264 pixels, up from 4,628. All 24 differences were at moving edges in normal motion, with a maximum channel difference of 5. The row interiors and the reduced-motion strip matched.

Separate runs used the same static font file as Rune for each region. With Inter Regular, body error fell from 2.34960 to 0.41792. With Inter Medium, header error fell from 2.31190 to 0.27512. Each run loaded one face for the entire frame. These measurements are separate from the primary result. Glyph coverage and moving edges still differ.

The local study is `../SaltyUI-references/parity-050-windows/rows-motion-win027/`. Use the preceding replay and capture commands with this study and a new output name. Run `python -B <study>/paired/regions.py fresh` for the strips. For `paired/matched.py fresh`, set `REFPIN` to the pinned Rune checkout. See `paired/review.html`, `paired/final-edges.csv`, `paired/matched-final.log`, `regression-proof.log` and `confirmed.log`. The five headless Rune probes reproduced their traces. The combined, timing, End/Home and click comparisons retain the scores above, including the 12 deliberate held-press differences. The independent bounds comparisons still pass and the earlier paint-equals-accessibility assertion still fails. Both editor comparisons under `motion-area-repeat-027/` and `motion-hard-repeat-027/` beside the study reproduced their 693 and 345 steps byte for byte.

### Windows glyph coverage and moving edges

Windows x64 at 1× with BLOOD 0.0.27 and LLVM 22.1.8. We repeated the 352 frames above at the same timestamps and added 352 frames with file names, invoice labels, accented letters and status words. Both use the same controls, two sizes, palettes and motion settings. Each comparison starts from the source used for the preceding Windows study. The two Rune executables at `4db55851` reproduced their raw buffers byte for byte.

| Mean absolute RGB channel difference from Rune, 0 to 255 | Before | After | Improved | Unchanged | Worse |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original 352 frames | 0.76558 | 0.74750 | 296 | 56 | 0 |
| Additional 352 frames | 1.41690 | 1.35866 | 294 | 56 | 2 |

The two increases occurred at 800 ms in the dark reduced-motion tree with file names, one at each width. Total absolute RGB error rose by 32 in each frame. The primary table body at End improved from 3.24214 to 3.22379, although the unequal pixel count rose from 63,658 to 63,718. These comparisons measure error magnitude. They do not establish identical rasterization.

**Text coverage.** The [Windows private font renderer](../../native/render_win.cpp) uses 0.5 grayscale enhanced contrast with the existing 2.2 gamma, symmetric smoothing and grid fitting. This setting affects application-installed fonts. We left system settings, fonts, tracking and glyph advances alone. The compact trial tested both Inter variants. Lowering gamma increased dark body error. Contrast 1 improved static Regular bodies but lost the light Medium header gain at 0.5. A single DirectWrite parameter only approximates Rune's color-dependent coverage. The primary study retains the shipped variable face. Separate same-font runs improved static Regular body error from 0.41792 to 0.31777 and static Medium header error from 0.27512 to 0.20982. These regions include the cursor outline.

To separate text from row decoration, we compared 432 fixed crops per set inside the header and body cells at the initial and End frames. Original label error fell from 8.35823 to 8.27618, with 208 crops better and 32 worse. Additional label error fell from 9.59521 to 9.29288, with 240 crops better and none worse. Dark body text was unchanged in both. See `labels.log`.

**Moving edges.** A [rounded hover fill](../../src/element_paint.blood) already covers a fractional edge once. Drawing it inside its own matching clip multiplied that coverage again. It now follows the children's rounded clip while retaining the ancestor clips. Moving square washes outside their clips worsened 16 table frames, so their order stays unchanged. In the original 56-frame tree strip at x = 100, y = 48 through 141, unequal pixels fell from 24 to 6 and the worst channel error fell from 5 to 1. All 4,904 interior samples and 1,904 table header hover samples matched.

[Fast wheel movement](../../src/element_scroll.blood) uses the existing velocity and one flag to align the cursor outline at 320 device pixels per second and release below 200, following Rune's `scroll_pose/rigid.rs`. Rounding the entire row reduced average error but moved fractional boundaries and worsened the 144 ms variable-font frames. We rejected it. Only the outline moves. At 96 ms its top aligns to 49 while the measured row, pointer boundary and accessibility rectangle stay at 48.5. The [regression](../../tests/row_paint_tests.blood) checks both the slower 80 ms sample and the crossing. Comparing all 704 frames before and after the outline change isolated 4,072 changed pixels in each set. They were confined to y = 47 and 48 at 96 ms. No changed pixel had higher summed RGB error. See `frame-check.log`.

**Reversal.** The [tree](../../src/tree.blood) now uses the shared presence spring for normal-motion ink, replacing an exit calculation that restarted at full opacity. It keeps velocity on reversal and retains a separate identity for input. The [test](../../tests/tree_tests.blood) checks the opening and reclosing labels at 544, 576 and 704 ms. The reduced-motion path is unchanged. The three regression checks failed against the previous source and all 84 row tests passed after the changes. No public API or dependency was added.

The final study is `../SaltyUI-references/parity-050-windows/rows-raster-final-win027/`. Use the preceding commands with a fresh output name for `paired/` and `other/`. The latter uses the additional labels. For the region checks use `paired/regions.py` on the original set and `labels.py` on both. See `paired/review.html`, `other/review.html`, `paired/regions.log`, `paired/matched-final.log` and `regression-proof.log`. Scratch results for the contrast, mask and whole-row experiments remain under `rows-raster-win027/` beside the final study.

### Windows ink coverage and reduced tree fades

Windows x64 at 96 DPI, BLOOD 0.0.27 and LLVM 22.1.8. We compared against the last Windows glyph and edge study. Both pinned Rune `4db55851` fixtures reproduced their 352 buffers byte for byte. The same two sizes, themes, motion settings and event clocks apply.

**Tree timing.** Rune's `rune-runtime/src/runtime/frame.rs` charges a new fade only the part of the frame after commit. The paired fixtures paint, dispatch the event and paint again at the same time. Adding one nominal interval to every sample made the fade run ahead. The [tree](../../src/tree.blood) now uses the existing control clock once at each opening or closing, then evaluates the unfinished 180 ms layers at the paint time. This removes the separate exit opacity calculation and keeps the 150 ms gap hold. The [regression](../../tests/tree_tests.blood) checks both children and their hit targets at 11 times. It failed on the preceding code. The existing unpaired test still checks the first step when time has elapsed.

At 544 and 576 ms the commanded opacities are 0.85259 and 0.65913. To check the output, we projected each capture of rows 3 and 4 onto that renderer's fully visible labels. Across the 44 theme, size and timestamp combinations, peak deviation from the additive ease-in-out curve fell from 0.15938 to 0.00242. Rune's peak was 0.00175. Pixel quantization and differences in glyph shapes limit that estimate. A removed or displaced row still loses its press.

**Windows text.** With a private font installed, [DirectWrite](../../native/render_win.cpp) now selects from five process-lifetime grayscale parameter sets using the eight encoded ink luminance bands in Rune's `rune-text-raster/src/raster/windows/skia_gamma.rs`. Opacity does not affect this choice. The surface remembers the last parameters until the ink band or render target changes. Layout, glyph advances, font files, system preferences and the public API are unchanged.

We sampled DirectWrite gamma from 1.0 through 2.2 and grayscale contrast from 0 through 1.2 in tenths. We compared the resulting coverage to Rune's sRGB transfer applied to a neutral DirectWrite mask. Across eight equally weighted gray levels the mean absolute coverage error on a 0 to 255 scale fell from 10.19272 to 3.12317. The two lightest bands were unchanged. Reversing draw order produced identical pixels. A separate string at 11, 14, 17 and 21 DIP, two weights and two opacities reduced mean channel error on covered pixels from 4.96 to 2.08 with variable Inter and 4.84 to 2.02 with static Inter. These are transfer checks. The following measurements compare complete renderers.

| Mean absolute RGB channel difference from Rune | Before | After | Improved | Unchanged | Worse |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original labels, shipped variable Inter | 0.74750 | 0.74497 | 271 | 66 | 15 |
| Additional labels, shipped variable Inter | 1.35866 | 1.34319 | 284 | 66 | 2 |
| Original labels, matching static Inter | 0.21773 | 0.18911 | 275 | 66 | 11 |
| Additional labels, matching static Inter | 0.45709 | 0.41277 | 262 | 66 | 24 |

The primary variable-font comparison improved on average. All 17 regressions were in the light theme. Original table body error at End rose from 3.22379 to 3.25069. For 432 fixed text crops per set at the initial and End frames, error rose from 8.27618 to 8.31459 on the original labels and fell from 9.29288 to 9.25217 on the additional labels. Six of 5,264 sampled tree edge pixels still differ by one channel level.

The separate font check uses the existing private collection loader. It loads Rune's hinted Inter Regular and Medium together from a study-only TrueType collection. The same crops improved from 1.55017 to 1.14816 and 1.88948 to 1.50341. The first light table digit covers 11 pixel rows with the static face and 10 with the shipped unhinted face at the same baseline. Global snapping worsened 86 of 92 compact variable-font tree frames, so fractional placement stays enabled. DirectWrite still differs from Rune's quarter-pixel glyph phases and mask transfer.

The local study is `../SaltyUI-references/parity-050-windows/rows-coverage-win027/`. Use the preceding replay and capture commands with a fresh output name. Run `fades/measure-alpha.py rune before final` for opacity. Run `recheck-ink.ps1` to rebuild the mask sweep and the separate string check against the saved memory renderers. For the matching font check, `position/ttc.py` assembles the two pinned faces and copies the Inter license. Run `ttc.py` and `ttc-labels.py ttc` against the saved and final memory renderers. The two `review.html` files under `paired/` and `other/` show previous captures and matching-font comparisons. See `mask.log`, `hold.log`, `labels.log`, `ttc.log`, `ttc-labels.log` and `fades/final-alpha.log`. No comparison fonts or tools ship with the framework.

### Windows variable fonts and scrolling captions

We repeated both 352-frame table and tree comparisons on Windows x64 with BLOOD 0.0.27 and LLVM 22.1.8. Rune `4db55851` reproduced all 704 reference buffers byte for byte. The fixtures, labels, themes, motion modes and times stayed fixed. We retained the shipped InterVariable.ttf. The previous study's 17 regressions were nine table frames and eight tree frames. Four light table frames at End accounted for 84.9% of their added error.

| Mean absolute RGB channel error, 0 to 255 | Moving edge study | Ink and fade study | Current |
| --- | ---: | ---: | ---: |
| Original labels | 0.74750 | 0.74497 | 0.32328 |
| Additional labels | 1.35866 | 1.34319 | 0.51574 |
| All 704 frames | 1.05308 | 1.04408 | 0.41951 |
| The 17 regressions | 1.58732 | 1.60239 | 0.62494 |

All 704 frames improved against both baselines. Compared with the ink and fade study, average channel error fell 59.8%. For 432 fixed table text crops per set at rest and End, error fell from 8.31459 to 3.30198 and from 9.25217 to 3.37483. All 864 crops improved. Original table body error at End fell from 3.25069 to 1.23988.

**Small type.** At 13 px per em the first variable-font digit occupied ten pixel rows, one fewer than the hinted face. The baseline was already correct. Translating all labels upward by half a pixel worsened 15 compact frames across both sets. Fitting the lowercase height around the baseline improved all 352 compact frames. A fixed 16% stretch overshot and worsened four.

The [DirectWrite adapter](../../native/render_win.cpp) checks the TrueType instruction limit in `maxp` as in Rune's `rune-text-raster/src/raster/windows/direct_write.rs`. For eligible unhinted variable faces it measures the top of “o” including its overshoot. At 13 px, Inter's round top is 460 units of 1/64 px. Applying the small-size rounding rule from the pinned static Inter hint program gives 512, or 8 px. The adapter limits growth to one eighth, skips short and multiline boxes and keeps the original clip. The [renderer guide](../render.md#windows-graphics-abi) describes the scope. This adds one retained face reference, one height ratio and a cached baseline. Three draw sites share the same transform and restoration path. No new public API, dependency or font asset was needed.

The isolated memory test compared 19 labels at 96, 144 and 192 DPI. It covered cache reuse, long text, accents, fallback, explicit system fonts, tight lines and nested clips. At the two higher densities the tested sizes exceeded the fitting range. Those pixels, static Inter and the configured display font stayed unchanged. The [Windows pixel test](../../tests/premium/windows.py) also checks a 13 px digit on first paint and replay.

**Wheel movement.** With just the font change, channel error fell in all frames but 12 fast-scroll frames had more unequal pixels. The [caption](../../src/element_paint.blood) now shares the [cursor outline's](../../src/element_scroll.blood) device-pixel rounding and speed thresholds. This replaces the separate outline calculation. At 96 ms the row starts at 48.5 DIP and the ink aligns to 49 DIP. The [test](../../tests/row_paint_tests.blood) checks caption, cursor, hit and accessibility together. The added assertion failed against the font-only version. Rounding captions improved both error measures at 96, 144 and 200 ms for both sizes and palettes with both label sets. The other 680 frames were unchanged. The held-press guard and tree clock are unchanged.

**Remaining differences.** No complete frame matched exactly. Of 110,592,768 pixels, 3,905,524 differ in one or more channels. Excluding locations where both renderers drew only the plain canvas, 67.97% of pixels matched. The largest average errors are still in the compact light table at End. Static-font comparisons isolate part of the remaining difference. DirectWrite and Rune also differ in glyph phase and mask coverage. Six of 5,264 sampled moving tree edge pixels still differ by one channel level.

The local study is `../SaltyUI-references/parity-050-windows/rows-variable-final-win027/`. Open `review.html` for the 17 regressions and highest remaining errors. The two full galleries are under `paired/` and `other/`. Repeat the preceding replay and capture commands using a fresh output directory. Run `audit/parity.py final`, `compare-wheel.py`, `labels.py final`, `ttc.py` and `fades/measure-alpha.py rune before final` against saved results after rendering both font sets. The isolated font trial, `test.ps1`, `scale.log`, `metrics/` and independent wheel trial are in the sibling `rows-variable-win027/`. The editor results are in `variable-final-area-repeat-027/` and `variable-final-hard-repeat-027/`.

### Windows glyph masks and tree edges

The Windows x64 replay used BLOOD 0.0.27, LLVM 22.1.8 and Rune study revision `4db55851`. All 704 Rune buffers reproduced byte for byte at 264 × 142 and 756 × 366, light and dark, both motion settings. We kept the original labels, additional labels, times, hit probes and shipped Inter Variable file. We inspected the rendered pairs at End, during wheel motion and during tree collapse and hover.

| Mean absolute RGB channel error, 0 to 255 | Previous | Current |
| --- | ---: | ---: |
| Original labels, 352 frames | 0.32328 | 0.14845 |
| Additional labels, 352 frames | 0.51574 | 0.25154 |
| All 704 frames | 0.41951 | 0.19999 |
| Original compact light table body at End | 3.00512 | 0.86737 |
| Fast wheel body, 24 frames | 0.68350 | 0.34942 |
| Moving tree, 24 frames | 0.18187 | 0.07122 |
| Separate comparison with matching static faces, 704 frames | 0.27694 | 0.06236 |

Each full frame improved on both average error and unequal pixel count in each font comparison. All 864 fixed table text crops improved on average error. With the shipped font, 3,633,373 of 110,592,768 pixels differ, including 2,233,028 that differ by at most one level in each channel. Exact agreement is 96.71% overall and 70.22% outside the shared plain canvas. Neither comparison produced a pixel-identical frame.

**Source and experiments.** Rune's `crates/rune-text-types/src/raster.rs` selects Windfoil Chromium in this build. Using the classic DirectWrite three-sample recipe increased error on all 176 original compact frames. We discarded it. The default uses outline box coverage and the Windows curve in `rune-text-raster/src/raster/coretext_match.rs`. In the compact End trial the best horizontal placement for all 150 visible glyphs in 26 labels agreed with `raster/windows.rs::glyph_x` when swept over ±1 pixel in quarter steps. Round the pen after adding unrounded advances. Rounding the whole moving row caused regressions.

The [Windows adapter](../../native/render_win.cpp) takes 16 horizontal grayscale samples per pixel. Small fitted variable outlines use four vertical samples and align round and flat tops using the actual glyph bounds. The tree reuses the table's line baseline adjustment. The renderer preserves vertical movement within 1/64 pixel. This adds 257 net lines to the graphics adapter against the last validation copy, including a lazy 512-entry bitmap cache, a synchronous DirectWrite callback and fractional edge handling. Cached and temporary layouts share one draw path. The graphics changes preserve the public API and font file and require no Rust dependency.

Rune's `rect_fast.wgsl` applies fractional coverage before rounding the premultiplied channels. Splitting the straight horizontal spans from the corners of translucent rounded fills fixed the last six sampled tree pixels. The first desktop pass exposed a one-level green difference in the full-coverage center on the default renderer. We applied the same rounding there and retained the exact assertion. A WIC sweep of 64 vertical positions at each of 96, 144 and 192 DPI matched the area formula along the entire sampled column. The original strips now match at all 5,264 tree and 1,904 table samples. This does not establish equality at every overlapping guide, corner or glyph.

**Regression checks.** A separate WIC trial caught two problems in an intermediate build. DirectWrite can return success when a later run declines the callback. We now discard all pending glyphs if any run declines. Filtered opacity masks also differed by one level between integer translations at 144 DPI. Sampling premultiplied bitmaps at the nearest device pixel removed that difference. For 19 labels at 96, 144 and 192 DPI with variable, static and configured faces, cold and cached draws and the translated copies matched. Fallback, multiline, long and explicit system samples retained their previous pixels. The 64-position horizontal sweep matched the predicted quarter steps, up from 43. Repainting after 800 different labels produced the same pixels.

**Remaining differences.** The highest frame average is 1.00885 in the additional compact light table at 64 ms. The Invoice column region's largest single-channel difference rose from 131 to 142 even as its mean fell from 1.916 to 1.037. Matching static faces reduced that peak to 28. The shipped font lacks the static faces' hint programs. Supersampling still differs from analytic coverage.

We checked the compact light table at 64 ms against End at 460 ms (`peaks.py`). After accounting for the one-pixel difference in row position, all four label crops matched exactly within each renderer. The high error on “light fit” at (116, 65) repeats at rest. The same crop's average falls from 2.561 to 0.610 with matching static faces. The “Queued” crop falls from 3.939 to 0.803. This isolates a remaining glyph difference independently of the wheel motion.

**Held tree press.** The user chose Rune's remount behavior over the earlier cancellation rule. At the study pin, `rune-kit-core/src/tree/view.rs` gives each child a stable path. In `rune-runtime/src/runtime/input/pointer/`, `drag.rs::sync_held_drag` retains a missing path, and `press.rs` resolves it against live nodes on release. The [scroll pane](../../src/element_scroll.blood) now retains the pressed key and logical branch ID across absence. Recording the live key on each virtual tree slot avoids consulting a key map that a measurement retry may already have replaced. [Frame commit](../../src/app.blood) resolves the returning child under the same tree. Its new key still has to pass the normal release hit test. Closing rows have no hit or accessibility action. The [regression](../../tests/tree_tests.blood) covers both motion settings and explicit cancellation.

All 1,206 row samples matched Rune. In the combined and accessibility runs only the cursor and selection changed from 2 to 3 in the 12 remount samples. The timing, End/Home and click traces and all 704 shipped-font frames were byte-identical to the preceding graphics run. See `confirmed/distinct/remount-delta.csv` for the individual samples.

A separate dark tree replay in `../SaltyUI-references/parity-050-windows/remount-hold-visual-win027/review.html` shows the final seven states of a 19-step press sequence at both sizes. All 24 pairs before the press repeated their earlier captures. At 544 ms the ring moves to child 3 as the old fill fades. By 840 ms the selection fill has settled on 3. Mean RGB errors at release are 0.11684 at 264 × 142 and 0.03499 at 756 × 366. These 38 pairs are separate from the 704-frame comparison.

**Reproduction.** In `../SaltyUI-references/parity-050-windows/rows-remount-win027/`, open `review.html` or inspect `audit/final.log`, `labels.log`, `slices.log`, `static-stats.log`, `regions-current.log` and `behavior.log`. From the repository root use the local `env.ps1` and repeat `final.ps1` in a fresh study directory with the frozen reference and fixture inputs. Run `python -B` on the study's `wic.py`, `probe.py`, `coverage.py` and `regions-current.py` after capture. The discarded mask experiments are in sibling `rows-phase-win027/`, the independent placement sweep in `placement-1231/rerun.ps1` and the isolated edge tests in `treeedge-local/`. The [validation record](../validation.md#windows-glyph-masks-and-tree-edges) covers input, packaging and live windows.

### Windows glyph hinting and tree guides

We replayed the same 704 frames against the preceding remount revision on Windows x64 at 96 DPI with BLOOD 0.0.27, LLVM 22.1.8 and Rune `4db55851`. The shipped Inter Variable file and both sets of fixtures stayed fixed. The additional static-font replay uses Rune's Inter Regular and Medium in a study-only collection.

| Mean absolute RGB channel error, 0 to 255 | Remount revision | Current |
| --- | ---: | ---: |
| Original labels, 352 frames | 0.14845 | 0.09567 |
| Additional labels, 352 frames | 0.25154 | 0.22098 |
| All 704 frames | 0.19999 | 0.15833 |
| Original compact light table body at End | 0.86737 | 0.56640 |
| Fast wheel body, 24 frames | 0.34942 | 0.26310 |
| Moving tree, 24 frames | 0.07122 | 0.06324 |
| Matching static faces, 704 frames | 0.06236 | 0.06228 |

**Glyphs.** Rune's `rune-text-raster/src/raster/windfoil.rs` chooses vertical TrueType hints for the reference faces. We ran its hinter on both fonts. At 13 px, Inter Regular's slash extends from 2 pixels below the baseline to 10.5 above it. The dot on “i” occupies about 1.1 vertical pixels. The shipped face lacks those instructions and some contours differ. The [Windows adapter](../../native/render_win.cpp) now fits tall marks at both ends when there is room above the x-height. For a detached dot it measures the stem to fit the dot before converting coverage to ink. This and handling square edges added 47 net lines. The first experiment changed ordinary descenders and increased errors at smaller sizes. We dropped it. Doubling horizontal sampling also increased error on 172 of the 176 compact additional-label frames.

In the compact light table at 64 ms the “light fit” crop fell from 2.561 to 1.768 and its largest channel difference fell from 142 to 73. “Queued” fell from 3.939 to 2.915. Across the original 864 fixed text crops, 608 improved on mean error and 256 held. The 28 crops that gained one unequal pixel each were repetitions in the light Status column. Summed channel error fell from 11,817 to 8,744 in each. All 864 static-font text crops stayed unchanged.

**Guides.** Rune's `rune-kit-core/src/tree/item.rs` places pinned guides over the row outline. The [tree](../../src/tree.blood) now carries depth and guide color on its existing virtual slots. The [scroll painter](../../src/element_scroll.blood) draws guides after the cursor and before the row fade. This removes one absolute element per depth and keeps the child mask, for nine net lines across both files. Removing the whole row mask also affected text. We kept it. The [ordering regression](../../tests/row_paint_tests.blood) fails on the previous implementation. A separate probe checks both ends of a one-pixel translucent guide.

**Remaining differences.** With the shipped font, 648 frames improved on mean error, 56 were byte-identical to the previous run and none worsened. Unequal pixels fell by 51,943 overall to 3,581,430. Exact agreement is 96.76% overall and 70.62% outside the shared plain canvas. No frame matched Rune exactly. Nine light tree frames gained 10 to 20 unequal pixels each at 360, 480 and 496 ms. In each, 22 guide pixels now differ by one level in one channel. At 480 ms the selection behind the guide is RGB (214, 230, 249) in Rune and (214, 230, 250) here. Both apply the same guide opacity. Trying to recover premultiplied color from the animated fill improved some frames but regressed others.

**Reproduction.** Under `../SaltyUI-references/parity-050-windows/`, the matching source probe is `placement-1231/outline/run.ps1` and the experiments are in `hint-explore-win027/` and `non-glyph-remount-study/`. The main replay is `rows-hint-win027/`. Use the preceding replay procedure with `rows-remount-win027/` as the immediate baseline. Open `review.html` or inspect `audit/final.log`, `slices.log`, `crops.log`, `peaks.log`, `unequal.log` and `static-stats.log`. The separate `remount-hold-hint-win027/review.html` shows the press sequence. Of those 38 frame pairs, 24 improved and 14 held. All eight post-release samples kept child 3 selected.

### Windows static Inter and row color

The user chose Rune's static Inter faces for neutral controls and kept Sona on Inter Variable. We compared the same 704 Windows x64 frames against Rune `4db55851` at 96 DPI. The two label sets each span 264 by 142 and 756 by 366, both themes, and ordinary and reduced motion. We reran the previous executables with the new three-face collection and checked all 704 results against the earlier two-face control. There were no pixel changes. This isolates rendering changes from the switch of fonts.

**Source.** The starter's `assets/Inter.ttc` contains the pinned Regular, Medium and SemiBold files. The [package test](../../tests/tools/test_catalog.py) reverses the table-offset relocation and checks the original digests. Sona still selects its own font and display tracking. Apps that select their own font keep it. There is no Rust build dependency or new public API.

Rune rounds the vertical component offset in `rune-font/src/hint/composite.rs`. Windows also rounds the horizontal translation. Reading x at 64 times scale while retaining the hinted y fixed the misplaced acute accent. The [adapter](../../native/render_win.cpp) uses the box integral in `rune-text-raster/src/outline/cover.rs` and the rounding rule in `fill.rs`. Reversing TrueType contour direction before integration corrected six half-coverage pixels on the compact light ID header. In the independent 13 px probe, 693 of 752 printable ASCII masks were identical at four x phases and two weights. Of 208 differing texels, 156 followed different vertical hints and 52 came from rounding. A tolerance around half-steps introduced more differences than it removed across the extended Latin probe.

**Motion and color.** The 16 DIP tree arrow at 1x uses Rune's hairline coverage and filters the mask as it turns. Other scales retain vector geometry. Stock selection uses the unrounded neutral accent from `rune-core/src/tok.rs` and premultiplied OKLab spring channels. Reduced motion rounds incoming and outgoing opacity independently. A moving row clips its children without covering its background twice. Aligned guides retain separator opacity through the fade. Table cells draw over their hover wash. Extending that change to tree rows worsened scrolling frames, so the tree kept its own order.

**Experiments.** In the first pass, 86 static frames matched exactly and 190,709 pixels differed. On that build the guide and corner changes improved 560 frames and held 144. Keeping floating-point coverage at fractional vertical positions separately improved 32 frames and held 672. Snapping all y positions to quarters increased the compact light table error at 80 ms from 1,826 to 50,306 summed RGB units. We retained 1/64 positioning. At 400 ms Rune still paints the compact table as outlines through a retained scroll node while the wide one uses the atlas. A viewport-size rule would only mimic the fixtures.

**Clipping.** In the second pass 117,713 pixels differed. An isolated test on the first selected table cell recovered the premultiplied text and its alpha by drawing over black and white. Blending that text over the painted row reproduced Rune exactly. A Direct2D layer containing both the selection and text rounded the intermediate result differently. The final pass clips the children separately and uses an axis-aligned clip for untransformed whole-pixel rectangular masks. This improved 208 more frames and held 496. The nested clip check includes fractional, rounded and translated layers at 96, 144 and 192 DPI.

| Static Inter on both builds | Prior mean RGB error | Final mean RGB error | Exact frames or crops |
| --- | ---: | ---: | ---: |
| Tree | 0.03997718 | 0.00028598 | 32/368 |
| Table | 0.08671121 | 0.00016402 | 142/336 |
| All frames | 0.06228206 | 0.00022778 | 174/704 |
| Original label crops | 0.3321228 | 0 | 432/432 |
| Additional label crops | 0.4304826 | 0.0004167 | 304/432 |

**Residuals.** All 704 static frames improved. Of 110,592,768 pixels, 43,623 differed and 1,842 differed by more than one channel level. Excluding the shared canvas, 12,049,854 of 12,093,477 pixels matched. All 14,336 sampled edge pixels matched. Outside those samples eight guide pixels differed by one level. Corner and arrow peaks dropped to three and four levels. The ten-level peak occurs on dark glyph fringes. Only 320 pixels differed across 864 measured label crops, including small internal strokes in the Status column. In a separate 38-frame held-press replay, the departing row still differs by up to four levels at 512 and 528 ms. Releasing at 544 ms selects child 3 as in Rune.

**Fixed variable-font control.** Mean error fell from 0.1583264 to 0.1494389. Of 704 frames, 592 improved and 112 held. The number of differing pixels fell from 3,581,430 to 1,839,285. The original dark table at 64 ms gained one unequal pixel at each size even as its summed RGB error fell by 109. No variable frame matched exactly.

**Cost.** Against the previous guide pass, the changes added 143 net BLOOD source lines, 373 Windows graphics lines and 123 test lines. The starter replaces the variable face with a 1,248,708-byte collection. The repository retains the variable asset for Sona. Each visible 1x disclosure writes 400 pixel bytes directly into the existing scene. The first experiment allocated a temporary raster for each. Reusable corner tiles replaced per-box bitmap allocation. Updating a tile can still flush queued graphics work. GPU cost has not been measured.

**Reproduction.** Under `../SaltyUI-references/parity-050-windows/`, the passes are `rows-ink-win027/`, `rows-ink2-win027/` and `rows-ink3-win027/`. Use the preceding replay procedure against `rows-hint-win027/`. In the third run inspect `review.html`, `static-stats.log`, `static-audit.log`, `crops.log`, `behavior.log` and `pass-delta.log`. The component and coverage probes are in `native-outline-1231/` and `native-outline-1231/mask/`. The color, arrow, scroll and clipping experiments are in `row-tint-hint/`, `chevron-ink-win027/`, `table-retained-generation-win027/` and `ink-lab-win027/`. See `remount-hold-ink3-win027/static-review.html` for the held press and `rows-safe-win027/` for the renderer with the coordinate guard.

### Windows retained scrolling and layer precision

The Windows 96 DPI CPU replay at Rune `4db55851` now matches all 704 static Inter frames byte for byte, including alpha. The two widths are 264 and 756 DIP. Each fixture runs in light and dark appearance with both motion settings. The comparison checks each raw buffer against the frozen Rune capture before decoding PNGs. All 110,592,768 pixels, 864 fixed label crops and 14,336 boundary samples match. Of the previous 704 frames, 530 improved and 174 stayed exact.

| Check | Previous | Current |
| --- | ---: | ---: |
| Tree frames | 32/368 | 368/368 |
| Table frames | 142/336 | 336/336 |
| Unequal pixels | 43,623 | 0 |
| Peak absolute channel error | 10 | 0 |

**Glyphs and scrolling.** Rune's `rune-font/src/hint/delta.rs` rounds the interpolation slope before positioning the intermediate points. The Windows adapter verifies the native span against the design coordinates before applying that rule. Endpoint coverage, the order of the luma calculation and fractional sRGB all affected the last few antialiased pixels. An integral baseline alone could not predict atlas use. The compact table crosses a virtual window boundary and keeps its moving outlines while the offscreen rows fill. A closing tree gap also retains outlines below the gap on its first settled paint. A second no-input paint distinguished a deferred fill from a persistent range. The retained-window test covers the recorded 80 pixel wheel sequence. Other distances and mixed wheel histories remain outside this result.

**Layers and input.** The header separator belongs below the hover wash. The tree retains the wash on a held branch while the old input target is absent. On release the live remounted child receives the selection. The scene still exposes the label and its fade group for inspection. For disjoint items the renderer can apply opacity to each item separately. Overlapping row content needs Rune's binary16 truncation between blends and one final opacity multiply. Applying opacity to an already quantized bitmap failed this comparison.

**Checks on the comparison itself.** The previous center-column probe predicted half-up rounding. Its assertion fails on the exact half steps. The original probe remains in the evidence. Rendering the same rounded rectangle and square guide through pinned Rune showed nearest-even rounding and the nearer edge determining coverage at a fractional corner. The final check compares all 192 full BGRA frames directly with Rune, across 64 positions each at 96, 144 and 192 DPI. All match. The legacy accessibility diagnostic also assumes painted and accessibility bounds are interchangeable. Both implementations differ by more than 0.01 DIP on the same 72 rows. The two comparisons against Rune each pass for all 4,429 rows.

**Cost and reproduction.** Compared with the preceding Windows static Inter pass, framework sources grew by 247 net BLOOD lines, the graphics adapter by 229 lines and tests by 15. A shared coverage calculation replaced separate corner and straight stroke paths. The new state tracks retained outlines and precision for fades. The overlapping layer has a bounded scratch allocation and rollback copy. There is no new public API or build dependency. No runtime performance claim is made.

Under `../SaltyUI-references/parity-050-windows/`, use `rows-match-final-win027/` for the pinned inputs, `final.ps1`, `static.ps1`, `ttc-bgra.csv`, `review.html`, `behavior.log` and `confirmed/access/access.log`. The earlier `rows-match-win027/` preserves the first square-guide result. See `retained-shape-win027/` and `rows-match-final-win027/shape-probe.py` for the shape comparison, and `retained-extended-win027/` for the retained-window experiment. All 76 supplemental held-press frames match, including 512, 528 and 544 ms. The 36 extra table captures after wheel landing at six viewport heights also match. See `held-bgra.csv` and `retained-extended-final-win027/final.log`. The 1,206 row samples, 11,608 hit checks and 1,038 editor samples match their recorded targets.

The variable-font control still compares different fonts. Its total unequal pixels dropped from 1,839,285 to 1,823,005. Of the 704 frames, 368 improved, 320 were unchanged and 16 had more error. The separate 5,544-sample variable mask grid remained unchanged. The neutral controls use the static collection and Sona keeps its variable font.

### Linux control replay

The 2026-12-30 work on top of `b2ea9f5` used BLOOD 0.0.27, Arch Linux x86-64, Cairo/Pango and Rune `4db55851` at 1×. The Rune headless renderer used Vulkan. The frozen manifests are in `../SaltyUI-references/parity-050/series/`. The scripts, original outputs, comparisons and paired images are outside Git. Run each study under the [serial memory guard](../../BOARD.md) with a fresh destination. See [validation](../validation.md#linux-after-the-windows-sync) for the toolchain and test scope.

- In `linux027/`, run `rows` and `contact` on a frozen snapshot. Reuse the original `integration/rows9` fixtures, distinct IDs, 53 timestamps per run, dark and light themes, both motion settings and sizes 288 × 212, 480 × 320 and 780 × 420. In `linux027-i` (manifest `84ec9557`), focus and selection matched all 1,908 frames. Shared foreground RGB mean absolute error was 2.213 out of 255, with 1.413 for tables, 2.728 for trees and 3.202 for resize grips. The earlier `linux027-a` run measured 3.298 overall. Each foreground mask includes the changing pixels of the compared pictures, so its area can differ. Preserve both runs.
- Clipped accessibility bounds matched in 1,854 frames at 0.02 DIP tolerance. All 54 misses were in trees. Comparing 7,832 visible layout rows over 636 tree frames showed at most 0.0103 DIP error. Rune's accessibility coordinates can differ from its own element coordinates by 0.0446 DIP. Two boundary samples also expose different row sets. Keep these failures visible. At 1,450 to 1,700 ms a primary press over a departing row left a keyboard ring in SaltyUI. The row must remain inert when the cue clears.
- `ime/seams/held.py` and `replay.py` with `WORDS` set to 0, 1 and 2 exercised `linux027-c1` (`844ba7bc`). The held set has 70 frames and 60 comparable carets. Height and y matched in all 60. The largest x error was 0.0159 DIP. The mixed-direction, word and word-run replays covered 51, 20 and 57 key samples. Maximum x errors were 0.007, 0.005 and 0.016 DIP. Four preedit samples differed by at most 0.002 DIP. These tests inject events. Live input methods remain unverified.
- `bar/preview.py` and `bar/compare.py` on the same snapshot matched focus, expansion, command result and trigger checks in 1,152 of 1,152 keyboard, pointer and stationary-hover frames. The maximum shared bound error was 0.034 DIP. Rune exposed the background button under a nonmodal menu scrim in 606 frames where SaltyUI suppressed it. Preserve blocked activation while investigating native navigation.
- `toasts/probe.py` with `TOAST_CASE=base` and `keys`, then `toasts/compare.py`, on `linux027-j` (`af041f0a`) matched focus and role sets on 832/832 keyboard frames. Escape on a two-card region without a saved restore target had moved focus to Clear in `linux027-g` and left just 58/128 two-card keyboard frames in agreement. The pointer run still has 30 focus and 16 role-set differences among 832 frames. A covered button remains blocked in the compact case.
- `linux027/shortcuts/compare.py` and `pair.py` on `linux027-g` (`8151edff`) use neutral colors, Inter, three widths and both themes. All 576 button, keycap group and link label, role, focus and bounds comparisons matched over 192 logical-key frames. Enter and recording visuals still differ. The second `linux027/physical` script includes physical codes, modifier rejection, retry, F5, clear, cancel and blur. In its 312 frames the three stable targets matched in role, label and focus 936 times, with 792 bounds within 0.02 DIP. This count excludes transient alerts. Recheck alert height and fade, keycap replacement and pointer focus rings independently.

### Framework size and authoring cost

Using the physical-line counts above, `v04` contains 17,506 framework lines, 4,918 native lines and 827 consumer template lines. The package-only snapshot `sdk7` contains 20,157, 5,128 and 1,029 respectively. Examples still total 9,615. The additions cover calendar and date fields, data grids and trees, typed selection, segmented and grouped tabs, menu gestures, overlays and host text metrics. The growth is material. The [table](../../src/table.blood) and [tree](../../src/tree.blood) share the variable-height index and one scroll path. Context commands and the menu bar share picker rows. The hover card reuses popover layout and keeps its timers out of the public style literal. Static labels and editor selection reuse shaped text metrics. Check these shared paths before adding more variants.

Concurrent reference builds exhausted host memory during a later check. The replacement workflow keeps authoring and review parallel and runs one bounded build or capture at a time. The central queue checks available memory, caps a transient Linux scope at 3,500 MiB and three CPUs, and uses a single Cargo compiler job. The external scratch folder holds the resource logs. Reuse the same compiled reference within a team and retain input scripts, frames and manifests when purging object caches.

## Verification

See the [host checks and reproduction commands](../validation.md#local-050-checks). Full visual comparison, live assistive technology and macOS validation remain open. This is a development build.
