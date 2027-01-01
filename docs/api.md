# Desktop API

[The photo counter](../tests/consumer/starter.blood.in) demonstrates measured composition, appearance changes and search in a standalone package. [Gallery](../examples/gallery.blood) adds a virtual list, motion curves and a modal dialog. The [small Counter](../tests/consumer/main.blood.in) remains the compatibility fixture.

## Text and image bindings

Text operations borrow UTF-8 for the call. An ordinary numeric weight retains the default family. For `FontFamily.weight`, mask the weight word with `0xfffff000`. Tags `0x53551000` and `0x53552000` select serif and monospace. The low 12 bits encode a weight from 1 through 999. This descriptor owns no native resources. Include the full word in cache identity. The preview mobile bridge falls back to the numeric weight. Windows uses Georgia and Consolas. Other desktop hosts request available equivalents. The [image contract](premium-api.md) covers raster storage and image positioning.

## Start an application

Implement `salty.Application`. Its two methods are pure with respect to the host. The caller supplies native providers at the entry point. BLOOD 0.0.27 requires trait methods to be pure, so every host operation requested by a view travels through a typed command.

~~~blood
namespace desk

@derive(Copy)
priv struct Model { priv count: u64 = 0 }

@derive(Copy, std.Json)
priv enum Action { Add }

impl salty.Application for Model {
    fn view(app: Model, mut f: salty.Frame) {
        let _ = f.show_actions<Action>(salty.col().named("root").pad(20.0).gap(8.0)
            .child(salty.label("total","Count  ${app.count}").h(38.0))
            .child(salty.button("plus","Add one",Action.Add).h(36.0)))
    }

    fn event(mut app: Model, e: salty.Event, f: salty.Frame, mut _out: salty.Commands) -> salty.Update {
        if f.action<Action>(e) is .Some(.Add) {
            app.count += 1
            return .Redraw
        }
        .Quiet
    }
}

pub fn main() -> u8 needs { std.sys.Fs } {
    provide { salty.Desktop, salty.Graphics, salty.Services } {
        let model = Model {}
        salty.run(mut model, [salty.WindowSpec { title: "Counter", width: 280, height: 136 }])
    }
}
~~~

The entry grants filesystem access to the desktop runner for open and save commands. Native calls are trusted. See the [workspace manifest](../tests/consumer/README.md) for dependency grants, installation and the root-only toolchain field.

## Images, overlays and window controls

Use [Frame.image, gradient, icon, vector and shadow](premium-api.md) alongside the standard text and geometry commands. When opening a blocking overlay, `frame.begin_modal()` clears the current pointer targets, focus order and semantic nodes while retaining the painted scene. Register the overlay's targets after that call. Store the invoker's key and restore focus when returning to the main view. See [Atlas](../examples/atlas.blood) for a working implementation.

On Windows, `WindowSpec.caption` accepts a `Caption` with a positive logical height. Its left and right insets exclude the title bar's controls from native dragging. Draw your minimize, maximize and close controls only when `frame.custom_caption` is true. Use `out.send(.Minimize)`, `out.send(.ToggleMaximize)` and the normal close update. The native system frame is the fallback on macOS and Linux. Windows custom chrome still needs testing with snap layouts, high contrast, taskbar placement and multiple monitors.

The optional Windows flags `instant` and `adaptive` are independent and default to false. The former skips system window transitions. The latter paints in software while preparing the hardware target. See [renderer lifetime](render.md) for caveats.

`WindowSpec.dark_caption` requests a dark system caption on Windows. `media_keys` delivers foreground media commands as key events. Both default to false and use bits 4 and 8 respectively in `sui_open_config`. Next, previous and toggle use the corresponding Windows virtual keys. Separate play and pause use 0x1002E and 0x1002F. No global hotkeys are registered.

`WindowSpec.min_width` and `min_height` set desktop client resize limits in logical units. Zero leaves that dimension at its platform default. On the window thread, `void sui_window_minimum(uint64_t handle, int32_t width, int32_t height)` borrows a live window handle and copies the limits into window state. Ownership and close behavior stay with the caller.

