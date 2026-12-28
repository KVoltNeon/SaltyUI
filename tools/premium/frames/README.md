# Windows Atlas scroll throughput

This probe counts observed 96-pixel scroll changes per second on one visible
Windows desktop. It measures a closed loop from posting a wheel input through
detecting its expected desktop color, then immediately posts the next input.
The result includes the application, compositor, screen read, Python and OS
scheduling delays. It cannot establish GPU frame duration, display scanout,
dropped frames or the number of internal draws.

## Run

Build the SaltyUI Atlas GUI and the separate [Rune](../rune/README.md) and
[GPUI](../gpui/README.md) reference applications. Use a visible primary display
at 96 DPI with at least 1280 by 900 pixels. Keep the pointer away from the
benchmark window and avoid other screen capture or benchmark jobs.

~~~powershell
python -B tools/premium/frames/scroll.py --output build/atlas-scroll.json
~~~

The default three configurations are the adaptive Atlas application, Rune and GPUI. The optional `--apps salty` override requests the non-adaptive default Direct2D target. The default binary paths are `build/gui/atlas.exe` and the sibling checkouts'
`target/release/examples/salty_premium.exe` files. Override the paths with
`--salty`, `--rune` and `--gpui`. To exercise a single binary use, for example,
`--apps salty --rounds 1 --pairs 3`. Inputs are posted only to the window
belonging to the launched process. The script exits on unexpected geometry,
stale pixels, missing windows or an unsuccessful shutdown.

## Method

1. Launch a fresh process per trial. Set `ATLAS_REDUCED=1` for the immediate
   scroll path and 60-card workload. Set the client to 1200 by 800 and position
   the window above overlapping applications. Wait for image contrast and the
   window opening animation, then turn the save button on and off.
2. Warm up with two scroll pairs. Check that the same three photograph samples
   move up 96 pixels and return, while a sample in the header stays fixed.
   Measure 24 stationary desktop GetPixel calls as an observer cost check.
3. Alternate one -120 and one +120 WM_MOUSEWHEEL at client point (580, 560).
   Each wheel message follows two pointer moves within the same window so Rune receives a fresh position. After each wheel post, read desktop point (580, 656) relative to the client origin.
   Its expected value alternates between the paper background and the initial
   photograph sample. Each process supplies its own initial photo color.
   A three-second wait for a missing transition fails the trial.
4. Repeat for 40 pairs per trial by default. Three rounds rotate application
   order, giving each of the three programs each launch position once. Retain
   raw intervals, polling counts and process snapshots. Use observed changes
   divided by elapsed time for each trial, then the median of trial rates.
   Interval summaries pool all transitions per app and use nearest-rank p95
   and p99. Threshold counts at 50 and 100 ms include equality. They indicate
   long observation intervals and do not attribute the cause.

## Instrumentation limits

The local account had neither elevated administrator rights nor membership in
Performance Log Users. Windows documents these permissions for controlling
[cross-process ETW sessions](https://learn.microsoft.com/en-us/windows/win32/api/evntrace/nf-evntrace-starttracew).
PresentMon and the Windows Performance Toolkit were unavailable. On this OS
[DwmGetCompositionTimingInfo](https://learn.microsoft.com/en-us/windows/win32/api/dwmapi/nf-dwmapi-dwmgetcompositiontiminginfo)
requires a null window handle, so it cannot isolate each application's
presentations. No session was started, no tools installed and no system
configuration changed.

Process working set, private bytes, page faults, CPU time and handle counts
provide coarse resource context. They cannot count allocator calls or bytes
allocated and freed between samples. Equivalent allocator-level instrumentation
and per-presentation timing remain open. The benchmark writes no screenshots.
