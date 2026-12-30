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
