# Component theme tokens

Keep local colors and metrics in [WidgetTheme](../src/widgets.blood). When a component needs its own set of related values, give it a concrete token type and a function that derives those values from the current theme.

```blood
@derive(std.Json, salty.ThemeToken)
priv struct CardInk {
    priv text: u32
    priv focus: u32
}

priv fn card_ink(t: salty.WidgetTheme) -> CardInk {
    CardInk { text:t.text,focus:t.focus }
}

priv fn preview(dark: bool) -> CardInk {
    let theme = if dark { salty.WidgetTheme.dark() } else { salty.WidgetTheme.light() }
    let page = salty.ThemeTokens.new(theme)
    let sidebar = page.clone()
    assert sidebar.set(CardInk { text:0xfafafaff,focus:0xa2bcffff })
    sidebar.resolve(card_ink)
}
```

Pass the local tokens to the components that use them. Give existing controls `page.theme` or `sidebar.theme` as usual. Changing `theme` affects the next derived value. An explicit override stays in effect until replaced, removed with `sidebar.remove<CardInk>()`, or cleared with `sidebar.clear()`. Use `sidebar.get<CardInk>()` to inspect only an override. Calling `sidebar.merge(incoming)` replaces matching overrides, keeps unrelated ones and leaves the sidebar palette intact.

The type's qualified name is its key. Use concrete wrappers for generic token types. Values must support a JSON round trip. The map stores encoded values and reads return owned values. Resolve once per component build when sharing a result among children.

Use `page.with_ext(ink)` to create a child with an override in one step. It returns `.None` if the value cannot round-trip. Check `page.contains<CardInk>()` for an explicit entry without decoding it, or `page.is_empty()` to check for any overrides.

## Text scale

Choose the density and set custom metrics before calling `page.with_text_scale(1.5)`. Pass the returned scope's `theme` to controls. It scales the shared text sizes and row height while preserving spacing, corners and overrides. Each call sets an absolute scale. Positive finite inputs clamp to 0.5 through 3.0 and other inputs select 1.0.

For custom layout, use `scope.text_size(16.0)` for a glyph beside a line and `scope.text(style)` for an unscaled style's size, line height and tracking. Use `scope.caption()` for small text on a scaled 16-point line. Values read from `scope.theme` already include the scale. Explicit control dimensions and extension values remain the caller's responsibility.

Use `scope.button_metrics(.Regular)` or `scope.icon_button_metrics(.Regular)` when sizing a custom control. The five sizes run from `.Mini` to `.ExtraLarge`. Edit the unscaled entries in `scope.button` and `scope.icon_button` to customize them. Labelled buttons scale their height and icon together. Square buttons grow by the change in glyph size, preserving the surrounding space. Calling `scope.with_touch_controls(true)` sets a 44-point minimum on the returned scope's resolved button heights and square sizes. These tables require explicit use by the layout.

To reuse these tables in a window theme, call `kit_theme.with_metrics(scope)` before resolving `kit(env)`. This copies only the button and icon button tables. The window theme keeps its own palette, text scale, touch preference and component overrides. Applying the scale before or after copying the tables produces the same resolved dimensions.

## Computed box shadows

```blood
let css = "#00000024 0px 0px 0px 0.5px, #0000001a 0px 1px 1.5px 0px"
let layers = salty.box_shadows(css) { color => color }
let elevation = salty.Elevation.neutral(false).with_input(layers)
let paint = salty.shadow_layers(elevation.input())
```

Each `BoxShadow` carries a straight RGBA color, x and y offsets, blur, spread and an inset flag. The reader accepts computed hex colors in `#rgb`, `#rrggbb` and `#rrggbbaa` form with up to four lengths in pixels or plain numbers. Missing lengths default to zero. Like Rune, the reader preserves numeric slots for NaN and infinity. Reject nonfinite geometry before drawing. It splits top-level commas, skips absent or transparent source colors, and calls the supplied color transform once per retained layer in order. Pass computed values after resolving variables and color functions.

`Elevation.neutral(dark)` supplies the neutral stacks. Field shadows inherit `button_neutral` until you call `with_input`. Pass an empty list to clear them. You can store the resulting `Elevation` as a typed override. Keep lists in CSS order until painting. `shadow_layers` reverses the order and accepts an optional ring color that replaces the color of every zero-blur layer.

For a seeded palette, use `palette.elevation()` and `palette.shadow_layers(layers)`. Rings pick up the current `border_base` even if you changed it after obtaining the stack.

Components must consume these layers explicitly. `El.shadow` takes one outer shadow with blur and vertical offset. It cannot represent every spread, horizontal offset, inset or stack returned by the parser.

The [tests](../tests/theme_tokens_tests.blood) use Rune 4db55851's OpenCode light and dark text, focus and field elevation values in sRGB blend mode. Product values live in the fixture. SaltyUI's neutral constructors do not depend on them.