For a private Windows or Linux font, call `salty.install_font(path, tracking, display_at, display_em)` with the Graphics capability before creating windows or measuring text. Tracking is in DIPs. At and above a positive display threshold, spacing becomes the font size times display_em. Drawing, measurement, caret and hit testing share the selection. The native call `uint32_t sui_render_install_font(const char *path, size_t n, float tracking, float display_at, float display_em)` borrows a nonempty UTF-8 path without embedded NUL for the call. A successful selection retains a private DirectWrite collection or Pango font map with its own Fontconfig configuration for the process lifetime. Keep the file available. A plain install uses the font’s default optical size. Display tracking retains the configured display behavior. On Linux the private selection retains the immutable Cairo font options and a temporary HarfBuzz face supplies the optical default and hint table information. The bridge releases the temporary face and its source data before returning. No system font is installed. Invalid input, unsupported hosts and a second selection return zero and leave the current font in place.

Pass nonzero tracking to `measure_text` or `Frame.label_width` for display text with explicit spacing. It overrides installed tracking. The graphics call `uint32_t sui_render_tracked_metrics(const char *bytes, size_t n, float size, uint32_t weight, float tracking, Metrics *out)` borrows UTF-8 and the output buffer for the call. Zero tracking uses ordinary metrics. It returns one on success. The host shares spacing and shaping with tracked drawing. Editable fields use the font defaults.

