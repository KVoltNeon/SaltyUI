# Controls and desktop services

The application owns each value and assigns a stable nonzero key per window. A view emits drawing commands and labels in paint order. The retained frame maps native input back to those same keys. A view can be rebuilt in a headless test using `Frame.new` and a zero handle.

## Controls

Each [control](../src/widgets.blood) records its own semantic entry and enabled hit target. Register each key once. Return values indicate whether registration succeeded. A disabled control still paints and exposes its name. A fully clipped control returns false. Reuse the same key across reordering, resizing and redraw. Keep a slider's bounds in sync between paint and event handling.

~~~blood
// In Application.view, where app and f are the current model and frame.
let rect = salty.Rect.new(16.0, 24.0, 180.0, 32.0)
let _ = f.checkbox(21, rect, "Show details", app.details)
let button = salty.Rect.new(16.0, 68.0, 120.0, 34.0)
let _ = f.button(22, button, "Open file", .{ theme: salty.WidgetTheme.dark() })
~~~

~~~blood
// In Application.event, where out is the command buffer.
if e.kind == .Activate && e.data.key == 21 {
    app.details = !app.details
    return .Redraw
}
if e.kind == .Activate && e.data.key == 22 { out.send(.Open) }
~~~

| Control | Behavior |
| --- | --- |
| `f.button(key, rect, label)` | The application receives `.Activate` for the enabled key. |
| `f.checkbox(key, rect, label, checked)` | Clicking the checkmark or caption activates the same control. |
| `f.switch_control(key, rect, label, checked)` | At widths of 48 DIPs or less the name remains available to assistive technology while the track is shown alone. |
| `f.slider(slider, label, value)` | Use `slider.change(f, e, value)` in the event handler. It returns an optional replacement value for drags and focused arrow, Home and End keys. Pointer adjustment is continuous. Keyboard step defaults to 0.01. |

`WidgetStyle` accepts `disabled` and a `WidgetTheme` with surface, text, focus, accent and interaction colors, an independent radius and type size. Use it as the final argument of the button, checkbox or switch. For a slider set its `style` field. Colors use 0xRRGGBBAA. Geometry is in logical device independent pixels.

## Effects and replies

The [command executor](../src/effects.blood) runs effects after event handling. Desktop views can send commands without gaining direct access to the operating system. Headless tests inspect `out.items` and deliver recorded reply events.

| Request | Result |
| --- | --- |
| `.Copy(text)` | Plain Unicode clipboard text. Failure yields `.Error`. |
| `.Paste` | `.Paste` with text or an empty string. |
| `.Menu(labels)` | A context menu at the pointer. `.Menu` returns the one-based original label index in `data.key`. Empty labels separate groups. Cancel returns zero. |
| `.Open`, `.Read(path)` | Read UTF-8 file contents into `.Opened` or report `.Error`. The native open picker selects an existing file. |
| `.SaveAs(text)` | The selected path is returned in `.Saved` after writing. The Windows picker confirms overwrites. Cancellation produces no event. |

Native dialogs and menu tracking are synchronous. Text clipboard reads are capped at 64 MiB of UTF-8. A clipboard change between sizing and retry can yield empty text. Embedded NUL characters are rejected on clipboard writes and in menu labels. Dialog failure and cancellation both return an empty path. Rich clipboard formats, drag transfer between arbitrary applications, nested menus, custom dialog filters and asynchronous file selection remain open.

## Check control semantics

After drawing, `f.access.find` matches a key, role and exact state. Omitted flags must be false, including focus. Missing keys never match. Use `f.access.entry(key)` when other flags may vary.

To check an inspected label, call `f.enable_inspection(true)` before drawing. After commit, check the entry and label with the same key.

~~~blood
assert f.access.find(25,.CheckBox,.{ checked: true }).is_some()
assert f.access.find(26,.CheckBox,.{ disabled: true }).is_some()
assert f.snapshot().nodes.any({ n => n.key == 26 && n.label == "Locked" })
assert !f.access.actionable(26)
~~~

`locate` uses a logical name, which may differ from the label. A disabled control keeps its semantic entry. A clipped row can keep an inspection label after losing its entry. Editors redact their labels. These checks cover the frame and inspection data. Native name queries require a platform accessibility probe.

## Native boundary

The [BLOOD declarations](../src/services.blood) lower byte slices to pointer and size_t. Windows accepts borrowed HWND tokens on the owning UI thread. String input remains valid only during the call. Output functions report the required UTF-8 byte count. Never consume more bytes than capacity. The [Windows bridge](../native/services_win.cpp) converts to UTF-16 only at Win32 calls. It relinquishes a successful clipboard allocation to the OS, destroys temporary menus after selection and releases dialog buffers before returning.

For a custom control add a key, role, name, value, rectangle and optional `AccessibleState` to `f.access`. The runtime publishes the complete snapshot after a successful presentation. Keys must be unique, and only one enabled item may have focus. Each native entry contains a 64-bit key, two 32-bit fields for role and state, then four 32-bit floats for x, y, width and height. State bits 1, 2 and 4 encode focus, disabled and checked. Bits 8, 16 and 32 encode selected, expanded and collapsed. Expanded and collapsed are mutually exclusive. Both remain clear on controls without disclosure. Name and value pairs follow node order in a separate NUL-delimited UTF-8 buffer. Both slices are borrowed only until `Services.publish` returns.

The [picker](pickers.md) advertises a collapsed trigger or an expanded list, a labelled editor when searchable, and the visible list items. Selected and keyboard-active choices can differ. The MSAA [picker probe](../tests/services/picker.ps1) exercises disclosure, disabled state, selected flags and default actions on the public snapshot. The separate MSAA `get_accSelection` query is unimplemented.

Windows exposes simple children of the client object through Microsoft Active Accessibility (MSAA). The window owns a COM reference, and clients can retain their own references. A publish replaces the copied labels and values. A default action posts the stable key to the window for normal `.Activate` dispatch. Destruction disconnects the provider and drops the window reference. Child numbers can change with order. Keep application state keyed by the element key. Native UI Automation text and range patterns, hierarchical accessible children, screen reader sessions and accessible slider adjustment remain unverified or missing.

For a queried MSAA provider with a location listener, the Windows host reports focused-child movement individually. It reports a single moving nonfocused child by child number and coalesces multiple nonfocused moves into one client location event. A reorder replaces these movement notifications. `accSelect` verifies native focus before posting a focus request and the window checks focus again on delivery. See the [Windows accessibility probe](../tests/services/accessibility.ps1).

## Reproduce the checks

The [BLOOD tests](../tests/services/) cover duplicate keys, focus ownership, invalid input, disabled hit targets, control registration and keyboard and pointer slider changes. With the Lights executable built, run the separate-process Windows test.

~~~powershell
& .\tests\services\accessibility.ps1 -Executable .\build\hello.exe
~~~

On Windows 11 x86-64 the test checked the switch name, checkbox role, unchecked state, screen bounds, hit testing, default action, subsequent checked state, Tab and Space input, and clean shutdown. It passed in Windows PowerShell 5.1 and PowerShell 7.7. It leaves the clipboard untouched. The invalid-handle tests do not exercise a user choosing files or publishing live clipboard data. See the [Linux](linux.md) and [macOS](macos.md) backend notes for their separate verification status.
