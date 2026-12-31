# SaltyUI

The goal for SaltyUI is a full 1:1 port of [pinned Rune](upstream.lock.json) to BLOOD, published under the SaltyUI name. Use the `rune_study` source as the contract across APIs, runtime, controls, rendering, accessibility, tools and platform behavior. Keep the implementation independent of Rust and preserve upstream attribution. Avoid SaltyUI-only behavior. Preserve existing compatibility obligations.

Work through [missing Rune capabilities](docs/engineering/rune-parity.md) first, then bring partial capabilities to 1:1. Follow an item through implementation, comparison and review. Keep new gaps open and record deferred dependencies. A replay proves only the cases it exercises. On the user's Windows setup run all GUI tests serially on DISPLAY2 at 96 DPI and verify placement.

Read [BOARD.md](BOARD.md) before choosing work, and start code lookups from [docs/agent-map.md](docs/agent-map.md) instead of scanning the full repository. Inspect Git status and recent history. Keep framework changes confined to this repository and preserve unrelated changes. Put external checkouts, reference apps, captures and comparison binaries in a sibling `SaltyUI-references` directory.

## Keep SaltyUI lean

- Start with `El` for new UI. Reuse existing layout, input, accessibility and motion code. Keep `View` compatibility and use `Frame` for custom drawing. Avoid parallel implementations and aliases for the same operation.
- Solve one-off needs in the app. Add a public API or dependency only when a concrete use case shows why existing pieces fall short. Check the cost in both framework and app code.
- Remove obsolete private helpers and duplicate paths as you edit. Check callers, packaged starters and platform builds before deleting code. Local usage alone cannot establish that a public API is dead. Preserve compatibility tests.
- For UI changes [inspect actual frames](docs/authoring.md#preview) at compact and wide sizes and during the primary interaction. Keep generated files, captures, caches and raw reports out of Git. Update the existing guide or test in place. For substantial changes, summarize what was removed, what grew and why.

## UI development

Follow the [design and release workflow](docs/design-workflow.md) for new UI experiences and substantive redesigns. Prioritize art direction, motion, interaction and ease of authoring. Correctness, accessibility, input safety, reduced motion and visible smoothness matter throughout. Defer dedicated runtime optimization until the experience is approved. Keep routine fixes and release maintenance focused.

1. Study pinned Rune first. Delegate the reference to a fresh designer with a neutral Rune-only workspace, no inherited history, saved memory, SaltyUI material or knowledge of the comparison. Check isolation. Preserve the brief, assets, initial draft and unaided result. Use an independent critic, then refine the running reference and its motion.
2. **Stop for the user's approval of the runnable Rune demo.** Show real recordings, stills, controls and limitations. Record the decision and approved revision on BOARD.md. No SaltyUI implementation of that experience, including the blind baseline, before approval.
3. Freeze the reference. Run a fresh, isolated SaltyUI attempt with the original brief and matched resources before revealing the reference. Evaluate unaided authoring separately from a 1:1 reproduction. Reproduce intermediate states and interruptions as well as endpoints. Record friction, improve reusable APIs, defaults, tools and documentation, then retest on unseen work.
4. **Stop for the user's approval of the reproduction** with side-by-side evidence and outstanding differences. Then optimize, check for visual regressions and validate the release.

## Continuous improvement

During substantial tasks, record recurring friction and test small, reversible improvements. At each release, delegate an independent retrospective. Compare alternative workflows with the previous process on matched tasks and a fresh case. Track time, retries, quality and human corrections. Recheck earlier changes, including the cost and effectiveness of the retrospective itself. Remove obsolete process. Keep evidence for adopted and rejected experiments in the [engineering record](docs/engineering/README.md) and update BOARD.md for the next cycle.

Keep instructions short and load evidence on demand. Never optimize a score by weakening review, changing acceptance criteria mid-run, sharing answers with blind agents or skipping validation. Changes to user approvals, isolation, UI priorities, framework independence, attribution or quality requirements require explicit user direction.

Do not load full `inventory/` tables, `build/` archives, `mobile/out/`, or raw `benchmarks/*.json` into context; use targeted lookups (`python -B tools/inventory/report.py --find uniform_list --limit 10`, `blood map`, `blood show`, or scoped `git grep`).

Use BLOOD 0.0.27 ([docs/toolchain.md](docs/toolchain.md)) for framework behavior. On Linux and macOS use `./blood.sh` for direct commands to inherit the repository's 2 GiB cache threshold. Keep native bindings limited to operating system and graphics calls, with an explicit ABI and ownership contract ([docs/api.md](docs/api.md)). Keep examples independent of particular consumers. Do not add Rust build dependencies. Use source pins (`upstream.lock.json`) for comparisons and retain attribution. Do not use em dashes in docs, code, or comments.

Treat unknown coverage as missing. Every verified entry needs a reproducible test, environment, and precise scope. Use `python -B tools/check_changed.py --plan` and `--run` for focused checks during iteration, and run the full validation suite ([docs/validation.md](docs/validation.md)) plus affected example builds before claiming a milestone. Run Windows GUI checks serially on an unobstructed 96 DPI desktop without changing user settings.
