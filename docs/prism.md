# Prism

[Prism](../examples/prism.blood) draws a changing three-dimensional curve using ordinary 2D display-list commands. The glow comes from two strokes on the same contour. No model files, prerendered frames or shaders are required.

![Prism with Knot selected](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/prism.png)

## Try it

On Windows with [BLOOD 0.0.26](toolchain.md), run these commands in the repository.

~~~powershell
New-Item -ItemType Directory -Force build
blood build salty.prism.main --release -o build/prism.exe
./build/prism.exe
~~~

Drag the artwork to rotate it. Press **1**, **2** or **3** for Knot, Bloom or Wave. Change the palette, twist, thickness, density and speed while the scene is moving. Pause and drag the playhead to study a single pose. Tab to a slider and use the arrow keys. In a compact window choose **Controls** to reach the panel and Escape to return.

**Reduce motion** replaces continuous playback with a one-second step. To start in this mode set the process variable `PRISM_REDUCED=1`. Reset preserves the motion preference.

## Draw a ring in another view

Build contours once. Sample a [timeline](motion.md) from elapsed nanoseconds and pass the resulting position into the frame. This example rotates an ellipse about its own center while light stays fixed in the window.

~~~blood
let ring = salty.VectorPath.new()
ring.arc(salty.Point { x: 0.0, y: 0.0 }, 74.0, 46.0, 0.0, 6.283185307)
ring.close()
let clock = salty.Timeline { duration_ns: 2400000000, cycles: 0 }
let t = clock.at(elapsed_ns, 0, reduced).progress
let pose = salty.Transform2D {}.rotate(t * 6.283185307).translate(110.0, 110.0)
let stops = [
    salty.GradientStop.new(0.0, 0x65f5ffff),
    salty.GradientStop.new(0.5, 0x8153ffff),
    salty.GradientStop.new(1.0, 0xfc67ddff)
]
let _ = f.linear_path(ring, salty.Point { x: 36.0, y: 36.0 },
    salty.Point { x: 184.0, y: 184.0 }, stops, 3.0, pose)
~~~

For a shape transition, give both paths the same sequence of move, line, cubic and close operations. `Frame.linear_morph` interpolates the control points before transforming them. Incompatible shapes return false without leaving a partial paint command. Stroke widths stay in DIPs. See [gradient coordinates and ownership](premium-api.md) and [path tests](../tests/render/path_tests.blood).

Prism computes a position and tangent for each section, projects it onto the stage, and orders sections by depth. This approximates occlusion at the ring level. Crossing strokes have no per-pixel depth buffer. The example uses one window timer and elapsed time, so slow paints can skip intermediate poses without extending the loop.

## Verify

Run `blood test examples/prism.blood` for model and dispatch coverage. After the Windows GUI build, run `python -B tools/prism.py --capture` at 96 DPI. The probe checks actual pixels after rotation, preset and palette changes, seeking, pause, stepping and resume. It writes the three preset captures to `build/prism-*.png`.
