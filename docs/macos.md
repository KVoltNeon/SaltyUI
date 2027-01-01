# macOS host

[desktop_mac.m](../native/desktop_mac.m) binds the desktop, graphics and services
interfaces to AppKit, Core Graphics, Core Text and QuartzCore. The
[macOS 26.7.3 arm64 job](https://github.com/KVoltNeon/SaltyUI/actions/runs/52374898952/job/162000316256)
passed 241 BLOOD tests, the native and timer fairness probes and the AppKit picker
probe. It built all eight v0.3.0 demos. See the [release verification record](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/docs/validation.md#published-v030)
for the source revision and cross-platform archive comparison.

## Building on a Mac

Use a native Apple Silicon Mac with Apple Clang 17 or later from Command Line Tools and BLOOD 0.0.30. The pinned
compiler's [package manifest tests](https://github.com/anomalyco/blood/blob/c28f09053cb2fdabfd3bd6ee6aa8222ad3614309/compiler/drive_core/workspace/pkg_manifest_tests.blood#L7)
and [Objective-C emitter tests](https://github.com/anomalyco/blood/blob/c28f09053cb2fdabfd3bd6ee6aa8222ad3614309/compiler/emit/native_tests.blood#L465)
cover `.m` input, ARC and Apple frameworks. The host must run on the main thread.

```sh
xcrun clang -fobjc-arc -Wall -Wextra -fsyntax-only native/desktop_mac.m
./blood.sh check
./blood.sh lint
./blood.sh test
bash tests/services/picker.sh
mkdir -p build
./blood.sh build salty.hello.main --release -o build/lights
./build/lights
```

The [AppKit picker probe](../tests/services/picker_appkit.m) publishes a test
accessibility tree to a native view. It checks roles, focus, selection and
expansion, rejects a disabled row, and requires one activation for an enabled
row. After collapse the old row must reject another press. VoiceOver and live
input method checks remain manual.

## Ownership and coverage

* Window tokens are process-local positive integers. AppKit delegates queue copied
  UTF-8 packets. `sui_next` peeks and `sui_take` consumes exactly one packet.
  An idle timeout has no queued payload. Closing drops all remaining packets for
  the token. A close request can be vetoed in BLOOD.
* Each paint owns a backing-scale bitmap. A CALayer holds its immutable image until
  the next frame. All paths, contexts and Core Text lines are released by the host.
  This path lacks the upstream Metal renderer, texture atlas and GPU timing.
* [Core Text lines](https://developer.apple.com/documentation/coretext/ctline)
  provide shaping, metrics, cluster hit testing and selection offsets.
  Index conversions go between UTF-8 bytes and native UTF-16 units. Selection draws
  one span. Mixed bidirectional text can require disjoint highlights.
* [NSTextInputClient](https://developer.apple.com/documentation/appkit/nstextinputclient)
  supplies marked and committed text and a caret anchor. The current packet format
  does not transport surrounding document contents or arbitrary replacement ranges.
  Command and Control share the control modifier. The keyboard map is incomplete.
* File drops, plain text pasteboard, synchronous file dialogs and context menus use
  AppKit. Native file promises, outgoing drag sessions and rich pasteboard types
  remain open. Blocking modal panels defer processing of BLOOD events.
* [NSAccessibilityElement](https://developer.apple.com/documentation/appkit/nsaccessibilityelement-swift.class)
  instances are reused by key. The host publishes roles, labels, values, focus,
  bounds, enabled state and a press action. More work is needed for rich text
  queries, live regions, nested navigation and VoiceOver action coverage.

## Manual checks

1. Exercise tab, shift-tab, space, return, pointer down, cancellation, click and
   Command-W. Log Down, Move and Up during middle, back and forward drags.
   Expect matching Down and Up keys 3, 8 and 9 respectively, with no primary
   activation. Repeat Control-click and release Control before the mouse button.
   Both packets should use key 2. Confirm idle waits and wake-up after timers.
2. Move between 1x and 2x displays. Resize while scrolling and inspect glyph and
   stroke placement. Compare rendering at matched sizes and scales.
3. Enter Japanese with marked text. Compare caret location and committed text.
   Test emoji, combining characters, RTL runs, paste and file drops.
4. Inspect labels, focus and press with Accessibility Inspector and VoiceOver.
5. Open two windows and close them in both orders. Repeat in Instruments and
   inspect live windows, queued messages, autoreleased objects and bitmap storage.
