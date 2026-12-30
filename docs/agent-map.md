# Agent routing map

Start here to locate the smallest relevant files, contracts, tests, demos, and validation commands for any task. For open priorities and current milestone status, read [BOARD.md](../BOARD.md). For verified host observations, read [docs/validation.md](validation.md).

## Context-budget rules and targeted lookups

Do **not** load these directories or generated files into context unless a task explicitly asks to edit or audit them:

- `inventory/**/*.tsv` (>100 MB total) and `inventory/README.md` (80 KB generated summary).
- `build/` (untracked binaries, ZIP/TAR archives such as `build/normalized/SaltyUI-Starter-v0.1.0.zip` that pollute naive recursive searches).
- `benchmarks/*.json` (raw trial JSON, 11-50 KB each) and `mobile/out/` (generated LLVM IR and object shards).
- `tools/premium/rune/`, `tools/premium/gpui/`, `tools/comparison/rune/`, `tools/comparison/gpui/`, and `benchmarks/fixtures/` (optional upstream Rust comparison harnesses, not framework source).

Use targeted lookups instead of recursive directory scans:

```powershell
# Search upstream Rune/GPUI parity tables without loading TSVs:
python -B tools/inventory/report.py --find uniform_list --limit 10
python -B tools/inventory/report.py --find RowHeights --limit 10
python -B tools/inventory/report.py --find ImageCache --limit 10

# Inspect BLOOD outlines, signatures, and callers without reading whole files:
blood map src/ --outline
blood show --sig salty.RowHeights
blood show --callers salty.Frame.image

# Scoped text search (never recursive Get-ChildItem across the repo root, and avoid unsliced tools/premium/ which includes Rust harnesses):
git grep -n "<pattern>" -- src/ native/ tests/
git grep -n "<pattern>" -- ':!inventory/' ':!benchmarks/' ':!tools/premium/rune/' ':!tools/premium/gpui/' ':!tools/comparison/'
```

## Task-to-source routing table

For the 0.5.0 authoring APIs see [authoring.md](authoring.md), [migration.md](migration.md), [controls.md](controls.md), [flow.md](flow.md), [edits.md](edits.md), [ai-ui.md](ai-ui.md), and [ai-ui-probes.md](ai-ui-probes.md). For earlier 0.3.0 control and motion evidence see [refinement evidence](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/refinement-0.3.md). The [window-free wheel replay](../tools/premium/headless_wheel.py) and [offscreen Windows and Linux renderer](../tools/premium/offscreen.py) are separate from the live desktop harnesses. Consult [wheel latency](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/wheel-latency.md) before comparing builds.

