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

## Run the motion study

Build `salty.motion.main` or open Motion in the [Windows examples](https://github.com/KVoltNeon/SaltyUI/releases/tag/v0.1.0). The [demo](../examples/motion.blood) samples 31 spring tracks with a 0.47 second period and 0.34 bounce. They start 21 ms apart. Elapsed time determines each shape, so dragging to the same moment reproduces its pose.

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

[The tests](../tests/render/motion_tests.blood) check the critical solution numerically, all three damping regimes, intermediate-frame independence, interruption velocity, reverse movement, time regression, cancellation and reduced motion. The [Rune comparison](../tools/comparison/rune/README.md) covers 114 samples across linear and named cubic curves, springs and a retargeted track. Current scope excludes custom curves, steps, piecewise tables, automatic system preference lookup, color interpolation, layers, keyframes, matched geometry, phase animation, timeline editing and automatic presentation callbacks.
