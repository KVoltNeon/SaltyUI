# SaltyUI handoff · 0.5.1

[Published v0.5.1](https://github.com/KVoltNeon/SaltyUI/releases/tag/v0.5.1) · [Notes](docs/notes-0.5.1.md) · [Verification](docs/validation.md#published-v051) · [Migration](docs/migration.md#working-with-051) · [Retrospective](docs/engineering/release-0.5.1.md)

[Published v0.5.0](https://github.com/KVoltNeon/SaltyUI/releases/tag/v0.5.0) · [Notes](docs/notes-0.5.0.md) · [Verification](docs/validation.md#published-v050) · [Open work](docs/validation.md#work-remaining-at-v050) · [Migration](docs/migration.md#working-with-050) · [Retrospective](docs/engineering/release-0.5.0.md)

Full 1:1 [Rune port to BLOOD](AGENTS.md) under the SaltyUI name. Use `rune_study` (`4db55851`), separate from GPUI and the old symbol inventory. After the [parallel comparisons](docs/engineering/rune-parity.md#parallel-model-comparisons) and [credential and showreel checks](docs/engineering/rune-parity.md#credentials-and-showreel-comparison), the [lookup](docs/agent-map.md) reports 0 missing rows and 192 partial. All 192 remain open. See [slider comparisons](docs/engineering/rune-parity.md#slider-trace) and [live input](docs/engineering/rune-parity.md#slider-density-and-live-input) for remaining pixel differences and physical display latency.

## Next parity work

1. Check the [matrix](docs/engineering/rune-parity.md) for new missing capabilities first. Continue the [Windows integrations](docs/engineering/rune-parity.md#windows-integration-of-viewer-and-editor-models) in order. Preview focus and rendered annotation capture have Windows replay coverage. Next verify gutter gestures across folds, then incremental highlighting after edits. Keep platform and rendering gaps open. Follow the [design workflow](docs/design-workflow.md) for new experiences.
2. Optimize [ChatGPT Pro usage](docs/engineering/README.md#chatgpt-pro-efficiency) throughout development. Start with one focused lookup and a brief check plan. Reuse work and measure retries, user corrections and quality on a fresh case. Preserve independent reviews, isolation and full validation.
3. Review N01 through N12 in `../SaltyUI-references/parity-050/neon-xhigh-20261230-1915/README.md` on the host holding those drafts. No integration or approval yet.

Follow the [disk budget guidance](docs/agent-map.md#disk-use) on Windows and Linux. On this Linux host reuse `../SaltyUI-references/parity-050/rune-target` for compatible non-blind reference builds. See `../SaltyUI-references-archive/wheel-picker-4db55851/README.md` for dependency reuse. Use the existing GTK wrapper and memory limiter. Run builds, captures and checks serially. Exit 75 means defer for desktop headroom. See [toolchain](docs/toolchain.md) for other hosts.

~~~sh
export PATH="$PWD/build:$PATH" BLOOD_JOBS=1
limit=../SaltyUI-references/parity-050/limited
"$limit" python -B tools/check_changed.py --jobs 1 --plan --brief
"$limit" python -B tools/check_changed.py --jobs 1 --run --brief
~~~

## Preserve for later work

- [Windows archive and recovery](docs/engineering/README.md#windows-reference-storage). Keep `../SaltyUI-references/cache-backup-33439e3/` with the snapshot when moving machines.
- On Linux see `../SaltyUI-references-archive/linux-46bf817/README.md` and its adjacent SHA256SUMS. Historical probes, captures, compiler 0.0.26 and idle Cargo builds are compressed. Retrieve individual cases as needed. Restore compatible dependencies into the empty shared target or let Cargo rebuild them. The pinned source, pending reviews, current compiler and limiter remain active. Check `python -B tools/reference_space.py` before and after substantial work.
- [Windows comparisons](docs/engineering/authoring-0.5.0.md#windows-retained-scrolling-and-layer-precision) live under `../SaltyUI-references/parity-050-windows/`. Retain `wheel-histories-win027` for scrolling, separate from the picker. 773 of 3,204 extended samples differed. Preserve live-child release after reopening, distinct row and column IDs, static Inter for controls and Inter Variable for Sona. Recheck Linux sparse and dense frames, 1,908 focus and selection samples, live IME and covered toasts.
- [Prior handoff, approvals, build hashes and release history](https://github.com/KVoltNeon/SaltyUI/blob/46bf8178c5a3539502f331c3a2e33b56bcd5a94e/BOARD.md) are also available via `git show 46bf817:BOARD.md`. The desktop refresh stays paused. Preserve frozen builds and blind submissions.
- On 2026-12-28 the user approved [Sona](docs/engineering/music-reference.md#second-review) Rune v2 `EE0CEF26` and reproduction `414f96df`. On 2026-12-29 the user approved Rune Luma `9ce9c78d`, Bloom Studio `2b22a812` and Harbor `4a97a4d0`. Only those three reproductions had [delegated design approval](docs/engineering/rune-study/iterations.md#second-blind-review). No approval transfers.
- [Published v0.4.0 checks](docs/validation.md#published-v040) include a [visible Atlas replay issue](docs/validation.md#public-downloads). Preserve historical restore tests, study builds and [review packs](https://github.com/KVoltNeon/SaltyUI/blob/ca52f4886fc3d09d530df35762f68bea9f09a2f9/BOARD.md). Run [full validation](docs/validation.md) before milestones, including desktop checks and affected example builds. Repeat [cached verdict checks](docs/engineering/release-0.5.1.md) on another host. Keep the Studio checks.
