# Lights on iOS and Android

These two hosts bind the same [BLOOD switch](../examples/hello.blood), [exported
step function](../web/bridge.blood.in), frame dispatcher and scene as the web demo.
Run the commands below from the repository root with BLOOD 0.0.30 and Node.js on
PATH. The build creates an isolated temporary package with the framework sources,
the example and its bridge. The native libraries contain BLOOD machine code. These
apps need no WebView, Rust toolchain or runtime compiler.

## iOS

Use an Apple Silicon Mac with Xcode and an installed iPhone simulator runtime at
iOS 17.4 or newer.

```sh
SALTY_IOS_SMOKE=1 bash mobile/ios-ci.sh
```

The script compiles arm64 device and simulator static libraries. It links the
[UIKit host](ios/main.m), validates the property list and ad hoc signs
`mobile/out/ios-sim-arm64/Lights.app` for the simulator. CI or
`SALTY_IOS_SMOKE=1` requests an isolated temporary iPhone simulator. The check
waits for a draw callback, drives press, cancel, release and accessibility
activation, and invokes the scene background callback during a press. It then
deletes only its temporary device. If no compatible installed
runtime is detected, the script reports a warning and limits verification to the build.

For manual input testing, use an already booted arm64 iPhone simulator.

```sh
xcrun simctl install booted mobile/out/ios-sim-arm64/Lights.app
xcrun simctl launch booted org.saltyui.lights
```

The device output is a library. Deployment to an iPhone needs an app target
linked with that device library, valid signing credentials and provisioning.

## Android

Use a Linux x86-64 build machine with the Android SDK and NDK, SDK Platform 35 or
later, Build Tools 35 or later, a JDK, binutils and zip. Set `ANDROID_HOME` and
optionally `ANDROID_NDK_HOME`. The script selects the latest installed tools if
no NDK path is supplied. The target is arm64-v8a, API level 28 or newer.

```sh
bash mobile/android-ci.sh
adb install mobile/out/android-arm64/Lights.apk
adb shell am start -n org.saltyui.lights/.Lights
```

The script checks the shared library exports and the Java descriptor, builds
the [Canvas view](android/Lights.java), assembles a 16 KiB aligned APK and verifies
its signature. It generates a temporary debug identity for each build. An APK
from another build has a different signer and cannot update an existing install.
No release credentials are read. The command adapter registers the Java method
via `JNI_OnLoad`. BLOOD's [Android export policy](https://github.com/anomalyco/blood/blob/c28f09053cb2fdabfd3bd6ee6aa8222ad3614309/compiler/drive_core/link_policy.blood#L1548)
preserves the loader hook and can hide other native symbols.

## Transfer format and limits

The host passes the previous opaque state word and a single event to
`sui_mobile_frame` on the UI thread. BLOOD constructs and updates the application.
[The native adapter](commands.c) copies drawing operands and semantic data into
[one caller-owned buffer](commands.h). No borrowed slice survives the call. The
buffer is 2,856 bytes and contains a header, one semantic node and up to 16
ordered drawing operations. Text is bounded to 127 UTF-8 bytes per label and 95
bytes per semantic string. Calls must be serialized.

Android links the [Linux accessibility publishers](../docs/api.md) for editor
state, ranges and custom actions. The Lights bridge accepts a plain node through
those entry points. Any editor metadata, range or action fails publication
before the node is copied. The bridge returns `UINT32_MAX` for that frame.

The Android host treats a release with `MotionEvent.FLAG_CANCELED` as a
cancellation. The iOS host cancels on scene background and window detachment.
To check either interruption, press the switch, interrupt, then release over
the switch. Its value should stay unchanged until the next complete tap.
Repeat with a second finger down before releasing either finger, in both lift
orders. Neither finger should toggle the switch. Android also clears the
active pointer on pause or detachment. The iOS simulator probe uses synthetic
contact identities to check ownership and late releases across backgrounding.

Android pause/resume and iOS scene deactivation/activation dispatch Blur and
Focus. Blur clears a held press and removes the switch focus indicator. Return
to the same host to recover its focus target. On Android activity recreation,
the BLOOD restore event (`0x10001`) retains only the saved switch value.

Touch release (`0x10004`) dispatches Up then Leave in one BLOOD frame. A mouse
release (`4`) keeps hover until the pointer exits. Android forwards mouse and
pen hover and replays single-pointer movement history before the current sample.

The shared renderer references `sui_render_premium` and `sui_render_caret` even
when the Lights scene contains only labels and rounded boxes. The adapter provides
both symbols for linking: `sui_render_caret` returns `0` (no native text shaper),
so `Scene.present` falls back to `sui_render_mark`. Selection marks, images,
gradients and vector paths exceed the packet's supported command set. Any such
command rejects the entire frame with `UINT32_MAX` from `sui_mobile_frame` (`-1`
through JNI). Discard the buffer on failure. The next call clears the failure flag
and starts a fresh frame.

This is a single-control integration. General state storage, multiple views,
scrolling gestures, IME, system menus, dialogs, asynchronous commands, rich
accessibility, native GPU renderers and device performance comparisons remain
open. The simulator checks callback behavior and does not inspect pixels or
drive VoiceOver. The Android build alone cannot verify runtime behavior.

## Independent checks

From Windows x86-64 with Clang, the [BLOOD prerequisites](../docs/toolchain.md)
and Python, run the transfer and machine-code checks.

```powershell
node mobile/build.mjs windows-x64
python mobile/test_bridge.py
node mobile/build.mjs android-arm64 --ir
node mobile/verify-ir.mjs
```

The local Windows DLL exercised the same command adapter through 10,000 activation
events plus cancellation, semantic value and resized bounds checks. The Windows
DLL test and Android IR check passed again with the expanded renderer import.
The Android probe emitted 34 IR shards. Clang compiled every shard
to an AArch64 ELF object. This machine lacks the Android NDK and Apple SDKs.
The local Android shared-library link reported a missing complete NDK. Both
iOS builds and simulator IR reported missing Xcode SDKs.

The [macOS 15 job](https://github.com/KVoltNeon/SaltyUI/actions/runs/52216911132/job/161473552569)
compiled both iOS libraries, linked an arm64 simulator executable and verified its
signature. The [first Linux job](https://github.com/KVoltNeon/SaltyUI/actions/runs/52216911132/job/161473552684)
built an Android shared library and exposed the missing direct JNI export,
which prompted the switch to `JNI_OnLoad`.

The [Android rerun](https://github.com/KVoltNeon/SaltyUI/actions/runs/52217738512/job/161476208618)
confirmed the `JNI_OnLoad` and `sui_web_step` exports, the Java method descriptor and
the assembled APK's v3 signature. An arm64 Android device or emulator is still
needed to check installation, rendering, gestures and TalkBack. The
[initial iPhone simulator run](https://github.com/KVoltNeon/SaltyUI/actions/runs/52217159701/job/161474373753)
booted an iOS 26.2 simulator but installation exceeded the former 15-second limit.
The script now records durations and allows up to 120 seconds for installation.
The [iOS 26.2 rerun](https://github.com/KVoltNeon/SaltyUI/actions/runs/52219016443/job/161480302225)
installed and launched Lights on an iPhone SE simulator, then verified its in-process
report of drawing, cancellation and switch activation. Physical touch events, screen
capture, VoiceOver and real devices remain untested.
