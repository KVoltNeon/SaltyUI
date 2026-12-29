# Buttons with artwork

Keep the same button key when switching its icon between `Icon.play()` and `Icon.pause()`. The two shapes morph in place, including when the user reverses during playback. Update the action name at the same time. The theme's `motion.playback` curve controls the timing. For a custom transport, `f.playback_glyph(key, rect, playing, color)` draws just the glyph. Pair it with `f.control_target(key, rect, name)` and `f.focus_ring(key, rect)`. Handle `.Activate` once for that key.

Buttons default to `press_scale: 0.965` and `hover_scale: 1.0`. A click between paints still gives feedback. To keep a flat surface use `press_scale: 1.0`. Text, icons, artwork and background scale around the center. The hit region, accessible bounds, focus outline and neighboring controls stay put. Disabled controls and reduced motion use the resting size. Nonpositive or nonfinite factors are ignored.

For built-in button feedback on a custom surface, unwrap `f.begin_button(key, bounds, name, style)`. Use `pose.hover` and `pose.pressure` to draw the surface, then call `pose.finish(mut f)` exactly once. This takes care of semantics, hit testing, scaling and focus. Clamp spring values before using them as opacity. Keep clips balanced within the group.

For custom motion, call `f.control_target` once per live control. It pairs input and accessibility without painting. It returns false on a blank name, empty bounds or an occupied key and adds nothing. For a slider, use `f.control_target(key, bounds, name, .Slider, .{}, readout, .Some(hit))` and handle range changes in the app. An empty hit keeps the tab stop. A disabled control exposes only semantics.

Short button captions roll automatically on the same key. Use `View.toolbar(...).reflow()` so the neighbors follow the new width. For a custom label use `f.changing_label`. Use `View.icon_toggle` or `f.symbol(key, bounds, selected, a, b)` to morph compatible paths. Different path structures blend around a common center. A fill change on the same silhouette can use the selection pulse.

For captions that change width, call `let fit = f.animated_label_width(key, caption, .{ padding: 16.0, leading: 24.0 }, changed_ns)`. Padding is per side and leading includes the icon and its gap. Use `fit.width` for layout, target and sibling placement. Use `fit.text` for the natural text advance. Set size and weight to match the painted font. Minimum and maximum constrain every sampled outer width. The parent decides how to fit long captions. The default property is reserved for one measured width per key. Give the glyph the same input timestamp. See the [Copy test](../tests/render/animation_tests.blood) and [Sona](../examples/sona.blood).

Use one accessible name that describes the action. The icon inherits the resolved foreground, including the contrasting foreground on a primary button. Its default tooltip repeats the name. Supply the final `hint` argument for a shortcut or a longer explanation.

~~~blood
let transport = View.toolbar("bar", [
    View.icon_action("previous", "Previous", Icon.previous(), .{ intent: .Quiet }),
    View.icon_action("play", if playing { "Pause" } else { "Play" },
        if playing { Icon.pause() } else { Icon.play() }),
    View.icon_action("next", "Next", Icon.next(), .{ intent: .Quiet }),
    View.icon_toggle("save", if saved { "Unsave" } else { "Save" }, saved,
        Icon.heart(), Icon.heart_filled(), .{ intent: .Quiet, length: 38.0 }),
    View.icon_label("list", "Queue", Icon.queue(), .{ intent: .Secondary })
])
~~~

`icon_label` keeps the icon and moves the caption to a tooltip when the available width shrinks. `icon_toggle` takes both states and the app's selection flag. Mount starts at rest. A state change immediately swaps artwork and semantic selection. The pulse changes only the glyph size, reverses from the sampled pose and finishes immediately with reduced motion. Set `theme.motion.pulse` in seconds. Give a keyed action a local binding with `.on(Intent.Save(id))` and a window-unique logical ID with `.identified("save-$id")` when moving it between parents.

## One action for an entire row

~~~blood
let content = View.row("content", [
    View.artwork("cover", "assets/atlas/3.jpg", .{ length: 48.0, radius: 6.0 }),
    View.column("copy", [
        View.text("title", "Evergreen", .{ weight: 600 }),
        View.caption("artist", "Mori")
    ]),
    View.badge("time", "3:08", .{ length: 54.0 })
], .{ gap: 8.0, padding: 6.0 })
let track = View.visual_button("track", "Play Evergreen by Mori", move content,
    .{ length: 60.0, intent: .Quiet })
~~~

The parent owns the accessible name, selected state, hit area, focus ring and activation. Keep the name synchronized with the visible content. Put independent controls beside it using `View.row`. A nested action fails validation. Visual content can contain text, glyphs, artwork, badges, spacing and layout containers. It clips to the pressed content area. The inherited ink applies to text and glyphs. A badge supplies its own background and foreground pair.

