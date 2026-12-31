# Drag release and inertia

Use one `VelocityTracker` for each captured pointer. Record the down, move and up events with `Event.time_ns` and logical positions. Velocity is a `Point` in logical units per second. Record the up event even if the pointer stayed still. A gap longer than 40 ms stops a flick, and a backwards timestamp starts a new history. The tracker ignores nonfinite positions and fits a line to at most 20 samples from the last 100 ms.

## Close a drawer by dragging right

Route down events to this helper only when the user presses the open drawer's handle. Continue sending the captured pointer's move, up, cancel and blur events. Draw at `drag.offset` during the drag. On release, `.Some(true)` means close and `.Some(false)` means return to the open position. Use the existing [motion track](motion.md) to settle at the chosen endpoint. Snap directly to it under reduced motion.

~~~blood
namespace desk

priv struct DrawerDrag {
    priv pointer: salty.PointerState
    priv track: salty.VelocityTracker
    priv offset: f32 = 0.0
}

priv fn drawer_drag() -> DrawerDrag {
    DrawerDrag { pointer: salty.PointerState.new(), track: salty.VelocityTracker.new() }
}

priv fn drag_event(mut drag: DrawerDrag, event: salty.Event, width: f32) -> Option<bool> {
    let at = salty.Point { x: event.data.x, y: event.data.y }
    if event.kind == .Down {
        drag.pointer.press(7,at.x,at.y)
        drag.track.reset()
        drag.track.add(event.time_ns,at)
        drag.offset = 0.0
    } else if event.kind == .Cancel || event.kind == .Blur {
        drag.pointer.cancel()
        drag.track.reset()
        drag.offset = 0.0
    } else if drag.pointer.captured == 7 && (event.kind == .Move || event.kind == .Up) {
        drag.track.add(event.time_ns,at)
        let travel = at.x - drag.pointer.origin_x
        let moving = drag.pointer.motion(at.x,at.y,6.0)
        if moving { drag.offset = salty.rubber_band_clamp(travel,0.0,width,width) }
        if event.kind == .Up {
            let _ = drag.pointer.release(7)
            let rule = salty.FlingRule {}
            return .Some(moving && rule.commits(travel,drag.track.velocity().x,width))
        }
    }
    .None
}
~~~

A default `FlingRule` commits at 24 units of travel with forward velocity at least 500 units/s, or past 35% of the span. A reverse flick at 500 units/s or faster vetoes either decision. Set `velocity_threshold` to zero to decide on distance alone. Orient both displacement and velocity toward the desired action. Pass the original displacement to the rule. Use `rubber_band_clamp` only for the displayed position. The lower-level `rubber_band` returns a signed displacement for an overshoot, with a default coefficient of 0.55.

## Let content coast

For a snap destination, `project_fling(x, vx)` adds the remaining travel from a discrete speed multiplier of 0.998 per millisecond. Pass 0.99 for a shorter coast. For a free coast, `Decay {}` and `Decay.fast()` give continuous exponential motion. The discrete projection and continuous integral have slightly different endpoints.

~~~blood
namespace desk

priv fn coast(origin: f64, speed: f64, elapsed: f64) -> (f64,f64) {
    let decay = salty.Decay {}
    let end = decay.settling_duration(speed,1.0,3.0)
    if elapsed >= end { return (decay.sample(origin,speed,end).0,0.0) }
    decay.sample(origin,speed,elapsed)
}
~~~

Keep the release position and velocity fixed and pass elapsed seconds on every frame. Stop requesting frames when the speed reaches the cutoff or the time cap expires. Skip coasting under reduced motion. If a new press interrupts the coast, start a fresh tracker at the displayed position. To choose a different rate, `Decay.per_ms(multiplier)` returns `.None` outside the open interval (0, 1). The public `Decay.rate` field uses inverse seconds.

## Scope and reference

The [gesture tests](../tests/gesture_tests.blood) use BLOOD 0.0.27. Compare [Rune gesture.rs](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-motion/src/gesture.rs) and [curve.rs](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-motion/src/curve.rs), MIT, copyright 2026 Anomaly. These helpers operate on one two-axis pointer and scalar coasts. They leave pointer routing, cancellation and frame scheduling to the caller.
