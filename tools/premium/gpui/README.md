# Atlas in GPUI

The [fixture](premium.rs.in) is a separate reference application for the Windows
Atlas workload. The framework and its demos have no Rust build dependency. This
fixture uses [GPUI](https://github.com/zed-industries/gpui/tree/ae352876787d0f3ec39592b7ba8fc6186eb4700e)
at the commit selected by [Zed](https://github.com/zed-industries/zed/blob/653d9b9fb1201edc55902db5996e190e260f720c/Cargo.toml#L508).
See the [inventory](../../../inventory/gpui/README.md) for source pins and licenses.

## Building the reference

Use the Windows MSVC build tools, the checkout's Rust 1.100.0 toolchain and
Python. From the SaltyUI root, prepare an external checkout once if needed.

~~~powershell
$pin = (Get-Content -Raw upstream.lock.json | ConvertFrom-Json).gpui.rev
git clone --depth 1 --revision $pin https://github.com/zed-industries/gpui.git ..\SaltyUI-references\gpui
~~~

Run from the SaltyUI root so the seven shared JPEG paths resolve.

~~~powershell
python tools/premium/gpui/build.py
& ..\SaltyUI-references\gpui\target\release\examples\salty_premium.exe
~~~

Use `--reference PATH` for another external checkout. Use `--offline` with a
populated Cargo cache. The builder checks the pinned revision and clean status,
stages an exclusively created example, builds the locked release target and
removes the staged source only if its bytes are unchanged. Binaries and caches
remain under the external checkout's target directory.

## Workload

GPUI lays out the fixed header, image hero, text and visible rows at a 1200 by
800 pixel client size at 96 DPI. The fixture uses GPUI's [image elements](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/img.rs#L90),
centered cover sizing, a gradient, paths, labels, one save toggle and a scroll
listener. File decoding is asynchronous. A visible button alone cannot establish
that all photographs are ready. Segoe UI and the Windows renderer determine text
metrics. Font antialiasing, image filtering and edge pixels can vary across hosts.

The 60 cards use six repeating assets. Each discrete wheel event of either sign
scrolls 96 logical pixels. The fixture normalizes [GPUI's line-count scaling](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui_platform_windows/src/window/events.rs#L634).
Pixel deltas pass through directly. The comparison covers the save button and
scrolling. Other controls are static visual references. It excludes responsive
layout, photo detail views, filtering and persistence.

For a short Windows check, close the manual instance and run the
[desktop sampler](../frames/README.md).

~~~powershell
python -B tools/premium/frames/scroll.py --apps gpui --rounds 1 --pairs 6 --output build/gpui-check.json
~~~

The local release check opened the expected client, toggled save, validated
three moving photo samples against a fixed header, completed 12 measured
transitions and exited cleanly. The sampler reads desktop pixels because the
window's own device context can lack the composed GPU surface.
