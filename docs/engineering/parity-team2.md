# Memoization, touch, shortcuts and drag targets

Linux x86_64, BLOOD 0.0.27, headless. Compared against Rune `4db55851` source and fixture expectations under `crates/`. No Rust build, GUI capture or live OS input. All four rows remain open.

## Memoized subtrees

Keep a `MemoCache.new()` per window. Call `begin(f, environment)` on each pass, `memo(id, version) { id => ... }` for each declared subtree and `apply()` after the committed pass. Include changing action captures and geometry reads in the version and theme or provided values in the environment. Scale and reduced motion come from the frame.

Compared with `rune-el/src/memo.rs` and the boundary of `rune-runtime/src/runtime/commit/memo_reuse.rs`. The cache clones a pristine El before mount, so a hit skips construction but still copies and lays out the tree. Tests cover duplicate bypass, changed inputs, retry versus applied omission, reordering a parent, removing a hidden target from hit testing and accessibility, and the 1,000-row window from `element_scroll_tests.blood`. Automatic read tracking, nested scopes, hot reload, flattened reuse, retention policies and cost comparisons remain open.

## Long press and touch

Use one `LongPressHold.new()` per pointer stream. Feed `step` the winning contact, moves and timer events in seconds. Set the initial pointer ID and pressure on `HoldStart`. Use `move_sample` for moves with telemetry, including stationary pressure changes. Read `sample` alongside `fire`. For a secondary hold, pass `false` as the second argument of `step` at fire time if no payload or secondary handler owns the down point. The release can still tap. Send `SecondDown(id)` when another finger joins and `Cancel` on scroll takeover or host blur. Set `HoldStart.target` to the winning Frame key and call `sync(f)` after each commit to invalidate an explicit hold when that key leaves the enabled input order. Handle `cancel_confirm` before new timer effects and honor `suppress_click`.

Compared `rune-runtime/src/runtime/input/{touch/hold,long_press,press_run}.rs` and `rune/src/runtime/input/{long_press,touch,touch_multi}_tests.rs`. Five tests cover single firing, release, radial touch versus axis slop, delay precedence, processing lag, host menu fallback and stale confirmation. Additional regression cases target pointer identity, anonymous updates, pressure clamping, drift cancellation, foreign touch moves, unhandled holds, second contacts and commit-time target loss against `runtime/input/{pointer/telemetry,touch,touch_machine,long_press}.rs` and `rune-el/src/el/handlers/pointer.rs`. Their execution is pending. El and host routing, automatic host cancellation, pinch and swipe arbitration, hardware pressure, haptics and reduced feedback remain open.

## Application and global shortcuts

Feed `HoldTracker.transition` host IDs and phases, then `cancel` on teardown. Register fresh IDs with `DoubleTapBank.register`, feed physical modifiers and other key downs and deliver a release when `unregister` returns `.Some(true)`.

Compared `rune-el/src/shortcuts/{hold,double_tap}.rs` and corresponding `rune/src/shortcuts/` tests. Six tests cover independent holds, repeats, cancellation, inclusive timeout, restart, sides, intervening keys, local conflicts and timestamp wrap. Parsing, application dispatch, native registration and conflicts, activation, portal consent, inhibition and backend teardown remain open.

## App drags and outbound transfers

Pass host slot candidates, OS hit and most recent focus first to `resolve_drag_target`. Use `source.intersection(target).resolve(event.data.modifiers)` and `DragImagePlacement.frame` in window points.

Compared `rune-host/src/window/app_drag.rs` target resolution and `rune-transfer/src/drag_out/{operation,drag_image,tests}.rs`. Four tests cover offer negotiation, native occlusion versus focus fallback, explicit sizing and snapshot handoff. Typed payloads, hover and drop routing, cross-window delivery, image capture, native offer lifetime and destination refusal remain open.

## Reproduction

~~~sh
export PATH="$PWD/build:$PATH" BLOOD_JOBS=1
limit=../SaltyUI-references/parity-050/limited
for name in memoized_subtrees long_press_touch application_global_shortcuts app_drags
do
    "$limit" ./blood.sh test "tests/${name}_tests.blood"
done
~~~

All 19 focused tests passed (4 memo, 5 touch, 6 shortcuts, 4 drag). Virtual rows built 9, 0, 1 and 1 new subtrees across initial, unchanged, swapped and restored passes. No timing claim follows from these counts.

The shared `tools/check_changed.py --plan --brief` selected check, lint and tests for these four test paths. The corresponding `--run --brief --jobs 1` stopped during typecheck with concurrent errors including `image_url.blood`, `open_share_print.blood` and `parity_math_tests.blood`. A separate package under build with the working copies of Git-tracked sources at base `46bf817`, chart sources (`chart*.blood`, `bar_chart.blood`, `line_chart.blood`), these four modules, only these tests, package manifests, wrapper, lint configuration and native directory passed all three checks with `--root` pointing to that package and `--blood ./blood.sh`.

[Combined check, lint and test results](rune-parity.md#parallel-model-comparisons) cover the integrated sources.
