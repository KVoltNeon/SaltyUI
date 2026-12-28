# Native README recordings

Run from the repository root on an unobstructed Windows desktop at 96 DPI, at least 1280 × 900. The capture tools use Python 3.11 or newer, FFmpeg and FFprobe on PATH. They use the Python standard library and the repository's Win32 test helpers. The GIFs were checked with FFmpeg 9.1.

```powershell
.\build.ps1
.\tools\windows_gui.ps1
python -B tools/showcase/atlas.py
python -B tools/showcase/motion.py
```

The scripts launch one temporary topmost demo window at a time. They post input to that window, copy pixels from its client DC with BitBlt and close the process. They leave the system cursor, display settings and user profile alone. Keep the desktop unlocked and leave the demo windows alone during capture.

* **Atlas** runs the normal six-image `build/gui/atlas.exe`. It opens the collection, saves a photo, previews three images, clears the heart, switches to dark mode and scrolls home. The 900 × 600 GIF uses selected real client frames, longer pauses on the photos and slower playback of short transitions. Ordered dithering and a shared palette keep the interface colors consistent. The original 1200 × 800 frames and the timing manifest are retained as PNGs and `frames.json`.
* **Motion** runs `build/motion.exe`. After startup the Home key resets the app clock without selecting a control. The script samples 270 distinct 840 × 480 client frames over one nine-second cycle, preserving native size. GIF frame delays alternate between three and four centiseconds for an average of 30 frames per second. The compressed source is `motion.bgra.gz`. If Windows misses a frame deadline, close other heavy workloads and repeat the recording.

Both scripts write to `build/showcase`. Each accepts `--encode-only` to reuse a recording without opening a window. FFprobe decodes and counts the GIF frames and the scripts check dimensions, duration and the infinite-loop extension. The output files are `atlas.gif` and `motion.gif`. GIF palettes are limited to 256 entries. Capture timing varies with the desktop compositor, so use the [benchmark tools](../premium/README.md) for measurements.
