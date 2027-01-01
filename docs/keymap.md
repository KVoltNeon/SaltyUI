# Keyboard shortcuts and chords

[Keymap](../src/keymap.blood) resolves numeric key codes to command IDs in BLOOD. Keep one map per window. Use [InputTree.action](../src/input.blood) for a stateless single-key lookup, or register the same `KeyBinding` with `Keymap.bind` for timeouts and sequences.

```blood
namespace salty

test "Ctrl+K waits for an optional Ctrl+C" {
    let tree = InputTree.new()
    assert tree.add(20, 0, Rect.new(0.0, 0.0, 200.0, 100.0), .Focusable)
    let map = Keymap.new(500000000)
    let k = Keystroke.new(75, 2)
    let c = Keystroke.new(67, 2)
    assert map.bind(KeyBinding.new(20, 75, 2, 6), [], 0)
    assert map.bind(KeyBinding.new(20, 75, 2, 7), [c], 0)
    assert map.press(tree, 20, k, 100).is_empty()
    assert map.press(tree, 20, c, 200)[0] == .Action(7)
    assert map.press(tree, 20, k, 300).is_empty()
    assert map.tick(tree, 20, 500000300)[0] == .Action(6)
}
```

The example uses the desktop key codes for K and C and the Control modifier bit. Keys and modifier masks match exactly. For an event, construct `Keystroke.new(event.data.key, event.data.modifiers.to_u64())` on key down.

## Choosing a binding

- The first `KeyBinding` supplies scope, first stroke and action. The second argument is a list of subsequent strokes. The final argument is a signed priority. Use zero for ordinary shortcuts. A sequence may contain one through 64 strokes. Longer registrations return false and preserve pending input.
- The active scopes are global scope zero followed by the enabled root-to-focus path from `InputTree.route`. Focus zero selects global bindings only. An invalid or disabled focus bypasses all bindings.
- For identical sequences, higher priority wins. Ties favor the nearest scope and then the latest registration. Action zero masks that sequence. Masked continuations cannot delay a shorter shortcut.
- A longer sequence delays a complete shorter binding when its priority and scope rank equal or exceed the shorter binding's rank. With direct `press`, an unresolved mismatch dispatches the longest completed prefix, then retries the remaining strokes. Without a completed prefix it replays the oldest stroke before retrying the suffix. This allows overlapping sequences such as A B C and B D to recognize B D after A B D.

## Handling the result

Process every item returned by `press` and `tick` in order. `Action(id)` requests a command. `Replay(stroke)` forwards that stroke once to ordinary key handling outside the map. An empty result can indicate a pending prefix. Check `pending_len()` for a count or use `pending_key_sequence()` to snapshot the keys for a hint. Use `cancel_pending_key_sequence()` to dismiss the hint without replaying the chord. It returns true only when a sequence was active and preserves suppression of paired text. A single call may both resolve an old sequence and start a new one.

Use monotonic nanoseconds such as `event.time_ns`. The timeout resets after each accepted prefix. Zero selects one second and `std.u64.MAX` disables expiry. Schedule a wake for `pending_deadline()` when present and call `tick(tree, focus, now_ns)` with the current route. Early wakes leave the pending keys intact. A key arriving exactly at or after a deadline first flushes the old sequence. Deadline arithmetic saturates at the largest timestamp.

