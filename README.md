<h1 align="center">
  <img src="docs/screens/mark.svg" width="64" alt=""><br>
  SaltyUI
</h1>

**SaltyUI 0.5.0** · [Release notes](docs/notes-0.5.0.md) · [Managed motion](docs/motion.md) · [Controls](src/controls.blood) · [Searchable picker](docs/pickers.md)

This experimental release includes a partial port of Rune to BLOOD. Check the [capability matrix](docs/engineering/rune-parity.md) for tested behavior and remaining differences before relying on a feature.

[App authoring](docs/authoring.md) · [Migration](docs/migration.md) · [Buttons and icons](docs/controls.md) · [Flow and typography](docs/flow.md) · [Bounded edits](docs/edits.md)

Build a screen as one `El` tree. The [starter](tests/consumer/starter.blood.in) combines custom artwork, buttons, a switch and a picker. See [Preferences](examples/preferences.blood) for forms and [Library](examples/library.blood) for custom buttons and drawers. [Migrating from 0.4.0](docs/migration.md#working-with-050)

<p align="center">
  <a href="examples/gallery.blood"><img src="https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/030/release/gallery-1280-light.png" width="900" alt="Gallery with appearance controls, a preset editor, adjustable spring preview and component search"></a>
</p>

Build this branch with BLOOD 0.0.27. Run Gallery to reverse a spring, try the compact dark theme, or filter 10,000 samples. Atlas now expands thumbnails into reversible previews and searches by title or location.

<p align="center">
  Build native desktop apps in <a href="https://blood-lang.org/">BLOOD</a>.<br>
  Compose controls, draw custom views and test interactions without a window.
</p>

<p align="center">
  <strong><a href="https://github.com/KVoltNeon/SaltyUI/releases/download/v0.5.0/SaltyUI-v0.5.0.zip">Download SaltyUI 0.5.0</a></strong> &nbsp; · &nbsp;
  <a href="docs/api.md">API guide</a> &nbsp; · &nbsp;
  <a href="https://github.com/KVoltNeon/SaltyUI/releases/tag/v0.5.0">v0.5.0</a>
</p>

<p align="center">
  <a href="docs/prism.md"><img src="https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/prism.png" width="900" alt="Prism renders a luminous knot of blue, pink and gold rings. The side panel adjusts its shape, palette and playback."></a>
</p>

**[Prism](docs/prism.md)** is a motion studio built with SaltyUI. Drag the shape to rotate it, change the light and geometry, or scrub through a loop. [Build from source](examples/prism.blood) with `blood build salty.prism.main --release -o build/prism.exe`. [Windows input measurements](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/wheel-latency.md)

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/motion.png">
    <img src="https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/motion.gif" width="840" alt="A row of colored strokes moves in a wave, curls into an orbit, then opens like a fan.">
  </picture>
</p>

**[Motion](examples/motion.blood)** uses 31 springs with a 21 ms delay between strokes. Pause the animation, drag the playhead or step through the three poses with reduced motion. [How it works](docs/motion.md) · [Still frame](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/motion.png)

## A closer look at the UI

[Atlas](examples/atlas.blood) is a photo browser with a responsive grid, keyboard navigation, light and dark themes and a full-size preview. The app draws its icons, shadows, gradients and image crops with [SaltyUI primitives](docs/premium-api.md).

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas.png">
    <img src="https://raw.githubusercontent.com/KVoltNeon/SaltyUI/44a17bd4a5e10aa1254263fa40157a950a14751d/docs/screens/atlas.gif" width="900" alt="Atlas scrolls through a photo collection, saves a favorite, opens three previews and switches to dark mode.">
  </picture>
</p>

[Light](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas.png) · [Dark](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas-dark.png) · [Preview](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/atlas-detail.png) · [Compare with Rune and GPUI](docs/atlas.md)

Both recordings show real Windows clients. Motion plays one nine-second cycle at 30 captured frames per second. Atlas uses selected frames and slows short transitions for readability. [Reproduce the captures](tools/showcase/README.md)

## Try it

The [complete ZIP](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.5.0/SaltyUI-v0.5.0.zip) includes the framework, drawing and image APIs, editable app, tests, documentation and 12 Windows demos.

**Windows x64** · Extract the ZIP, open `Windows` and run `gallery.exe`, `prism.exe`, `motion.exe` or `atlas.exe`. Keep the assets folder beside the executables. These builds are unsigned and may need the [Visual C++ runtime](docs/toolchain.md). Press Ctrl+Shift+I to inspect controls, hit targets and drawing counts.

| [Workspace](examples/workspace.blood) | [Data](examples/data.blood) | [Editor](examples/editor.blood) |
| --- | --- | --- |
| [![Two-pane project dashboard](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/workspace.png)](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/workspace.png) | [![Table scrolled to row one million](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/data.png)](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/data.png) | [![Editor with multilingual text](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/editor.png)](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/editor.png) |
| Open an inspector and change shared state across windows. | Press End to jump to the millionth virtualized row. | Edit Unicode text, undo changes or drop a UTF-8 file. |

[Gallery](examples/gallery.blood) demonstrates interruptible springs and theming. [Lights](examples/hello.blood) shows a small custom switch. [All screenshots](docs/screens/README.md)

The ZIP includes these four apps. Build them from source with `.\build.ps1 -Demos preferences,library,console,sona` on Windows. To build just the preferences app with BLOOD, run `blood build salty.preferences.main`.

- [Sona](docs/sona.md) simulates playback. Press Q to open the queue or N to expand Now Playing. Use a writable folder for its session file.
- [Reading preferences](examples/preferences.blood) updates a chapter preview as you change text size, search editions or edit the heading. Try the [segmented buttons](docs/segmented.md) with the arrow keys, clear the [required field](docs/form-field.md) and open the [reading details](docs/reflow.md).
- [Vesper](examples/library.blood) combines transport controls, composable rows and an animated queue. Keep `assets/atlas` beside the executable.
- [Archive log](examples/console.blood) uses a responsive grid, a searchable region picker and visual rows to inspect incidents.

## Start an app

Open `App` in the [extracted download](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.5.0/SaltyUI-v0.5.0.zip). With BLOOD 0.0.27 and your [platform tools](#build-from-source) installed, run these commands there.

~~~sh
blood run salty.blood -- offline
blood test
blood build desk.main -o counter.exe
~~~

Open `counter.exe` on Windows. On macOS or Linux use `-o counter` and run `./counter`. The app includes its pinned framework archive. Edit `desk/main.blood` to change the button or how it responds to activation.

~~~blood
@derive(Copy, std.Json)
priv enum Intent { Add, Theme, Clear }

priv fn counter(count: u64) -> salty.El {
    salty.row().center().gap(9.0).radius(21.0).fill(0x17634aff).color(0xffffffff)
        .named("add").press("Count $count, add one",Intent.Add).hover_fill(0x20795cff).press_scale(0.94)
        .child(salty.icon(salty.Icon.plus(),17.0))
        .child(salty.text("Count $count").named("count").center().font(15.0,600))
}
~~~

The [photo counter](tests/consumer/starter.blood.in) exposes the icon and changing caption as one button. Its tests activate the counter, reverse the theme switch, filter the photo picker and check that the animation clock settles.

[Local development, updates and rollback](docs/updates.md) · [Application walkthrough](docs/api.md) · [App authoring](docs/authoring.md) · [Migration](docs/migration.md) · [Consumer recipes](tests/consumer/recipes.blood.in)

## Build from source

Use BLOOD 0.0.27 and the native toolchain for your platform, both for this checkout and for `Framework` in the v0.5.0 ZIP. GitHub's language breakdown currently omits `.blood` files.

| Source | What runs there |
| --- | --- |
| [Framework](src) · [Examples](examples) · [Updater](tools/release/salty.blood.in) | BLOOD handles application logic, layout, input, drawing commands, animation and package updates. |
| [Platform bindings](native) | C++ calls Win32, Direct2D and DirectWrite. Objective-C calls Cocoa and Core Graphics. C connects to GTK, Cairo and Pango. |
| [Maintainer tools](tools) | Python and PowerShell automate packaging, capture and testing. Rust and Cargo build the optional Rune and GPUI comparisons. |

**[Windows](docs/toolchain.md)** · Install LLVM, Visual Studio C++ Build Tools and a Windows SDK. The build script verifies and installs BLOOD outside the repository. If it reports `could not start clang.exe`, set `$env:BLOOD_CC` to the full path of your LLVM installation's `clang.exe` in the build shell.

~~~powershell
.\build.ps1 -Verify
.\build\motion.exe
.\build\atlas.exe
~~~

**[macOS](docs/macos.md) and [Linux](docs/linux.md)** · Install BLOOD, Clang and the platform development files. From the repository root run

~~~sh
./blood.sh check
./blood.sh test
./blood.sh build salty.motion.main -o motion
./motion
~~~

The repository build scripts and validation runner enforce a [maximum BLOOD cache threshold of 2 GiB](docs/toolchain.md#shared-build-cache). On Linux and macOS, `./blood.sh` applies it without changing your shell profile. For [bare `blood` commands on Linux](docs/toolchain.md#bare-commands-on-linux), run `./tools/toolchain/setup-cache.sh` once and open a new terminal.

## Documentation

| Area | Guides |
| --- | --- |
| Author | [App authoring](docs/authoring.md) · [Migration](docs/migration.md) · [Buttons and icons](docs/controls.md) · [Flow and typography](docs/flow.md) · [Bounded edits](docs/edits.md) |
| Compose | [Views and styles](docs/view.md) · [Layout and events](docs/layout.md) · [Variable-height lists](docs/row_heights.md) |
| Draw | [Rendering](docs/render.md) · [Images and paths](docs/premium-api.md) · [Motion](docs/motion.md) |
| Interact | [Controls and system services](docs/services.md) · [Keyboard shortcuts](docs/keymap.md) · [Async work](docs/work.md) |
| Test | [Platform checks](docs/validation.md) · [Quick perf feedback](docs/quick-perf.md) · [Benchmarks](docs/benchmarks.md) · [Atlas measurements](docs/atlas.md) |

SaltyUI is **experimental**. APIs may change before 1.0. Windows has the most interactive testing. macOS and Linux have native builds, while [mobile](mobile/README.md) and [web](web/README.md) currently host only the Lights example. [Coverage](inventory/README.md) tracks work toward Rune and GPUI behavior. [Open issues and priorities](BOARD.md) include text input, accessibility and large image collections.

[Contribute](CONTRIBUTING.md) · [MIT license](LICENSE) · [Third-party notices](NOTICE.md)
