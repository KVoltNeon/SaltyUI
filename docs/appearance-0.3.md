# Gallery and Atlas appearance review

Reviewed the 0.3.0 candidate on Windows x64 build 26200, at 96 DPI. The [capture driver](../tools/premium/appearance.py) painted both demos through Direct2D software rendering, DirectWrite and Windows Imaging Component (WIC). It used a memory bitmap without opening a window. The [BLOOD fixture](../tools/premium/appearance.blood.in) ran 42 semantic and layout checks across seven poses for each demo and width. The 36 distinct stills are linked below. For all six motion comparisons, the settled normal image was byte-identical to the reduced image before PNG encoding.

## Stills

| Demo and width in DIPs | Light focus | Dark focus | Open picker | Empty search | Normal midpoint | Reduced endpoint |
| --- | --- | --- | --- | --- | --- | --- |
| Gallery 360 | [Save](screens/030/release/gallery-360-light.png) | [Compact](screens/030/release/gallery-360-dark.png) | [Disabled Export](screens/030/release/gallery-360-picker.png) | [No results](screens/030/release/gallery-360-empty.png) | [325 ms](screens/030/release/gallery-360-motion.png) | [Curves](screens/030/release/gallery-360-reduced.png) |
| Gallery 768 | [Save](screens/030/release/gallery-768-light.png) | [Compact](screens/030/release/gallery-768-dark.png) | [Disabled Export](screens/030/release/gallery-768-picker.png) | [No results](screens/030/release/gallery-768-empty.png) | [325 ms](screens/030/release/gallery-768-motion.png) | [Curves](screens/030/release/gallery-768-reduced.png) |
| Gallery 1280 | [Save](screens/030/release/gallery-1280-light.png) | [Compact](screens/030/release/gallery-1280-dark.png) | [Disabled Export](screens/030/release/gallery-1280-picker.png) | [No results](screens/030/release/gallery-1280-empty.png) | [325 ms](screens/030/release/gallery-1280-motion.png) | [Curves](screens/030/release/gallery-1280-reduced.png) |
| Atlas 360 | [Find](screens/030/release/atlas-360-light.png) | [Sort](screens/030/release/atlas-360-dark.png) | [Six photos](screens/030/release/atlas-360-picker.png) | [No results](screens/030/release/atlas-360-empty.png) | [130 ms](screens/030/release/atlas-360-motion.png) | [Preview](screens/030/release/atlas-360-reduced.png) |
| Atlas 768 | [Find](screens/030/release/atlas-768-light.png) | [Sort](screens/030/release/atlas-768-dark.png) | [Six photos](screens/030/release/atlas-768-picker.png) | [No results](screens/030/release/atlas-768-empty.png) | [130 ms](screens/030/release/atlas-768-motion.png) | [Preview](screens/030/release/atlas-768-reduced.png) |
| Atlas 1280 | [Find](screens/030/release/atlas-1280-light.png) | [Sort](screens/030/release/atlas-1280-dark.png) | [Six photos](screens/030/release/atlas-1280-picker.png) | [No results](screens/030/release/atlas-1280-empty.png) | [130 ms](screens/030/release/atlas-1280-motion.png) | [Preview](screens/030/release/atlas-1280-reduced.png) |

Gallery stacks its cards at 360 DIPs. The top of the next card remains visible at the fold. At 768 and 1280 the cards fit side by side. The disabled Export option appears with a lock in the picker at every width. The separate disabled button fits in the 1280-DIP action row. The selected pin has an underline in the compact dark sample. The focus outline remains visible around Save in both themes.

Atlas lays out one, two and three columns respectively. At 360 the photo picker sits flush with the left edge, with the text and field focus ring inside the viewport. The header omits Save series at this width. The dark sample shows both the sort outline and a saved photograph. In the viewer, Close receives focus during expansion and retains it at rest.

Every sampled pose required balanced clipping, positive semantic rectangles confined to the client, and exactly one focused, enabled node with a hit target. A disabled node must have neither a pointer target nor an accessible default action. Opening a picker required the expanded list and focused search field. Filtering to zero left only those two entries. The Atlas viewer excluded the first card from the accessible tree. These are in-process semantic assertions. This run did not exercise MSAA, ATK, AppKit, screen readers, IME, OS focus transfer or high-DPI output.

## Recordings

| Client | Normal | Reduced | What to inspect |
| --- | --- | --- | --- |
| Gallery | [MP4](screens/030/release/gallery-normal.mp4) | [MP4](screens/030/release/gallery-reduced.mp4) | Switch reversals, selected pin, interrupted picker, tab changes and curves |
| Atlas | [MP4](screens/030/release/atlas-normal.mp4) | [MP4](screens/030/release/atlas-reduced.mp4) | Scroll, favorite, interrupted preview, previous photograph, sort and search |

Each recording contains 195 frames at 1280 × 800 over 3.25 seconds. FFprobe decoded all frames in each clip. Visual review sampled frames 0, 13, 37, 49, 68, 75, 91, 110, 121, 152, 165 and 172. The scripted clock advances at 60 Hz. These recordings show the resulting poses and cannot establish monitor cadence, latency, dropped frames or compositor behavior.

The two runs use the same scripted steps. Atlas keeps six photographs and its custom caption in both runs. Reduction uses `Frame.set_reduced_motion(true)`, leaving the app-specific control values alone. Gallery's Reduce motion switch therefore shows its local override as off, while the Spring preview badge reads Static. Reduced runs require no animation wake after the action or during the movie. The normal midpoint must differ from the settled image. The normal endpoint is sampled after two seconds to allow for the spring tail.

After the Atlas scroll update, the first 44 decoded frames showed the bottom of the hero moving monotonically from y = 384 to 288 and back. On the first wheel frame (8), it reached y = 373 with motion enabled and y = 288 with reduction. On the return wheel frame (26) it reached y = 300 and 384 respectively. The probe used the first light pixel below y = 90 at x = 560, with all three RGB channels above 230, 230 and 225 respectively.

**Grid reversal.** The first recording exposed a pile of six photos at the midpoint. The complete two- and three-column grids now share one 240 ms phase, making room at the ends before cards change rows. Frames 148 through 155 of the new normal recording show the separate photos and captions. The [Atlas tests](../examples/atlas.blood) check all 15 pairs of bounds with captions at 121 phases for widths 620, 700, 768, 979, 980 and 1280 DIPs. Reversing mid-turn preserves the displayed pose. Reduced motion jumps to the same slots. Single-column and partially filtered lists still use individual rectangle tweens.

## Reproduce

On Windows x64, put BLOOD 0.0.25, LLVM 23.1.6 and FFmpeg with libx264 on PATH. This run used Python 3.12.10 and FFmpeg 9.1. Allow about 2 GB of scratch space under `build/` for one raw capture at a time.

```powershell
python -B tools/premium/appearance.py
```

Use `--stills-only` to skip encoding movies or `--demo atlas` to isolate one demo. The [offscreen adapter](../tools/premium/offscreen.py) copies the rendering sources into a temporary package, removes the desktop and services bindings, and replaces the window target with a [WIC bitmap](../tools/premium/bitmap.cpp.in). Layout receives the actual client width on each pass. The driver crops unused columns of the 1280 × 800 backing store without scaling and writes results to [the release capture folder](screens/030/release/).
