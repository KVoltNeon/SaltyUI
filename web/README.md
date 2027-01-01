# Lights on the web

From the repository root, put BLOOD 0.0.30 and LLVM's `wasm-ld` on PATH.
Use Node.js 22 or newer. No packages need installing.

```sh
node web/build.mjs
node web/test.mjs
node web/browser_test.mjs
python -m http.server 8080 --bind 127.0.0.1 --directory web
```

Open [Lights](http://127.0.0.1:8080/) and click the switch or press Tab and Space.
The optional browser test uses headless Edge on Windows or `chromium` elsewhere.
Set `CHROMIUM` to override the browser executable, `BLOOD` for the compiler or
`BLOOD_WASM_LD` for the linker. The browser test serves four local files on an
ephemeral loopback port and uses a new temporary profile.

## How the target works

The build copies the framework and [native example](../examples/hello.blood) into
a temporary package. It appends [a BLOOD export](bridge.blood.in) to the example file
so the private `Lights` type remains private. The freestanding target uses
`--target wasm32-unknown-unknown --emit cdylib` and produces `out/lights.wasm`.
The [BLOOD FFI guide](https://github.com/anomalyco/blood/blob/c28f09053cb2fdabfd3bd6ee6aa8222ad3614309/docs/guide/ffi.md#L57)
documents this ABI.

The browser supplies pointer, keyboard, focus and activation packets. The returned
state word is opaque to JavaScript. BLOOD owns the switch state, frame, hit testing,
dispatch, accessibility snapshot and display list. [Canvas](canvas.mjs) supplies
the drawing and snapshot callbacks. Slices are decoded synchronously
and discarded before returning to BLOOD. The DOM exposes the switch label and checked
state and supports keyboard focus. The canvas watches CSS size changes and display scale changes. Browsers without
a resize observer use window resize events. Pointer moves use coalesced samples
when available and measure the canvas origin once per DOM event.

The 0.0.26 release build of Lights imports only frame begin/end, box, label and
accessibility publication. The build also generates a separate test module,
`out/paint_probe.wasm`. The browser app needs only `out/lights.wasm`.
The [paint probe](paint_probe.blood.in) constructs a gradient and queries
`salty.text_caret` in BLOOD so that the test can require and exercise
`sui_render_premium` and the no-native-metrics `sui_render_caret` fallback
(returning `0`) through the same Canvas host.

Canvas accepts
rounded two-stop gradients, custom multi-stop linear and elliptical gradients
with offset highlights and centered borders, gradient vector fills and strokes, plus the [BLOOD path
stream](../docs/premium-api.md) with even-odd fill and rounded stroke caps and joins.
It reads unaligned little-endian float coordinates from the current WASM memory.
The adapter throws on malformed paths or gradients, unknown paint commands and local
image requests. There is no browser image loader. Radial path strokes require
`OffscreenCanvas` and reuse one backing-store-sized paint surface per drawing context.

## Verification scope

On Windows 11 x86-64 build 26200 with BLOOD 0.0.26, LLVM 22.1.8 and Node 26.13.0,
`node web/build.mjs` and `node web/test.mjs` passed. Lights used 1,114,112 bytes of
linear memory before and after 10,000 activations. The probe traced nested clipping,
a UTF-8 selection, an unaligned three-stop gradient and a line through a recording
Canvas context. The tests check the imported function and the resulting drawing
commands. This run did not exercise a browser.

### Previous 0.0.25 run

On Windows x86-64 with BLOOD 0.0.25, LLVM 23, Node 26.12.1 and Edge 159,
the build, Node trace and headless browser test passed. The trace includes pointer
cancellation, focus, keyboard activation, resize, 1.5x scale, semantic data and
10,000 activation frames. WASM linear memory was 1,114,112 bytes before and after
that loop. This measurement does not count individual allocations, browser memory
or GPU resources. [The Node test](test.mjs) also checks the import, gradient
coordinates, vector commands, alpha handling and rejection paths using a recording
Canvas context. Lights itself emits no gradients or vectors. The browser check
samples Lights pixels and the switch's checked attribute across keyboard and DOM
activation. It also draws an offset elliptical gradient on a separate canvas
and checks the highlight, corners and outline width. A screen reader was not exercised.

This adapter handles one scene and one semantic control. It does not implement
general application storage, multiple windows, IME, clipboard, WebGPU, WebGL,
threading or async commands. The Canvas prefix measurement for marks does not
address bidirectional runs. The controls in the example do not depend on it.
