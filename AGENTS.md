# SaltyUI

The goal for SaltyUI is a full 1:1 port of [pinned Rune](upstream.lock.json) to BLOOD, published under the SaltyUI name. The `rune_study` source defines APIs, runtime, controls, rendering, accessibility, tools and platform behavior. Preserve compatibility and attribution. No Rust build dependencies or SaltyUI-only behavior.

## Start small

- Read [BOARD.md](BOARD.md), check Git status and recent history, then use [docs/agent-map.md](docs/agent-map.md) for targeted lookups. Preserve unrelated changes.
- Finish missing capabilities before partial ones. Take one through implementation, comparison and review. Reuse existing fixtures. Keep new gaps and deferred dependencies open. Unknown coverage is missing. Record the reproducible test, environment and exact scope of each verified result.
- Keep framework changes here. Use sibling `SaltyUI-references` for external checkouts, reference apps, captures and comparison binaries. Keep generated files, caches and raw reports out of Git.
- Keep **active `SaltyUI-references` below 10 GB** on every host, including caches and scratch. Before generating references run `python -B tools/reference_space.py --reserve-mb N` with estimated peak growth. If it fails, reduce batches or clear verified scratch first. [Reuse and compress](docs/agent-map.md#disk-use) without weakening isolation or coverage. Preserve evidence and shared caches. Recheck at handoff, aiming for **under 10 GB including archives**. Report any overage.
- Load only relevant symbols, evidence and failures. Never load full `inventory/` tables, `build/` archives, `mobile/out/` or raw `benchmarks/*.json` into context. Keep handoffs short. No em dashes in docs, code or comments.

## Implementation and checks

- Use [BLOOD 0.0.30](docs/toolchain.md) for behavior. Use `./blood.sh` on Linux and macOS for the 2 GiB cache threshold. Limit native code to OS and graphics calls with [explicit ABI and ownership](docs/api.md).
- Start UI with El. Reuse layout, input, accessibility and motion. Preserve View compatibility and use Frame for custom drawing. Keep one-offs in the app and examples consumer-independent. Require a concrete gap for new APIs or dependencies. Check costs in framework and app. Avoid aliases and duplicate paths.
- Remove obsolete private code after checking callers, packaged starters and platform builds. Local usage cannot establish public API obsolescence. Preserve compatibility tests. Update existing tests and guides. Summarize substantial additions and removals.
- Use `python -B tools/check_changed.py --plan --brief` and `--run --brief` during iteration. Before claiming a milestone run [full validation](docs/validation.md) and affected example builds. Run Windows GUI checks serially on unobstructed DISPLAY2 at 96 DPI, verify placement and leave user settings unchanged.
- For UI changes [inspect actual frames](docs/authoring.md#preview) at compact and wide sizes and during interaction. Maintain correctness, accessibility, input safety, reduced motion and visible smoothness.

## Design and review

Follow the [design workflow](docs/design-workflow.md) for new experiences and substantive redesigns. Prioritize art direction, motion, interaction and ease of authoring. Keep routine fixes and release maintenance focused.

1. Study pinned Rune first. Delegate to a fresh, isolated Rune-only designer unaware of SaltyUI and the comparison, without inherited history or saved memory. Verify isolation, preserve brief, assets, draft and unaided result, then use an independent critic and refine the running reference.
2. **Stop for user approval of the runnable Rune demo** with real recordings, stills, controls and limitations. Record the decision and revision on BOARD.md. No SaltyUI implementation, even blind, before approval.
3. Freeze the reference. Run a fresh isolated SaltyUI attempt with matched resources and original brief before revealing it. Evaluate unaided authoring separately. Reproduce intermediate states and interruptions. Improve reusable tools, APIs, defaults and guidance, then retest on unseen work.
4. **Stop for user approval of the reproduction** with side-by-side evidence and differences. Then optimize, check visual regressions and validate release.

During substantial tasks test reversible fixes to recurring friction. At each release delegate an independent [retrospective](docs/design-workflow.md#6-improve-how-the-work-gets-done). Compare matched and fresh cases, time, retries, quality and human corrections. Recheck previous changes and review costs, prune obsolete process, record [adopted and rejected trials](docs/engineering/README.md) and update BOARD.md.

Never weaken review, change criteria mid-run, leak answers to blind agents or skip validation to raise a score. Changes to approvals, isolation, UI priorities, independence, attribution or quality require explicit user direction.
