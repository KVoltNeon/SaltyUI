# SaltyUI 0.3.0 proposal · Responsive controls and motion

**The release test is a new app.** Starting from the packaged starter, a developer can build a responsive toolbar, a switch and a searchable photo picker. They supply data, labels, artwork and actions. SaltyUI handles sizing, transitions, input routing, focus, scrolling and accessibility. Flip the switch twice quickly. Its thumb should reverse smoothly under the pointer. Close the picker halfway through opening it. Focus should return immediately while the panel recedes. Copying private demo code or writing a timer loop for these interactions fails this test.

This is a plan against [v0.2.0](https://github.com/KVoltNeon/SaltyUI/releases/tag/v0.2.0). No item below claims a shipped 0.3.0 feature. Keep BLOOD 0.0.25, the existing direct drawing API, application-owned values and the [native boundary](api.md). Keep reference builds outside the product.

## Where the gap shows

The [Gallery](screens/gallery.png) gives Move and Reset the same emphasis. [Workspace](screens/workspace.png) paints navigation as a row of buttons. [Atlas](screens/atlas.png) and [Prism](screens/prism.png) have more distinct identities, but both implement private buttons and focus treatment. Prism also draws its own slider rails. The challenge is making the better experience available to every caller.

| Area | What 0.2.0 offers | What a developer still has to build |
| --- | --- | --- |
| Controls and visual design | [Frame](../src/widgets.blood) has button, checkbox, switch and slider. [View](../src/view.blood) exposes the first three. | Hierarchy between primary actions and secondary actions, icon buttons, consistent spacing, density and keyboard states across composites. |
| Interaction motion | [Springs, tweens, keyframes, color tracks and stagger](motion.md). [Gallery](../examples/gallery.blood#L36-L53) schedules its own spring. [Atlas](../examples/atlas.blood#L310-L330) animates scrolling and preview entry. | [Stock controls](../src/widgets.blood#L81-L142) jump between states. Each app owns the clock, track lifetime, redraws and motion preference. Atlas preview exit and grid changes are instant. |
| Layout | [Grid, wrapping and popover geometry](layout.md), keyed rows and columns, clipped hit bounds. | Measure labels, choose breakpoints, integrate helpers into the view tree and coordinate popup lifetime. |
| Text and input | [Document](../src/document.blood), grapheme editing, native single-line shaping, [key sequences](keymap.md) and IME anchoring. | A reusable input field, active composition handling inside popups, rich paragraphs, bidi selection and automatic shortcut routing. |
| Lists and runtime | [RowHeights](row_heights.md) supports splice, reorder and anchor remapping. [Scoped tasks](work.md) support cancellation. | Keep active items visible through filtering, schedule measurements, wake a blocked window on completion and retain unchanged subtrees. |
| Paint and platforms | [Transformed gradient paths](premium-api.md), images, shadows and [timelines](motion.md). [All three desktops](validation.md#published-v020) ran 148 tests. | Path masks, composited layers, asynchronous images, native role coverage and visual equivalence across hosts. Mobile and web run Lights only. |

## First pull request

**Fix two reproducible Atlas input bugs before restyling it.** On Windows 11 x64 build 26200 at 96 DPI, the [published demo](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.2.0/SaltyUI-Demos-v0.2.0-windows-x64.zip) reproduced both behaviors with posted Win32 input. Use the normal six-photo 1200 × 800 client, no `ATLAS_REDUCED`, and the [existing interaction harness](../tools/premium/interaction.py). Coordinates are client pixels.

| Reproduce on 0.2.0 | Observed | 0.3.0 acceptance |
| --- | --- | --- |
| Open sort at (1102, 435), press Down. | The menu closes. The image sample at (580, 656) moves to (580, 560), a 96 px page scroll. | Highlight Reverse order, leave the gallery still and keep the popup open. Enter commits exactly once. Escape cancels and restores the trigger. |
| Return Home, open sort, click the first heart at (367, 509). | The menu closes and the photo becomes saved. | The first complete press and release dismisses only. A second click toggles the heart once. |

The [Atlas event handler](../examples/atlas.blood#L332-L369) routes arrows to page scrolling before handling the open menu. An outside press closes it while the underlying target can still activate. Add failing model traces and native checks first. Fix routing in [the framework](../src/app.blood), then migrate Atlas. Preserve the existing pointer sort and preview cases. Do not special-case these coordinates in application code.

## Delivery order

### 1. Make popups own their input

- [ ] Add an opt-in, per-window popup scope with a stable trigger key. Reuse [placement](../src/composition.blood), [input routing](../src/input.blood) and [focus requests](../src/app.blood). A modal dialog confines Tab to its children. A choice popup closes on Tab and moves to the next eligible control. Escape closes only the top layer.
- [ ] Give the top layer first use of arrows, Enter, wheel, clicks and accessible actions. Consume the dismissing gesture through release. Clear capture and pending chords on blur or cancellation. Restore focus to the trigger when present, otherwise to the next enabled control or the window if none remains.
- [ ] Verify nested dismissal, a removed trigger, two independent windows and clipping at all four window edges. Use [dispatch tests](../tests/dispatch_tests.blood), [replay](../tests/replay_tests.blood) and the two Atlas cases. Existing apps with no popup keep their current dispatch behavior.

### 2. Make the first switch feel right

- [ ] Keep the checked value in the application. Give [Frame](../src/app.blood) and [View](../src/view.blood) a shared way to declare a target by stable element key and property. Start with scalar, color and rectangle targets backed by the existing [motion primitives](motion.md). Paint the initial value on mount. An unchanged target never restarts. A new target starts from the displayed value and preserves spring velocity.
- [ ] Pass the same monotonic paint timestamp through [native drawing](../src/app.blood#L284-L306) and [replay](../src/replay.blood#L35-L52). Keep the view pure. Coalesce active tracks into at most one pending animation wake per window, independent of [application timer tokens](../src/effects.blood#L38-L68). Preserve earlier deadlines during fast input. Paint the exact endpoint once, retire unused tracks and cancel pending wakes on close.
- [ ] Support the desktop reduced-motion preference and an app option to reduce motion. Record how each host reports changes and expose an explicit fallback where detection is unavailable. Switching to reduced motion mid-flight settles immediately. Keep all controls and actions available. Keep the [Atlas benchmark configuration](../examples/atlas.blood#L383-L385) separate because it also changes the caption and photo count.
- [ ] Prove the switch in Gallery, via both APIs and in the starter. Flip it on, reverse halfway and remove it before it settles. Repeat in two windows with the same key. Check the visible thumb, accessible checked state, action count, unrelated timers and cleanup.

### 3. Give the default controls a visual hierarchy

- [ ] Extend [WidgetTheme and WidgetStyle](../src/widgets.blood) with named surface, text, accent and focus roles, typography, spacing, corner and motion settings. Keep old constructors valid. Offer light and dark palettes and compact and comfortable density. Let Atlas and Prism keep their own art direction.
- [ ] Share primary, secondary, quiet and destructive treatments between Frame and View. Make icon buttons and text buttons work at either density. Give icon-only actions accessible names. Add a keyed slider. Define resting, hover, pressed, keyboard focus, disabled and selected states where applicable. Reserve the strongest fill for one main action in a group. Provide a visible focus ring and a check or shape cue for selection. Reduced motion must immediately reach the same final state.
- [ ] Replace the three [Workspace buttons](../examples/workspace.blood#L37-L47) with a reusable tab strip. Use it in Gallery to switch between controls and motion examples. Give the strip one Tab stop, Left, Right, Home and End navigation, disabled-tab skipping, a selected state and a labelled active panel. Keep Inspector changes in sync. Hide inactive content from input and accessibility.
- [ ] Integrate measured wrapping into [View](view.md) for an Editor toolbar. [Text measurement](../src/render.blood#L27) needs Graphics, while `Application.view` is pure. Supply immutable metrics from a host measurement pass, invalidate on label, font or scale change, and inject deterministic widths in tests. Reuse `wrap_rows`. Preserve logical keys and order when controls move between rows.
- [ ] Show the same controls side by side in [Gallery](../examples/gallery.blood). Keep the spring demo. In [Editor](../examples/editor.blood#L68-L72) the last button currently ends at 522 DIPs. At 360, 768 and 1280 DIPs, all actions must be reachable, including with doubled label lengths. The document must start below the actual toolbar. No overlaps, orphaned focus or clickable clipped content.

### 4. Ship one complete searchable picker

- [ ] Compose a single-line field from Document, caret and clipboard support. Cover selection, horizontal reveal, paste with line breaks, undo, redo and grapheme deletion. Keep provisional IME text separate. Enter during composition must not choose an option. Ignore application shortcuts while the field is composing.
- [ ] Build a single-select list with stable item IDs, disabled rows, active versus committed selection, optional leading artwork and an explicit empty state. Support pointer, Up, Down, Home, End, Enter and Escape. Use [visible rows](layout.md) for a 10,000-item fixture. Mount only the visible range plus documented overscan. Filter, reorder and remove items without moving selection to a different identity.
- [ ] Expose the field label, expanded state, selected item and disabled choices in the [semantic model](../src/services.blood). Test native roles and actions through MSAA, ATK and AppKit, recording the exact tested subset on each. No action from an obscured or removed row may reach the model. Do not infer screen-reader support from model assertions.
- [ ] Use the picker in Atlas to jump to a photograph and in Gallery to choose a component. Both clients share the popup, field and selection code. Atlas sort uses the same list without a search field. Provide one [external consumer](../tests/consumer/README.md) using only the packaged API and sample data.

## Interaction motion

These are required interactions. The timings are starting points for native review. Use a small set of named theme settings so changing the feel applies across controls. Commit actions, focus and accessible state immediately. Never wait for a transition to finish before accepting the next input.

| Interaction | Proposed feel | Interrupt it |
| --- | --- | --- |
| Button and slider | Tint hover over 100 ms. Press immediately, then ease back over 120 ms. The focus ring appears immediately. The slider thumb follows a drag exactly. | Press, drag outside and release. No activation, stuck tint or delayed thumb. |
| Workspace and Gallery tabs | Slide a single indicator between measured label bounds over 180 ms. Update the selected panel immediately. | Hold Right, then reverse and resize. The indicator catches up from its current position. Only the active panel receives input. |
| Checkbox, switch and save heart | Draw the check over 140 ms. Slide the switch with a restrained spring. Let the heart briefly grow on save and return to its original size. Keep the hit area fixed. | Reverse twice before settling. Only deliberate activations change the value. No replay of queued effects. |
| Menu and picker | Move 6 DIPs from the trigger over 160 ms on entry and return over 110 ms on exit. Keep a closing panel only for painting. | Escape during entry, reopen during exit and hold Down. One active panel, no stale targets, no delayed keyboard highlight or page scroll. |
| Atlas grid | Move visible cards to their new rectangles over 220 ms on sort or filtering. Follow the photo ID. Use the current painted bounds for hit testing and accessibility. | Reverse twice, then resize. Select the photo under the pointer. Skip travel when the previous rectangle was offscreen. |
| Atlas preview | Expand the selected thumbnail into the viewer over 260 ms and return it over 200 ms. Draw one [cover-cropped image](../src/premium.blood) with interpolated bounds and radius over a dimming backdrop. | Close mid-open. If the source disappeared or scrolled away, dismiss in place and restore a valid focus target. |

Keep the image transition specific to one visible rectangle. General subtree transitions, blur, arbitrary masks, momentum scrolling and a motion editor remain outside this release. Do not animate every row on mount, delay typing, or keep an idle decorative loop running.

## BloodUI study

Reviewed [Mail-0/BloodUI at `8e129c536e8def87f799469c1e4cc00bcd188736`](https://github.com/Mail-0/BloodUI/tree/8e129c536e8def87f799469c1e4cc00bcd188736) as a separate BLOOD implementation. This was a source review. Its [coverage matrix](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/README.md#gpui-parity-matrix) distinguishes headless conformance from live platform behavior. Keep this reference outside the framework and the Rune and GPUI coverage counts. Implement the following checks independently.

| Reference | What to apply in SaltyUI |
| --- | --- |
| [Theme roles](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/registry/default/theme/theme.blood#L7-L29), [button tests](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/registry/default/button/button_tests.blood#L8-L37) and [tab tests](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/registry/default/tabs/tabs_tests.blood) | Pair each surface with a readable foreground. Vary button intent independently of size. Assert bounds, label color, visible content and hit targets in light and dark themes. Disabled controls reject pointer, keyboard and accessible actions. |
| [Timing API](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/animation.blood), [popover](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/showcase.blood#L241-L269) and [fake-clock test](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/showcase_tests.blood#L102-L134) | The sample checks position and image alpha halfway through a 200 ms entry and at rest. Closing clears it immediately. Keep SaltyUI springs and timelines. Test the rendered position, tint, hit area and focus through entry, reversal, exit and reopening with a controlled clock. |
| [Overlay stacking](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/elements_extra_tests.blood#L139-L191), [dialog backdrop](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/registry/default/dialog/dialog_tests.blood#L31-L43) and [press identity](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/interactive_tests.blood#L90-L131) | Check paint order against hit order even across clips. A decorative child cannot steal its parent's click. Filter or reorder between press and release. A replacement row at the same index must never receive the original click. |
| [Virtual rows](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/showcase_tests.blood#L80-L100) and [text composition](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/gpui_conformance_tests.blood#L201-L237) | For 10,000 entries, assert which IDs were built, painted and exposed as targets after scrolling and filtering. A zero-height list paints no rows. Exercise composition commit and cancellation with a selection and a multi-codepoint grapheme. |
| [Redraw deadline](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/gpui_conformance_tests.blood#L317-L334) and [frame statistics](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/bench_harness.blood#L4-L106) | Advance to just before a wake, then exactly to the deadline. Expect a single redraw and quiet after settlement. Report CPU scene construction and native presentation call times separately from observed frame intervals. Include p99 and refresh-budget overruns. A returned present call alone cannot establish display timing. |

## Comparison cases

**There is no defensible 1:1 percentage.** The [source index](../inventory/README.md) at the 0.2.0 baseline has 496,278 overlapping rows, of which 13 are marked verified. Missing includes unreviewed records. [GPUI geometry](../tools/comparison/gpui/README.md) and [Rune motion](../tools/comparison/rune/README.md) establish narrow numerical matches. Fast [Atlas input](atlas-0.2.md) on one Windows host says little about API breadth.

Use the [pinned revisions](../upstream.lock.json). Record inputs, expected outputs, actual outputs, OS, test and remaining differences for each row. The first six comparisons are proposed release work. The last two set the boundary for subsequent releases.

| Reference | Behavior to compare | Observable result |
| --- | --- | --- |
| [Rune motion](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-motion/src/lib.rs#L6-L15) | Change a spring target during travel, then remove an exiting item | Compare position and velocity at the reversal and the last visible frame of the exit. Extend the [114 scalar observations](../tools/comparison/rune/README.md) with an element lifecycle trace. |
| [GPUI animation](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/animation.rs#L80-L127) | Remount a keyed spring and reduce motion during a one-shot animation | Compare first pose, continuity on target changes, static endpoint and subsequent frame requests. |
| [Rune select](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/overlays/select_tests.rs#L303) | Disabled choice between enabled choices | Accessible disabled state, skipped navigation and zero click actions. |
| [Rune dialog](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/overlays/dialog_parity_tests.rs#L182) | Close with an explicit return target | Focused key after close and next Tab destination. |
| [GPUI anchored element](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/anchored.rs#L538) | Attach near a constrained edge | Chosen side and final bounds for matched fixtures. |
| [GPUI scrolling](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/interactivity.rs#L4633) | Reveal a row, then remove rows | Clamped scroll offset and visible range. |
| [Rune combobox](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/overlays/combobox.rs) | Search ranking, modifiers and multiple selections | Document the single-select subset. Defer fuzzy ranking and multiple selections. |
| [GPUI pending input](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/key_dispatch.rs#L2007) | Timeout on a printable prefix | Compare committed text and action count when automatic replay lands. |

[Zed's popover menu](https://github.com/zed-industries/zed/blob/653d9b9fb1201edc55902db5996e190e260f720c/crates/ui/src/components/popover_menu.rs#L128) is a separate application reference. Track it separately from GPUI core. Reconcile the [older evidence](../tools/inventory/gpui_evidence.tsv) on key sequences, the image cache limit and gradient path paint with current tests before regenerating the tables. A local equivalent remains partial until matched behavior is reproduced.

## Release gates

| Gate | Required evidence |
| --- | --- |
| Interaction and appearance | Keep all existing tests, including 27 Atlas interactions. Add the two failures above, field and popup traces and an independent consumer. Review light and dark captures at all three widths, including focus, empty results, disabled and reduced motion. Check bounds and focus in tests, then inspect native pixels. |
| Motion correctness | Replay the [interaction cases](#interaction-motion) at start, midpoint, reversal and rest. Sample with 60 and 120 Hz clocks and inject a 100 ms stall. At equal elapsed times expect the same pose within documented tolerances. Require identical final values, focus and actions with motion reduced, zero pending animation wakes at rest and no retained tracks after removal or close. |
| Visible smoothness | Record Gallery and Atlas with normal and reduced motion using the same six photos, controls and window size in Atlas. Collect native frame timestamps separately from recording. Log refresh rate, renderer, p50/p95 frame intervals, missed refreshes and stalls of at least 50 ms during continuous movement. Investigate repeatable stalls before release. Keep these traces separate from the [reduced Atlas benchmark](atlas-0.2.md). |
| Reliability and access | Run 100 open, filter, choose or cancel cycles. Assert one action per selection, zero on cancel, no leftover layers, timers or capture and stable target counts. Record host-specific accessibility and live IME results. Name any unavailable input method or display setup explicitly. |
| Performance | Compare 0.2.0 and the candidate on the same machine, driver, scale and workload using the [Atlas procedure](atlas-0.2.md). Preserve the matched scene, report startup outliers and count intervals of at least 50 ms. Investigate repeatable click or wheel p95 regressions above 10% across two paired runs before shipping. Measure filtering and painting separately for the large list. |
| Distribution | Run the [full validation suite](validation.md#020-reproduction), build all demos, run Desktop CI on the release revision and verify identical library and starter digests across hosts. Exercise the [release procedure](../tools/release/README.md), offline starter and real 0.2.0 upgrade and rollback after publication. Keep the older pinned consumer test. |

If scope tightens, defer extra button variants, density presets and Gallery catalog breadth first. Keep everyday motion, the Atlas round trip, both input fixes, the shared picker, narrow layout, accessibility checks and external consumer together.

## After 0.3.0

| Candidate | Next proof of progress |
| --- | --- |
| 0.4 · Text and editing | A wrapped paragraph editor with styled runs, bidi selection, font fallback, real CJK composition and shortcut replay. Compare caret, selection and undo traces on each desktop. |
| 0.5 · Rendering and runtime | Extend motion to whole subtrees, composited opacity, path clips and gesture-driven scrolling. Add asynchronous image decode, cancellation on teardown and selective repaint. Measure large-library scrolling, cold startup, resource lifetime and invalidated regions. |
| 0.6 · Complex applications | A virtualized tree and resizable table, split panes, drag and drop, subscriptions and window transfer. Exercise a keyboard-only multi-window project browser with live data changes. |
| Every release | Improve the inspector, API examples, native access, DPI coverage and platform tests. Expand mobile and web only behind explicit capability checks. Require a second interactive application before describing either bridge as general purpose. |
