# Motion

## Declare targets in view

Start with `View.toolbar(...).reflow()` to spring the immediate children into their measured positions. A stable name keeps caption replacement, button feedback and the moving hit box together. For custom surfaces use the `reading_tools` recipe in the installed starter. Use `contrast_ink` on the current opaque background for an animated theme. A photograph or gradient needs a separate check over the actual text region.

For whole-button hover and press feedback, changing labels and animated icon pairs, see [controls](controls.md). For a shared item, keep its identity across both layouts, choose the current destination and draw it once with `f.animate_rect_since`. Use one common coordinate space outside both page fades. In the view tree, try `.identified(...)` with `animate_layout: true` for ordinary layout moves.

### Page changes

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
- The first scalar, rectangle or color is already at its destination. A change starts from the sampled pose at `f.time_ns`. A spring carries its velocity through interruption. Unchanged targets continue the existing trajectory. Rectangle channels animate x, y, width and height. Colors use premultiplied linear light. Scalar tracks can drive radii, scales or other continuous values.
- Pass the presented rectangle to paint, hit testing and accessibility. Change logical selection and focus immediately. The input handler can inspect `animated_rect`, `animated_value` and `animated_velocity` for the last committed frame. Omit the declaration for one committed frame to remove it. An offscreen row can reappear at its new destination without travelling across the viewport.
- Use `f.presence(key, property, open, enter_ms = 160, exit_ms = 110)` for a reversible layer. Its value runs from zero to one. Register input and semantic children only while open, including the initial frame at zero. Draw while open or while progress is positive. Keep declaring the closed target until exit completes. The closed endpoint retires the track automatically.
- Use `f.play(key, property, revision, clock, index = 0)` to drive the keyframes below. Supply a distinct key per item and increment the revision to restart. Initial mount starts playback. The index selects a stagger offset. A waiting timeline sleeps until its own start unless another track needs an earlier paint. An infinite loop deliberately requests frames until removed or reduced.

## Clock, preference and lifetime

Use `f.animate_since(key, property, target, curve, changed_ns)` for an input-driven transition. Store `e.time_ns` alongside a changed value. A wheel packet arriving four milliseconds before paint can already move the first frame. The input clock is bounded by the previous committed paint and the current paint. Zero starts now. The same target never restarts. Read `animated_value` for the displayed position and `animated_target` for the destination accepted at the last commit. The [Atlas wheel handler](../examples/atlas.blood) uses both to transfer from discrete scrolling to fractional input.

For a scrolling surface, call `f.scroll_offset(key, property, target, changed_ns, direct)` on each paint with a clamped target in DIPs. Use its return value for painting and hit testing. The first declaration mounts at the target. A new discrete target takes a first step of one twelfth of the remaining distance, bounded to 1 through 8 DIPs and capped at the remaining distance. The rest follows a 180 ms ease-out from the input timestamp. A reversal begins at the last displayed position. Set `direct` to true for trackpad deltas or dragging. Direct input and reduced motion both snap immediately and cancel an unfinished tween, even when its target has not changed. The [clock tests](../tests/render/animation_tests.blood) exercise both 60 and 120 Hz.

For held poses, set `Timeline.steps` to the number of equal intervals in each traversal. For example, `Timeline { duration_ns: 1000000000, steps: 4 }` samples 0, 0.25, 0.5 and 0.75, then finishes at 1. `Frame.play` requests only the next boundary. A delay or stagger sleeps first. Yoyo and reverse mirror the held poses. Zero steps keeps continuous sampling. `TimelineSample.step_in_ns` is the relative time to the next step while traversing, zero otherwise. Segment-level `TimingFunction.Steps` still shapes a keyframe curve independently of wake scheduling. See the [integer clock tests](../tests/render/stepped_tests.blood).

The desktop runner and `Tape.run` pass the paint event's monotonic nanoseconds into the frame. `draw_at(app, mut f, packet, time_ns)` advances a synthetic clock. Plain `draw` holds it still. For custom hosts, call `begin_at`, declare targets, then `commit`. `animation_deadline()` returns the earliest pending wake and `take_animation_wake(now)` consumes it once. Invalidate the window on success. `animating()` reports whether committed tracks remain active or waiting, and `animation_count()` includes resting targets.

The [pump](../src/effects.blood) merges the wake with application deadlines without reserving timer tokens. An intervening paint preserves an earlier pending wake while still active. A stall advances elapsed time in one step. Small wake jitter carries forward the prior cadence. A settled or removed animation schedules nothing. Closing drops the window's entire store.

| Host | Motion preference read during paint | Nominal cadence |
| --- | --- | --- |
| Win32 | `SPI_GETCLIENTAREAANIMATION`. A matching setting change invalidates the window. | Current monitor display mode |
| AppKit | `accessibilityDisplayShouldReduceMotion` on the next paint | Maximum screen frame rate on macOS 12+ |
| GTK 3 | `gtk-enable-animations` on the next paint | Current GDK monitor refresh rate |

