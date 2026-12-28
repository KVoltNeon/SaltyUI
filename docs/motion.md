# Motion

[Motion](../src/motion.blood) drives one scalar per instance. Keep each track in the state of the element that owns it. Timestamps are caller-supplied monotonic nanoseconds. Tests and replay can use synthetic timestamps without a window or clock service.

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

Call to() when the destination changes. Sample with tick(now_ns) on a timer or frame callback. Draw the value even when tick returns false so the settled position appears. Request another frame only while active. No timer or redraw is scheduled automatically. Timestamps before the last sample are clamped to it.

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

[Motion tests](../tests/render/motion_tests.blood) check the critical solution numerically, all three damping regimes, intermediate-frame independence, interruption velocity, reverse movement, time regression, cancellation and reduced motion. The [Rune comparison](../tools/comparison/rune/README.md) covers 114 samples across linear and named cubic curves, springs and a retargeted track.

The [timeline tests](../tests/render/timeline_tests.blood) exercise the independent SaltyUI API, including repeated sampling with the BLOOD heap counter. Run `blood test tests/render/timeline_tests.blood --engine native --release`. This check covers the prepared sampling loop and excludes construction, drawing, native allocations and system preference lookup. Applications provide playback controls, scheduling and the reduced-motion preference.
