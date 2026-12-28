# Atlas wheel latency in 0.3.0

**The desktop latency gate remains open.** The new code removes redundant redraws, starts moving on the first delayed paint, and avoids restarting grid motion while scrolling. A CPU replay cannot establish how long Windows takes to show those pixels.

## What the previous desktop measurements show

On Windows 11 build 26200, Intel Iris Xe, 60 Hz and 96 DPI, the [earlier packaged build](../benchmarks/030/paired-package.json) took 20.410 ms at the median and 34.130 ms at p95 from posting a wheel event to observing the expected pixel. The tagged 0.2.0 comparison took 20.320 and 26.823 ms. The p95 increase was **27.2%**. Five of 60 candidate observations took at least 30 ms, three down and two up, across three launches. None of 60 baseline observations did. One baseline launch needed a retry.

The [offline audit](../tools/premium/wheel_report.py) verifies the recorded summaries and keeps binary revisions separate. With 60 observations, nearest-rank p95 selects the fourth slowest. Omitting one paired launch at a time gives changes from +19.6% to +43.9%. Resampling the five launch pairs with replacement gives a much wider central 95% range of -7.8% to +62.0%. Neither establishes a repeatable effect size.

In a [separate instrumented run](../benchmarks/030/wheel.json), p95 from BLOOD dispatch through return from presentation was 15.088 ms on the candidate and 14.763 ms on 0.2.0. The desktop observations were 34.583 and 26.325 ms. Two events took 2.299 and 4.104 ms internally but 32.679 and 36.021 ms to observe. Internal timing excludes delivery before dispatch, presentation after the call returns and the cost of the observer.

Stationary desktop GetPixel reads alone had median durations of 16.708, 17.261 and 16.585 ms across the three complete continuous runs. The previous harness slept for 61 to 67 ms, read the prior pixel and then posted the wheel. A blocking read may align the post with the display cycle. Subtracting separate percentiles cannot isolate that effect.

The new [short probe](../tools/premium/wheel_phase.py) uses one nonactivating Windows client, alternates the position of the precondition read in four blocks and checks that the client stays in the background. One attempt on the intermediate build `6f1847658` failed the initial visual calibration before any wheel samples. The client closed. The script now waits for readiness within its time limit. That revised desktop path has not run. The [fresh-process variant](../tools/premium/wheel_observer.py) is available with `--diagnose-wheel` in compare.py and wheel.py. Its synthetic clock tests passed. Repeat paired observations on an isolated 96 DPI desktop and correlate OS delivery and compositor timing before closing the regression.

## Headless dispatch and scene construction

The [replay driver](../tools/premium/headless_wheel.py) builds a separate release executable for each source tree with BLOOD 0.0.25 and x86-64 code generation. It substitutes a console entry point for Atlas and supplies no window, graphics or platform services. The [fixture](../tools/premium/atlas_wheel.blood.in) uses the real application, two moves, wheel dispatch, drawing, hit tests and semantic construction. Each process warms up 128 times, then alternates 4,096 wheel changes at 1200 by 800 DIPs in the 60-card matched configuration. Six rounds cover the six orders of three clients. All produced 65 commands down, 64 up and 19 semantic nodes, with zero BLOOD heap allocations in the timed loops.

[Final run](../benchmarks/030/model-scroll-final.json) on the same Windows laptop. Entries are medians of six per-process percentiles in **microseconds**. The ranges overlap. Neither application startup nor native rendering is included.

| Source | Dispatch p95 | Scene p95 | Total p50 / p95 / p99 | Range of total p95 | Redraws at top edge |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tagged 0.2.0 | 0.20 | 8.35 | 5.15 / 8.60 / 9.20 | 6.30 to 10.20 | 128 of 128 |
| Previous local 0.3.0 | 0.20 | 10.00 | 6.25 / 10.20 / 10.90 | 5.40 to 14.90 | 128 of 128 |
| Refined 0.3.0 | 0.20 | 7.65 | 4.70 / 7.80 / 8.30 | 5.40 to 14.70 | 0 of 128 |

An [earlier six-round run](../benchmarks/030/model-scroll.json) before the last Atlas focus cue change returned 9.35, 12.05 and 9.30 microseconds respectively at p95. CPU costs are far smaller than the desktop tail. No comparable desktop timing follows from these numbers. The matched configuration forces reduced motion, skips redundant preference and refresh queries, avoids inactive tint tracks and computes the unfiltered extent directly. The OS query savings are outside this headless measurement.

## First movement and settling

The normal client uses six photos and motion. In a separate replay the wheel arrives at 20 ms and the first paint starts at 24 ms. Previously the 180 ms tween began at that paint, leaving the old position in the first frame. It now samples the elapsed four milliseconds and draws **3.570 DIPs** of travel at both 60 and 120 Hz. At the next simulated wake the positions were 17.586 and 10.717 DIPs respectively. Both reach 96 DIPs and retire their wakes by 250 ms. The grid uses original content coordinates, avoiding spurious retargets caused by rounding during subtraction and addition of scroll offsets.

The offscreen Direct2D check of the matched client sampled pixel (580,656) as RGB (93,38,17), then (247,247,242), then (93,38,17) on reversal. The software bitmap bypasses desktop presentation. [Regression tests](../examples/atlas.blood) also cover fractional takeover and edge rejection. [Frame tests](../tests/feedback_tests.blood) verify that a scroll under a stationary pointer updates the highlighted row in the same paint and keeps press identity.

## Reproduce without windows

Use Python 3.11 or later, BLOOD 0.0.25 and LLVM on PATH. Keep a clean checkout of tag v0.2.0 at `../SaltyUI-references/salty-020`. Run these from the repository root.

~~~powershell
python -B tools/premium/wheel_report.py
python -B tools/premium/headless_wheel.py --rounds 6
python -B tools/premium/offscreen.py --atlas
python -B -m unittest discover -s tests/tools -p 'test_wheel*.py'
~~~

The optional `--previous` adds the local snapshot at `../SaltyUI-references/salty-030-prewheel`. Its library came from the original candidate tar with SHA-256 starting `ab2440870b`. Its Atlas source was preserved before editing. The driver checks both digests. That unpublished snapshot is local to this comparison. The default two-client run needs only the tagged baseline and this checkout. The bitmap check needs Windows and FFmpeg.
