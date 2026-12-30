# Contributing to SaltyUI

Try a [desktop example](README.md#try-it), then start with a small reproducible behavior. The [board](BOARD.md) lists open work. For a bug, include the platform, BLOOD version, display scale, renderer and steps. Please use synthetic input or a minimal public sample.

## Develop

Read [AGENTS.md](AGENTS.md). Check Git status and recent commits before branching. Follow the [build instructions](README.md#build-from-source) for your platform. Preserve the [native boundary](docs/api.md) and keep consumer-specific code outside the library.

~~~sh
./blood.sh check
./blood.sh lint
./blood.sh test
~~~

Build the affected examples. On Windows, use `./build.ps1 -Verify -Smoke` on an unobstructed desktop. See [validation](docs/validation.md) for other platforms. For changes to release packaging, run the [isolated consumer tests](tools/release/README.md).

## Submit

- Include a regression test. For UI changes add a native capture or a short recording, the display scale and any accessibility implications.
- Link a relevant [source matrix](inventory/README.md) entry when matching a Rune or GPUI contract. Keep upstream source trees and comparison builds outside this repository. Preserve notices.
- For performance changes provide comparable runs on the same machine, the workload and raw timings. Identify what the measurement excludes.
- Document API or dependency changes. Note which platforms were tested and which still need verification.

Original contributions are distributed under the [MIT license](LICENSE). See [NOTICE.md](NOTICE.md) for third-party terms.
