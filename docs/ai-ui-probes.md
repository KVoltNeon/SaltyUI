# Seven probes for AI-generated UI edits

These tests describe the **old behavior** behind the [next iteration](ai-ui.md). They deliberately pass when they reproduce a problem or an existing identity rule. When implementing a fix, put the desired assertions in the normal test suite. Keep this historical example out of the suite.

## Reproduce

All seven ran in the SaltyUI checkout at [7c993e9](https://github.com/KVoltNeon/SaltyUI/commit/7c993e9f17fe9ae31c75bd2af1d5e7430089e06e) on Windows x64 build 26300 with [BLOOD 0.0.25](toolchain.md), native release engine. Output was `picked=7 executed=7 passed=7 failed=0 skipped=0 refused=0`. They inspect frame state, events and draw commands. They do not measure pixels, assistive technology, actual frame pacing or model success.

From the repository root with the pinned compiler and LLVM installed, use an unused test path. This extracts the single BLOOD block below and removes its temporary file after the run.

~~~powershell
$probe = 'tests/authoring_probe.blood'
if (Test-Path -LiteralPath $probe) { throw "Already exists $probe" }
$doc = Get-Content -LiteralPath docs/ai-ui-probes.md -Raw
$code = [regex]::Match($doc, '(?ms)^~~~blood\r?\n(.*?)^~~~').Groups[1].Value
if (!$code) { throw 'Missing probe source' }
$blood = '..\SaltyUI-references\blood-0.0.25\bin\blood.exe'
$oldPath = $env:Path
try {
    $env:Path = "$env:ProgramFiles\LLVM\bin;$oldPath"
    Set-Content -LiteralPath $probe -Value $code -NoNewline -Encoding ascii
    & $blood test $probe --engine native --release
    if ($LASTEXITCODE -ne 0) { throw "Probe exit code $LASTEXITCODE" }
} finally {
    $env:Path = $oldPath
    if (Test-Path -LiteralPath $probe) { Remove-Item -LiteralPath $probe }
}
~~~

## Characterization tests

~~~blood
namespace salty

test "moving a control to another parent changes its key" {
    let f = Frame.new(0, 0, Rect.new(0.0, 0.0, 200.0, 48.0))
    assert f.mount(View.row("wide", [View.button("play", "Play")]))
    f.commit()
    let key = f.path(["wide", "play"])
    assert key != 0
    f.focus = key
    f.begin(.{ width: 180.0, height: 48.0 })
    assert f.mount(View.column("narrow", [View.button("play", "Play")]))
    f.commit()
    let next = f.path(["narrow", "play"])
    assert next != 0 && next != key && f.focus == 0
}

test "replacing a button with a checkbox at the same path retains focus" {
    let f = Frame.new(0, 0, Rect.new(0.0, 0.0, 200.0, 48.0))
    assert f.mount(View.button("item", "Play"))
    f.commit()
    let key = f.path(["item"])
    assert key != 0
    f.focus = key
    f.begin(.{ width: 200.0, height: 48.0 })
    assert f.mount(View.checkbox("item", "Repeat", false))
    f.commit()
    assert f.path(["item"]) == key && f.focus == key
}

test "a rejected icon can leave an earlier sibling active" {
    let f = Frame.new(0, 0, Rect.new(0.0, 0.0, 200.0, 48.0))
    assert !f.mount(View.row("bar", [
        View.button("save", "Save"),
        View.icon_button("add", "   ", "M12 3 V21 M3 12 H21")
    ]))
    f.commit()
    let key = f.path(["bar", "save"])
    assert key != 0 && f.access.actionable(key) && f.hit(10.0, 10.0) == key
}

test "a nonempty invalid path can leave an actionable button without a glyph" {
    let f = Frame.new(0, 0, Rect.new(0.0, 0.0, 48.0, 48.0))
    assert f.mount(View.icon_button("add", "Add", "not-a-path"))
    f.commit()
    assert f.access.actionable(f.path(["add"]))
    for command in f.scene.commands {
        assert !(command is .Premium { kind, .. } && kind == 4)
    }
}

@derive(Copy)
priv struct ActivationProbe { priv activations: u64 = 0 }

impl Application for ActivationProbe {
    fn view(_app: ActivationProbe, mut _f: Frame) {}

    fn event(mut app: ActivationProbe, e: Event, _f: Frame, mut _out: Commands) -> Update {
        if e.kind == .Activate { app.activations += 1 }
        .Quiet
    }
}

test "releasing over a replacement can activate the new control" {
    let app = ActivationProbe {}
    let out = Commands.new()
    let f = Frame.new(0, 0, Rect.new(0.0, 0.0, 200.0, 48.0))
    assert f.mount(View.button("item", "Play"))
    f.commit()
    let click = Packet { x: 12.0, y: 12.0, key: 1 }
    let _ = dispatch(mut app, mut f, Event { kind: .Down, data: click }, mut out)
    assert f.pressed != 0 && app.activations == 0
    f.begin(.{ width: 200.0, height: 48.0 })
    assert f.mount(View.checkbox("item", "Repeat", false))
    f.commit()
    let _ = dispatch(mut app, mut f, Event { kind: .Up, data: click }, mut out)
    assert app.activations == 1
}

test "a muted parent replaces primary button ink in both themes" {
    for t in [WidgetTheme.light(), WidgetTheme.dark()] {
        let f = Frame.new(0, 0, Rect.new(0.0, 0.0, 200.0, 48.0))
        assert f.mount(View.row("bar", [View.button("save", "Save")], .{ color: t.muted }), t)
        f.commit()
        let ink = false
        let fill = false
        for command in f.scene.commands {
            if command is .Text { color, .. } && color == t.muted { ink = true }
            if command is .Box { color, .. } && color == t.accent { fill = true }
        }
        assert ink && fill && t.muted != t.on_accent
    }
}

@derive(Copy)
priv struct ProbeHoverAtRest { priv moved: bool = false }

impl Application for ProbeHoverAtRest {
    fn view(app: ProbeHoverAtRest, mut f: Frame) {
        let x = if app.moved { 0.0 } else { 100.0 }
        let rect = f.animate_rect(9, 1000, Rect.new(x, 0.0, 50.0, 40.0),
            .Tween { seconds: 0.2, easing: .EaseInOut })
        assert f.target(9, rect)
    }

    fn event(mut _app: ProbeHoverAtRest, _e: Event, _f: Frame, mut _out: Commands) -> Update {
        .Quiet
    }
}

test "a stationary pointer and a moving registered target on two paint paths" {
    for managed in [true, false] {
        let app = ProbeHoverAtRest {}
        let out = Commands.new()
        let f = Frame.new(0, 0, Rect.new(0.0, 0.0, 180.0, 48.0))
        let packet = Packet { width: 180.0, height: 48.0 }
        draw_at(app, mut f, packet, 0)
        let point = Event { kind: .Move, data: .{ x: 30.0, y: 15.0 } }
        let _ = dispatch(mut app, mut f, point, mut out)
        assert f.hover == 0
        app.moved = true
        let times: [u64; 2] = [1, 150000001]
        for now in times {
            if managed { draw_at(app, mut f, packet, now) }
            else {
                f.begin_at(packet, now)
                app.view(mut f)
                f.commit()
            }
        }
        assert f.animating() && f.hit(30.0, 15.0) == 9
        assert f.hover == (if managed { 9 } else { 0 })
    }
}
~~~

## Interpreting the hover test

At 150 ms into a 200 ms tween the registered target has moved under the stationary pointer on both paths. With [`draw_at`](../src/replay.blood#L61-L85), `hover` is 9. In the manual `begin_at`, `view`, `commit` sequence, `hit` is 9 and `hover` is still 0. The desktop runner calls the managed layout helper. This probe isolates the custom host path. See also the [wheel and reflow test](../tests/feedback_tests.blood#L87-L113).

## Interpreting the color test

The sixth test checks which two theme colors reach the scene. Calculate the ratio using [relative luminance](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance) and divide the lighter luminance plus 0.05 by the darker plus 0.05. These are opaque sRGB token pairs from [WidgetTheme](../src/widgets.blood) at rest.

| Theme | Background | Default foreground | Default ratio | Inherited foreground | Inherited ratio |
| --- | --- | --- | --- | --- | --- |
| Light | `#2658BC` | `#FFFFFF` | 6.55:1 | `#52647B` | 1.08:1 |
| Dark | `#AEC9FF` | `#112850` | 8.73:1 | `#ABBDD4` | 1.15:1 |

Use [WCAG's 4.5:1 criterion for ordinary text](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) as a design target for enabled, normal-sized desktop labels. A token check alone cannot establish conformance. Inspect actual backgrounds, blend states, text and focus cues in native captures too.
