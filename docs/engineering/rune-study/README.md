# What makes the next screen easier to build?

See the [iteration log](iterations.md) for the approved targets, independent attempts, playback experiments and reproduction evidence. The [BLOOD 0.0.26 experiments](authoring-trials.md) track what the redesigned API changed for authors.

Read the [protocol](protocol.md), [scope](scope.md), the three investigations on [authoring](authoring.md), [visuals](visual.md) and [runtime](runtime.md), and the [independent decision](review.md). This is a source and consumer audit. No visual winner or author productivity difference can be inferred here.

## Baseline

The control is the local 0.4.0 checkout at c7ead93. To recreate it, use a separate export of c7ead93 with BLOOD 0.0.25 and run `python -B tools/release/package.py --output build/control-replay` in that export. Use an empty output folder. Compare the digests with the frozen control, which must remain unchanged. The runtime TAR digest is `e8cd2cc6afeec1618bc5688742b515d38329ea36869576f306b1dc82edf7a706` and the starter ZIP digest is `38197abb5538df70b4bb52c282d79511e7c3a7855b26a82e2050d954515e8993`. Preserve the previous experiment rather than counting its twelve manual drawing submissions as attempts on this version. The earlier board records eight of twelve replays on the follow-up. No one has established that this version yields the same author choices.

### Reproduced on the control

The control passed the 16 headless checks (372 BLOOD tests) and 10 serial Windows GUI checks on this Windows x64, 1920 by 1080, 96 DPI host. Use the [split commands](../../validation.md#running-checks-after-an-edit) on c7ead93. The first run could not find Clang. Adding the installed sibling `llvm-23.1.6/bin` and `blood-0.0.25/bin` to this shell's PATH resolved the failures. The headless run overlapped Rune compilation, so elapsed times here cannot establish a performance baseline.

On Windows x64 with BLOOD 0.0.25, five diagnostic VM tests passed. They asserted the faulty or surprising outcomes, not successful fixes. In a disposable export of c7ead93 append the following to `tests/binding_tests.blood` and run `blood test tests/binding_tests.blood --engine vm -k diagnose`. The third test examines the snapshot helper independently of native dispatch. It does not show how frequently input coalesces in a live app. Two further probes reproduced a 100 DIP jump at the same timestamp and insufficient height for a wrapped label after a fixed sibling took 96 DIPs.

~~~blood
test "diagnose blank label loses button" {
    let f = Frame.new(0,0,Rect.new(0.0,0.0,240.0,200.0))
    assert f.show(row().on_press(43,""))
    f.commit()
    assert f.issue().is_none() && f.access.entry(43).is_none() && f.hit(10.0,10.0) != 43
}
test "diagnose builder replaces action id" {
    let f = Frame.new(0,0,Rect.new(0.0,0.0,240.0,200.0))
    assert f.show(row().on_press(43,"Open").key(7))
    f.commit()
    assert f.issue().is_none() && f.hit(10.0,10.0) == 7
}
test "diagnose repeated snapshot events" {
    let f = Frame.new(0,0,Rect.new(0.0,0.0,240.0,200.0))
    assert f.mount(controls_for_input())
    f.commit()
    f.focus = f.path(["tools","level"])
    let pin = f.path(["tools","pin"])
    for _ in 0..2 {
        let .Some(step) = f.change<BindingIntent>(Event { kind: .KeyDown, data: .{ key: 39 } }) else { assert false; return }
        assert step.change is .Range(value) && value == 0.75
        let .Some(toggle) = f.change<BindingIntent>(Event { kind: .Activate, data: .{ key: pin } }) else { assert false; return }
        assert toggle.change is .Checked(false)
    }
}

priv fn transfer_probe(mut f: Frame, other: bool, now: u64) -> f32 {
    f.begin_at(.{ width: 320.0,height: 120.0 },now)
    let l = el().key(11).size(100.0,70.0).absolute(0.0,0.0)
    let r = el().key(12).size(100.0,70.0).absolute(100.0,0.0)
    let tag = row().size(40.0,30.0).on_press(17,"Open")
    if other { r.push(move tag) } else { l.push(move tag) }
    assert f.show(el().child(move l).child(move r))
    f.commit()
    let .Some(bounds) = f.target_bounds(17) else { assert false; return -1.0 }
    bounds.x
}
test "diagnose reparent at same time" {
    let f = Frame.new(0,0,Rect.new(0.0,0.0,320.0,120.0))
    assert transfer_probe(mut f,false,0) == 0.0
    assert transfer_probe(mut f,true,0) == 100.0
}
test "diagnose wrong height after grow" {
    let f = Frame.new(0,0,Rect.new(0.0,0.0,280.0,360.0))
    let caption = "A much longer caption that must take more lines in the available space when the inspector opens."
    let wide = f.content_height(View.body("copy",caption),280.0)
    let narrow = f.content_height(View.body("copy",caption),184.0)
    assert narrow > wide
    assert f.show(col().child(row().child(el().w(96.0)).child(control(View.body("copy",caption)).grow())).child(row().on_press(3,"Next").h(36.0)))
    f.commit()
    let .Some(bounds) = f.target_bounds(3) else { assert false; return }
    assert bounds.y == wide && bounds.y < narrow
}
~~~

## Recommended first implementation

Prioritize defects that can silently drop work or activate the wrong target, then make the public composition path usable without custom geometry. Keep changes small enough to retest independently.

| Priority | User problem | Intervention and pass condition |
| --- | --- | --- |
| P0 | A blank label can erase an action and successive builders can redirect a key. | Preserve action intent, diagnose invalid names and conflicting identifiers, roll back invalid mounts and prove valid stable keys still activate once. |
| P0 | Rapid input can derive two changes from a single mounted value. | Offer a path based on current application state. Test two steps and two toggles without a redraw, limits, disabled controls and targeted identity. Preserve the snapshot contract. |
| P0 | Earlier review reproduced unsafe dismissal, hidden focus, unreadable states, lost edits, clipped Tab stops and broken keyboard seeking. | Recheck the [six exact cases](../../visual-review-0.4.md) on this checkout. Fix confirmed failures with regressions. Keep the release hold. |
| P0 | Input may reach an invisible page or a clipped corner. | Before extending motion, send both Down and Up on the first committed replacement with a quiet handler. Repeat with a reused key, a reversed transition, a reduced-motion change and a point outside a rounded ancestor mask. Separate the documented immediate ownership policy from click-through. Require a guarded path to suppress hidden actions and keep the settled target reachable. |
| P1 | A measured control may wrap after a row divides its width. | Measure at the allocated width, reserve the resulting height and verify adjacent controls, hit testing and narrow to wide changes. |
| P1 | An author sees signatures without practical guidance. | Ship behavior and constraints for constructors and modifiers in the offline catalog. Compile a recipe with real input, a mid-flight sample and a small edit. Test the packaged output. |
| P1 | A child changing animated parents can jump when the local coordinate system changes. | Probe first-frame position, intermediate velocity, reversal, clipping, focus and reduced motion. Retain local animation by default unless an improvement is demonstrated. |

## How to decide what to keep

Use the packaged API as an external author. Compare a recipe-only change against a library change when both could solve the problem. Measure whether fresh authors choose composition, how many coordinates and custom timers they introduce, and whether edits preserve action identity. A component that exists but cannot be found is still a problem. Keep application art direction and domain logic outside the framework.

The investigations also identify larger work in text editing, accessibility, platform services, retained presentation, graphics and developer tooling. These need independent contract tests and, where relevant, native host sessions. A working demo cannot verify those subsystems. Do not port a Rust dependency into the framework or infer performance from code structure.
