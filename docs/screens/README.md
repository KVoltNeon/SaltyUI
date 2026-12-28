# Native Windows examples

These are client-area captures from the BLOOD executables on Windows 11 x64, using Direct2D and DirectWrite at 96 DPI. Each view uses the same [desktop API](../api.md). The examples ship with generated or embedded data.

## 0.3.0 candidate

See the [release review](../appearance-0.3.md) for all 36 stills and four silent recordings of Gallery and Atlas. These use the Windows renderer offscreen with a scripted clock. [Separate native timing results](../release-candidate-0.3.0.md) cover real window paints.

The [subsequent review](../refinement-0.3.md) uses a separate [set of offscreen renders](030/refined/gallery-940x700-1.png) from Windows Direct2D and DirectWrite. The table below preserves the first candidate's desktop captures.

Use the [capture commands](../candidate-0.3.md#reproduce) on a 96 DPI desktop. The before images come from the v0.2.0 tag built on the same computer. The full local review includes 360, 768 and 1280 DIP clients plus four six-second recordings. These stills preserve the original client sizes.

| Example | v0.2.0 | Candidate | Interaction |
| --- | --- | --- | --- |
| Gallery | [Motion preview](030/gallery-before.png) | [Controls](030/gallery.png) | [Dark](030/gallery-dark.png) · [No results](030/gallery-360-empty.png) · [Curves](030/gallery-motion.png) · [10,000 items](030/gallery-list.png) |
| Atlas | [Original](030/atlas-before.png) | [Search and sort](030/atlas.png) | [Picker](030/atlas-picker.png) · [Preview](030/atlas-preview.png) |
| Workspace | [Buttons](030/workspace-before.png) | [Tabs and chart](030/workspace.png) | Switch sections or open a second inspector. |
| Editor | [Toolbar](030/editor-before.png) | [Measured actions](030/editor.png) | [360 DIP client](030/editor-360.png) |

[Independent starter search](030/starter-search.png) · [Committed at 300 DIPs](030/starter-narrow.png) · [Prism](030/prism.png) · [Motion](030/motion.png) · [Data](030/data.png) · [Lights](030/hello.png)

![Searchable component gallery with a spring preview and editable preset](030/gallery.png)

## Earlier releases

The following images remain available as historical references for the original release plans.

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
