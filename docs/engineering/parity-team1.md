# Editable grid, notes, Mermaid and math

These are headless subsets. All four rows remain open. Comparison is against source and adapted assertions from Rune study `4db55851` under `crates/`, MIT copyright 2026 Anomaly (see NOTICE.md). No Rust execution, GUI, platform or timing comparison.

## Editable grid

Use `GridEditState {}` with one host editor. Call `begin_edit`, pass live errors to `set_validation`, then call `cancel_edit` or `commit_edit`. A rejected commit leaves the draft active. A successful unchanged commit still returns a destination. Capture a `CellRange` for asynchronous clipboard work. Pass current dimensions and model callbacks to `format_tsv_range`, `plan_paste_edits` or `plan_clear_edits`. Apply the returned changes together in the host.

Compared with `rune-headless/src/table/{machine,edit,tsv}.rs` and `edit_tests.rs`, `primitives_tests.rs`, `tsv_fast_tests.rs`. Three tests cover validation and cancellation, row wrapping and edge traversal, quoted tabs, line breaks, quotes, CRLF, empty fields, reversed and shrinking ranges, clipping versus filling, locked and unchanged cells, and rejection above 1,048,576 cells or 32 MiB of expanded text. Allocation failure, selection gestures, editor focus, IME, virtualization, accessibility, clipboard transport and Kit callbacks remain open.

## Markdown and notes

`cut_note(source)` returns ordered `NotePiece` values. Render ordinary Markdown separately. Four tests compare the seven pieces of `rune-kit-core/src/notes_tests.rs` SAMPLE_NOTE and signed size cases with `notes.rs` cut, pairs, steps, size and code metadata. Added cases cover CRLF, aliases, continuation lines, saturation, indentation and unfinished fences. Full GFM, source mapping, incremental updates, layout and interaction remain open.

## Mermaid diagrams

`MermaidPie.parse(source)` defaults to 400 slices. Pass measured sizes to `layout` and `percentage_at`. Use `slice_path` for a closed fill path. Compared with `rune-mermaid/src/chart/{pie,pie_tests}.rs` and header, syntax and style helpers. Four tests cover Pets adopted, skipping invalid values, item limits, punctuation and front matter, 70/26/4 label fit, legend placement at 312 DIP, path counts and paired 1e308 weights. Other diagrams, full grammar, diagnostics, rich labels, internal font measurement, painting, accessibility and streaming remain open.

## Math

Use `MathWorkerMachine.new()`, check `full()` before submission, and process effects from `step(event, now_ms)` in order. Keep equation requests in the host by job handle. `reset()` returns the worker and outstanding jobs for cancellation. Five tests compare `rune-kit-core/src/math/{worker_machine,worker_machine_tests,web_worker}.rs` and the core sequence counter. They cover 5 s initialization and 250 ms render deadlines, stale events, byte replies, restarts, exponential backoff capped at 8 s, queue wrap and reset. Exhaustive traces, actual workers, native sandbox, cache, RaTeX assets, malformed equations and rendering remain open.

## Reproduction

From the repository root on Linux x86_64 with BLOOD 0.0.27, run serially.

~~~sh
export PATH="$PWD/build:$PATH" BLOOD_JOBS=1
limit=../SaltyUI-references/parity-050/limited
for name in editable_grid parity_markdown_notes parity_mermaid parity_math
do
    "$limit" ./blood.sh test "tests/${name}_tests.blood"
done
~~~

All 16 tests passed individually in the shared checkout (3 grid, 4 notes, 4 pie, 5 math). Focused check, lint and all 16 tests also passed together using `tools/check_changed.py --jobs 1 --run --brief --paths` with the four test paths and `--root` pointing to an isolated copy. The copy included the working tree versions of tracked sources, manifests, wrapper, environment, native files, lint configuration, existing chart sources and these eight BLOOD files. This excludes other concurrent teams' new work.

[Combined check, lint and test results](rune-parity.md#parallel-model-comparisons) cover the integrated sources.
