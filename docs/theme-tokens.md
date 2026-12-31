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

## Computed box shadows

```blood
let css = "#00000024 0px 0px 0px 0.5px, #0000001a 0px 1px 1.5px 0px"
let layers = salty.box_shadows(css) { color => color }
```

Each `BoxShadow` carries a straight RGBA color, x and y offsets, blur, spread and an inset flag. The reader accepts computed hex colors in `#rgb`, `#rrggbb` and `#rrggbbaa` form with up to four finite lengths in pixels or plain numbers. Missing lengths default to zero. It splits top-level commas, skips absent or transparent source colors, and calls the supplied color transform once per retained layer in order. Pass computed values after resolving variables and color functions.

These are data for the component to consume. `El.shadow` takes one outer shadow with blur and vertical offset. It cannot represent every spread, horizontal offset, inset or stack returned by the parser.

The [tests](../tests/theme_tokens_tests.blood) use Rune 4db55851's OpenCode light and dark text, focus and field elevation values in sRGB blend mode. Product values live in the fixture. SaltyUI's neutral constructors do not depend on them.
