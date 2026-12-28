# SaltyUI

SaltyUI is an experimental native UI framework written in BLOOD. A desktop application owns its model, describes a view and responds to input. Keyed controls and custom drawing share the same display list, hit targets and accessibility snapshot.

**Status** · The desktop examples run on a common API. [Source coverage](inventory/README.md) is incomplete. No Rune or GPUI compatibility or speed target has been certified. [The handoff board](BOARD.md) tracks the gaps.

[![Atlas, a native photography browser built in BLOOD](docs/screens/atlas.png)](docs/atlas.md)

[Try Atlas and compare Windows measurements](docs/atlas.md) · [Drawing images, paths, gradients and shadows](docs/premium-api.md)

[View the other native windows](docs/screens/README.md)

## Start on Windows

Use Windows x64 with LLVM, lld-link, Visual Studio C++ Build Tools and a Windows SDK. See [the verified BLOOD installation](docs/toolchain.md). Run PowerShell in the checkout.

~~~powershell
.\build.ps1
.\build\atlas.exe
~~~

For copies that launch from Explorer without a console, run `.\tools\windows_gui.ps1 -Smoke` after building. Then open `build\gui\atlas.exe` or another demo. The optional GUI packaging step needs LLVM objcopy and readobj. Its smoke test needs Python 3.11 or newer and a visible desktop.

The build downloads the pinned BLOOD 0.0.25 Windows archive on first use and verifies its checksum. It installs outside this repository. Pass `-Blood C:\path\to\blood.exe` for your own installation or `-Demos editor,data` for a subset. No Rust, Cargo or reference checkout is required. The native system and graphics bindings do require a C/C++ toolchain at build time.

| Program | What to try |
| --- | --- |
| [Atlas](examples/atlas.blood) | Open a photo, use the arrow keys, save favorites and resize the window. Use the moon for dark mode. Keep the bundled assets beside the executable and start in its directory or at the repository root. |
| [Gallery](examples/gallery.blood) | Toggle dark appearance, retarget a spring and switch on reduced motion. |
| [Editor](examples/editor.blood) | Type Unicode, select with Shift, undo and redo, paste, drop a UTF-8 file, open with Ctrl+O or save a copy with Ctrl+S. Saving normalizes line breaks to LF. |
| [Data](examples/data.blood) | Scroll a million generated rows. Home, End, Page Up, Page Down and arrows move selection. Reverse order while retaining the selected record. |
| [Workspace](examples/workspace.blood) | Change sections, open extra inspectors, adjust the slider and close any window while keeping the others live. |
| [Lights](examples/hello.blood) | Click the switch or press Tab then Space. Used for small-window measurements. |
| [Fairness](examples/fairness.blood) | Repeatedly request an immediate timer and check that the host still processes a paint. |
| [Probe](examples/probe.blood) | Open a window, draw text, publish a semantic node and exit with a status code. |

Use Ctrl+Shift+I to show control bounds, focus, hover, scale and drawing counts. On Windows the optional `SALTY_D2D=software` environment setting requests the software Direct2D target for new processes.

## Build on another platform

On [macOS](docs/macos.md) and [Linux](docs/linux.md) install the same compiler version, Clang and the platform development files. The desktop programs share their BLOOD sources.

~~~sh
mkdir -p build
blood check
blood test
blood build salty.gallery.main -o build/gallery
./build/gallery
~~~

The [browser](web/README.md) and [mobile](mobile/README.md) experiments share Lights and its event and drawing code. They currently host that example only. Their tooling is independent of the desktop build.

## Develop and test

- [API and native boundary](docs/api.md) · [Views and styling](docs/view.md) · [Layout and input](docs/layout.md) · [Variable-height lists](docs/row_heights.md) · [Key sequences](docs/keymap.md) · [Rendering](docs/render.md) · [Drawing primitives](docs/premium-api.md) · [Controls and OS services](docs/services.md)
- [Async work](docs/work.md) · [Motion](docs/motion.md) · [Independent package example](tests/consumer/README.md) · [Migration from Rune or GPUI](docs/migration.md)
- [Validation](docs/validation.md) · [Measurements and raw trials](docs/benchmarks.md) · [Source pins](upstream.lock.json) · [Licenses and notices](NOTICE.md)

~~~powershell
.\build.ps1 -Verify -Smoke
.\tests\consumer\verify.ps1
.\tests\services\ime.ps1
python tools/inventory/report.py --check
~~~

Smoke tests use a visible Windows desktop and Python 3.11 or newer. Keep the test windows unobstructed. They post events only to the launched processes. The separate upstream comparison tools are described in [the measurement guide](docs/benchmarks.md).
