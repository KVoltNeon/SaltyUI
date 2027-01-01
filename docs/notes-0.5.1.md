# SaltyUI 0.5.1

[Windows demos, app and source](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.5.1/SaltyUI-v0.5.1.zip) · [Checksums](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.5.1/SHA256SUMS) · [Upgrade guide](https://github.com/KVoltNeon/SaltyUI/blob/v0.5.1/docs/migration.md#working-with-051)

SaltyUI 0.5.1 uses [BLOOD 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30). It adds keyboard focus handling for image previews, annotation rendering for media comparisons and folded row mapping for editor gutters.

## What changed

- `Frame.image_preview` focuses Close on opening, keeps Tab inside the preview and restores a live page control on dismissal. At higher zoom, the first Escape fits the image.
- `Frame.media_annotations` draws live strokes, frame ghosts and the eraser in single, two-up and split-wipe views. `MediaViewerState.handle` tracks drags outside the viewer, rolls back lost capture and handles focused undo and redo.
- `GutterPlan.uniform` accepts fold ranges and maps visible rows to source line numbers. Gutter selection includes the hidden lines of a collapsed header.

## Get started

Extract the ZIP to a writable directory. `Windows` contains 12 unsigned x64 demos. Keep their assets with the executables. `Framework` contains the sources, tests and guides. To build the starter, install BLOOD 0.0.30 and the [native build tools](https://github.com/KVoltNeon/SaltyUI/tree/v0.5.1#build-from-source), then run these commands in `App`.

~~~sh
blood run salty.blood -- offline
blood test
blood build desk.main -o counter.exe
~~~

For an existing app, commit your lock and set `toolchain: "0.0.30"` in the root `workspace.blood`. Test the app first. Then run `blood run salty.blood -- update v0.5.1`, review `salty.lock`, test again and rebuild. The updater uses the [framework TAR](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.5.1/SaltyUI-v0.5.1.tar). ARM64 builds on macOS need Apple Clang 17 or later. Linux ARM64 needs Clang 18 or later.

## Remaining work

This is an engineering preview. All 192 capabilities in the [Rune comparison](https://github.com/KVoltNeon/SaltyUI/blob/v0.5.1/docs/engineering/rune-parity.md) remain partial. Live editor fold controls, multiple carets, incremental highlighting, native pen input, assistive technology and exact rendering still need work. Mobile and web examples cover a limited set of interactions.
