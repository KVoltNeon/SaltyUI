# Source provenance and attribution

SaltyUI is an independent implementation released under the [MIT license](LICENSE). The upstream licenses below cover the identified third-party materials.

| Input | Revision and terms | Included material |
| --- | --- | --- |
| Rune | [51fd90cb](https://github.com/anomalyco/rune/tree/51fd90cb4d27dcfc0317040b0ed0053e9c358b75), MIT, copyright 2026 Anomaly | [License](inventory/rune/LICENSE), [third-party notices](inventory/rune/THIRD_PARTY_NOTICES.md), index of source locations |
| GPUI | [ae352876](https://github.com/zed-industries/gpui/tree/ae352876787d0f3ec39592b7ba8fc6186eb4700e), Apache 2.0 | [License](inventory/gpui/notices/LICENSE-APACHE), index and [attribution details](inventory/gpui/README.md) |
| Zed companion crates | [653d9b9f](https://github.com/zed-industries/zed/tree/653d9b9fb1201edc55902db5996e190e260f720c), includes Apache 2.0 and GPL 3.0 or later | [GPL text](inventory/gpui/notices/LICENSE-GPL), [Apache text](inventory/gpui/notices/LICENSE-APACHE), index of consumer surfaces |
| BLOOD | [0.0.25](https://github.com/anomalyco/blood/tree/427981f4d5a53da52eaa1f70b75170bd23c2de46) | [License](tools/toolchain/BLOOD-LICENSE), [runtime and third-party notices](https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/THIRD-PARTY-NOTICES.md), [Unicode terms](https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/UNICODE-LICENSE.txt) |

The [Rune motion fixtures](tests/rune_parity_tests.blood) record samples of the upstream curves. The [GPUI geometry tests](tests/gpui_geometry_tests.blood) adapt three upstream cases to BLOOD and add independent comparisons. These inputs retain the respective MIT and Apache 2.0 terms above. Release archives include copies named RUNE-LICENSE and GPUI-LICENSE.

The reference sources, published example executables and external toolchains live outside the project. The optional comparison fixtures live under [benchmarks/fixtures](benchmarks/fixtures) and [tools/premium](tools/premium). The seven [Atlas images](assets/atlas) are original synthetic scenery generated for this demonstration and exported as JPEGs from a single contact sheet. The Atlas name, captions, icons and locations are illustrative. The same JPEGs feed all three examples. No upstream photographs or icon sets were imported. The production package links to host graphics and OS services. Platform packages and redistributable toolchains have their own terms. Check bundled runtime and asset terms for the exact distribution. The framework does not ship upstream font sets, grammars, music, sample media or Zed editor code.
