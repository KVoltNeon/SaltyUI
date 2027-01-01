# Agent routing map

Use the [board](../BOARD.md) for priorities. Pick one capability. Start with its name or Rune module.

~~~sh
python -B tools/inventory/rune_study.py --focus zoom_pan
~~~

The [matrix checker](engineering/rune-parity.md#how-to-use-the-matrix) validates the whole matrix against the pinned Git objects and shows just the matching gaps, source paths and tests. Check the sibling checkout revision before using its files. Inspect symbols with `git -C ../SaltyUI-references/rune-study grep -n 'fn zoom_at' 4db55851 -- crates/rune-headless/src/zoom_pan.rs`. Read only the matching ranges. Use `--find TERM --limit 3` for full rows and GitHub links.

For other work search the [subsystem table](agent-routes.md) by keyword. It also covers native ownership, compiler constraints and platform caveats.

~~~sh
git grep -in 'row_heights' -- docs/agent-routes.md
./blood.sh show --sig salty.RowHeights
./blood.sh show --callers salty.Frame.image
python -B tools/check_changed.py --plan --brief --paths src/row_heights.blood
~~~

Use `blood map` for outlines. Keep searches scoped to relevant files. Use `python -B tools/inventory/report.py --find uniform_list --limit 10` only for the older symbol inventory.

Follow [AGENTS.md](../AGENTS.md) and the [local setup](../BOARD.md) for checks. Inspect failures from the saved log before rerunning. For milestone checks use [validation](validation.md#running-checks-after-an-edit).

## Disk use

- In PowerShell 7 find a case with `Select-String -Raw -SimpleMatch rows-match-final-win027 ../SaltyUI-references-archive/windows-33439e3/folders.tsv`. See the adjacent `README.md` for selective recovery with Python 3.14 or later.
- Keep `../SaltyUI-references` below 10,000,000,000 bytes. Run `python -B tools/reference_space.py --reserve-mb 500` for a 500 MB peak increase, including temporary extraction and compiler outputs. Estimate from a small batch when unsure. Recheck without the reservation after cleanup. The tool counts hard links once and uses allocated bytes when available, otherwise file lengths. It never deletes files.
- Reuse one compatible target per toolchain and pin for non-blind Rune probes. Disable incremental reference builds when unnecessary. Keep blind work isolated. Avoid copying compiler databases, whole workspaces, targets or reference binaries per case. BLOOD's 2 GiB threshold covers only its own cache.
- Compare frames in batches. Stream raw pixels and extract selected cases directly from archives. Preserve required frames, traces, inputs, scripts, digests, provenance, failures, frozen builds and independent drafts. Verify lossless archives before dropping your scratch copies. Never trim coverage to save space.
- Keep cold evidence in `../SaltyUI-references-archive` with checksums and restore instructions. Deduplicate and compress at source. Never shift uncompressed overflow or caches there. Report active, archive and combined sizes. Preserve prior evidence, shared targets and user archives. Remove your own disposable intermediates after validation. Check ownership and live processes first. A Cargo target can contain the only copy of a reference executable.
