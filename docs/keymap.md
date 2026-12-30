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
- A longer sequence delays a complete shorter binding when its priority and scope rank equal or exceed the shorter binding's rank. An unresolved mismatch dispatches the longest completed prefix, then retries the remaining strokes. Without a completed prefix it replays the oldest stroke before retrying the suffix. This allows overlapping sequences such as A B C and B D to recognize B D after A B D.

## Handling the result

Process every item returned by `press` and `tick` in order. `Action(id)` requests a command. `Replay(stroke)` forwards that stroke once to ordinary key handling outside the map. An empty result can indicate a pending prefix. Check `pending_len()` to show a hint. A single call may both resolve an old sequence and start a new one.

Use monotonic nanoseconds such as `event.time_ns`. The timeout resets after each accepted prefix. Zero selects one second and `std.u64.MAX` disables expiry. Schedule a wake for `pending_deadline()` when present and call `tick(tree, focus, now_ns)` with the current route. Early wakes leave the pending keys intact. A key arriving exactly at or after a deadline first flushes the old sequence. Deadline arithmetic saturates at the largest timestamp.

Call `cancel()` on blur, Escape, pointer press, IME composition start, or any modal or focus transition. Changing the observed focus path or successfully editing bindings also drops pending keys without replay. A focus change away and back between two calls cannot be inferred from identical paths.

For window event loops with text input and IME composition, use `Keymap.suppress_text(e)` and `Keymap.handle_event(tree, focus, e)`:

- `handle_event` cancels pending chords on non-empty `.Composition`, `.Blur`, `.Down`, `.Cancel`, or Escape, ignores keys while `is_composing()` is true, routes `.Timeout` to `tick`, and arms paired text suppression whenever a `.KeyDown` stroke is held pending or completes an action. On `.Down`, event-only callers preserve composition when focus stays on the same route and clear it when the focus route changes.
- Inside `Application.event`, prefer `Keymap.handle_frame_event(tree, frame, e)` over `handle_event(tree, frame.focus, e)`. It checks the focused editor before key, timer and focus events. An editor can consume preedit before a shortcut handler sees it. A timer arriving during that composition must drop a pending prefix without firing its shorter command. A `.keep_selection()` press can preserve the editor even while another control holds the pointer.
- `suppress_text(e)` returns `true` for the single `.Text` event immediately paired with a consumed or pending chord stroke so printable chord keys (such as `Ctrl+K, c` or `g, g`) do not leak into a text document. A queued key release can precede the paired text. The next key press or composition starts a fresh pairing. Expiry is resolved before Escape. Ordinary unbound keys and IME commits pass through untouched.

## Upstream scope

The [tests](../tests/keymap_tests.blood) exercise scope precedence, cancellation, replay, deadlines, overlapping input, paired text suppression and IME cancellation. [Rune's keymap](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-el/src/input/keymap.rs#L177-L205) and [chord machine](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-el/src/input/keymap/machine.rs#L75-L151) informed explicit priority, scope cancellation and bounded buffering. [GPUI's dispatch tree](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/key_dispatch.rs#L476-L559) informed longest-prefix replay. SaltyUI uses one winning binding per sequence. [GPUI's context predicates, source rankings and multiple matching handlers](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/keymap.rs#L147-L275) remain partial.

The desktop runner does not automatically attach a `Keymap` to each window. Replay carries key codes and modifiers only. The caller remains responsible for choosing when to call `handle_event` and `suppress_text`, keyboard layout translation, repeat policy and matching timer events. There is no shortcut string parser or automatic unhandled-command replay.
