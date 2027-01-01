# Motion

## Declare targets in view

Start with `View.toolbar(...).reflow()` to spring the immediate children into their measured positions. A stable name keeps caption replacement, button feedback and the moving hit box together. For custom surfaces use the `reading_tools` recipe in the installed starter. Use `contrast_ink` on the current opaque background for an animated theme. A photograph or gradient needs a separate check over the actual text region.

For whole-button hover and press feedback, changing labels and animated icon pairs, see [controls](controls.md). For a shared item, keep its identity across both layouts, choose the current destination and draw it once with `f.animate_rect_since`. Use one common coordinate space outside both page fades. In the view tree, try `.identified(...)` with `animate_layout: true` for ordinary layout moves.

### Open a drawer

Keep the layer declared and change one boolean. In this row the cover gives up 156 DIPs for the drawer and 12 for the gap. Both follow the same spring. The [starter recipe](../tests/consumer/recipes.blood.in) adds a typed toggle and a Done button. Run `blood test -k "print inspector"` in the installed starter.

~~~blood
let trigger = cover.named("toggle").press("Inspect Cypress",PrintAction.Inspect).expanded(open).grow()
let drawer = details.named("details").size(156.0,112.0)
    .shown(open,.{ x: 16.0,restore: "toggle" })
let _ = f.show_actions<PrintAction>(salty.row().gap(12.0).child(move trigger).child(move drawer))
~~~

