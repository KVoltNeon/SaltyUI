# GPUI and Zed inventory

[Zed's workspace manifest](https://github.com/zed-industries/zed/blob/653d9b9fb1201edc55902db5996e190e260f720c/Cargo.toml#L505-L515)
selects [GPUI](https://github.com/zed-industries/gpui/tree/ae352876787d0f3ec39592b7ba8fc6186eb4700e)
from a separate repository. Use the pair in [upstream.lock.json](../../upstream.lock.json)
for reference builds.

## Reading the matrix

The `gpui-*.tsv.xz` tables cover all Rust files in GPUI's 21 workspace crates, including
internal declarations, test cases, benchmarks, examples, shader entry points, Cargo feature
flags and explicit targets. The web gallery and website counter have independent manifests.
The index also includes guide headings, visual scenes and native event dispatch.

The `zed-*.tsv.xz` tables cover 19 consumer-side crates. They include the Tokio bridge,
UI primitives and widgets, component previews, themes, menus, input, prompts, inspector,
latency displays, markdown, picker and workspace. They include application-specific details
for traceability. They do not define a new dependency or a requirement to reproduce the
editor. The exact list is in [the generator](../../tools/inventory/gpui.py).

Each ID combines repository, path, line and item kind with a sequence number for ties.
The source column links to that precise upstream revision. Visibility reflects declarations,
including inherited trait and enum visibility. The **missing** state is the conservative
default until someone maps a BLOOD counterpart. **partial** records a known subset.
**implemented** requires the complete mapped behavior. **verified** requires reproducible
evidence on the relevant target. A test row names an upstream case that still needs to be
ported. Product ideas belong outside the upstream tables.

Initial extraction found 27,880 GPUI rows and 11,539 Zed rows. These counts include
source files and overlapping declarations. They cannot be used as a parity percentage.
For example, start a virtualization audit with [uniform list](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/uniform_list.rs#L19),
[variable list](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/list.rs#L1)
and the [10,000-row example](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/examples/data_table.rs#L15).

## Reproduction

Use Git 2.56 or another version supporting `clone --revision` and Python 3.14.
The parser dependencies are for regenerating this index only. From the SaltyUI root,
use a fresh reference directory or reuse clean checkouts at the same revisions.

```powershell
$refs = '../SaltyUI-references'
$lock = Get-Content -Raw upstream.lock.json | ConvertFrom-Json
git clone --depth 1 --revision $lock.gpui.rev https://github.com/zed-industries/gpui.git "$refs/gpui"
git clone --depth 1 --filter=blob:none --sparse --revision $lock.zed.rev https://github.com/zed-industries/zed.git "$refs/zed"
git -C "$refs/zed" sparse-checkout set crates/component crates/component_preview crates/gpui_tokio crates/input_latency_ui crates/inspector_ui crates/markdown crates/menu crates/miniprofiler_ui crates/picker crates/picker_preview crates/platform_title_bar crates/syntax_theme crates/theme crates/theme_settings crates/ui crates/ui_input crates/ui_macros crates/ui_prompt crates/workspace
python -m pip install --target "$refs/index-deps" tree-sitter==0.27.0 tree-sitter-rust==0.24.2
$env:PYTHONPATH = "$refs/index-deps"
python tools/inventory/gpui.py $refs --check
```

Omit `--check` to regenerate. Record reviewed mappings in [gpui_evidence.tsv](../../tools/inventory/gpui_evidence.tsv) with columns
`id`, `status`, `replacement`, `tests`, `gaps`. Regeneration checks for stale IDs.
Keep test names, platform and method scope explicit.

## Known limits

* This is a source index across configurations. It does not resolve the complete exported
  API after conditional compilation, glob imports, derives, tuple fields or arbitrary macro
  expansion. The utility-method loops in `gpui_macros/src/styles.rs` are separately modeled,
  including valid auto sizes and negated values. Check generated names against Rust metadata
  before considering those APIs complete.
* Twelve `parse-gap` rows mark grammar recovery. Five are the lifetime-first trait object
  type in the platform `run` callback and its implementations. The other seven are
  attributes in [window option destructuring](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/window.rs#L1878)
  and [element state destructuring](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/window.rs#L5076).
  They need checking against compiler output.
* Source names alone cannot characterize every branch, timing guarantee, fallback,
  platform difference or interaction. Review test bodies and guide sections, add behavior
  mappings, and replay equivalent traces. JavaScript helpers are indexed by file. Shader
  functions are pattern matched. Documentation prose, binary assets and unrelated Zed
  application crates are outside the declaration scan.
* Platform selection includes Windows, macOS, iOS, Linux, FreeBSD and browser WASM.
  Check X11 and Wayland separately. Headless support varies by target. The [visual
  catalog](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui_visual_tests/README.md#L1)
  specifies real Metal, D3D11 and wgpu comparisons at four scales on light and dark backdrops.

## Attribution

GPUI and Zed are maintained by Zed Industries and contributors. The GPUI workspace and
Zed's `gpui_tokio` declare [Apache-2.0](notices/LICENSE-APACHE). The other indexed
Zed companion crates declare [GPL-3.0-or-later](notices/LICENSE-GPL). The separate
browser gallery contains a LICENSE-APACHE link without a manifest license field.
Both upstream root license texts are preserved unchanged. No standalone NOTICE file
was found in the indexed crates. References here are names and source locations.
Keep third-party assets separate, including the [Lucide icon](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/examples/image/color.svg.LICENSE),
[IBM Plex](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/assets/fonts/ibm-plex-sans/license.txt),
[Lilex](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/assets/fonts/lilex/OFL.txt)
and [Noto visual test fonts](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui_visual_tests/fonts/noto/OFL.txt).