On expiry, the longest complete prefix fires once. As in [Rune’s buffered replay](https://github.com/anomalyco/rune/blob/4db55851/crates/rune-runtime/src/runtime/input/keymap/route.rs#L272-L323), leftover keys replay directly to ordinary handlers. If A B C and B are bound, timing out after A B replays both keys without invoking B. On a mismatch, `handle_event` and `handle_frame_event` replay the buffered remainder the same way, then route only the new key through the map again.

Call `cancel()` on blur, Escape, pointer press, IME composition start, or any modal or focus transition. Changing the observed focus path or successfully editing bindings also drops pending keys without replay. A focus change away and back between two calls cannot be inferred from identical paths.

For window event loops with text input and IME composition, use `Keymap.suppress_text(e)` and `Keymap.handle_event(tree, focus, e)`:

- `handle_event` cancels pending chords on non-empty `.Composition`, `.Blur`, `.Down`, `.Cancel`, or Escape, ignores keys while `is_composing()` is true, routes `.Timeout` to `tick`, and arms paired text suppression whenever a `.KeyDown` stroke is held pending or completes an action. On `.Down`, event-only callers preserve composition when focus stays on the same route and clear it when the focus route changes.
- Inside `Application.event`, prefer `Keymap.handle_frame_event(tree, frame, e)` over `handle_event(tree, frame.focus, e)`. It checks the focused editor before key, timer and focus events. An editor can consume preedit before a shortcut handler sees it. A timer arriving during that composition must drop a pending prefix without firing its shorter command. A `.keep_selection()` press can preserve the editor even while another control holds the pointer.
- `suppress_text(e)` returns `true` for the single `.Text` event immediately paired with a consumed or pending chord stroke so printable chord keys (such as `Ctrl+K, c` or `g, g`) do not leak into a text document. A queued key release can precede the paired text. Call this filter before routing the event and return immediately when it consumes text. Forward unpaired text to the map. A non-empty commit cancels the pending chord even when the host omitted preedit. An empty preedit or text reply outside composition leaves the pairing intact. The next key press or active composition starts a fresh pairing. Expiry is resolved before Escape. Ordinary unbound keys and IME commits pass through untouched.

## Application shortcut registrations

Use `ShortcutBindings.new()` for a virtual registry in one application. Give each registration a fresh ID. Pass the optional error from `register(id,stroke,hold)` to `ShortcutRecorder.finish_change` when accepting a proposed chord. Registering the same stroke twice returns `.Conflict`. A bare key needs Ctrl, Alt or Super unless it is F1 through F24 or Print Screen, or `allow_unmodified` is enabled.

Queue phases with `fire_phase` and take events with `drain()`. Press-only registrations ignore releases. Hold registrations suppress repeats and orphan releases. Unregistering before delivery cancels queued presses. A previously delivered hold receives one final release. This registry models headless delivery and does not grab any OS key.

## Double-press shortcuts

Use [`ShortcutModifier.parse`](../src/application_global_shortcuts.blood) for a modifier name such as `right_option`. It returns `.Ok(.RightAlt)`. Save the result with `canonical_name()` to get `right_alt`. The parser rejects accelerator strings like `Ctrl+K`. Supply the modifier to `DoublePress` and register it with `DoubleTapBank` for local tracking. Call `contains(id)` to identify a double-press registration at teardown. If `unregister(id)` returns `.Some(true)`, deliver a single synthetic `.Released`. Native global registration still needs host support.

Feed physical keys from `win32_vk_to_modifier` or `x11_modifier_keycodes` into `on_modifier_key`. On macOS, pass the three values from `macos_flags_changed` to `on_modifier_flags`. Forward unrelated key presses to `on_other_key_down` so they cancel an incomplete double press.

## Upstream scope

The [tests](../tests/keymap_tests.blood) exercise scope precedence, cancellation, replay, deadlines, overlapping input, paired text suppression and IME cancellation. [Rune's keymap](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-el/src/input/keymap.rs#L177-L205) and [chord machine](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-el/src/input/keymap/machine.rs#L75-L151) informed explicit priority, scope cancellation and bounded buffering. [GPUI's dispatch tree](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/key_dispatch.rs#L476-L559) informed longest-prefix replay. SaltyUI uses one winning binding per sequence. [GPUI's context predicates, source rankings and multiple matching handlers](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/keymap.rs#L147-L275) remain partial.

The desktop runner does not automatically attach a `Keymap` to each window. Replay carries key codes and modifiers only. The caller remains responsible for choosing when to call `handle_event` and `suppress_text`, keyboard layout translation, repeat policy and matching timer events. There is no shortcut string parser or automatic unhandled-command replay.
