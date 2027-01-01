# Linux desktop backend

The [GTK 3 adapter](../native/desktop_linux.c) implements the same Desktop, Graphics and Services calls as the Windows adapter. It targets GTK 3.24 on x86-64 Ubuntu 24.04. GDK selects X11 or Wayland. These are two display-server paths through the same binding. Neither direct compositor protocols nor GPU submission are exposed.

## Reproduction

Install BLOOD 0.0.30 and place it on PATH. Linux ARM64 requires Clang 18 or later. Run the commands below from the checkout root. [`./blood.sh`](toolchain.md#shared-build-cache) supplies the 2 GiB cache threshold. The root package lists the Ubuntu GTK, GLib, Pango, PangoFT2, Fontconfig, HarfBuzz, FreeType, ATK and Cairo headers and libraries. To check a different distribution, compare its pkg-config flags to the manifest.

For [bare `blood` commands](toolchain.md#bare-commands-on-linux) across projects, run `./tools/toolchain/setup-cache.sh` once as your regular user and open a new terminal.

```sh
sudo apt-get install clang lld libgtk-3-dev libpango1.0-dev libharfbuzz-dev libfreetype-dev libcairo2-dev xvfb xauth weston at-spi2-core dbus-x11
clang -Wall -Wextra -Wno-unused-parameter -Werror $(pkg-config --cflags gtk+-3.0 pangocairo pangoft2 fontconfig harfbuzz freetype2) -c native/desktop_linux.c -o /tmp/salty-linux.o
mkdir -p build
clang tests/services/font_linux.c -o build/font-linux $(pkg-config --cflags --libs gtk+-3.0 pangocairo pangoft2 fontconfig harfbuzz freetype2) -lm
./build/font-linux
./blood.sh check
./blood.sh build salty.probe.main -o build/probe
GDK_BACKEND=x11 xvfb-run -a dbus-run-session -- ./build/probe
./blood.sh build salty.scale2.main -o build/scale2
./blood.sh build salty.fairness.main -o build/fairness
GDK_SCALE=2 xvfb-run -a dbus-run-session -- timeout 20s ./build/scale2
xvfb-run -a -s "-screen 0 2048x1280x24" dbus-run-session -- bash tools/wayland.sh
xvfb-run -a ./blood.sh test
./blood.sh build salty.hello.main -o build/hello
GDK_BACKEND=wayland ./build/hello
```

Run the last command inside a Wayland session. The probe initializes GTK, requests a window, waits for a paint, submits a scene and publishes an accessibility node. It does not verify the pixels shown by the compositor. A passing Xvfb run covers X11 only.

## Private font metrics

Plain `install_font(path)` uses the font's default optical size when present. Passing tracking or display overrides retains size-dependent optical sizing. The Linux adapter inspects the font once at installation with HarfBuzz and releases the temporary face and file mapping. When the file has a weight axis, a callback on the private Pango map prefers that file even if the host offers static faces with the same family name. The map, its copy of the path and the Cairo options last for the process. GTK dialogs and explicit system serif and monospace labels retain their own settings.

For plain, untracked text the adapter borrows the primary font’s coverage from the [configuration retained by the private map](https://docs.gtk.org/PangoFc/method.FontMap.set_config.html). When a missing character is followed by ordinary spaces, it [disables Pango fallback](https://docs.gtk.org/Pango/func.attr_fallback_new.html) on those spaces if the primary font supplies them. Otherwise a fallback font can change the distance between words and shift every subsequent caret. Spaces followed by a combining mark or joiner keep their original shaping. The same attributes apply to measurement, hit testing and painting.

Default private fonts preserve fractional advances. Labels align to a device pixel using the primary font's ascent and descent and [Rune's half-leading convention](https://github.com/anomalyco/rune/blob/4db55851f18452a370df9d319540199819501983/crates/rune-text/src/engine/spans.rs). The renderer uses Pango's ink bounds to keep accents and fallback glyphs inside tight lines when possible. Actual hinted glyphs may extend beyond the reported bounds. Leave room for accents and test short line heights with the languages your app supports.

For a private variable font with an optical size axis and no TrueType hint program, the Linux adapter asks FreeType to raise small lowercase letters to the pixel grid through 14 pixels per em. At 13 px this also restores the capital height of the bundled Inter. The adapter checks the file of the shaped run, borrows Cairo's scaled font and locks the FreeType face only to read or write its `increase-x-height` property. It saves the prior limit and restores it after painting. This affects neither the C ABI nor the file on disk. If the property is unavailable, drawing continues with the font's existing settings.

The [Linux font probe](../tests/services/font_linux.c) checks scoped settings, kerning, tracked and plain layouts, UTF-8 fallback baselines at 1x and 2x, and caret hit round trips. Installed fonts and FreeType builds can change glyph coverage and pixel output.

## ABI and lifetime

- GTK and the GLib queue run on one UI thread. Opaque 64-bit tokens index live windows. Closing removes pending messages, destroys the GTK window and its input method, drops the last trigger event, unregisters accessibility children and releases the Cairo image.
- Coordinates are logical pixels. Size or GTK scale changes discard the old image and enqueue a paint. Rendering uses a scaled Cairo ARGB32 backing per window. Expose events repaint from that image. A completed scene schedules a GTK draw. During a captured single-slider drag a mapped X11 window can present the backing image immediately if the drawing area fills the toplevel. The idle event pump can block until the next GLib source or BLOOD deadline.
- A packet owns its optional UTF-8 payload until the next take. IM context preedit and commit are separate. Keyboard codes normalize navigation and punctuation for the common action layer. Printable key events including Space are forwarded before GTK filters them outside active preedit. Unmapped keys use zero and committed text arrives separately. GDK handles native pointer grabs. File drops emit one `DropFile` per local URI, in source order. Use `event.accepts_extensions(["png", "jpg"])` for per-file filtering. Wayland also delivers plain text as `DropText` at the drop coordinates. URI lists take priority over text. Route the event to Field.handle for plain editable fields. The field requests focus and a shaped text hit, then inserts and selects the dropped text in one undo step. Custom handlers can use `frame.drop_target(event)` to check the visible destination.
- Pango shapes system or [private app fonts](api.md), resolves fallback, maps hit positions to UTF-8 byte indices and supplies visual ranges for selections. Metrics, hit testing and selection marks expect one line. Font coverage and fallback depend on installed fonts. A marked composition exposes its text only. Inline composition styling, surrounding-text queries and selection replacement still need a broader input method contract.
- Discrete vertical wheel steps report one unit. Smooth scrolling forwards negated GTK vertical deltas. The application chooses the conversion to logical pixels. Horizontal deltas, gesture phases and inertia metadata are currently discarded.
- The clipboard, native open/save chooser and pointer menu use synchronous GTK calls. Use `clipboard_write_formats(hwnd, ClipboardOffer.new().text("Hello").html("<b>Hello</b>"))` to publish multiple eager forms in a single ownership change. GTK copies each payload for delayed requests and releases it on ownership loss. Each form is limited to 32 MiB. Other desktop hosts currently receive only the plain-text fallback. A rejected offer fails the cut before deletion. A context menu needs a preceding button event. GTK modal loops may queue more events until control returns to BLOOD.
- The GTK drawing area exposes virtual ATK children with names, descriptions, roles, state, bounds and activation on actionable nodes. The current snapshot reuses a child at the same position and key. Changes in order rebuild the affected accessible nodes.

## Validation and gaps

Clang 23.1.6 on Windows produced an x86-64 Linux object using Ubuntu 24.04 headers extracted separately from the Noble main archive. The compile used GTK 3.24.41, Pango 1.52.1 and Cairo 1.18.0 with warnings treated as errors except unused callback arguments. Cross-compilation alone does not demonstrate linking, input, presentation or AT-SPI behavior. The [Ubuntu 24.04 job](https://github.com/KVoltNeon/SaltyUI/actions/runs/52216330260) also linked the demos, opened the native probe under Xvfb and ran the suite. A [later job](https://github.com/KVoltNeon/SaltyUI/actions/runs/52219016443/job/161480301890) also ran the native probe against headless Weston configured at 2x. That configuration emitted a GTK keyboard seat warning and did not check the negotiated scale.

The [current matrix](https://github.com/KVoltNeon/SaltyUI/actions/runs/52220463973/job/161484926088) runs Weston under Xvfb with a virtual input seat. A [second probe](../examples/scale2.blood) requires a 2x paint packet on both GDK backends. It passed along with the timer probe and 78 tests. The AT-SPI registry started. The virtual display reported no DRI3 device and Weston disabled explicit GPU synchronization. No physical DPI, GPU timing or assistive client claim follows from this run.

Pending checks include real Wayland and X11 sessions, compositor scale changes, IME input with IBus and Fcitx, fractional scaling, portals, clipboard manager persistence, Orca, mixed-direction selection, very large buffers and repeated teardown. Missing features include horizontal and touch gestures, outgoing drag payloads, explicit Wayland layer-shell support, ATK editable text and value interfaces, GPU rendering and partial damage.
