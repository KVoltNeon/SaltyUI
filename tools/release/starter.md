# SaltyUI desktop starter

Open a terminal in this folder. You need BLOOD 0.0.25 on PATH and the [native tools for your platform](https://github.com/KVoltNeon/SaltyUI#build-from-source). The photo counter uses a measured toolbar, an animated appearance switch and a searchable picker. Resize to see wrapping, reverse the switch mid-slide or type "coast" and press Enter. Its headless test uses a controlled clock.

~~~sh
blood run salty.blood -- offline
blood test
blood build desk.main -o counter.exe
~~~

Open counter.exe. On Linux and macOS change the output name to counter. Edit desk/main.blood to start your application.

## Compose a screen

Start with `salty.El`. Each function returns a layer you can put inside another layer. A button can contain a photo, a stack of text, a symbol or a custom arrangement of all three. This function returns a complete control.

~~~blood
priv fn action(id: u64, caption: str, move mark: salty.Icon) -> salty.El {
    salty.row().center().gap(8.0).padding(15.0,0.0).h(38.0)
        .radius(19.0).fill(0x21262bff).color(0xffffffff)
        .on_press(id,caption).hover_fill(0x363e46ff).press_scale(0.95)
        .child(salty.icon(move mark,17.0))
        .child(salty.text(caption).font(14.0,600))
}
~~~

In `Application.view`, return the result to the frame. In `event`, handle `.Activate` with `e.data.key == 41` for mouse, Enter, Space and assistive activation.

~~~blood
let _ = f.show(salty.col().pad(24.0).gap(18.0).fill(0xf9f8f4ff)
    .child(salty.row().gap(12.0)
        .child(salty.text("Collection").font(28.0,650).tracking(-0.8).grow())
        .child(action(41,"Import",salty.Icon.download())))
    .child(salty.image("assets/atlas/1.jpg").radius(18.0).grow()))
~~~

- `f.show(tree)` fills the window. `f.place(rect,tree)` fills a region in an existing drawing. Root dimensions come from this viewport. Both return a bool. A failed frame keeps the last good layout. Read `f.issue()` for duplicate keys and invalid embedded controls.
- `salty.row()` vertically centers its children. `salty.col()` stretches them to the available width. `salty.el()` overlays layers back to front. Use `.center()` or `.align(.End,.Center)` for intrinsic children. Use `.absolute(x,y)` inside a parent for a freely positioned child. Use `.w(w)`, `.h(h)`, `.size(w,h)`, `.pad(all)`, `.padding(x,y)` and `.gap(d)` in DIPs. `.grow()` and `salty.spacer()` share remaining main-axis space. Build lists with `items.push(move child)`. Chain temporary expressions directly.
- `salty.text(value).font(18.0,600,.Serif).line_height(28.0)` inherits ink. Other families are `.System` and `.Mono`. Tracking is in DIPs on a single line. Use `salty.control(salty.View.body("copy",value))` for wrapped paragraphs. Use this same bridge for sliders, fields, switches, pickers and measured toolbars. Give controls in rows an explicit width or grow share.
- `salty.icon(salty.Icon.search(),18.0)` takes its color from the parent. See `icons.builtins` in components.json for the complete set. Use `salty.Icon.outline(path)` or `salty.Icon.filled(path)` for custom 24-unit SVG paths. Layer gradients with `.gradient(top,bottom)`, use `.clip().radius(16.0)` around children, and add `.shadow(color,blur,y)` outside the clip.
- `.on_press(41,"Import")` gives any layer a stable numeric identity, hit area, focus ring, semantics and spring feedback. Add `.checked(on)` for a checkbox or switch. `.hover_scale(1.03)` zooms the paint. A child with `.group_opacity(0.0,1.0)` fades in over a hovered parent button. Use `.selected(on)`, `.disabled(off)` and meaningful names. Children without their own actions stay decorative.
- `.key(42)` automatically moves the layer and animates changes to its size, fill, radius, opacity, border color, scale and explicit ink. Use a unique positive u64 per layer. A button already has its key. Keep keys tied to items through sorting. Pick `.motion(.Snap)`, `.Settle`, `.Reflow`, `.Glide`, `.Morph`, `.Pop` or `.Drift`. Use `.motion(.Still)` when following a pointer, scrolling or driving a value from a timeline.
- `salty.symbol(43,on,salty.Icon.play(),salty.Icon.pause(),20.0)` morphs at the same optical center. A keyed, centered text layer rolls through short caption changes. `salty.page(44,tab,move content).grow()` dissolves between panels. Change the revision, keep the panel key. `.transition(45,photo_id)` does the same on any layer. For a custom painting, remember `let first = f.scene.len()` before drawing and call `f.transition_from(first,46,tab,rect)` afterwards. Set the fifth argument true for an opaque background. The new content owns input immediately. Replacing a panel at a different rectangle settles directly. Snapshots are bounded to 4096 commands, 8 MiB and four consecutive interruptions. Prefer stable keys for continuous changes.

See `elements` in components.json for signatures and `desk/main.blood` for working input and testing. Use direct drawing for custom artwork, plots or dense surfaces. All layers share the frame clock and reduced motion preference.

## Component catalog and recipes

Inspect [the seven bundled scenes](assets/atlas/README.md) and the image transition in `desk/main.blood`. Choose a subject and position the crop at compact and wide sizes. For an original illustration, `tidal_print` in `desk/recipes.blood` builds a two-ink print from scratch. Keep it in app state and reuse it with `f.pixels`. Large static assets are cheaper as local PNGs or JPEGs. Inspect `artwork.helpers` for the available methods.

`components.json` is generated from the shipped BLOOD signatures and validators for this exact starter package and is bound to the runtime SHA-256 digest in `salty.lock`. Inspect it for available `View` controls, required props and defaults, child rules, typed actions, motion roles, built-in icons, validation and platform limits, and runnable recipe pointers.

`desk/recipes.blood` contains runnable offline examples exercising the cataloged controls, typed actions, inspection snapshots and validation checks alongside `desk/main.blood`. Run `blood test` to verify both files against the installed package, and remove or replace `desk/recipes.blood` once your app no longer needs the reference examples.

Start with `reading_tools` for an animated screen. Keep the same control name across changes. A button already responds to quick clicks and animates its caption. Use `View.toolbar(...).reflow()` to move the neighbors with it. Use `View.icon_toggle` for two silhouettes and `Icon.play()` and `Icon.pause()` for playback.

For original artwork, draw between `f.begin_button` and `pose.finish(mut f)`. Use the returned hover and pressure values for the surface and `f.symbol` for a reversible glyph. Give a title its own type treatment with `.{ family: .Serif, size: 22.0, line_height: 32.0 }`. Compute `salty.contrast_ink` against the current opaque background during a theme transition.

See `motion.helpers` and `typography.helpers` in the catalog. Use `Frame.animated_label_width` for manual layout, `Frame.page_transition` for navigation with an outgoing passive page and `Frame.animate_rect_since` for one item moving between layouts. Check at least one interrupted transition and reduced motion with the controlled clock.

Start with `settings_form` in `desk/recipes.blood` for a settings screen.

- In `View.segmented`, bind each button with `.on(...)` and derive exactly one `selected` flag from app state. Tab enters the selected enabled button. Return `.Quiet` for unhandled key events so dispatch can send `.Activate` after an arrow key, Enter or Space. Read `f.action<SettingsIntent>(e)` on activation, update the selection and return `.Redraw`.
- In `View.form_field`, keep the `Picker` and `Field` in the app. Route events through `Picker.handle` first, then `Field.handle`, then button actions. See the picker match in `desk/main.blood`. The app validates input and sets `error` to replace `help`. The `required` flag labels the field.

## Manage the runtime

For a local checkout, use `blood run salty.blood -- local ../SaltyUI` before rebuilding. Run it again after editing the checkout. `blood run salty.blood -- sync` restores the locked version. Edit framework code in the checkout. The helper protects the generated salty folder against accidental replacement if you edit it directly.

Commit `salty.lock` and `salty.blood` with your app. The starter includes the pinned package in `.salty-cache` for offline builds. In a fresh clone, use `blood run salty.blood -- sync` to download the exact release via curl.

To change versions, choose a [published tag](https://github.com/KVoltNeon/SaltyUI/releases) and replace `TAG` in `blood run salty.blood -- update TAG`. Review the lock change and retest your app. See [updates and rollback](https://github.com/KVoltNeon/SaltyUI/blob/main/docs/updates.md). Native FFI runs trusted code. Review the source and lock before use.

The starter is licensed under MIT. Keep relevant licenses and runtime notices when distributing your app. See [attribution](https://github.com/KVoltNeon/SaltyUI/blob/main/NOTICE.md).
