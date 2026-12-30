# Sona for SaltyUI

Sona is a desktop listening room with 72 fictional tracks on 12 releases. Its clock, queue, player controls and waveform work locally. Playback is silent, as in the approved Rune demo. The [application](../examples/sona.blood), [catalog and icons](../examples/sona_catalog.blood) and [artwork](../assets/sona/README.md) are separate from the framework.

## Run on Windows

Use [BLOOD 0.0.27](toolchain.md) and run the following commands in the repository root. Keep the working directory writable. Sona reads `assets/sona/` and saves `sona-session.json` in the working directory on normal exit. Use a fresh copy of the distribution for a clean comparison.

```powershell
blood build salty.sona.main --release -o build/sona.exe
./build/sona.exe
```

The review size is 1320 by 860 client pixels at 96 DPI. Resize down to 600 by 490 to see the narrow sidebar and stacked player controls.

## Walkthrough

1. Start playback. Click the small sleeve and watch it travel into Now Playing. Press **N** mid-flight to reverse it. Repeat with the collapse arrow. Toggle play several times before the glyph settles.
2. Scrub the waveform or dock timeline. Drag the volume control. Press **Esc** during a drag to cancel. Click the speaker twice to check volume restoration.
3. Click the search field. Discover stays in place until you type. Try `blue`, clear it and check the original scroll position. Open a release, visit an artist and use Back.
4. Try Mood Radio, adjust both axes and save a playlist. Rename it in the library and reopen the app to check the saved state.
5. Search for `Slipstream`. Hover over the row, click its artwork twice in quick succession and move onto the artist link. The glyph should morph without disappearing. Move off the row during playback to reveal the meter.
6. Open Shortcuts, close it with Esc or the close button, and reopen it during dismissal. Check that the right column keeps its alignment throughout the fade.
7. On Deep Focus, click Play twice quickly. Watch the pencil follow the button as it grows and shrinks. Try Follow on an artist and toggle the plus on Bloom Theory. The plus and checkmark share two moving strokes.
8. Drag the Mood Radio dial into each corner. Rings, shadows and gradients share the same rounded boundary.

| Shortcut | Action outside text entry |
| --- | --- |
| Space | Toggle play and pause |
| N, Q | Toggle Now Playing or Queue |
| Left, Right | Seek five seconds |
| Ctrl + Left or Right | Previous or next track |
| Up, Down, M | Volume up, down or mute |
| F, S, R | Favorite, shuffle or cycle repeat |
| Ctrl + K or Ctrl + F | Focus search |
| Alt + Left or Right | History back or forward |

## Verification

Run `blood test` for the state, motion and input tests. With Python and FFmpeg on Windows, this command renders the actual app on a controlled clock. The click here occurs at one timestamp. The [review evidence](engineering/music-reference.md#saltyui-reproduction) also separates press and release to match Rune.

```powershell
python -B tools/premium/offscreen.py --app examples/sona.blood --factory 'sona()' --scene sona --width 1320 --height 860 --times-ms 0 100 180 250 310 700 1000 1260 1800 --click 100 54 812 --click 1000 44 37
```
