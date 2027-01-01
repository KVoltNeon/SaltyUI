# SaltyUI 0.5.0

[Download SaltyUI-v0.5.0.zip](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.5.0/SaltyUI-v0.5.0.zip) · [Checksums](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.5.0/SHA256SUMS) · [Migration guide](https://github.com/KVoltNeon/SaltyUI/blob/v0.5.0/docs/migration.md#working-with-050)

SaltyUI 0.5.0 is an experimental release of the Rune port to BLOOD. The [capability matrix](https://github.com/KVoltNeon/SaltyUI/blob/v0.5.0/docs/engineering/rune-parity.md) tracks 192 areas against Rune `4db55851`. Each has some implementation. All 192 still have differences or unverified behavior.

## What changed

- Build forms and toolbars with smaller controls, neutral palettes and more button styles. Use `.comfortable()` to retain the previous 36 DIP control height. A plain picker now displays the selected value. Set `.prompt(...)` for a persistent label.
- Work with virtualized tables and trees, scroll through variable-height rows and test focus, selection and motion on a controlled clock. Existing `View` subtrees can remain inside `El` layouts.
- Connect image zoom controls to camera actions, edit annotations across media panes, route gutter presses through wrapped and folded rows, and turn lexer output into styled document spans.
- Start from a photo counter with an offline library cache, component catalog, tested recipes and bundled Inter typefaces for Windows and Linux.

## Try it

Extract the ZIP into a writable folder. Open `Windows` for 12 unsigned Windows x64 apps. Keep the assets directory alongside the executables. Try searching for Morocco in Atlas or interrupt a transition in Motion. Sona is silent and saves its session on exit.

Use `Framework` for the source, tests and guides. To build the example app, install **BLOOD 0.0.27** and the [native tools](https://github.com/KVoltNeon/SaltyUI/tree/v0.5.0#build-from-source), then run these commands in `App`.

~~~sh
blood run salty.blood -- offline
blood test
blood build desk.main -o counter.exe
~~~

For an existing app, commit your current lock, set `toolchain: "0.0.27"` in the root `workspace.blood` and test the app first. Run `blood run salty.blood -- update v0.5.0`, review `salty.lock`, test again and rebuild. Check exhaustive matches for new event kinds, accessibility roles, button styles and easing variants. The updater uses `SaltyUI-v0.5.0.tar`. See [updates and rollback](https://github.com/KVoltNeon/SaltyUI/blob/v0.5.0/docs/updates.md).

## Remaining work

Preview focus restoration, rendered annotations and native pen input, multi-caret gutter interactions and incremental syntax highlighting remain incomplete. Pixel differences, live IME and screen-reader behavior, and physical mixed-DPI transfers still need verification. Web and mobile examples cover a limited set of interactions. Consult the [validation record](https://github.com/KVoltNeon/SaltyUI/blob/v0.5.0/docs/validation.md) before choosing a deployment target.