- A row reveals width, a column reveals height. The child paints behind a clip and keeps its expanded content size. A pinned or overlaid layer slides and fades without displacing siblings. Use `salty.Presence` to set the hidden offsets `x` and `y` in DIPs, `fade` (default true), `enter` (default `.Settle`) and `exit` (default `.Snap`). A fading ancestor supplies the group fade once.
- Opening and closing can reverse at any sample with spring velocity intact. Space and opacity stay within their endpoints. During reflow the affected layout uses the sampled allocation directly, including keyed siblings. An independent pinned child keeps its own motion. The first window paint, a window resize, reduced motion and `.motion(.Still)` settle the disclosure immediately.
- The drawer accepts input, Tab and accessible actions once open. Closing drops them immediately. Set `restore` to the name of a trigger in the same parent scope to return focus when a drawer control held it. During motion, the drawer reserves its moving clip against earlier pointer targets. Later overlays still work. Use a modal to exclude background keyboard actions.
- Keep the name, role, binding and parent scope stable. The closing content comes from the current declaration. Removing the layer or a parent drops it immediately. A fully closed layer keeps its own name, occupies zero space and releases its child targets and motion. Use [page replacement](#page-changes) when a revision should dissolve from a retained picture.

The [controlled tests](../tests/element_presence_tests.blood) exercise interrupted entry, pointer barriers, focus restoration, adjacent drawers, resizing, rollback and large live exits. Run `blood test tests/element_presence_tests.blood --engine vm` with BLOOD 0.0.27. These tests inspect layout and display commands. Host rendering and screen readers need separate checks.

For a single line under a button, delay its fade until the row has room for the text. Give the line a stable name. This example reserves 40 DIPs for a centered 20-DIP caption. The offset keeps the caption centered as the opening grows. Test the threshold against your own type and focus ring.

~~~blood
let line = salty.row().named("detail").h(40.0).center()
    .child(salty.text(description).h(20.0))
    .shown(open,.{ y: -20.0,exit: .Settle,fade_after: 0.75 })
~~~

`fade_after` is a fraction of the opening from zero up to, but excluding, one. At 0.75 the line stays transparent for the first three quarters of its allocation and fades in over the last quarter. Closing runs the same mapping in reverse.

By default a nested drawer uses the lower of its own progress and the parent's disclosure opacity. Synchronized drawers fade once. A drawer opened later can keep fading in after its parent settles. A positive `fade_after` multiplies the local opacity by the inherited disclosure opacity. Set `fade: false` to inherit just the parent's fade. A separate `.opacity()` still applies to the result.

### Move a composed action across parents

An ordinary keyed child moves relative to its nearest animated parent. If the same action changes parents, put `.matched()` on the child in **both** layouts. Mount it exactly once per frame.

```blood
let source = salty.el().key(11).absolute(0.0,0.0).size(40.0,40.0)
let destination = salty.el().key(12).absolute(100.0,0.0).size(160.0,160.0)
let tile = salty.el().fill(0x456978ff).on_press(17,"Move tile").matched()
if expanded { destination.push(move tile) } else { source.push(move tile) }
let _ = f.show(salty.el().child(move source).child(move destination))
```

The key tracks one rectangle in window DIPs. Retargeting keeps the sampled position and size. Each pair of edges projects its spring velocity onto the new path. An edge already at its new destination stops there. For custom window-space rectangles, pass `LayoutAnim.new(curve).screen()` to `animate_layout`. Removing the key for a committed frame retires its motion. Reduced motion lands on the first paint. The destination still controls sibling order and clipping. If the tile starts outside a clipped destination it has no live target until it enters. Partially clipped actions use the visible rectangular intersection. For a completely visible journey, use an unclipped common surface. Group scaling and hover effects remain paint-only.

For a paragraph beside a fixed-width sibling, use `salty.control(salty.View.body("copy",caption)).grow()`. Layout measures its height at the assigned width after gaps, padding and sibling widths. A 280 DIP row with a 96 DIP sibling and no gap or padding gives the paragraph 184 DIPs. An explicit height still takes precedence over the measured height.

### Guard an incoming page or a rounded corner

A noninteractive container with children and a solid opaque fill shields earlier controls when its painted box differs from its target or the covered hit target is moving. This includes buttons moving with their `salty.control(...)` layer or through View layout animation. The cover's children stay interactive, and wheel input can still reach the owning list. The check follows rectangular clips, the container's own corners and rounded ancestors marked `.guarded()`. Uncovered corners remain clickable. A new target has no previous hit box. A cover that moves solely through sampled layout may already equal its target. Handle these cases explicitly, along with stationary overlaps, gradients, scaled containers, translucent fills and custom drawing. For moving labels that would cross, fade the changing rows out before switching their positions.

By default `salty.page(id,revision,move body)` transfers ownership immediately, even at zero incoming opacity. Add `.guarded()` on every revision to suppress page actions, accessibility entries and Tab stops throughout the dissolve. The panel consumes pointer presses and their paired releases in its clipped rectangle. Later overlays remain interactive. Background controls keep their keyboard and accessible actions. Use a modal for exclusive focus. A new destination is usable immediately when the dissolve is skipped, including reduced motion. Keep revision IDs distinct when an action changes meaning.

With `.clip().radius(50.0).guarded()`, the descendant element's target must share some area with the combined rounded clips. Two circles that only touch leave no visible area, so the child loses its action, semantic entry and Tab stop. Partly visible actions keep their generous rectangular hits. This check applies to a `control(...)` layer as a whole. Keep individual actions inside an embedded View within visible bounds. The check uses layout geometry and ignores artwork transforms.

The [controlled tests](../tests/element_motion_tests.blood) check display commands, bounds, dispatch, clipping, reversal, interrupted pages and wrapping. Run `blood test tests/element_motion_tests.blood` with BLOOD 0.0.27. These are window-free tests. Live renderer cadence, raster edges and assistive technology sessions need separate verification.

### Keep a toggle readable

When a toggle changes from dark text on a light fill to light text on a dark fill, animating both colors can make the label disappear halfway through. Hover also changes the painted background. Check the transition in both directions with the pointer over the button, then interrupt it.

Prefer one ink that stays legible on both surfaces. For example, keep the accent text and animate between two light fills. If the two palettes must invert, put `.motion(.Still)` on the trigger and animate its drawer separately. This also stops the trigger's own keyed layout, border, corner and scale changes. Press and hover feedback still work.

### Page changes

Use `salty.master_detail(width,move list,move detail)` to show both panes. Pass the available content width in DIPs. The panes stack below 596 by default (240 sidebar, 16 gap and 340 minimum detail width). For a tall scrolling list, pass `240.0,340.0,16.0,112.0` after the detail to limit the stacked master to 112 DIPs. Short lists retain their measured height. Pane layout snaps to its allocation, including in-flow descendants. Use page dissolves or control feedback for motion inside the panes. Keep the selected row in your model.

For one compact page at a time, store `salty.Navigation.new(1)` in that model. In a typed Open handler call `app.nav.push(2,"item","return")`. Give the invoking button `.identified("item")` and the destination Back button `.identified("return")`. On Back or an unhandled Escape call `app.nav.pop()`. It returns false at the root. Request a redraw after changing the stack.

Save `app.nav.entries()` in root-to-top order. Restore the IDs with `salty.Navigation.with_entries(ids)` when starting a new host. An empty list returns `.None`. The snapshot excludes focus targets and page contents, so keep edits and selection in the app model.

For an app-routed Back gesture, call `begin_swipe(width,now)` at the leading edge, then `update_swipe(offset,width,now)` with travel toward dismissal in DIPs. Use monotonic seconds. Call `end_swipe(.None,cancelled,now)` to use tracked velocity. A true result means the stack already popped. The app handles pointer capture and can use `salty.page_offsets(nav.swipe_progress(),width,nav.swipe_config(),rtl)` to position both layers during the drag.

Use `app.nav.replace(3,"save")` to swap the top page and focus Save without adding a Back destination. To unwind several pages at once, call `app.nav.pop_to(2)` for the nearest matching route or `app.nav.pop_to_root()` for the first page. Both return the removed IDs in stack order, oldest first, and restore the surviving page's invoking control. A missing or already current destination leaves focus unchanged.

Build the current body from `app.nav.top()`, then call `let root = app.nav.page(mut f,88,move body)` before `f.show_actions`. Use one stable, unique host key per stack. The incoming page owns input throughout the dissolve. A held press ends at a route change, even when the new page reuses a control. Focus resolves once when the destination mounts. If the page or an enclosing page uses `.guarded()`, the request waits until the dissolve stops blocking input. Use a visible, enabled target on the first interactive paint. A missing target does not steal focus later. When a row may disappear or become disabled, pass an initial focus ID as in `app.nav.page(mut f,88,move body,"next")`. A live invoking control takes priority over this fallback.

A live toolbar or resize grip outside the page keeps keyboard focus, even if it paints after the page. When opening a row programmatically after resizing a pane, focus the invoking row first if the next page should take focus. See the [packaged examples](../tests/consumer/recipes.blood.in) for both behaviors and the [navigation tests](../tests/page_navigation_tests.blood) for interrupted Back and reduced motion.

To keep a sidebar on wide windows and switch to one page on compact windows, choose the body before mounting it. Here `list` and `detail` are typed trees. Keep the selection independent of the current page so Back leaves the row selected.

```blood
let body = if f.bounds.w >= 596.0 {
    salty.master_detail(f.bounds.w,move list,move detail)
} else if app.nav.top() == 1 {
    move list
} else {
    salty.col().child(salty.button("back","Back",Intent.Back).identified("return"))
        .child(detail.grow())
}
let root = app.nav.page(mut f,88,move body)
let _ = f.show_actions<Intent>(move root)
```

Change the selection on every Open. Push the detail route and handle Escape only in the compact branch. On a wide window the sidebar stays available. A button shared by both layouts keeps focus through its logical ID. If the focused Back button disappears, Tab enters the wide layout. Resize leaves the stack intact, so returning to compact width restores the previous compact route.

For a collapsing header, `salty.AppBar.new(56.0,20.0)` puts 56 collapsible DIPs above a 20 DIP pinned row. Feed `bar.scroll(offset,restoring,keep_shown)` clamped offsets. Set `restoring` for programmatic jumps or layout corrections. Call `bar.settle()` after momentum ends. Use `bar.height()` for the visible area or `bar.offset_y()` for the collapsible region's translation. Defaults filter the first 8 DIPs of downward travel and 4 upward. At rest the header snaps closed at half collapse unless the offset is less than its collapsible height. The last three arguments to `AppBar.new` customize those thresholds.

For a header directly inside a scrolling column, apply `.sticky_top_showing(bar.height())` to its full-height row. After a commit, call `bar.observe(f,f.path(["notes"]),f.path(["notes","header"]),source)` to sample the offset and focus of nested header controls. Use one bar per viewport. Pass `.None` at initial layout and the actual scroll source thereafter. Redraw when `collapse_changed` is present. The app still supplies the source and the end of scrolling.

For separate headers, read the last committed viewport with `f.scroll_info(f.path(["notes"]))`. When the scroll source is known, use `bar.step(.Scroll { offset_y:info.offset,max_y:info.limit(),source:.Momentum })` for a coasting update. Only `.Direct` and `.Momentum` drive collapse. Other sources reset the baseline. Send `.FocusWithin(true)` on focus entry and `.FocusWithin(false)` on exit. An independent `.SetKeepShown(true)` override lasts until cleared. Use `bar.step(.Settle)` to receive an optional `snap_to` target followed by `collapse_changed` when the fraction changes. See the [app bar replays](../tests/page_navigation_tests.blood).

Call `let pose = f.page_transition(host_key, revision, changed_ns)` every paint. Change the revision when replacing the page, including back navigation. It can be any u64. Each host owns one track per window. The first mount is settled. A change retargets travel, arrival opacity and outgoing opacity from the previous motion at the event timestamp. Pass a fourth argument such as `.{ offset: .{ x: 18.0, y: 0.0 } }` for horizontal movement. The `travel`, `enter` and `exit` curves can be customized separately.

1. While `pose.outgoing > 0.0`, draw the previous page using `f.begin_passive()` and `f.end_passive(mut layer)`. Enclose its commands with `f.scene.fade_from(first, pose.outgoing)`. Save `first = f.scene.len()` before drawing each group.
2. Lay out the new page at `pose.offset` relative to its destination, including its targets. Fade that group with `pose.opacity`. The caller owns both pages and the order of shared artwork. The helper retains only motion state.
3. Test immediate back navigation, an interrupted second change and reduced motion. Under reduction the new page appears at its destination and the old page receives zero opacity. Omit the host to retire its tracks. See [the controlled trace](../tests/render/animation_tests.blood).

### Individual properties

The [window runner](../src/app.blood) schedules [keyed transitions](../src/animation.blood) automatically. Change application values in `event` and request one redraw. In `view`, declare the desired value each time. Stock controls and keyed views use this same system.

For continuous custom motion, call `f.request_animation_frame()` in each view while the animation is visible. It shares the window's next refresh deadline with other motion, allocates no property and stops when omitted or when reduced motion is enabled. Calculate position from `f.time_ns` so missed refreshes do not slow the animation. Keep application timers for state changes that must continue when painting stops. [Sona](../examples/sona.blood) uses a transport tick for track boundaries and samples the record angle at the paint timestamp.

```blood
namespace salty

pub fn tile(mut f: Frame, id: u64, destination: Rect, selected: bool) {
    let slide = Curve.Tween { seconds: 0.22, easing: .EaseInOut }
    let box = f.animate_rect(id, 1000, destination, slide)
    let tint = f.animate_color(id, 1001, if selected { 0x2958bfff } else { 0x172941ff }, slide)
    let corner = f.animate(id, 1002, if selected { 18.0 } else { 8.0 },
        .Spring { seconds: 0.26, bounce: 0.08 })
    f.scene.fill(box, tint, corner)
    let _ = f.target(id, box)
    let _ = f.access.add(id, .Button, "Tile", "", box, .{ selected })
}
```

- Use a stable item key through sorting or filtering and a distinct property ID for each transition. IDs below 1000 are reserved for stock controls. Each window has its own store. Scalar, color, rectangle, presence and timeline declarations have independent slots. Declare each slot once per paint and reuse its result.
- The first scalar, rectangle or color is already at its destination. A change starts from the sampled pose at `f.time_ns`. A spring carries its velocity through interruption. Unchanged targets continue the existing trajectory. Rectangle channels animate the left, top, right and bottom edges independently. At rest the rectangle recovers its exact target dimensions. `Frame.animate_color` and `ColorTrack` use premultiplied OKLab. `mix_color` uses premultiplied linear light. Scalar tracks can drive radii, scales or other continuous values.
- Use `f.animate_layout(key, property, destination, LayoutAnim.axes(x, y))` for separate horizontal and vertical curves. `LayoutAnim.new(curve).width_leads()` shortens the horizontal spring period to 78%. `.lead(fast, slow)` assigns curves by travel direction on each axis, comparing successive destination centers.
- Pass the presented rectangle to paint, hit testing and accessibility. Change logical selection and focus immediately. The input handler can inspect `animated_rect`, `animated_value` and `animated_velocity` for the last committed frame. Omit the declaration for one committed frame to remove it. An offscreen row can reappear at its new destination without travelling across the viewport.
- Use `f.presence(key, property, open, enter_ms = 160, exit_ms = 110)` for a reversible layer. Its value runs from zero to one. Register input and semantic children only while open, including the initial frame at zero. Draw while open or while progress is positive. Keep declaring the closed target until exit completes. The closed endpoint retires the track automatically.
- Use `f.play(key, property, revision, clock, index = 0)` to drive the keyframes below. Supply a distinct key per item and increment the revision to restart. Initial mount starts playback. The index selects a stagger offset. A waiting timeline sleeps until its own start unless another track needs an earlier paint. An infinite loop deliberately requests frames until removed or reduced.

## Clock, preference and lifetime

Use `f.animate_since(key, property, target, curve, changed_ns)` for an input-driven transition. Store `e.time_ns` alongside a changed value. A wheel packet arriving four milliseconds before paint can already move the first frame. The input clock is bounded by the previous committed paint and the current paint. Zero starts now. The same target never restarts. Read `animated_value` for the displayed position and `animated_target` for the destination accepted at the last commit. The [Atlas wheel handler](../examples/atlas.blood) uses both to transfer from discrete scrolling to fractional input.

To observe a scalar target change, pass a nonzero final token to `f.animate(key, property, target, curve, token)` or `f.animate_since(key, property, target, curve, changed_ns, token)`. The token belongs to that change. Mounting at the target and repeating a target leave it untouched. After commit, inspect `f.motion_events()` or drain with `f.take_motion_events()`. Each event carries the key, property, token and a `finished` flag. Retargeting, direct takeover and omission interrupt a running track. A discarded measurement produces no event. Each frame store retains the latest 1,024 events.

For a scrolling surface, call `f.scroll_offset(key, property, target, changed_ns, direct)` on each paint with a clamped target in DIPs. Use its return value for painting and hit testing. The first declaration mounts at the target. A new discrete target takes a first step of one twelfth of the remaining distance, bounded to 1 through 8 DIPs and capped at the remaining distance. The rest follows a 180 ms ease-out from the input timestamp. A reversal begins at the last displayed position. Set `direct` to true for trackpad deltas or dragging. Direct input and reduced motion both snap immediately and cancel an unfinished tween, even when its target has not changed. The [clock tests](../tests/render/animation_tests.blood) exercise both 60 and 120 Hz.

For a feed with short nudges and large jumps, use `f.scroll_offset(key, property, target, changed_ns, direct, true)` to select adaptive timing. The first step and cancellation rules stay the same. A discrete step uses ease-in-out over 200 ms up to 120 device pixels, 100 ms at 480 pixels or more and a linear blend between those limits. The frame chooses that duration when the target changes. The distance policy follows the [pinned Rune wheel study](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-runtime/src/runtime/scroll/wheel.rs). Callers choose the distance per detent.

For held poses, set `Timeline.steps` to the number of equal intervals in each traversal. For example, `Timeline { duration_ns: 1000000000, steps: 4 }` samples 0, 0.25, 0.5 and 0.75, then finishes at 1. `Frame.play` requests only the next boundary. A delay or stagger sleeps first. Yoyo and reverse mirror the held poses. Zero steps keeps continuous sampling. `TimelineSample.step_in_ns` is the relative time to the next step while traversing, zero otherwise. Segment-level `TimingFunction.Steps` still shapes a keyframe curve independently of wake scheduling. See the [integer clock tests](../tests/render/stepped_tests.blood).

The desktop runner and `Tape.run` pass the paint event's monotonic nanoseconds into the frame. `draw_at(app, mut f, packet, time_ns)` advances a synthetic clock. Plain `draw` holds it still. For custom hosts, call `begin_at`, declare targets, then `commit`. `animation_deadline()` returns the earliest pending wake and `take_animation_wake(now)` consumes it once. Invalidate the window on success. `animating()` reports whether committed tracks remain active or waiting, and `animation_count()` includes resting targets.

The [pump](../src/effects.blood) merges the wake with application deadlines without reserving timer tokens. An intervening input or timeline paint preserves the next refresh while continuous motion stays active. A late refresh keeps its cadence if the following tick is still in the future. A longer stall or a change of monitor frequency starts a fresh period at the next paint. A settled or removed animation schedules nothing. Closing drops the window's entire store.

| Host | Motion preference read during paint | Nominal cadence |
| --- | --- | --- |
| Win32 | `SPI_GETCLIENTAREAANIMATION`. A matching setting change invalidates the window. | Current monitor display mode |
| AppKit | `accessibilityDisplayShouldReduceMotion` on the next paint | Maximum screen frame rate on macOS 12+ |
| GTK 3 | `gtk-enable-animations` on the next paint | Current GDK monitor refresh rate |

The cadence is a scheduling hint. Unavailable rates or values outside 15 to 1000 Hz fall back to 60 Hz (16,666,666 ns). A reported 60 Hz rounds to 16,666,667 ns. It does not measure compositor presentation. Unknown preferences default to normal motion. Use `WindowSpec.reduced_motion`, send `.ReduceMotion(true)` from an event, or call `f.set_reduced_motion(true)` in a headless host. Passing false restores the host preference. A per-view override can set `f.reduced_motion = f.prefers_reduced_motion() || app.reduce` before declaring controls. Reduced tracks settle on this paint. Restart a reduced timeline by changing its revision. The Atlas workload flag also changes the scene and is independent of these controls.

The [managed animation tests](../tests/render/animation_tests.blood) cover two windows, rapid reversals, 60 and 120 Hz sample clocks, a 100 ms stall, removal, switch commands and checked state, staggered deadlines, reduced motion, replay and closing. Run `blood test tests/render/animation_tests.blood --engine native --release`. The allocation check covers 246 warmed paints of four declarations and excludes native presentation and widget construction. Native desktop preference changes and high-refresh hardware require separate checks.

## Sample a standalone scalar

[Motion](../src/motion.blood) drives one scalar per instance. Use it directly when a simulation needs its own playback rules. Timestamps are caller-supplied monotonic nanoseconds. Tests and replay can use synthetic timestamps without a window or clock service.

```blood
namespace salty

test "move one control" {
    let slide = Motion.new(0.0)
    slide.to(24.0, .Tween { seconds: 0.2, easing: .EaseInOut }, 0, false)
    assert slide.tick(100000000)
    assert (slide.value() - 12.0).abs() < 0.0001
    slide.to(0.0, .Spring { seconds: 0.3, bounce: 0.1 }, 100000000, false)
    assert !slide.tick(5000000000)
    assert slide.value() == 0.0
}
```

For a standalone instance, call `to()` when the destination changes. Sample with `tick(now_ns)`. Draw the value even when tick returns false so the settled position appears. Only the Frame API schedules automatic wakes. Timestamps before the last sample are clamped to it.

- Tween uses a duration in seconds. The initial slope comes from the easing curve. Finishing sets the exact target and zeroes velocity.
- Spring preserves the current position and velocity on interruption. The period and bounce parameter follow [Rune's spring convention](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-motion/src/spring.rs#L7). A zero bounce is critically damped, a positive value overshoots and a negative value is overdamped. The period must be at least one microsecond and under 10,000 seconds. Bounce must be strictly between -1 and 1.
- Both curves evaluate elapsed time from the last retarget. A spring settles when the sum of squared displacement and squared velocity divided by squared angular frequency is at most 0.00000001. The threshold is in the track's own units.
- cancel(now_ns) freezes at the current value. finish() jumps to the target. Pass true as the last argument to to() for reduced motion. Invalid curve parameters snap to the target. Non-finite targets are ignored.

## Sample a gesture release

Record pointer positions with `VelocityTracker.add(time_ns, point)` and read `velocity()` in DIPs per second. For a scalar or up to four coordinates, use `add_lanes(time_ns, values)` and `velocity_lanes()`. Reset between drags. The tracker fits up to 20 valid samples in the last 100 ms and stops at gaps over 40 ms.

For each axis, call `decay.release(position, speed, pixel_scale)` once. Pass elapsed seconds since release to `track.sample(seconds)` for position and speed. The track rounds the projected destination to single precision and settles at `track.duration`. A custom view requests another animation frame while it is moving. For analytic projection, `decay.sample(position, speed, seconds)` evaluates the continuous double-precision curve without snapping. See the [release tests](../tests/gesture_tests.blood) for the threshold and rounding cases.

## Choreograph a group

[Timeline](../src/timeline.blood) converts elapsed nanoseconds into progress for any number of tracks. Build keyframes once. Keep the tracks in application state, then sample them with the same progress to synchronize position, size and color.

```blood
namespace salty

test "stagger a group and scrub its second item" {
    let clock = Timeline { duration_ns: 1000000000, stagger_ns: 50000000, cycles: 2, yoyo: true }
    let lift = Keyframes.new(0.0)
    assert lift.key(0.5, 20.0, .Enter)
    assert lift.key(1.0, 12.0, .EaseInOut)
    let ink = ColorTrack.new(0x000000ff)
    assert ink.key(1.0, 0xffffffff, .EaseInOut)

    let p = clock.at(550000000, 1).progress
    assert lift.sample(p) == 20.0
    assert ink.sample(p) == 0x636363ff
    assert clock.at(1550000000, 1).progress == p
    assert clock.at(50000000, 1).progress == 0.0
    assert !clock.at(0, 1, true).active
}
```

- `at(elapsed_ns, index = 0, reduced = false)` accepts time in any order. Store the elapsed value to pause. Substitute a new value to seek. Each item waits for `delay_ns + stagger_ns * index` once. A waiting sample reports `waiting` and `active` with the starting pose. Post another wake only if a sample remains active.
- `duration_ns` covers one traversal. `cycles` defaults to one, and zero repeats indefinitely. The zero-based `cycle` changes exactly at each internal boundary. `reverse` starts at progress one. `yoyo` flips direction on alternate cycles. The final sample stays at the last traversal's endpoint and reports `active = false`.
- Passing `reduced = true` or setting duration to zero skips all delays and settles immediately. Infinite repeats settle at the first endpoint in this mode.
- `Keyframes` and `ColorTrack` start at position zero. Append keys at strictly increasing positions through one. The easing ends at that key and defaults to linear. Duplicate or invalid positions and nonfinite scalar additions return false without mutation. Nonfinite scalar initialization becomes zero. Equal values at adjacent keys create a hold.
- Sampling uses binary search and keeps the first or last value outside the keyed range. NaN selects the first value. Scalar overshoot is allowed within finite f32 limits. Color tracks preserve exact stops and interpolate in premultiplied OKLab. Easing can overshoot. The conversion to straight-alpha sRGB in `0xRRGGBBAA` uses the unclamped alpha to preserve hue and clamps output bytes.

### Custom curves and steps

Use `key_with` on either track to set a custom timing function for an interval. A cubic Bézier takes two control points between the fixed endpoints (0, 0) and (1, 1). Both x coordinates must fall within zero and one. Finite y coordinates can extend past either endpoint. Use `TimingFunction.eval(progress)` to sample a curve directly. It returns `None` for invalid parameters.

```blood
namespace salty

test "draw a stroke and switch its color on the last frame" {
    let length = Keyframes.new(0.0)
    assert length.key_with(1.0, 200.0, .Cubic { x1: 0.42, y1: 0.0, x2: 0.58, y2: 1.0 })
    assert (length.sample(0.5) - 100.0).abs() < 0.0001
    let ink = ColorTrack.new(0x103854ff)
    assert ink.key_with(1.0, 0x14a692ff, .Steps(1))
    assert ink.sample(0.99) == 0x103854ff
    assert ink.sample(1.0) == 0x14a692ff
}
```

`.Steps(n)` holds each level until the right edge of its interval. Four steps reach one quarter, one half, three quarters and the final value at the corresponding boundaries. A count of zero is rejected without changing the track. Use `.Preset(.Enter)` to select a named curve through the same API.

## Run the motion study

Build `salty.motion.main` or open Motion in the [Windows examples](https://github.com/KVoltNeon/SaltyUI/releases/tag/v0.2.0). The [demo](../examples/motion.blood) samples 31 spring tracks with a 0.47 second period and 0.34 bounce. They start 21 ms apart. Elapsed time determines each shape, so dragging to the same moment reproduces its pose.

- Play or pause with the first control. Replay returns to the beginning.
- Drag the timeline to scrub. Left and Right select adjacent poses. Home and End select Ribbon and Fan.
- **Reduce motion** stops the timer and steps directly between poses.

[Five tests](../tests/motion_showcase_tests.blood) cover stagger, overshoot, the loop boundary, delayed timers, pause, seek, reduced motion and focus targets. [Native recording](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/motion.gif) · [Still frame](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/motion.png)

## Easing

Use `Easing.EaseIn.eval(t)` for progress or `Easing.EaseIn.eval_with_slope(t)` for a pair of progress and slope. At normalized time `t` the tween's velocity equals the slope times the distance divided by the duration, until the track settles.

| Variant | Curve |
| --- | --- |
| Linear | Constant speed |
| Ease, EaseIn, EaseOut, EaseInOut | CSS cubic Bézier presets |
| Enter, Exit, Overshoot, DrawOn | [Rune's additional named curves](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-motion/src/easing.rs#L31-L38) |
| QuadIn, QuadOut, QuadInOut | Explicit quadratic forms |

To preserve the earlier quadratic trajectory, change `EaseIn` to `QuadIn`, `EaseOut` to `QuadOut`, and `EaseInOut` to `QuadInOut`. The CSS variants use a bounded solver for the time coordinate of the cubic, then evaluate position and slope. Overshoot intentionally exceeds one before settling.

## Replay a consumer interaction on Windows

Give the [offscreen runner](../tools/premium/offscreen.py) an app entry and a factory expression that returns the same starting state as the desktop entry. The factory must also install any custom font. The runner supplies the frame, graphics context, clock and event dispatch. This example uses the default starter.

```powershell
python -B tools/premium/offscreen.py --app "$starter/desk/main.blood" --factory 'library()' --assets "$starter/assets" --scene counter --width 480 --height 458 --times-ms 0 200 300 400 800 --click 200 222 368 --key 300 27 --out ../SaltyUI-references/counter
```

The assets directory is copied under `assets/` for the run. Supply just the files needed by the app. Each input time must appear after zero in the sample list. Clicks dispatch down and up before key pairs at the same time, then the frame paints. Key 27 is Escape. This tests virtual keys, without text composition, held keys or OS focus changes. Compare the exported PNGs against the timestamped trees and try the same command with `--reduced`. A fresh run writes over the same scene name, so use a separate name for each variant.

The runner paints only at the times in `--times-ms`. If a reversal starts from the last presented pose, include the frame just before the input. For example, at 60 Hz a reversal at 350 ms follows a frame at about 333 ms. Omitting that frame can change both the starting position and speed. For exact timing, replay the same presentation and input sequence with `draw_at` in nanoseconds.

## Evidence and limits

The [headless interaction comparison](../tools/comparison/animation/README.md) exercises the pinned Rune and GPUI implementations. The sampled positions agreed within tolerance. The GPUI test dispatcher delivered queued callbacks at two instants when the SaltyUI scheduler had no wake due.

[Motion tests](../tests/render/motion_tests.blood) check the critical solution numerically, all three damping regimes, intermediate-frame independence, interruption velocity, reverse movement, time regression, cancellation and reduced motion. The [Rune comparison](../tools/comparison/rune/README.md) covers 114 samples across linear and named cubic curves, springs and a retargeted track.

The [timeline tests](../tests/render/timeline_tests.blood) exercise the independent SaltyUI API, including repeated sampling with the BLOOD heap counter. Run `blood test tests/render/timeline_tests.blood --engine native --release`. This check covers the prepared sampling loop and excludes construction, drawing, native allocations and system preference lookup.
