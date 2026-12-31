# Source provenance and attribution

SaltyUI is an independent implementation released under the [MIT license](LICENSE). The upstream licenses below cover the identified third-party materials.

| Input | Revision and terms | Included material |
| --- | --- | --- |
| Rune | [51fd90cb](https://github.com/anomalyco/rune/tree/51fd90cb4d27dcfc0317040b0ed0053e9c358b75), MIT, copyright 2026 Anomaly | [License](inventory/rune/LICENSE), [third-party notices](inventory/rune/THIRD_PARTY_NOTICES.md), index of source locations |
| Rune design study | [4db55851](https://github.com/anomalyco/rune/tree/4db55851f18452a370df9d319540199819501983), MIT, copyright 2026 Anomaly | [Source comparison](docs/engineering/rune-study/README.md), [upstream license](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/LICENSE) and [notices](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/THIRD_PARTY_NOTICES.md). The neutral control colors and dimensions follow measurements of Rune Kit at this pin. |
| GPUI | [ae352876](https://github.com/zed-industries/gpui/tree/ae352876787d0f3ec39592b7ba8fc6186eb4700e), Apache 2.0 | [License](inventory/gpui/notices/LICENSE-APACHE), index and [attribution details](inventory/gpui/README.md) |
| Zed companion crates | [653d9b9f](https://github.com/zed-industries/zed/tree/653d9b9fb1201edc55902db5996e190e260f720c), includes Apache 2.0 and GPL 3.0 or later | [GPL text](inventory/gpui/notices/LICENSE-GPL), [Apache text](inventory/gpui/notices/LICENSE-APACHE), index of consumer surfaces |
| BLOOD | [0.0.27](https://github.com/anomalyco/blood/tree/635fdfc3b31d20361847ba01d5da6d3fd8193937) | [License](tools/toolchain/BLOOD-LICENSE), [runtime and third-party notices](https://github.com/anomalyco/blood/blob/635fdfc3b31d20361847ba01d5da6d3fd8193937/THIRD-PARTY-NOTICES.md), [Unicode terms](https://github.com/anomalyco/blood/blob/635fdfc3b31d20361847ba01d5da6d3fd8193937/UNICODE-LICENSE.txt) |

The starter includes [Inter Regular, Medium and SemiBold](assets/Inter.ttc) from [Rune's font assets at 4db55851](https://github.com/anomalyco/rune/tree/4db55851f18452a370df9d319540199819501983/crates/rune-text-fonts/assets). The TrueType collection stores the three original files in that order, adjusting only their table offsets to be relative to the collection. Sona retains [Inter Variable](assets/sona/README.md). Both ship under the [SIL Open Font License](assets/sona/Inter-LICENSE.txt), copyright 2016 The Inter Project Authors.

The [Windows graphics adapter](native/render_win.cpp) adapts glyph positioning, coverage and blending from Rune `4db55851`, copyright 2026 Anomaly, under the Rune MIT terms above. See [rune-text-raster](https://github.com/anomalyco/rune/tree/4db55851f18452a370df9d319540199819501983/crates/rune-text-raster/src) for pen rounding and the Windows coverage curve in `raster/windows.rs` and `raster/coretext_match.rs`, vertical hint selection in `raster/windfoil.rs` and quadratic box coverage in `outline/cover.rs` and `outline/fill.rs`. Premultiplied color rounding follows `rune-cpu-boot/src/blend.rs`. Translucent edges follow the coverage order in `rune-render-core/src/shaders/rect_fast.wgsl`.

The [element builders and timing presets](src/element.blood) adapt the public vocabulary of Rune's rune-el and the spring parameters in rune-motion/src/tokens.rs. The [Rune motion fixtures](tests/rune_parity_tests.blood) record samples of the upstream curves. The [GPUI geometry tests](tests/gpui_geometry_tests.blood) adapt three upstream cases to BLOOD and add independent comparisons. These inputs retain the respective MIT and Apache 2.0 terms above. Release archives include copies named RUNE-LICENSE and GPUI-LICENSE.

The 4db55851 study informed the [radio](src/radio.blood), [segmented](src/segmented.blood), [checkbox and switch](src/widgets.blood) metrics, [submenu pointer navigation](src/menu.blood) from rune-headless, [commit timing](src/animation.blood), and [multiline editing](src/text_area.blood). The [picker](src/picker.blood) and [multiple selection](src/multiselect.blood) adapt Rune's matching and chip interaction. Their small check and close paths and the [search field](src/field.blood) magnifier adapt `rune-kit-core/src/tokens/glyphs.rs`. The [caret](src/caret.blood) uses the mixed-direction check from `rune-kit-core/src/diff/view/edit.rs`, with cursor samples informed by `rune-text/src/layout/cursor_tests.rs`. Stock caret sizing and pixel placement follow `caret_vertical_span` and `caret_pixel_rect` in `rune-runtime/src/runtime/paint/state/scratch.rs`. Context-menu behavior follows `rune-runtime/src/runtime/input/secondary.rs`. These adaptations use the Rune MIT terms above, copyright 2026 Anomaly.

The reference sources, published example executables and external toolchains live outside the project. The optional comparison fixtures live under [benchmarks/fixtures](benchmarks/fixtures) and [tools/premium](tools/premium). The seven [Atlas images](assets/atlas) are original synthetic scenery generated for this demonstration and exported as JPEGs from a single contact sheet. The Atlas name, captions, icons and locations are illustrative. The same JPEGs feed all three examples. No upstream photographs or icon sets were imported. The production package links to host graphics and OS services. Platform packages and redistributable toolchains have their own terms. Check bundled runtime and asset terms for the exact distribution. The runtime TAR excludes font assets, grammars, music, sample media and Zed editor code.

## Locale data

The [plural rules](src/locale_plural.blood), [list joins](src/locale_list.blood) and [decimal symbols](src/locale_number.blood) adapt the CLDR data in Rune 4db55851, rune-i18n/src/cldr/{plurals,lists,numbers}.rs. Locale matching and catalog lookup follow rune-i18n, copyright 2026 Anomaly, under the MIT terms above.

UNICODE LICENSE V3 -- COPYRIGHT AND PERMISSION NOTICE
Copyright © 1991-2025 Unicode, Inc. All rights reserved.
Derived from Unicode CLDR (plural rules, wide list patterns and decimal symbols) (https://www.unicode.org/license.txt).

Permission is hereby granted, free of charge, to any person obtaining a copy
of data files and any associated documentation (the "Data Files") or software
and any associated documentation (the "Software") to deal in the Data Files
or Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, and/or sell copies of the Data
Files or Software, and to permit persons to whom the Data Files or Software
are furnished to do so, provided that either (a) this copyright and permission
notice appear with all copies of the Data Files or Software, or (b) this
copyright and permission notice appear in associated Documentation.

THE DATA FILES AND SOFTWARE ARE PROVIDED "AS IS", WITHOUT WARRANTY OF ANY
KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF
THIRD PARTY RIGHTS. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR HOLDERS INCLUDED
IN THIS NOTICE BE LIABLE FOR ANY CLAIM, OR ANY SPECIAL INDIRECT OR
CONSEQUENTIAL DAMAGES, OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE,
DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE
OF THE DATA FILES OR SOFTWARE.