Direct buttons take a numeric key and rectangle in place of the local name. For example, the [Atlas card](../examples/atlas.blood) uses `Frame.icon_toggle` with a 38 DIP square, an app-specific palette and the same pair of hearts. Direct registration returns a boolean. Dispatch sends one `.Activate` event to the parent key. Use `Frame.visual_button` with an ordinary visual child, or draw a decorative icon with `Frame.glyph`.

## Use the app's paths

Check for supplied assets first. `Icon.new(path, options)` parses the supported SVG path commands once into owned geometry. Reuse the value for repeated rows. `Icon.valid()` checks syntax, geometry and paint settings. Mounting a bad icon fails validation. The original `Frame.icon`, `icon_button` and `button_with_icon` path APIs remain available.

~~~blood
let mark = Icon.new("M0 0 L32 8 L0 16 Z", .{
    view_box: Rect.new(0.0, 0.0, 32.0, 16.0),
    fill: true, stroke: 1.5, size: 24.0, offset_x: 0.04, color: .Foreground
})
~~~

The view box fits uniformly into a centered square. Stroke width and optional size use DIPs. A zero size follows the theme. Optical offsets use fractions of the square from -0.5 to 0.5. A narrow target limits the glyph. Fill and stroke share the resolved color. Choose `.Foreground`, `.Muted`, `.Accent`, `.Danger` or `.Custom(ink)`. Disabled ink takes precedence over all roles. `Icon.filled(path)` and `Icon.outline(path)` are convenience constructors for 24-unit art.

## Values between paints

Use `f.change_from` when a slider, checkbox or switch can receive multiple edits between paints. Supply the same message used by `.on(...)` and the latest value accepted by the app. For example, route Vesper's slider before checking global keyboard shortcuts.

~~~blood
if f.change_from(e,Intent.Seek(app.current),.Range(app.elapsed.to_f32())) is .Some(edit) && edit.change is .Range(value) {
    app.elapsed = value.to_u64()
    return .Redraw
}
~~~

For a checkbox, pass `f.change_from(e,Intent.Pin,.Checked(app.pinned))`. Include the item ID in the message for repeated controls. The committed frame supplies focus, capture, geometry and enabled state. A repeated drag to the same value or a step past a limit returns `.None`. Reject an edit by keeping the old model value. The next event will use that value. Use `f.change<Intent>(e)` to propose edits from the last painted values. See the [binding tests](../tests/binding_tests.blood) for both paths.

## Library example

[The Vesper example](../examples/library.blood) uses the Atlas project's [original local artwork](atlas.md) and a silent transport model. The narrow layout moves Save into the masthead. Activate any part of a track to select it, press K to toggle the transport, or use Tab and Space on each control. The queue button and Escape close the list. The sun or moon switches palettes. Choose Saved and remove the last heart to see the empty state. F2, F3 and F4 show loading, failure and the loaded fixture. Retry transitions through loading. The app owns its clock for elapsed seconds. The controls own their animation clocks.

Focus Position to seek with the arrow keys in one-second steps or Page Up and Page Down in ten-second steps. Home and End jump to the track boundaries.

The [cover](../src/button_content.blood) uses `View.poster` to compose a local image and decorative overlay. To restyle the example, change the color tokens, corner radius and motion in `ink`, the title scale in `player` and row spacing in `track`. Artwork and track names live with the app.

~~~powershell
blood test examples/library.blood
blood build salty.library.main --release -o build/library.exe
python -B tools/premium/offscreen.py --app examples/library.blood --factory 'Library {}' --width 360 --height 800 --scene vesper-closed --times-ms 0 18 98 250 600 --click 18 323 420
~~~

Run from the checkout root. The Windows offscreen command uses FFmpeg and BLOOD on PATH. The third captured frame shows the exiting tracks while the transport retains its original geometry. Use `--factory 'Library { light: true, playing: true }'` to compare a paused triangle and playing bars at the same window size.

## Design comparisons and reproduction

The heart reuses Atlas's original cubic silhouette in stroked and filled states. The other transport paths are original. The play triangle has its mass shifted right. The two pause bars share its optical axis. Previous and Next use mirrored stroked contours with a separate end bar.

The pinned Rune comparison covers [button content and state](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/actions.rs#L294-L332) and [centering an icon in a rectangular target](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/actions/icon_button_tests.rs#L608-L622). SaltyUI's shared face and registration live in [widgets](../src/widgets.blood). The [content constructors](../src/button_content.blood) and [icon values](../src/icons.blood) use the existing scene and path protocol.

On Windows x64, run the window-free checks with BLOOD 0.0.26 and LLVM on PATH.

~~~powershell
blood test tests/services/button_content_tests.blood tests/design_tests.blood tests/services/widgets_tests.blood examples/atlas.blood
~~~

The checks exercise geometry, paint commands, accessible state and event counts. They sample interrupted motion at 60 and 120 Hz with a controlled clock. Native pixels, monitor timing and screen reader interaction require separate review.