The cadence is a scheduling hint. Unavailable rates or values outside 24 to 1000 Hz fall back to 60 Hz. It does not measure compositor presentation. Unknown preferences default to normal motion. Use `WindowSpec.reduced_motion`, send `.ReduceMotion(true)` from an event, or call `f.set_reduced_motion(true)` in a headless host. Passing false restores the host preference. A per-view override can set `f.reduced_motion = f.prefers_reduced_motion() || app.reduce` before declaring controls. Reduced tracks settle on this paint. Restart a reduced timeline by changing its revision. The Atlas workload flag also changes the scene and is independent of these controls.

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

## Choreograph a group

[Timeline](../src/timeline.blood) converts elapsed nanoseconds into progress for any number of tracks. Build keyframes once. Keep the tracks in application state, then sample them with the same progress to synchronize position, size and color.

```blood
namespace salty

test "stagger a group and scrub its second item" {
    let clock = Timeline { duration_ns: 1000000000, stagger_ns: 50000000, cycles: 2, yoyo: true }
    let lift = Keyframes.new(0.0)
    assert lift.key(0.5, 20.0, .Enter)
    assert lift.key(1.0, 12.0, .EaseInOut)
    let ink = ColorTrack.new(0x244680ff)
    assert ink.key(1.0, 0x92e8cdff, .EaseInOut)

    let p = clock.at(550000000, 1).progress
    assert lift.sample(p) == 20.0
    assert ink.sample(p) == mix_color(0x244680ff, 0x92e8cdff, 0.5)
    assert clock.at(1550000000, 1).progress == p
    assert clock.at(50000000, 1).progress == 0.0
    assert !clock.at(0, 1, true).active
}
```

- `at(elapsed_ns, index = 0, reduced = false)` accepts time in any order. Store the elapsed value to pause. Substitute a new value to seek. Each item waits for `delay_ns + stagger_ns * index` once. A waiting sample reports `waiting` and `active` with the starting pose. Post another wake only if a sample remains active.
- `duration_ns` covers one traversal. `cycles` defaults to one, and zero repeats indefinitely. The zero-based `cycle` changes exactly at each internal boundary. `reverse` starts at progress one. `yoyo` flips direction on alternate cycles. The final sample stays at the last traversal's endpoint and reports `active = false`.
- Passing `reduced = true` or setting duration to zero skips all delays and settles immediately. Infinite repeats settle at the first endpoint in this mode.
- `Keyframes` and `ColorTrack` start at position zero. Append keys at strictly increasing positions through one. The easing ends at that key and defaults to linear. Duplicate or invalid positions and nonfinite scalar additions return false without mutation. Nonfinite scalar initialization becomes zero. Equal values at adjacent keys create a hold.
- Sampling uses binary search and keeps the first or last value outside the keyed range. NaN selects the first value. Scalar overshoot is allowed within finite f32 limits. Colors clamp at segment endpoints and interpolate in premultiplied linear light before returning straight-alpha sRGB in `0xRRGGBBAA`. Use `mix_color` for two colors, or precompute a `ColorTrack` for repeated palette samples.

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

[Five tests](../tests/motion_showcase_tests.blood) cover stagger, overshoot, the loop boundary, delayed timers, pause, seek, reduced motion and focus targets. [Native recording](screens/motion.gif) · [Still frame](screens/motion.png)

## Easing

Use `Easing.EaseIn.eval(t)` for progress or `Easing.EaseIn.eval_with_slope(t)` for a pair of progress and slope. At normalized time `t` the tween's velocity equals the slope times the distance divided by the duration, until the track settles.

| Variant | Curve |
| --- | --- |
| Linear | Constant speed |
| Ease, EaseIn, EaseOut, EaseInOut | CSS cubic Bézier presets |
| Enter, Exit, Overshoot, DrawOn | [Rune's additional named curves](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-motion/src/easing.rs#L31-L38) |
| QuadIn, QuadOut, QuadInOut | Explicit quadratic forms |

To preserve the earlier quadratic trajectory, change `EaseIn` to `QuadIn`, `EaseOut` to `QuadOut`, and `EaseInOut` to `QuadInOut`. The CSS variants use a bounded solver for the time coordinate of the cubic, then evaluate position and slope. Overshoot intentionally exceeds one before settling.

## Evidence and limits

The [headless interaction comparison](../tools/comparison/animation/README.md) exercises the pinned Rune and GPUI implementations. The sampled positions agreed within tolerance. The GPUI test dispatcher delivered queued callbacks at two instants when the SaltyUI scheduler had no wake due.

[Motion tests](../tests/render/motion_tests.blood) check the critical solution numerically, all three damping regimes, intermediate-frame independence, interruption velocity, reverse movement, time regression, cancellation and reduced motion. The [Rune comparison](../tools/comparison/rune/README.md) covers 114 samples across linear and named cubic curves, springs and a retargeted track.

The [timeline tests](../tests/render/timeline_tests.blood) exercise the independent SaltyUI API, including repeated sampling with the BLOOD heap counter. Run `blood test tests/render/timeline_tests.blood --engine native --release`. This check covers the prepared sampling loop and excludes construction, drawing, native allocations and system preference lookup.
