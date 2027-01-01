# Scoped background work

[with_work](../src/work.blood) starts one structured child task. Its first callback computes an owned, portable result. The second callback runs on the caller thread and may borrow a Work mailbox for the lifetime of an application. The channel has one slot and one result. Both the channel and the cancellation source close after the child joins.

Use std.tasks.PoolTasks for native desktop work. Keep window handles, native services and mutable view state in the second callback. The worker runs once even when the consumer returns before the worker starts. Cancellation suppresses delivery. Check stop.is_cancelled() at entry and between bounded chunks to skip unnecessary work. Cancellation cannot interrupt an arbitrary blocking foreign call. Returning from the consumer requests cancellation and waits for that child to finish.

## Desktop example

This short program starts one worker, updates the window once and closes. The event handler polls on the first Ready event and schedules another timeout only while waiting. The work completion itself does not wake a blocked desktop event pump.

```blood
namespace salty.workprobe
priv struct Demo {
    work: view salty.Work<str>
    message: str = "Waiting"
}
impl salty.Application for Demo {
    fn view(app: Demo, mut frame: salty.Frame) {
        frame.scene.text(frame.bounds, app.message, 16.0, 0x121212ff, 400)
    }
    fn event(mut app: Demo, event: salty.Event, _frame: salty.Frame, mut out: salty.Commands) -> salty.Update {
        if event.kind == .Ready || event.kind == .Timeout {
            if event.kind == .Timeout && event.data.key == 2 { return .Close }
            let result = app.work.poll()
            match move result {
                .Ready(value) => {
                    app.message = move value
                    out.send(.After { token: 2, ms: 75 })
                    return .Redraw
                }
                .Pending => out.send(.After { token: 1, ms: 16 })
                .Cancelled | .Finished => {}
            }
        }
        .Quiet
    }
}
pub fn main() -> u8 {
    provide { std.sys.Host, std.tasks.PoolTasks, salty.Desktop, salty.Graphics, salty.Services } {
        salty.with_work<str, u8>({ stop =>
            if stop.is_cancelled() { "" } else { "Done" }
        }, { work =>
            let app = Demo { work }
            let code = salty.run(mut app, [salty.WindowSpec { title: "Work probe" }])
            if app.message != "Done" { 7 } else { code }
        })
    }
}
```

## Result and cancellation contract

| Operation | Effect |
| --- | --- |
| work.is_pending() | Checks for outstanding delivery without taking the result. Returns false once queued, taken or cancelled. |
| work.poll() | Takes a ready value without waiting. An empty open channel gives Pending. |
| work.wait(timeout_ns) | Waits up to the requested number of nanoseconds. Use in checks or worker code where blocking is acceptable. |
| work.cancel() | Signals the worker and closes delivery. Repeated calls are safe. Cancellation discards a queued reply immediately. |
| Ready(value) | Caller receives ownership once. Further polling reports Finished unless cancelled. |
| Cancelled | Cancellation suppresses any unread result. |
| Finished | The mailbox closed and contains no result. |

Applications that need typed failure details can use a portable result enum as the payload. Implicit desktop wakeups, persistent worker queues, progress streams, task priorities and replacement of in-flight requests are pending. The explicit timer pattern keeps these choices in the consumer. The inline annotation on with_work allows BLOOD 0.0.30 to distinguish the worker's service permissions from the caller's native services.

## Reproduction

Run blood test using its default engine selection for [the work tests](../tests/work_tests.blood). To exercise the two schedulers independently, run these filters.

```sh
blood test --engine vm -k "deterministic task" -k "cancel hides"
blood test --engine native -k "pool task delivers" -k "worker observes cancellation"
```

Both groups passed in an isolated Windows package on BLOOD 0.0.25. The example above also built and exited successfully as a native window on Windows. The deterministic tests use VM fibers. Forcing them onto the native engine is refused by this compiler because the deterministic layer runs inline there.