| Task or subsystem | BLOOD source | Native binding | Public contract | Tests and probes | Demos | Focused check |
| --- | --- | --- | --- | --- | --- | --- |
| Typed El controls, forms and responsive layout | `src/controls.blood`, `src/element_layout.blood` | None | [authoring.md](authoring.md) | `tests/element_controls_tests.blood` | Preferences, Library, Console, Editor, Gallery | `blood test tests/element_controls_tests.blood` |
| Composed elements, named actions, disclosure, reflow and replacement input | `src/element.blood`, `src/element_layout.blood`, `src/element_paint.blood`, `src/animation.blood`, `src/replacement.blood` | Shared scene renderer | [Authoring](authoring.md), [Drawers](motion.md#open-a-drawer) | `tests/element_tests.blood`, `tests/element_authoring_tests.blood`, `tests/element_action_tests.blood`, `tests/element_motion_tests.blood`, `tests/element_presence_tests.blood` | `tests/consumer/starter.blood.in`, `tests/consumer/recipes.blood.in` | `python -B tools/check_changed.py --paths src/element.blood --run` |
| App loop, `Frame` (`set_background`, `request_focus`), `dispatch`, modals, timers, `Commands` | `src/app.blood`, `src/effects.blood`, `src/window.blood` | `native/window.h`, `native/window_win.cpp` (single-deadline `CreateWaitableTimerExW` in `sui_next`, `WM_SYSCHAR`), `native/desktop_linux.c`, `native/desktop_mac.m` | [api.md](api.md) | `tests/dispatch_tests.blood`, `tests/replay_tests.blood`, `tests/services/ime.ps1` (`WM_SYSCHAR`, timer wait) | `examples/hello.blood`, `examples/fairness.blood`, `examples/workspace.blood`, `examples/probe.blood` | `blood test` (shared core; full suite) |
| Authoring core: typed actions (`View.on`, `Frame.action`, `Frame.change`), `.identified`, pre-commit `View.issue`/`Frame.issue`, transactional rollback, named `Frame.transition`/`View.reveal`, `UiSnapshot`, `interact`, `recheck_hover` | `src/actions.blood`, `src/view_check.blood`, `src/transaction.blood`, `src/transitions.blood`, `src/inspection.blood`, `src/interaction.blood` | None (reuses `Frame`, `Scene`, `AccessibilityTree`) | [authoring.md](authoring.md), [migration.md](migration.md), [ai-ui.md](ai-ui.md), [ai-ui-probes.md](ai-ui-probes.md) | `tests/authoring_tests.blood`, `tests/view_tests.blood`, `tests/dispatch_tests.blood`, `tests/render/animation_tests.blood`, `tests/consumer/recipes.blood.in` | `examples/console.blood`, `examples/library.blood` | `blood test tests/authoring_tests.blood tests/view_tests.blood tests/dispatch_tests.blood tests/render/animation_tests.blood` (`python -B tools/check_changed.py --paths src/actions.blood --run`) |
| Composable buttons (`visual_button`, `icon_action`, `icon_label`, `icon_toggle`, `poster`, `artwork`, `glyph`, `badge`) and validated `Icon` values | `src/button_content.blood`, `src/icons.blood`, `src/widgets.blood`, `src/premium.blood` | Indirect via `Scene` vector/image path protocol | [controls.md](controls.md), [authoring.md](authoring.md) | `tests/services/button_content_tests.blood`, `tests/design_tests.blood`, `examples/atlas.blood`, `examples/library.blood` | `examples/atlas.blood`, `examples/console.blood`, `examples/library.blood` | `blood test tests/services/button_content_tests.blood tests/design_tests.blood examples/atlas.blood examples/library.blood` (`python -B tools/check_changed.py --paths src/icons.blood --run`) |
| Number fields, single and interval sliders | `src/number_field.blood`, `src/widgets.blood`, `src/range_slider.blood` | Existing field and slider hosts | [Controls](controls.md#editable-numbers) | `tests/number_field_tests.blood`, `tests/slider_tests.blood`, `tests/range_slider_tests.blood` | Mixer and interval recipes | `blood test tests/number_field_tests.blood tests/range_slider_tests.blood` |
| Virtual tables and trees | `src/table.blood`, `src/tree.blood`, `src/element_scroll.blood` | Existing scroll host | [Rows](element-scroll.md#tables-and-trees) | `tests/table_tests.blood`, `tests/tree_tests.blood` | Outline and table recipe | `blood test tests/table_tests.blood tests/tree_tests.blood` |
| Calendar, date, time and color | `src/calendar.blood`, `src/date_time.blood`, `src/date_labels.blood`, `src/date_field.blood`, `src/color_picker.blood` | Existing accessibility and field hosts | [Pickers](pickers.md#dates-times-and-colors) | `tests/date_time_tests.blood`, `tests/calendar_tests.blood`, `tests/date_field_tests.blood`, `tests/color_picker_tests.blood` | Schedule recipe | `blood test tests/calendar_tests.blood tests/date_field_tests.blood tests/color_picker_tests.blood` |
| Menu bars, context menus, commands, submenus and choice navigation | `src/menubar.blood`, `src/menu.blood`, `src/picker.blood`, `src/multiselect.blood`, `src/popup.blood` | Existing popup and focus handling, menu key on the desktop | [Pickers](pickers.md) | `tests/menubar_tests.blood`, `tests/menu_tests.blood`, `tests/picker_tests.blood`, `tests/multiselect_tests.blood` | `examples/gallery.blood` (picker) | `blood test tests/menubar_tests.blood tests/menu_tests.blood tests/picker_tests.blood tests/multiselect_tests.blood` |
| Flow containers (`View.stack`, `section`, `grid`, `actions`, `field`, `picker`) and text fitting (`Frame.label`, `fit_text`, `TextFit`) | `src/flow.blood`, `src/typography.blood`, `src/label_metrics.blood` | Existing `Graphics` text measurement | [flow.md](flow.md), [authoring.md](authoring.md) | `tests/flow_tests.blood`, `tests/design_tests.blood`, `examples/console.blood` | `examples/console.blood`, `examples/library.blood` | `blood test tests/flow_tests.blood tests/design_tests.blood examples/console.blood` (`python -B tools/check_changed.py --paths src/flow.blood --run`) |
| Settings forms, radio groups, arrow navigation and reveal sizing | `src/radio.blood`, `src/segmented.blood`, `src/app.blood`, `src/form_field.blood`, `src/flow.blood`, `src/transitions.blood` | Existing input and accessibility providers | [Segmented](segmented.md), [Form field](form-field.md), [Reflow](reflow.md), [Event routing](authoring.md#build-a-settings-form) | `tests/segmented_tests.blood`, `tests/form_field_tests.blood`, `tests/reflow_tests.blood`, `tests/consumer/recipes.blood.in` | [Reading preferences](../examples/preferences.blood), [Vesper](../examples/library.blood) | `blood test tests/segmented_tests.blood tests/form_field_tests.blood tests/reflow_tests.blood examples/preferences.blood` |
| Bounded runtime tree edits (`EditSurface`, `EditBatch`, `ViewEdit`, `allow_button`) | `src/edits.blood` | None | [edits.md](edits.md), [authoring.md](authoring.md) | `tests/edits_tests.blood`, `tests/authoring_tests.blood` | None | `blood test tests/edits_tests.blood tests/authoring_tests.blood` (`python -B tools/check_changed.py --paths src/edits.blood --run`) |
| Offscreen Windows and Linux bitmap preview, contact strips and motion checks | `tools/premium/offscreen.py`, `tools/premium/scene.blood.in`, `tools/premium/reveal.blood.in` | `tools/premium/bitmap.cpp.in` (links `native/render_win.cpp` + `native/premium_win.inc` against WIC bitmap) or `native/desktop_linux.c` (Cairo) | [authoring.md](authoring.md#preview), [validation.md](validation.md#replay-a-packaged-application-on-windows-or-linux) | `tests/tools/test_offscreen.py` | `examples/console.blood`, `examples/library.blood`, `examples/gallery.blood`, `examples/atlas.blood` | `python -B -m unittest discover -s tests/tools -p test_*.py -v` (+ `python -B tools/premium/offscreen.py --app tools/premium/reveal.blood.in --scene reveal --width 280 --height 80 --times-ms 0 16 56 96 136 176 216 316 --click 16 35 32 --watch 42` on Windows) |
| Windowless quick-perf developer feedback (allocations/wakes at rest, frame motion, scroll scaling, picker profile) | `tools/premium/quick.py`, `benchmarks/picker_profile.blood` | None (windowless; optional `--with-offscreen` uses Windows WIC renderer) | [quick-perf.md](quick-perf.md) | `tests/tools/test_quick.py` | N/A | `python -B -m unittest tests/tools/test_quick.py -v` and `python -B tools/premium/quick.py --plan` |
| Vector drawing, ramps, transforms, morphs | `src/path.blood`, `src/premium.blood` | `native/path_stream.h`, `native/premium_*.inc`, `web/canvas.mjs` | [Prism](prism.md), [paint](premium-api.md) | `tests/render/path_tests.blood`, `tests/premium_tests.blood`, `tools/prism.py` | `examples/prism.blood` | `python -B tools/check_changed.py --paths src/path.blood --run` |
| Timeline, stagger, keyframes, color interpolation | `src/timeline.blood` | None | [motion](motion.md) | `tests/render/timeline_tests.blood` | `examples/prism.blood` | `blood test tests/render/timeline_tests.blood --engine native --release` |
| Keyed targets, frame deadlines and reduced motion | `src/animation.blood`, `src/effects.blood`, `src/replay.blood` | `sui_reduced_motion`, `sui_refresh_hz` in desktop providers | [motion](motion.md) | `tests/render/animation_tests.blood`, [upstream fixture](../tools/comparison/animation/README.md) | Gallery and Atlas | `blood test tests/render/animation_tests.blood` |
| Tab strips, measured toolbars, read-only wrapping, feedback and status | `src/tabs.blood`, `src/view.blood`, `src/label_metrics.blood`, `src/feedback.blood`, `src/surfaces.blood` | Existing Graphics metrics | [view](view.md) | `tests/design_tests.blood` | Gallery, Workspace and Editor | `blood test tests/design_tests.blood` |
| Track sizing, responsive grids, wrapping, popovers | `src/composition.blood` | None | [layout](layout.md) | `tests/layout/composition_tests.blood` | `examples/prism.blood` | `blood test tests/layout/composition_tests.blood --engine native --release` |
| Shaped caret and IME anchor | `src/caret.blood`, `src/render.blood` | `native/window.h`, desktop text backends | [IME](ime.md) | `tests/editor_caret_tests.blood`, `tests/services/ime.ps1` | `examples/editor.blood` | `blood test tests/render/caret_tests.blood` |
| Scene, Direct2D/DirectWrite text, shared 256-entry LRU label cache, adaptive hardware handoff | `src/render.blood` (`Graphics`, `Scene`, `measure_text`, `text_hit`) | `native/render_win.cpp` (`Surface`, `Label[labelSlots]`, `applyHardware`, `prepareHardware`, `sui_render_release`, `sui_render_invalidate_text`), `native/desktop_linux.c`, `native/desktop_mac.m` | [render.md](render.md) | `tests/render/render_tests.blood`, `tools/premium/lifetime.py` | `examples/probe.blood`, `examples/atlas.blood` | `blood test tests/render/render_tests.blood` (+ `tools/premium/lifetime.py` on Windows GUI) |
| Images, WIC cache & 96 MiB LRU eviction, SVG paths, gradients, shadows | `src/premium.blood` (`Frame.image`, `gradient`, `shadow`, `vector`, `icon`), `src/render.blood` (`Graphics.premium = "sui_render_premium"`, `PaintCommand.Premium`, `Scene.present`), `package.blood` (`sui_*`, `windowscodecs`) | `native/premium_win.inc` (`#include`d by `native/render_win.cpp`; `imageBudget`, dynamic `ImageCache` 32..1024 entries, `FindFirstChangeNotificationW` watches, `findImage`, `discardImage`, `uploadImage`, `sui_premium_reset_bitmaps`, `sui_premium_release`), `native/path_stream.h`, `native/premium_linux.inc`, `native/premium_mac.inc` | [premium-api.md](premium-api.md), [atlas.md](atlas.md) | `tests/premium_tests.blood` (display-list), staged probe `tests/premium/verify.py` (`paint_probe.blood.in`, `cache_probe.blood.in` covering >96 MiB eviction, 48-image cache, overwrite reload, minimize+restore, `windows.py`, `profile.blood.in`), `tools/premium/interaction.py` | `examples/atlas.blood`, `examples/probe.blood` | `blood test tests/premium_tests.blood` (+ `tests/premium/verify.py --compiler $blood --mode pixels`) |
| Motion, springs, cubic Bezier easing, reduced motion | `src/motion.blood` | None | [motion.md](motion.md) | `tests/render/motion_tests.blood`, `tests/motion_showcase_tests.blood`, `tests/rune_parity_tests.blood` | `examples/motion.blood`, `examples/gallery.blood` | `blood test tests/render/motion_tests.blood tests/motion_showcase_tests.blood tests/rune_parity_tests.blood` |
| Geometry (`Rect`, `Point`) and GPUI bounds parity | `src/geometry.blood` | None | [layout.md](layout.md), [gpui README](../tools/comparison/gpui/README.md) | `tests/geometry_tests.blood`, `tests/gpui_geometry_tests.blood` | All demos | `blood test tests/geometry_tests.blood tests/gpui_geometry_tests.blood` |
| Fixed layout, `flex_row`/`flex_column`, `grid_cell`, `scroll_axis`, `visible_rows_at` | `src/layout.blood` | None | [layout.md](layout.md) | `tests/layout/layout_tests.blood` | `examples/data.blood` | `blood test tests/layout/layout_tests.blood` |
| Measured scrolling columns (`El.scroll`, `Scroll`, `Frame.scroll_info`) | `src/element_scroll.blood`, `src/element_layout.blood`, `src/app.blood` | None | [element-scroll.md](element-scroll.md) | `tests/element_scroll_tests.blood` | [Notes](element-scroll.md) | `blood test tests/element_scroll_tests.blood --engine vm` |
| Variable-height lists and scroll anchoring (`RowHeights`: `from_heights`, `splice`, `reorder`; `RowAnchor.remap`; `AnchorMode`) | `src/row_heights.blood` (uses `RowRange`, `positive_size`, `padded_rows` from `src/layout.blood`) | None | [row_heights.md](row_heights.md) | `tests/layout/row_heights_tests.blood` (anchoring, splice, reorder, collapsed rows, linear scan, 1M rows) | [row_heights.md](row_heights.md) | `blood test tests/layout/row_heights_tests.blood --engine native --release` |
| Input tree, focus order, pointer drag, single-key routing | `src/input.blood` | `native/window_win.cpp` (Win32 input/capture) | [layout.md](layout.md) | `tests/layout/input_tests.blood` | `examples/workspace.blood`, `examples/atlas.blood` | `blood test tests/layout/input_tests.blood` |
| Keymap chords, timeouts, IME, replay, keycaps and shortcut capture | `src/keymap.blood`, `src/shortcut.blood` | Desktop key events | [keymap.md](keymap.md) | `tests/keymap_tests.blood`, `tests/shortcut_tests.blood` | [keymap.md](keymap.md) | `blood test tests/keymap_tests.blood tests/shortcut_tests.blood` |
| Text `Document`, grapheme editing, undo/redo, clipboard edits, IME | `src/document.blood`, `src/find.blood` | `native/window_win.cpp` (`WM_CHAR`, `WM_SYSCHAR`, `WM_IME_*`, UTF-16 surrogates, `CreateWaitableTimerExW` in `sui_next`), `native/render_win.cpp` (`sui_render_hit`, `sui_render_mark`) | [api.md](api.md), [ime.md](ime.md) | `tests/document_tests.blood`, `tests/navigation_tests.blood`, `tests/clipboard_tests.blood`, `tests/services/ime.ps1` | `examples/editor.blood` | `blood test tests/document_tests.blood tests/navigation_tests.blood tests/clipboard_tests.blood` (+ `.\tests\services\ime.ps1`) |
| Single and multiline fields, selection lists, popup routing, dialogs and anchored menus | `src/field.blood`, `src/document.blood`, `src/text_area.blood`, `src/picker.blood`, `src/multiselect.blood`, `src/popup.blood`, `src/app.blood`, `src/services.blood` | Existing text, input and semantic providers | [Pickers](pickers.md), [IME](ime.md) | `tests/text_area_tests.blood`, `tests/picker_tests.blood`, `tests/multiselect_tests.blood`, `tests/services/picker.ps1`, `benchmarks/picker_profile.blood` | Gallery, Atlas and the independent starter | `blood test tests/text_area_tests.blood tests/picker_tests.blood tests/multiselect_tests.blood examples/atlas.blood` |
| Controls (`button`, `checkbox`, `switch_control`, `slider`) and keyed `View` | `src/widgets.blood`, `src/view.blood` | Indirect via `Frame`, `Scene`, `AccessibilityTree` | [services.md](services.md), [view.md](view.md), [authoring.md](authoring.md) | `tests/services/widgets_tests.blood`, `tests/services/button_content_tests.blood`, `tests/view_tests.blood`, `tests/authoring_tests.blood`, `tests/flow_tests.blood` | `examples/gallery.blood`, `examples/workspace.blood`, `examples/hello.blood`, `examples/console.blood`, `examples/library.blood` | `python -B tools/check_changed.py --paths src/view.blood src/widgets.blood --run` |
| Desktop services (clipboard, dialogs, menus) and accessibility (MSAA/ATK/AppKit) | `src/services.blood` (`Services`, `AccessibilityTree`) | `native/services_win.cpp` (MSAA COM provider, `accSelect`, `sui_accessibility_focus`, clipboard, dialogs, menus), `native/desktop_linux.c` (ATK), `native/desktop_mac.m` | [services.md](services.md) | `tests/services/services_tests.blood`, `tests/services/accessibility.ps1` | `examples/hello.blood`, `examples/editor.blood` | `blood test tests/services/services_tests.blood` (+ `.\tests\services\accessibility.ps1`) |
| `Store<T>`, `Entity`, `Watch`, keyed `Ids` | `src/state.blood` | None | [api.md](api.md) | `tests/state_tests.blood` | `examples/workspace.blood` | `blood test tests/state_tests.blood` |
| Deterministic event `Tape` replay and `Trace` | `src/replay.blood` | None | [api.md](api.md) | `tests/replay_tests.blood` | `tests/consumer/main.blood.in` | `blood test tests/replay_tests.blood` |
| Scoped background work (`with_work`, `Work<T>`) | `src/work.blood` | None (`std.tasks`) | [work.md](work.md) | `tests/work_tests.blood` | [work.md](work.md) | `blood test tests/work_tests.blood` (default engine; see VM/native split below) |
| Release updater, consumer workspace, packaging | `tools/release/salty.blood.in`, `tools/release/package.py`, `tools/release/catalog.py`, `tools/release/salty.lock`, `package.blood`, `workspace.blood` | N/A | [Starter guide](../tools/release/starter.md), [updates.md](updates.md), [release README](../tools/release/README.md), [consumer README](../tests/consumer/README.md) | `tools/release/verify.py` (`--pinned`), `tests/consumer/verify.ps1` (also compiles `docs/api.md`) | `tests/consumer/main.blood.in`, `tests/consumer/starter.blood.in`, `tests/consumer/recipes.blood.in` | `python -B tools/release/verify.py`, `--pinned`, `.\tests\consumer\verify.ps1` |
| Source coverage index and upstream pins | `tools/inventory/report.py`, `tools/inventory/*_evidence.tsv`, `upstream.lock.json` | N/A | [BOARD.md](../BOARD.md) | `python -B tools/inventory/report.py --check` | N/A | `python -B tools/inventory/report.py --check` |
| WebAssembly and mobile Lights hosts | `web/`, `mobile/` | `mobile/commands.c`, `web/canvas.mjs` | [web README](../web/README.md), [mobile README](../mobile/README.md) | `node web/test.mjs`, `python -B mobile/test_bridge.py` | Lights bridge only | `node web/test.mjs` or `python -B mobile/test_bridge.py` |

## Cross-file wiring, native boundary, and ownership

- **Shared BLOOD namespace**: all files in `src/*.blood` share `namespace salty` with no per-file imports (for example, `src/row_heights.blood` calls `RowRange`, `positive_size`, and `padded_rows` from `src/layout.blood`, and `src/premium.blood` extends `Frame` and `Scene` from `src/app.blood` and `src/render.blood`).
- **Native compile and `#include` wiring**: `package.blood` allowlists `sui_*` symbols and compiles `native/window_win.cpp`, `native/render_win.cpp`, and `native/services_win.cpp` on Windows (`native/desktop_linux.c` on Linux, `native/desktop_mac.m` on macOS). The `*.inc` files are not listed in `package.blood`:
  - `native/render_win.cpp` `#include`s `native/premium_win.inc` at EOF (WIC decoding, dynamic 32-to-1024-slot / 96 MiB pre-upload LRU `ImageCache` with per-directory `FindFirstChangeNotificationW` watches for up to 16 parent dirs polled non-blocking once per dir per frame and fallback `GetFileAttributesExW` stat only on change or overflow, vector path rendering, gradients).
  - `native/desktop_linux.c` `#include`s `native/premium_linux.inc`; `native/desktop_mac.m` `#include`s `native/premium_mac.inc`.
  - Shared native headers: `native/window.h` (48-byte `SuiEvent` / `Packet` ABI, `SUI_MSG_*` constants, cross-file `sui_*` prototypes) and `native/path_stream.h` (little-endian unaligned M/L/C/Z float reader).
- **Windows surface, text-cache, and image-cache teardown chain**:
  - `WM_DESTROY` (`native/window_win.cpp`) calls `sui_render_release` (`native/render_win.cpp`), which also runs on failed `Resize` and failed `EndDraw`.
  - `sui_render_release` calls `sui_premium_release` (`native/premium_win.inc`) before dropping the Direct2D render target; `sui_premium_release` removes `SaltyUI.Render.WIC.v1`, discards all cached `ImageEntry` slots, closes directory watches via `FindCloseChangeNotification`, drops `IWICImagingFactory`, and frees `ImageCache`.
  - Adaptive software-to-hardware handoff (`applyHardware` in `native/render_win.cpp`) calls `sui_premium_reset_bitmaps` (`native/premium_win.inc`) to release target-dependent bitmaps while retaining the per-window WIC factory and directory watches, then swaps `d2d`/`target`/`brush` so the next frame reloads bitmaps onto the hardware target.
  - `WM_FONTCHANGE` / `WM_SETTINGCHANGE` (`native/window_win.cpp`) call `sui_render_invalidate_text` (`native/render_win.cpp`) to drop cached DirectWrite formats and layouts; focus messages call `sui_accessibility_focus` (`native/services_win.cpp`); `WM_NCDESTROY` calls `sui_accessibility_clear` (`CoDisconnectObject` + cleanup) and frees `GWLP_USERDATA`.
- **ABI and lifetime rules**: single UI thread / STA. Native handles are opaque borrowed `u64` tokens invalid after close. BLOOD slices lower to `(ptr, size_t)` and native providers must never retain a borrowed BLOOD buffer after return. Host event payloads stay queued until `sui_take` copies and frees them.
- **Staged `.blood.in` native probes**: BLOOD skips `tests/` during program builds, so standalone native probes and templates live as `.blood.in` files copied into temporary directories by their runners: `tests/premium/verify.py` (`paint_probe.blood.in`, `cache_probe.blood.in`, `windows.py`, `profile.blood.in`), `tests/consumer/verify.ps1` (`main.blood.in`), `tools/release/package.py` (`tests/consumer/starter.blood.in`, plus `tests/consumer/recipes.blood.in`), `tools/premium/offscreen.py` (`tools/premium/scene.blood.in`, `tools/premium/reveal.blood.in`, `tools/premium/bitmap.cpp.in`), `tests/services/ime.ps1` (`ime.blood.in`, `ime_win.cpp.in`), and `tools/toolchain/verify.ps1` (`tests/toolchain/main.blood.in`, `probe.cpp`).
- **Ownership separation**: reusable behavior belongs in `src/` and `native/`; demo-only layout/styling stays in `examples/`; consumer-specific code stays outside this repository. Keep `tools/release/salty.lock` pinned to `v0.1.0` and preserve `upstream.lock.json` pins and notices.

## BLOOD 0.0.27 compiler and repository constraints

- **Pinned compiler**: BLOOD 0.0.27 at `..\SaltyUI-references\blood-0.0.27\bin\blood.exe` (resolved via `.\tools\toolchain\install.ps1`). Never add Rust or Cargo dependencies to the framework build.
- **Root-only toolchain pin**: keep `toolchain: "0.0.27"` in `workspace.blood` only; never add `toolchain:` to `package.blood` (breaks consumer workspaces and `tools/release/package.py`).
- **External compiler DB**: keep `BLOOD_DB` outside this checkout. Isolated/staged builds clear `BLOOD_DB` so BLOOD does not bind to an unrelated workspace.
- **LLVM PATH on Windows**: prepend `$env:ProgramFiles\LLVM\bin` (`clang.exe`, `lld-link`, `llvm-objcopy.exe`, `llvm-readobj.exe`) before running `blood` or `windows_gui.ps1`. Both `build.ps1` and `tools/check_changed.py` do this for child processes without modifying the caller PATH.
- **Pure trait methods**: BLOOD 0.0.27 requires `Application.view` and `Application.event` to be pure; host effects travel through `salty.Commands` and execute inside `salty.run`.
- **Affine types and lint**: `blood-lint.json` allows `unwired_export` for public library APIs and marks `salty.Slot` and `salty.WorkState` as `affine` (skipping `unmarked_copy`).
- **Test filtering and engine split**: `blood test` accepts path targets (`blood test tests/layout/row_heights_tests.blood`) and `-k TEXT` filters. Default engine routes VM and native tests automatically. `tests/work_tests.blood` mixes `Tasks.Deterministic` (VM-only; refused under `--engine native`) and `PoolTasks` (native), so run it with the default engine or separate `--engine vm` / `--engine native` `-k` filters. When targeted tests are solely within `tests/layout/*` (for example `src/row_heights.blood` or `tests/layout/*.blood`), `tools/check_changed.py` automatically passes `--engine native --release` (matching [docs/row_heights.md](row_heights.md) and [docs/layout.md](layout.md)); mixed selections stay on the default engine.
- **Formatting rule**: do not use em dashes in docs, code, or comments.

## Platform caveats and validation commands

- **Desktop GUI serialization**: Windows GUI tests (`build.ps1 -Smoke`, `windows_gui.ps1 -Smoke`, `tools/premium/interaction.py`, `tools/premium/lifetime.py`, `tests/services/accessibility.ps1`, `tests/services/ime.ps1`, `tests/premium/verify.py --mode pixels`) require an unobstructed 96 DPI desktop and must run serially (one agent at a time). Do not change user settings. Use `SALTY_D2D=software|default|adaptive` and `ATLAS_REDUCED=1` per process.
- **Untested host honesty**: Linux, macOS, mobile, and WebAssembly paths cannot be interactively verified from a Windows-only host. Record untested platforms explicitly; treat unknown coverage as missing.

### Fast focused loop (during development)

```powershell
# Inspect changed staged, unstaged, and untracked paths + planned vs skipped checks:
python -B tools/check_changed.py --plan

# Run the focused headless checks (propagates non-zero exit codes):
python -B tools/check_changed.py --run

# Useful flags: --paths <files...> | --base <git-ref> | --gui | --all | --json
python -B tools/check_changed.py --paths src/row_heights.blood --plan
python -B tools/check_changed.py --paths native/premium_win.inc --gui --plan
```

### Targeted standalone commands

```powershell
$blood = & .\tools\toolchain\install.ps1
& $blood test tests/layout/row_heights_tests.blood --engine native --release
python -B tests/premium/verify.py --compiler $blood --mode pixels
.\build.ps1 -Demos atlas,probe
.\tests\consumer\verify.ps1
.\tests\services\ime.ps1
.\tests\services\accessibility.ps1
```

### Mandatory integration validation (before milestones)

Full integration checks remain mandatory before committing milestones (see [docs/validation.md](validation.md); preview the core integration suite with `python -B tools/check_changed.py --all --plan`):

```powershell
blood check
blood lint
blood test
.\build.ps1 -Verify -Smoke
.\tools\windows_gui.ps1 -Smoke
python -B tools/prism.py --capture
python -B tests/native/recovery.py --blood (Get-Command blood).Source
python -B tools/premium/interaction.py
python -B tools/premium/lifetime.py
python -B tools/release/verify.py
python -B tools/release/verify.py --pinned
python -B tools/inventory/report.py --check
```

Additional host checks in [docs/validation.md](validation.md) and [docs/premium-api.md](premium-api.md) for consumer, IME, pixel/cache probes, and software-renderer coverage:

```powershell
$blood = & .\tools\toolchain\install.ps1
.\tests\consumer\verify.ps1
.\tests\services\ime.ps1
python -B tests/premium/verify.py --compiler $blood --mode pixels
$env:SALTY_D2D = "software"; python -B tools/windows_smoke.py; Remove-Item Env:SALTY_D2D
```
