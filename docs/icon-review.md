# Vesper transport at 96 DPI

![Previous, Play and Next at rest on the left. The same row with Pause and a focus ring after a click on the right.](https://raw.githubusercontent.com/KVoltNeon/SaltyUI/e63c26fa74bf858551b63367bb15ed945164a903/docs/screens/transport.png)

Play (left) and Pause (right) stay visually centered when the action changes. The filled triangle's tip reaches farther right than the bars, balancing the vertical edge on its left. Pause looks slightly heavier because both bars keep their width from top to bottom. The gap between them stays open for five full pixel columns. The focus ring adds emphasis after the click.

The outlined Previous and Next triangles keep distinct hollow centers and separate end stops. Their 1.7 DIP strokes give them less weight than the solid center glyph. Each 42 × 54 DIP neighbor sits 12 DIPs from the 54 × 54 DIP primary button. The three centers stay 60 DIPs apart in both samples. The primary glyph uses a 26 DIP square in both states. [Original SaltyUI paths](../src/icons.blood#L95) · [Vesper controls](../examples/library.blood#L97)

## Reproduce the pair

Run from the repository root with BLOOD 0.0.30, LLVM and FFmpeg on PATH. The [offscreen driver](../tools/premium/offscreen.py) used Windows 11 x64, software Direct2D, a WIC bitmap and 1 DIP per pixel.

```powershell
python -B tools/premium/offscreen.py --app examples/library.blood --factory 'Library {}' --width 1120 --height 800 --scene icons --times-ms 0 16 600 --click 16 271 728
ffmpeg -i build/offscreen/icons-1120x800-0.png -i build/offscreen/icons-1120x800-2.png -filter_complex "[0:v]crop=196:72:176:692[a];[1:v]crop=196:72:176:692[b];[a][b]hstack" -frames:v 1 build/offscreen/transport.png
```

In `icons-1120x800.json`, compare the bounds at 0 and 600 ms. To isolate the dark fill from the button and focus ring, take the 27 × 27 region starting at (261, 715) in each full frame. Count pixels with red channel ≤ 148, halfway between the two rest colors. Each shape covers 196 pixels. The mean of their pixel centers moves from (274.11, 728.23) to (274.50, 728.19), within half a pixel of the button center (274.4, 728.2) in each state. These measurements cover the dark theme at this scale only.

## Rune source comparison

At the [pinned anomalyco/rune revision](../upstream.lock.json), Rune Kit places an 18 pt glyph in its largest 36 pt square and tests a centered regular glyph in an 18 × 44 pt rectangle. Vesper uses a similar half-width glyph for its primary action and centers the adjacent icons in rectangular targets. [Rune metrics](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/tokens/metrics.rs#L109-L130) · [Rune centering test](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-kit-core/src/controls/actions/icon_button_tests.rs#L610-L615)

Rune's [now-playing scene](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/examples/showreel/src/scenes/glass.rs#L18-L69) shows a waveform and queue. Its [video player](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/examples/video-player/src/main.rs#L152-L162) toggles playback on input. Neither source supplies the reported app's transport artwork. Both captures show SaltyUI. Rune pixel fidelity and blind preferences remain untested.
