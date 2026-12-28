# SaltyUI

Read [BOARD.md](BOARD.md) before choosing work, and start code lookups from [docs/agent-map.md](docs/agent-map.md) instead of scanning the full repository. Inspect Git status and recent history. Keep changes confined to this repository and preserve unrelated changes. Put external checkouts and comparison binaries in a sibling `SaltyUI-references` directory.

Do not load full `inventory/` tables, `build/` archives, `mobile/out/`, or raw `benchmarks/*.json` into context; use targeted lookups (`python -B tools/inventory/report.py --find uniform_list --limit 10`, `blood map`, `blood show`, or scoped `git grep`).

Use BLOOD 0.0.25 ([docs/toolchain.md](docs/toolchain.md)) for framework behavior. Keep native bindings limited to operating system and graphics calls, with an explicit ABI and ownership contract ([docs/api.md](docs/api.md)). Keep examples independent of particular consumers. Do not add Rust build dependencies. Use source pins (`upstream.lock.json`) for comparisons and retain attribution. Do not use em dashes in docs, code, or comments.

Treat unknown coverage as missing. Every verified entry needs a reproducible test, environment, and precise scope. Use `python -B tools/check_changed.py --plan` and `--run` for focused checks during iteration, and run the full validation suite ([docs/validation.md](docs/validation.md)) plus affected example builds before claiming a milestone. Run Windows GUI checks serially on an unobstructed 96 DPI desktop without changing user settings.