Private Windows fonts use grayscale antialiasing and fractional positioning for consistency across opacity layers. DirectWrite rendering parameters live alongside the private collection. The host falls back to the system rendering parameters if creation fails. See [tracked display text and passive frames](premium-api.md#native-contract).

## Lifetime and rendering

1. [run](../src/app.blood) starts one UI thread's desktop session. The caller owns the model across all windows. Supply a nonempty slice of `WindowSpec` values. The spec index is stable even when another window closes. Dynamic windows take the next unused index. When a window closes, the runner drops its frame and cancels its outstanding timers. Handles are borrowed, native, thread-affine and invalid after close. A startup failure returns 2 and presentation failure returns 3. Normal termination returns 0.
2. [next_event](../src/window.blood) decodes the host packet and transfers owned UTF-8 into an Event. Host events, timeouts and the Ready event carry monotonic nanoseconds. Synchronous command replies can have time_ns set to zero. [Frame animation](motion.md) samples one paint timestamp across all controls. Each window owns one animation wake independent of application timer tokens. The event loop waits for the nearest deadline or input.
3. [dispatch](../src/app.blood) uses the most recently committed hit targets. Later targets win. Tab traverses eligible targets. Shift reverses traversal. A matching primary press and release, Enter or Space produces Activate when the raw event returns Quiet. The app still receives held keys. A reported Enter or Space repeat skips default activation and picker acceptance. Arrow and Tab navigation still repeat. Buttons and checkboxes suppress the paired text space for Space activation and its repeats, even if the action moves focus. A fresh key, composition, focus loss or pointer down clears suppression. A control can also be activated by an accessibility adapter. Capture loss or focus loss clears the press. Ctrl+Shift+I toggles the frame inspector.
4. Return Quiet to leave paint alone, Redraw to request the source window, All to refresh the live windows, Close to close the source or Veto to reject an incoming close. Close requests are accepted unless explicitly vetoed. The shell cancels that window's timers and frees its resources.
5. On Paint, the runner clears frame scratch buffers, applies dimensions and scale, calls view, then commits IDs and visible targets. Newly requested label widths can trigger a second view pass at the same timestamp. Only the final layout updates animation targets. [draw_at](../src/replay.blood) accepts the same paint timestamp for headless tests. [Scene](../src/render.blood) owns the commands and text bytes until the next frame. Native presentation precedes accessibility publication. Each window receives Ready once with its stable index in data.key after its first successful paint and presentation, or at the first event loop turn where its one-second deadline has elapsed. A later paint cannot repeat the notification. Use that event to queue initial commands. The regular runner currently treats publication failure as best effort. The probe checks its return code.
6. In `event`, append commands with `out.send(...)`. Leave earlier entries intact. The desktop runner executes commands in issue order after the callback. Immediate replies go to the same application and new commands join the tail of the queue. An unbounded reply cycle will block the UI. Headless `dispatch` applies newly appended `Focus`, `RevealRow` and `ReduceMotion` commands in order and keeps the command log for inspection. Both paths skip pending commands on `Close`. See [reply timing](#inspection-and-tests) when replaying host operations.

For a custom keyboard action, check `e.key_repeat()` to recognize a held key. On `KeyDown`, Win32 and AppKit set `Packet.delta` to `1.0` for auto-repeat. Use the same marker in synthetic events. An unmarked down counts as a fresh press, even if the previous release was missed. The GTK 3 host leaves repeats unmarked. Wheel distance and modifier bits are unchanged.

### Saved placement and application requests

[WindowPlacement](../src/window_placement.blood) stores physical desktop pixels. Its logical helpers divide by the saved scale, using 1 for a nonpositive or nonfinite scale. Supply connected display areas to `reopen_position` in physical pixels on Windows or X11 and logical points on macOS. It returns the saved physical origin only if one display leaves a draggable title bar visible, or sufficient frame area for full screen. Omit the position on Wayland. `PlacementWatch` coalesces dirty notifications and deduplicates successful samples. The host must still supply the sample and apply the result.

Set `WindowSpec.watch_placement` on GTK X11 to receive `Placement` events. Read `e.window_placement()` for the frame and client origins, client size, display, work area, scale and window state. The runner sets bit 16 in `sui_open_config`. Native event 23 carries a UTF-8 JSON array of 15 signed integers in GTK logical units. The fields are frame x/y, client x/y, client width/height, display x/y/width/height, work area x/y/width/height and state flags (1 maximized, 2 minimized, 4 full screen). The normal event queue owns this payload until `sui_take`. Wayland does not publish window positions.

Use `out.focus_window(index)` with the target's stable `Frame.index`. The last request wins. After sibling commands the desktop runner uses window action 5 to restore a minimized target and request foreground focus. It ignores stale, closed and hidden targets. Headless callers can inspect the request once with `out.take_focus_window()`.

In an event, `out.hide_app()` and `out.unhide_app()` request whole-application visibility. The last call wins across immediate replies. The desktop runner skips visibility when closing the last window. It calls `void sui_window_action(uint64_t token, uint32_t action)` on the UI thread with token zero and action 3 for hide or 4 for unhide. AppKit performs the action synchronously. Other desktop platforms ignore it. No handle or storage is transferred. Headless callers can drain the request once with `take_app_hide_request()`.

For [headless quit consent](../src/quit.blood), queue `request_quit`, `request_relaunch` or `cancel_quit` on the command buffer and drain it with `QuitConsentState.drain`. After a wake, pass the combined window response to `decided`. Deferral preserves an update or relaunch across later requests until cancellation. Session end suppresses relaunch. The desktop runner does not yet dispatch consent hooks or perform relaunch.

### Desktop animation waits

`uint32_t sui_next_ns(SuiEvent *event, uint32_t ns)` has the same packet, return value and payload ownership as `sui_next`. The host borrows the output pointer for one call. A successful event still requires the matching `sui_take`. All durations are finite, including UINT32_MAX. Zero polls. Windows rounds up to the next 100 ns timer unit and keeps a single budget across message dispatch. Linux and macOS round up to whole milliseconds. The runner uses the shorter wait only for a pending animation that precedes the normal millisecond timeout. Input can wake the thread earlier. Timer resolution and display delivery remain host dependent.

The Windows graphics binding borrows the active surface on the drawing thread between `sui_render_begin` and `sui_render_end`. Only calls for the same window can reuse this lookup. Ending or releasing the surface clears the borrow, including on device loss. The window retains ownership.

### Repeated backgrounds

Call `f.scene.cache_background()` immediately before the first continuously changing element. Keep drawing the entire frame, including the background. The desktop runner compares every command, data byte and clear color up to the first eligible hint. Only the graphics submission can be reused. Hit targets, accessibility, focus and animation still update on each frame. A fade or mask crossing the boundary cancels the hint. The hint accepts at most one open rectangular clip, 4,096 commands and 256 KiB of variable data. Direct `Scene.present` always replays the full scene.

The graphics ABI `uint32_t sui_render_backdrop(uint64_t hwnd, uint32_t save)` borrows the window during an active draw with no open clips or layers. Pass 1 to copy the current target after two matching submissions, or 0 to draw the previous frame's copy when BLOOD has checked the prefix. Success returns 1. A zero result falls back to ordinary drawing. Direct2D owns at most one opaque BGRA bitmap of up to 16 MiB per surface, checks size, DPI, image revisions and directory notifications, and releases the copy on text reset, target replacement or destruction. Other backends currently return zero. No scene data crosses the call by reference.

On Linux the private `sui_render_premium` kind 21 borrows a byte slice for one clipped label draw. The first 256 bytes map grayscale coverage to alpha and the remaining bytes are the UTF-8 text. The rectangle is in logical units, `a` is RGBA, `b` is weight, `radius` is font size and `width` is unused. The host owns the temporary Pango layout and Cairo alpha group. It releases them before returning. System fonts and color glyphs use ordinary label drawing. For a single scalable run the adapter borrows Pango's scaled font and uses a temporary Cairo glyph array. It frees the array and restores the font setting before returning.

Linux kind 22 hints that the active draw tracks a captured thumb. It carries no data and applies to this submission only. At `sui_render_end` a mapped X11 window whose content fills the toplevel can draw the retained backing image immediately. The host opens and closes one GDK drawing context on the UI thread. The window keeps ownership of its backing surface. Other windows continue through the GTK draw queue.

## Identity and state

Manual control keys are positive integers below 2^63. Zero means absent. [Frame.key](../src/app.blood) interns exact parent and name pairs into the upper half of the ID space. Names are unique among siblings. Reordering preserves identity. Omission at commit expires the path, so later insertion creates a new identity. [Frame.path](../src/view.blood) reads committed IDs during input. Its result is local to that frame's window. A keyed name preserves identity and does not automatically allocate model data.

[Store](../src/state.blood) owns typed values with generation-checked slots. An Entity is a non-owning key local to its creating store. Keep the store and its keys together. Other stores reject the key. Polling a Watch against another store leaves its pending changes intact. Reads clone. Set publishes a new revision. Use `set_if_changed` to skip equal values or `touch` to publish a change inside a retained handle. Remove invalidates old handles before slot reuse. A Watch reports coalesced changes when polled, including disappearance. The application decides which windows to invalidate.

For [memoized subtrees](../src/memoized_subtrees.blood), call `cache.begin(frame, environment)` each pass and `cache.apply()` after commit. Inside `cache.region(id, store) { mut reads => ... }`, use `reads.read(store, key)` to subscribe to the entries used by that build. Each region tracks one store. Read `reads.window_width()` or `reads.window_height()` to rebuild when that dimension changes. Use `reads.window_size()` for both. Each rebuild replaces the previous set of state and size dependencies.

Keep theme changes in the environment. Wrap scoped builds in `cache.provide(handle) { mut scoped => ... }` and read `handle.value()` inside the closure. Keep each `Provided` handle across passes. A replacement invalidates nested entries even for an equal value. Call `cache.clear()` between passes after a successful code reload. For other changing captures, use `cache.memo(id, version)` with an explicit version instead.

## Commands and events

| Command | Effect or reply |
| --- | --- |
| Copy, Paste | Plain Unicode clipboard. Paste replies with Paste. Copy failure reports Error. Empty and inaccessible clipboard reads share an empty string. Document ignores empty paste. |
| Cut | Write the selected text, then reply with Copied and the text, or Error. Forward both replies to Document.edit. It verifies that the selection was preserved before deleting anything. |
| Open, Read, SaveAs | Native chooser or explicit path. Opened supplies text, Saved supplies the path, Error supplies a message. Cancel has no reply. Synchronous file access can block. |
| Menu | Native context menu with one-based result in Menu. Zero means cancelled. |
| Hit | Measure a single line. Hit returns a UTF-8 byte offset adjusted by start. A failed hit has no reply. |
| OpenWindow | Open a WindowSpec, then send WindowOpened with the new logical index in data.key to the requesting frame. Failure sends Error. Requests are processed in order and do not run after Close. |
| InWindow | Send `out.send(.InWindow { index, action:.Focus(key) })` or use `.RevealRow(key)` with a key from the target frame. The current window applies the action in queue order. Other live windows receive queued actions in order after same-turn opens, even when the source closes. Closing skips local actions. Closed and unknown targets are ignored. This preserves native window activation. |
| Focus | Focus a live target, including a mounted editor in a clipped row. An unmounted target releases the old editor immediately and waits for the next paint. Repeating the same target stays quiet unless it supersedes pending navigation. Zero clears focus. |
| RevealRow | Bring a mounted direct row of a [scrolling column](element-scroll.md) into view by key on the next paint. The list ignores missing keys and requests made during thumb capture. |
| Ime | Set a logical composition position. Native support varies. |
| After | Request a Timeout with a token and delay in milliseconds. The most recent deadline for the same window and token wins. The loop gives native input and paint a turn between due timers. |
| ReduceMotion | Override the current window's motion preference. True settles on the next paint, false restores the desktop preference. A change requests a redraw. |

[Document](../src/document.blood) uses LF text and UTF-8 byte offsets. Extended grapheme boundaries come from the pinned BLOOD standard library. Selection, movement, clipboard commands, typing and deletion live in the model. Undo keeps up to 64 complete versions. The editor is a small-file demo. Full-document scans, history size and publishing the full text to accessibility limit large-file use. The example displays preedit separately and anchors IME to the visible caret only while the document has focus. It does not support a full marked-range protocol or soft wrapping.

[`text_caret(rect, value, byte, size, weight)`](../src/caret.blood) returns an optional one-DIP insertion bar at a UTF-8 boundary in a complete shaped line. It needs `Graphics`. The bar is in scene coordinates before clipping. Use `Document` movement for grapheme boundaries. Embedded line breaks, invalid offsets and failed layouts return `.None`.

Use `Scene.ime_caret` with the same arguments as `Scene.caret` for the active editor. It records a normal caret and remembers the last accepted mark without copying its text again. `Scene.ime_bounds()` intersects its bar with the line and enclosing clips. A new frame or modal resets the anchor. After a focused window presents, the runner positions IME at the lower left of the visible bar. The manual `.Ime` command remains available for custom placements.

[visible_rows_at](../src/layout.blood) accepts a double-precision scroll position. For large coordinates, subtract `range.origin` in f64 before converting local positions to f32. The half-open interval includes requested overscan. The [million-row example](../examples/data.blood) materializes its visible cells from stable record IDs.

## Native boundary

The desktop runner reads two unsigned 32-bit results on its UI thread. `uint32_t sui_reduced_motion(void)` returns one when the host reports reduced motion and zero otherwise, including unavailable settings. `uint32_t sui_refresh_hz(uint64_t handle)` borrows the live window for this call and returns the display's nominal frequency in whole Hz, or zero if unknown. The [BLOOD scheduler](../src/animation.blood) chooses the fallback cadence. Neither call transfers ownership. The Win32 binding caches the monitor and frequency with the window and invalidates them on display change.

[window.h](../native/window.h) and [Packet](../src/window.blood) describe the same 48-byte record. Position and dimensions are logical pixels. Modifiers use bit 0 for Shift, bit 1 for Control or the mapped platform shortcut, bit 2 for Alt and bit 4 for Super on GTK and Win32 key events. GTK sets bit 5 on pointer down when the source device is a touchscreen. The device is borrowed for the event and no device pointer crosses the ABI. On secondary pointer down only, bit 3 requests Windows menu repost. After dismissal, both points must hit the same enabled context target in the original parent scope. The packet remains 48 bytes. Wheel values are host-normalized steps. On Wheel, `key = 1` identifies a precise device even at a full step or more. GTK marks smooth scrolling and AppKit marks precise deltas. Unmarked input keeps the existing sub-step heuristic. Text and file drops are UTF-8. A slice lowers to a borrowed pointer plus a native size. The host holds a queued payload until take copies and removes it. Size zero from next signals termination. Other sizes equal the payload length plus one. No native provider may retain a borrowed BLOOD buffer after return.

For Linux slider snapshots, `sui_accessibility_publish_ranges` takes the editor publication arguments followed by a borrowed `const SemanticRange *` and `size_t` count. Each 24-byte record contains a 64-bit key and four floats for current, minimum, maximum and keyboard step. A NaN current denotes a mixed value. Records follow the keyed sliders in the entry slice. GTK validates both slices before updating children and copies each range into the owning ATK object. `ADJUST_RANGE` (packet 20, `.Adjust`) carries the key and a logical step of +1 or -1 in `delta`. A zero delta requests the absolute value in `x`. BLOOD validates the committed target, applies the grid and delivers a proposed edit. ATK never changes the model directly. See [slider controls](controls.md) and the [ATK probe](../tests/services/picker_atk.c).

On Linux, register `CustomAction` values with `AccessibilityTree.set_custom_actions` or `push_custom_action` after adding the node. The ATK provider lists the node's standard actions first. Handle `.CustomAction` with `frame.custom_action_id(event)` and the node key in `event.data.key`. Dispatch rejects a request after a new frame commits, including when the key is reused.

`sui_accessibility_publish_actions` extends the Linux range arguments with three borrowed slices. Each pointer has a following `size_t` count. The first two contain parallel `uint64_t` node keys in publication order and `int32_t` action IDs. The third holds a NUL-terminated UTF-8 name per action and its count is in bytes. ATK copies the actions onto each node, releasing them on replacement or finalization. Packet 22 carries the node key and a JSON object with `revision` and `id`. The Windows and macOS providers do not yet publish these actions.

The graphics binding `uint32_t sui_render_cursor_stops(const char *bytes, size_t n, float size, uint32_t weight, const uint64_t *offsets, size_t count, float *positions, size_t capacity)` borrows one UTF-8 line, an ordered array of byte boundaries and an output buffer. A successful call returns 1 and supplies one logical x coordinate per offset in the original order. Failure returns 0 and the caller ignores the output. No text or pointer is retained. [Editing](ime.md) describes how BLOOD chooses the next visible caret.

The desktop graphics call `uint32_t sui_render_caret(float w, float h, const char *bytes, size_t n, uint64_t byte, float size, uint32_t weight, SuiCaret *out)` borrows a complete UTF-8 line and a caller-owned output record for the duration of the call. Success returns 1 and writes three consecutive floats for x, y and height in logical pixels relative to the line box. A return value of 0 leaves the output unspecified. DirectWrite uses UTF-16 positions, Core Text uses string indices and Pango uses byte indices. [Geometry tests](../tests/render/caret_tests.blood) and the [Editor focus test](../tests/editor_caret_tests.blood) have local Windows coverage. Linux and macOS placement still need native verification.

| Service | Responsibility | Implementations |
| --- | --- | --- |
| Desktop | Session, native windows, event pump, redraw, IME position | [Win32](../native/window_win.cpp), [AppKit](../native/desktop_mac.m), [GTK](../native/desktop_linux.c) |
| Graphics | Submit primitives, shapes and clips, measure text, resolve native hit positions and visual selections | [Direct2D and DirectWrite](../native/render_win.cpp), Core Graphics and Core Text, Cairo and Pango |
| Services | Native clipboard, file chooser, context menu, accessibility snapshot | [Windows services](../native/services_win.cpp), AppKit, GTK and ATK |

The browser and mobile probes use a separate, smaller frame ABI. Their current host is specific to the Lights test. Production desktop applications should use the typed desktop entry point.

The desktop [accessibility snapshot](../src/services.blood) stores a 32-bit state mask on each semantic entry. Its flags are focused (1), disabled (2), checked (4), selected (8), expanded (16), collapsed (32), mixed (64), multiline (128), read only (256), multiselectable (512), offscreen (1024) and indeterminate progress (2048). Only a progress bar can be indeterminate. The bit records the absence of a numeric target independently of the value string. Fully clipped entries keep their logical bounds for inspection and publish an empty native rectangle. Hosts reject actions on these entries. Multiline applies to editors. Read-only applies to editors, static column headings and spin buttons. Lists, tables, trees and grids may be multiselectable. Only a checkbox can be mixed. A mixed checkbox clears the checked bit. The bridges publish [ATK indeterminate](https://docs.gtk.org/atk/enum.StateType.html), [MSAA mixed](https://learn.microsoft.com/en-us/windows/win32/winauto/object-state-constants) and [AppKit checkbox](https://developer.apple.com/documentation/appkit/nsaccessibilitycheckbox) value 2. The [host header](../native/window.h) and BLOOD share a 32-byte entry with a 64-bit key, 32-bit role and state, then four 32-bit floats for logical bounds. Roles 1 through 9 retain their original meanings. Additional codes are radio group (10), radio button (11), menu (12), menu item (13), check menu item (14), combo box (15), menu bar (16) and radio menu item (17). The composite roles are table (18), table row (19), column header (20), tree (21), tree item (22), grid (23), grid cell (24), spin button (25), group (26) and table cell (27). Dialog (28), alert dialog (29), switch (30), tab (31), tab list (32), tab panel (33), status (34), alert (35), region (36), toolbar (37), progress bar (38), note (39), description list (40), term (41) and definition (42) use the same layout. Each entry consumes a NUL-terminated UTF-8 label and value in order from the string buffer. Both slices passed to `sui_accessibility_publish` are borrowed only for the duration of the call. Providers copy retained data and reject disabled or obsolete actions. [Services](services.md) describes provider-specific limitations.

## Inspection and tests

[Tape](../src/replay.blood) copies input including timestamps, scrubs the native window value and replays it against one frame. Record explicit Paint events for layout and supply replies for host operations. Replay collects the command log and a per-event Trace with target IDs, command and semantic counts and the invalidation decision. Recordings contain user text. Keep them local unless scrubbed for sharing.

By default, `Tape.run` replays recorded Ready packets literally. Pass `true` as the final argument in `tape.run(mut app,index,bounds,true)` to synthesize Ready after the first committed paint and ignore recorded Ready packets. A rejected paint leaves startup pending. Closing before the first commit skips startup. No wall clock is involved. Single-window replay logs commands for sibling windows without applying them.

The [desktop runner](../tests/command_queue_tests.blood) delivers an immediate reply before the next queued command. Headless `dispatch`, `interact` and `Tape.run` finish the current input's frame commands before a recorded reply can arrive. If editor A has focus and a zero-key callback sends `Paste` then `Focus(B)`, the desktop pastes into A. [Replaying a direct paste](../tests/element_scroll_tests.blood) as the next input sends it to B. To paste into a mounted editor B in both paths from that callback, send `Focus(B)` first. [Tagged clipboard replies](services.md) belong to their original focus and are discarded if it moves.

See also [composition](view.md), [layout](layout.md), [variable-height lists](row_heights.md), [key sequences](keymap.md), [Windows input](ime.md), [native drawing](render.md), [controls](services.md), [animations](motion.md), [tasks](work.md) and [validation](validation.md).
