# SaltyUI handoff · dev/0.5.0

Full 1:1 [Rune port to BLOOD](AGENTS.md) under the SaltyUI name. Use `rune_study` (`4db55851`), separate from GPUI and the old symbol inventory. After the [parallel comparisons](docs/engineering/rune-parity.md#parallel-model-comparisons) and [credential and showreel checks](docs/engineering/rune-parity.md#credentials-and-showreel-comparison), the [lookup](docs/agent-map.md) reports 0 missing rows and 192 partial. All 192 remain open. The [single-slider trace](docs/engineering/rune-parity.md#slider-trace) covers 12 modes, 810 callbacks, Linux range actions and a matched offscreen Rune Vulkan comparison. Of 3,240 pairs, 402 match exactly. See the [renderer trial](docs/engineering/rune-parity.md#slider-rendering-and-gpu-cost) for remaining pixels and timing limits. The [scale and live comparison](docs/engineering/rune-parity.md#slider-density-and-live-input) adds 2,160 samples with and without titles at four densities. The mean foreground error is 0.02937 out of 255. The measured drag gap closed on Xvfb and on virtual Xwayland at 1× and 2×. Pixel differences and physical display latency remain open.

## Next parity work

1. Check the [matrix](docs/engineering/rune-parity.md) for new missing capabilities first. For the next four partials, connect the image camera to preview controls, media layouts to annotations, line selections to editor hit testing and syntax highlighting to lexer output. Share reference builds and run checks serially. Keep live platform and rendering gaps open. Follow the [design workflow](docs/design-workflow.md) for new experiences.
2. Review N01 through N12 in `../SaltyUI-references/parity-050/neon-xhigh-20261230-1915/README.md`. No integration or approval yet.

Follow the [disk budget guidance](docs/agent-map.md#disk-use) on Windows and Linux. On this Linux host reuse `../SaltyUI-references/parity-050/rune-target` for compatible non-blind reference builds. See `../SaltyUI-references-archive/wheel-picker-4db55851/README.md` for dependency reuse. Use the existing GTK wrapper and memory limiter. Run builds, captures and checks serially. Exit 75 means defer for desktop headroom. See [toolchain](docs/toolchain.md) for other hosts.

~~~sh
export PATH="$PWD/build:$PATH" BLOOD_JOBS=1
limit=../SaltyUI-references/parity-050/limited
"$limit" python -B tools/check_changed.py --jobs 1 --plan --brief
"$limit" python -B tools/check_changed.py --jobs 1 --run --brief
~~~

## Preserve for later work

- On Linux see `../SaltyUI-references-archive/linux-46bf817/README.md` and its adjacent SHA256SUMS. Historical probes, captures, compiler 0.0.26 and idle Cargo builds are compressed. Retrieve individual cases as needed. Restore compatible dependencies into the empty shared target or let Cargo rebuild them. The pinned source, pending reviews, current compiler and limiter remain active. Check `python -B tools/reference_space.py` before and after substantial work.
- [Windows comparisons](docs/engineering/authoring-0.5.0.md#windows-retained-scrolling-and-layer-precision) live under `../SaltyUI-references/parity-050-windows/`. Retain `wheel-histories-win027` for scrolling, separate from the picker. 773 of 3,204 extended samples differed. Preserve live-child release after reopening, distinct row and column IDs, static Inter for controls and Inter Variable for Sona. Recheck Linux sparse and dense frames, 1,908 focus and selection samples, live IME and covered toasts.
- [Prior handoff, approvals, build hashes and release history](https://github.com/KVoltNeon/SaltyUI/blob/46bf8178c5a3539502f331c3a2e33b56bcd5a94e/BOARD.md) are also available via `git show 46bf817:BOARD.md`. The desktop refresh stays paused. Preserve frozen builds and blind submissions.
- On 2026-12-28 the user approved [Sona](docs/engineering/music-reference.md#second-review) Rune v2 `EE0CEF26` and reproduction `414f96df`. On 2026-12-29 the user approved Rune Luma `9ce9c78d`, Bloom Studio `2b22a812` and Harbor `4a97a4d0`. Only those three reproductions had [delegated design approval](docs/engineering/rune-study/iterations.md#second-blind-review). No approval transfers.
- Published release remains v0.4.0. Before milestone review run [full validation](docs/validation.md), including serial Windows GUI checks on DISPLAY2 and affected examples. Recheck macOS before publication. Next [retrospective](docs/engineering/README.md) should measure lookup cost on fresh work and test equal-sized substitutions in held-out tests. Keep Studio checks.
