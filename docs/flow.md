# Fit controls and text to the available width

Use `TextStyle` with `.{ family: .Serif, size: 22.0, line_height: 32.0 }` for a reading sample and `.Mono` for code. The default `.System` uses the installed face where supported. The line height is a minimum in DIPs. Extra space is shared above and below the line. For a custom editor, pass the same `FontFamily.Serif.weight(400)` value to measurement, drawing, hit testing and caret placement.

Use [El containers](authoring.md#compose-a-screen) for new screens. For existing View forms, put a `View.toolbar` inside `View.stack` when a row should wrap. Controls follow declaration order as their positions change. The [packaged starter](../tests/consumer/starter.blood.in) includes an event handler and a test for this pattern.

```blood
let form = salty.View.section("library", "Photo counter", [
    salty.View.toolbar("tools", [
        salty.View.button("count", "Count: ${app.count}").on(Intent.Count),
        salty.View.switch_control("theme", "Dark appearance", app.dark).on(Intent.Theme),
        salty.View.button("clear", "Reset", .{ intent: .Secondary }).on(Intent.Clear)
    ]),
    salty.View.picker("photo", app.photos, "Photo", "Find a photo")
], .{ padding: 20.0, gap: 16.0 })
let _ = f.mount(form, t)
```

## Pick a container

| Need | Constructor | Behavior |
| --- | --- | --- |
| Controls in reading order | `View.stack(name, children)` | Fill the offered width and measure each height. Use `length` to fix a child's height. |
| Heading and content | `View.section(name, title, children)` | Insert a heading with the local name `heading`. |
| Side by side when space permits | `View.grid(name, minimum, children)` | Fit equal columns at the minimum cell width. A single column can narrow further. Each row takes its tallest height. |
| Measured controls that wrap | `View.toolbar(name, children)` | Keep control names stable across line breaks. |
| Confirm and cancel | `View.actions(name, children)` | End-align and wrap buttons. Exactly one must use primary intent. Pass `.{ intent: .Secondary }` to Cancel. |
| Explicit fixed and flexible tracks | `View.row`, `View.column` | Set `length` for fixed space or distribute the remainder by `grow`. A column can measure nested stacks, grids and toolbars. |

Pass an optional style last. Stacks, grids and wrapping groups default to the current theme gap. Use `f.content_height(form, width, t)` to reserve a measured region when integrating with a custom canvas. Content can extend below the offered height. Supply a scroll region or a more compact design in that case.

Keep each `Field` and `Picker` in application state. Declare `View.field("query", app.query, "Search")` or `View.picker("region", app.region, "Region", "Find a region")` in the same tree as the buttons. Keep app keys unique across editors, picker triggers, search inputs and choices. The path resolves to the app key. In the event handler, deliver input to the picker and field before matching other actions. The open picker paints over later siblings of the same mount and owns their input scope. The [Archive log](../examples/console.blood) uses one grid, a searchable region picker, a filter and a detail pane. It stores the selected notice separately so a user can undo a review after the unread filter removes its row.

## Measure a title or duration

```blood
let fit = f.label(bounds, "3:27", .{ align: .End, role: .Caption }, t)
```

Use `f.fit_text` with the same arguments to measure without painting. Both return `TextFit`. The first line's `baseline` uses frame coordinates. `intrinsic` is the original single-line width of the measured paragraph. `bounds` covers the visible line boxes within the supplied rectangle. `lines` counts laid-out lines. Check `shortened` for clipping or ellipsis and `estimated` for fallback measurements.

- Use `View.heading` for section names, `View.text` for single-line values, `View.body` for wrapping prose and `View.caption` for secondary information. Each takes a local name, full string and optional style.
- Put `text: .{ align: .End, vertical: .Start, overflow: .Ellipsis }` inside the view style. The same `TextStyle` works directly with `f.label`. Both axes accept `.Start`, `.Center` and `.End`. Horizontal alignment uses physical edges.
- `.Ellipsis` keeps complete grapheme clusters before the mark. If the mark itself cannot fit, the visible line is empty. `.Wrap` honors explicit line endings and prefers spaces, then whole graphemes. The final line uses an ellipsis when more text remains. `.Clip` cuts at the rectangle. A keyed label retains the full accessible name in all three modes.

The desktop host queues candidate lines for native measurement and retries the layout up to eight times. For the same layout in a windowless test, call `salty.draw_measured(app,mut f,packet,time_ns)` inside `provide { salty.Graphics }`. It commits the frame without presenting it. Use the same fonts and provider when comparing measurements. Unsupported labels and new candidates after the last retry can still use estimates.

Pure `draw_at` and `Tape.run` rely on cached metrics, explicit inputs or estimates. Use `f.set_label_metrics` for deterministic width, line height and baseline, including the ellipsis and shortened candidates when those matter. `f.set_label_width` leaves vertical metrics estimated. Changing scale clears the cache. This implementation fits shaped strings in logical order. It covers simple line breaking and alignment, with language-specific hyphenation and bidirectional paragraph layout still open.

## Reproduce

Use BLOOD 0.0.26 in this checkout. The tests cover headless metrics, clipped captions, combining characters, emoji, mixed scripts, two densities and palettes, 360, 768 and 1280 DIP widths, doubled button measurements, popup focus and keyboard order.

```powershell
blood test tests/flow_tests.blood tests/picker_tests.blood examples/console.blood --engine native --release
```

For a Windows or Linux bitmap of the utility in both palettes, run the [offscreen driver](../tools/premium/offscreen.py) with BLOOD, LLVM and ffmpeg on PATH. Each click toggles Dark mode. At 360 DIPs the switch wraps to the second line. The region picker sits below it.

```powershell
python -B tools/premium/offscreen.py --app examples/console.blood --factory "console()" --scene desk --width 768 --height 500 --times-ms 0 10 450 --click 10 316 24
python -B tools/premium/offscreen.py --app examples/console.blood --factory "console()" --scene desk --width 360 --height 860 --times-ms 0 10 450 --click 10 30 75
```

[Layout source](../src/flow.blood) · [Text fitting](../src/typography.blood) · [Metrics](../src/label_metrics.blood) · [Headless tests](../tests/flow_tests.blood)
