# Native Windows examples

These are client-area captures from the BLOOD executables on Windows 11 x64, using Direct2D and DirectWrite at 96 DPI. Each view uses the same [desktop API](../api.md). The examples ship with generated or embedded data.

## Prism

[Prism](../prism.md) at the beginning of the loop, with the Iris palette. Reproduce the three preset captures with `python -B tools/prism.py --capture` after building the GUI demos.

![A projection of a twisted tube constructed from colored ring strokes](prism.png)

## Motion

[Motion](../motion.md) uses the same spring API as the controls. [Watch the nine-second cycle](motion.gif) or [reproduce both recordings](../../tools/showcase/README.md).

![Ribbon pose, with pause, replay, scrubbing and reduced motion](motion.png)

## Atlas

[Atlas](../atlas.md) renders a responsive photo grid. The hero, gallery, vector shapes, typography, window controls and preview are live drawing commands. The source photos are synthetic assets.

![Windows light mode](atlas.png)

![Windows dark mode](atlas-dark.png)

![Preview layer](atlas-detail.png)

## Workspace

The [workspace](../../examples/workspace.blood) shares selection and chart state across windows. Open additional inspectors, switch sections or drag a slider. Each window has an independent focus order and lifetime.

![Project workspace, section buttons and chart](workspace.png)

![Inspector with visibility switch, scale slider and section action](inspector.png)

## Editor

The [editor](../../examples/editor.blood) displays Unicode text and a caret positioned with DirectWrite. Test grapheme deletion, selection and undo before opening a file. Saving writes UTF-8 and normalizes line endings to LF.

![Editor with a multilingual sample and insertion caret](editor.png)

## Data

The [data view](../../examples/data.blood) has reached the end of a million generated records. It materializes the visible range and overscan. The last record is selected.

![Batch explorer with row one million selected](data.png)

## Gallery

The [gallery](../../examples/gallery.blood) combines a keyed column and row with custom drawing. Trigger a spring, reverse it in flight, switch to a dark theme or enable reduced motion.

![Motion controls, appearance switch and reduced motion checkbox](gallery.png)

## Reproduce

Run `./build.ps1` and `python tools/capture.py` in the repository root. Keep the Windows desktop visible and the test windows unobstructed. Use `python tools/premium/screens.py` for the three interactive Atlas captures. The [original script](../../tools/capture.py) captures only the launched processes' client areas. It writes PNG files under build. Review each frame before replacing a reference. Fonts, display scaling and hover state can change pixels. These captures are for inspection and do not prove rendering equivalence to the upstream applications.
