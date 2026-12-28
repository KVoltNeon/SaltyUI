# Rune source inventory

[anomalyco/rune at 51fd90cb4d27dcfc0317040b0ed0053e9c358b75](https://github.com/anomalyco/rune/tree/51fd90cb4d27dcfc0317040b0ed0053e9c358b75) is the comparison target. The matrix covers the whole committed source archive, including tools and research packages. It records overlapping source evidence. An entry count does not measure parity.

## Reading the matrix

| Table | Source and meaning |
| --- | --- |
| [Packages](packages.tsv), [features](features.tsv) | Cargo package names and feature flags. There are 96 crate directories, 46 example packages, themes and auxiliary packages. |
| [Platforms](platforms.tsv) | Window systems, mobile hosts, browser and graphics backends. |
| [Builders](builders.tsv) | All 2,111 entries in Rune's published builder index, including generated methods for El, Cx, Tx, App and AppSpec. |
| [Widgets](widgets.tsv) | Publicly declared rune-kit and rune-kit-core components, configuration, methods and helper types. |
| [Public](public.tsv), [members](members.tsv), [exports](exports.tsv) | Other public declarations, visible members including enum variants, and individual re-export paths. |
| [Implementations](implementations.tsv), [macros](macros.tsv) | Trait and inherent implementations, plus item-level macro calls requiring expansion review. |
| [Internal](internal.tsv), [internal fields](internal-fields.tsv) | Private and restricted declarations and member data. Includes tests' helper functions and source mirrored between crates. |
| [Behaviors](behaviors.tsv) | 35,233 named test or benchmark declarations. Source links point to upstream cases, including example tests. |
| [Bindings](bindings.tsv) | Non-Rust host files, shader files and recognizable declaration lines. |
| [Changes](changes.tsv) | Unreleased change file names as review leads. Entries can describe historical fixes, reversions or proposals. Confirm in code before assigning a requirement. |

Each row has a deterministic ID derived from the kind, path, line and name. The source column links directly to a pinned file and line. The remaining columns record the current state, SaltyUI replacement, test or reproduction entry point, and outstanding work. A dash means no mapping. Missing is the default for unaudited items. Partial means a real subset exists. Implemented requires a complete mapped contract. Verified additionally requires reproducible evidence with scope and environment. A partial package does not confer any status on its individual members. Proposed SaltyUI improvements belong outside these upstream tables.

Visibility is syntactic. The parser does not evaluate the feature graph, prove reachability, resolve glob exports, or expand arbitrary macros. The separate builder index supplies generated entries only for the five named types. Rust error recovery occurred in [35 files](syntax-review.txt). Host-language symbols use line matching. Test names and release notes cannot capture all behavioral conditions, implicit invariants or cross-platform differences. The matrix remains a starting point for manual contract review.

## Review paths

- Follow the [switch example](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/examples/hello/src/main.rs#L13) through keyed elements, input, animation and the headless test. Compare [SaltyUI hello](../../examples/hello.blood).
- Check the [runtime frame](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-runtime/src/runtime/frame.rs#L1), [virtual row updates](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-runtime/src/runtime/virtual_list.rs#L1) and [idle memory policy](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-host/src/window/state/rest.rs#L1) separately. A working draw loop only covers part of this flow.
- Separate [text shaping, line breaking and atlas caching](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-text/src/lib.rs#L1) from editing, accessibility and clipboard transport. The [DirectX backend](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-gpu/src/dx12/mod.rs#L1) has its own resource, submission and recovery contracts.
- Check [kit components](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/lib.rs#L18) alongside their feature flags. Remaining companion work includes diagrams, rich markdown, charts, media, localization, syntax, notifications, preview, live scripting and performance tools.

## Reproduction

Python 3.14, Git 2.56 and the pinned parser wheels were used on Windows. These tools are only required for regenerating the inventory. Run from the SaltyUI root. Skip cloning if the checkout already contains the pinned object.

```powershell
$refs = '../SaltyUI-references'
$lock = Get-Content -Raw upstream.lock.json | ConvertFrom-Json
git -c core.longpaths=true clone --depth 1 --revision $lock.rune.rev https://github.com/anomalyco/rune.git "$refs/rune"
python -m pip install --target "$refs/index-deps" tree-sitter==0.27.0 tree-sitter-rust==0.24.2
$env:PYTHONPATH = "$refs/index-deps"
python tools/inventory/rune.py "$refs/rune" --check
```

The [generator](../../tools/inventory/rune.py) reads Git archive bytes at the pin, independent of local modifications. Update [the evidence file](../../tools/inventory/rune_evidence.tsv), then omit the check flag to regenerate. The tool rejects stale or duplicated evidence IDs.

## Notices

Rune is MIT licensed, copyright 2026 Anomaly. [LICENSE](LICENSE) retains the original text. [Third-party notices](THIRD_PARTY_NOTICES.md) reproduce Rune's notices with typographic separators normalized. Refer to the [pinned upstream notices](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/THIRD_PARTY_NOTICES.md#L1) for the exact source formatting and the locations of asset-specific terms. No Rune fonts, grammars, native bindings, cursor art or compiled shaders are bundled here.
