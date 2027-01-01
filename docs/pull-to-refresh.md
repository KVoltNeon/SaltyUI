# Pull to refresh

Keep a `PullToRefresh` in the model for each refreshable list. Use `handle` for a desktop scroll pane or `step` for an input source that already reports signed overscroll. Choose one path per gesture. Both use the same busy guard as the explicit Refresh action.

For an initially busy list, use `PullToRefresh.new(64.0,true)` and enable requests with `set_disabled(false)` once loading completes. `threshold()` returns the effective threshold after validation. Use `armed()` to distinguish a pull ready for release from a refresh already in progress. Both report progress of one.

## Desktop pane

The following inbox counts requests so the input path can be exercised without a network service. In an application, start work when the count advances. On completion or error, call `pull.finish()` and redraw. A second request cannot start while refreshing. Keep the button available to keyboard and assistive technology users, including users who cannot drag.

~~~blood
namespace desk

@derive(Copy,std.Json)
priv enum InboxAction { Refresh }

@derive(Copy)
priv struct Inbox {
    priv pull: salty.PullToRefresh
    priv requests: u64 = 0
}

impl salty.Application for Inbox {
    fn view(app: Inbox, mut f: salty.Frame) {
        let list = salty.col().named("Inbox").scroll()
            .child(salty.el().h(420.0))
        let busy = app.pull.refreshing() || app.pull.disabled()
        let refresh = salty.button("refresh","Refresh",InboxAction.Refresh).disabled(busy)
        assert f.show_actions<InboxAction>(salty.col().child(refresh.h(32.0)).child(list.grow()))
    }

    fn event(mut app: Inbox, event: salty.Event, f: salty.Frame, mut _out: salty.Commands) -> salty.Update {
        match app.pull.handle(event,f,f.path(["Inbox"])) {
            .Refresh => { app.requests += 1; return .Redraw }
            .Changed => return .Redraw
            .Ignored => {}
        }
        if f.action<InboxAction>(event) is .Some(.Refresh) && app.pull.trigger() {
            app.requests += 1
            return .Redraw
        }
        .Quiet
    }
}
~~~

Only a primary drag captured by the viewport at its top can arm a refresh. The pointer must move down at least 64 DIP by default. Pulling back below the threshold before releasing disarms. A child button, the thumb, a queued reveal or lost capture prevents the pull. Desktop wheel events cancel an active pointer pull. The desktop packet has no reliable momentum phase.

For desktop feedback, replace the call to `handle` with `let (reply,change) = app.pull.handle_with_effects(event,f,f.path(["Inbox"]))`. Send selection feedback to the host when `change.effect == .ArmedHaptic`, then match on `reply` as above. A reversal below the threshold disarms the pull so a new crossing can signal again. The `.Refresh` reply and effect describe the same request. Start work only once.

A queued reveal can take over before release. In that case the viewport's release returns `.Changed` so the app can clear the indicator. An armed cancellation waits for the edge to reset. Disabling an active pull instead clears it to idle. Disabling during an existing reset wait preserves that wait.

## Signed offsets

Use a negative `offset_y` above the top. Feed every offset, including the return to zero, while an operation runs. A source reporting the hand tracks `.Direct`. After a direct pull arms, the first `.Momentum`, `.EdgeReturn` or `.None` sample acts as release. These sources cannot arm on their own. A `.Programmatic` restore disarms without firing.

~~~blood
namespace desk

priv fn edge_return() {
    let pull = salty.PullToRefresh.new()
    let edge = pull.step(.Scroll { offset_y: -80.0, source: .Direct })
    assert edge.effect == .ArmedHaptic && pull.raw_progress() == 1.25
    let release = pull.step(.Scroll { offset_y: -72.0, source: .EdgeReturn })
    assert release.effect == .Refresh
    pull.finish()
    assert pull.phase() == .AwaitingReset
    let _ = pull.step(.Scroll { offset_y: 0.0, source: .EdgeReturn })
    assert pull.phase() == .Idle
}
~~~

Use `.Release` if the input source reports an explicit release. Send `.Cancel` when another gesture takes over. Finishing or canceling an armed pull above the top enters `.AwaitingReset` until the edge returns. An explicit `.Trigger` can still request a refresh there. Use `.SetRefreshing(true)` to reflect work started elsewhere without requesting it again. Disabling clears an active pull and preserves work already in flight.

A step returns one edge effect and an optional clamped progress update. `.ArmedHaptic` signals one threshold crossing. The host decides whether to provide feedback. The indicator can read `progress()` in the range zero to one, or `distance()` for the active drag. The helper supplies no built-in indicator, vibration service or custom screen-reader action on the viewport. The desktop example exposes a named button instead.

See [headless tests](../tests/pull_to_refresh_tests.blood) and [desktop input tests](../tests/element_scroll_tests.blood). The state and effects follow [Rune 4db55851](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-headless/src/pull_to_refresh.rs), MIT, copyright 2026 Anomaly.
