# Atlas wheel latency in 0.3.0

The first wheel packet now moves Atlas even when paint and input have the same timestamp. A blocked wheel step at the edge schedules no redraw. The matched benchmark uses immediate scrolling in both releases, so those improvements to animated scrolling cannot explain its full latency distribution.

## Matched Windows observations

The [Desktop workflow](../.github/workflows/desktop.yml) builds both clients with the pinned BLOOD compiler. Each pair uses one Windows Server 2025 Hyper-V desktop at 1920 × 1080 and 96 DPI, identical photos, a 1200 × 800 client, 60 cards and forced reduction. Each row covers five fresh launches per build, each with 12 clicks and 12 alternating wheel inputs after idle. All targets upgraded. No launches were aborted. Each time below is in milliseconds from the posted input sequence through observation of the expected desktop pixel. Each cell lists 0.2.0 followed by the candidate. The launch maximum is the slowest whole-scene readiness observation.

| Trace | Wheel p95 | Change | Click p95 | Wheels ≥50 ms | Launch max |
| --- | ---: | ---: | ---: | ---: | ---: |
| [f920c0d A](../benchmarks/030/hosted-1.json) | 47.106 / 46.574 | -1.1% | 46.385 / 45.096 | 0 / 0 | 207.207 / 150.628 |
| [f920c0d B](../benchmarks/030/hosted-2.json) | 48.849 / 47.041 | -3.7% | 45.362 / 49.042 | 3 / 2 | 131.447 / 138.210 |
| [95401fa A](../benchmarks/030/hosted-final-1.json) | 46.598 / 46.833 | +0.5% | 46.897 / 46.760 | 0 / 0 | 170.120 / 144.444 |
| [95401fa B](../benchmarks/030/hosted-final-2.json) | 46.327 / 47.227 | +1.9% | 46.952 / 46.659 | 0 / 1 | 149.366 / 127.314 |
| [e335f6a A](../benchmarks/030/hosted-controls-1.json) | 47.134 / 47.065 | -0.1% | 46.649 / 46.306 | 1 / 1 | 129.633 / 115.453 |
| [e335f6a B](../benchmarks/030/hosted-controls-2.json) | 46.230 / 46.710 | +1.0% | 46.641 / 46.833 | 0 / 0 | 130.393 / 130.673 |
| [123e102 A](../benchmarks/030/hosted-release-1.json) | 48.165 / 48.569 | +0.8% | 56.409 / 55.979 | 2 / 2 | 111.446 / 123.831 |
| [123e102 B](../benchmarks/030/hosted-release-2.json) | 60.643 / 48.597 | -19.9% | 58.220 / 59.185 | 4 / 3 | 90.504 / 132.737 |

The [last pair of runs](https://github.com/KVoltNeon/SaltyUI/actions/runs/52369242442/job/161980846208) used the final Atlas source including grid turns. Neither click nor wheel p95 rose by 10% in either series. In series B the fourth slowest 0.2.0 wheel landed one polling interval later than the candidate. This accounts for a large change in the reported p95 even though their medians were 33.319 and 33.318 ms.

The first three revisions shared Atlas and framework sources. Each measurement step finished before unrelated interaction checks failed later in the job. These results concern that step alone. The hosted virtual display reports 1 Hz and often returns samples in roughly 15.6 ms increments. It can mask smaller differences. A guarded nonactivating probe on the original laptop could not see the readiness markers because other windows covered them. It stopped before timing. No estimate here replaces the original physical-display observation.

## Local trace through EndDraw

The [local trace](../tools/premium/private_latency.py) posts the same moves, button and wheel sequence on an inactive Windows desktop, then timestamps message delivery, paint, scene completion and Direct2D drawing with QueryPerformanceCounter. The clock stops when presentation returns. It excludes desktop polling and scanout. This used the original Intel Iris Xe laptop and driver 32.0.101.6733 at 96 DPI with upgraded targets. No measured click or wheel reached 50 ms in these traces.

| Source and series | Inputs per kind per client | Wheel p95 in ms | Click p95 in ms |
| --- | ---: | ---: | ---: |
| [Earlier A](../benchmarks/030/private-latency.json) | 60 | 8.120 / 6.907 | 5.593 / 6.210 |
| [Earlier B](../benchmarks/030/private-latency.json) | 60 | 6.526 / 6.387 | 6.017 / 6.299 |
| [Final Atlas A](../benchmarks/030/private-turn.json) | 60 | 6.211 / 7.847 | 5.958 / 6.861 |
| [Final Atlas B](../benchmarks/030/private-turn.json) | 60 | 6.481 / 11.950 | 7.877 / 5.555 |
| [Extended A](../benchmarks/030/private-extended.json) | 144 | 7.329 / 7.700 | 7.994 / 9.165 |
| [Extended B](../benchmarks/030/private-extended.json) | 144 | 6.545 / 6.130 | 6.027 / 6.202 |

The two short final runs exceeded the 10% threshold internally. Candidate drawing before EndDraw took 4.776 and 5.628 ms at p95 versus 2.605 and 2.967 ms. Some events also incurred an extra paint before dispatch. The second short run counted ten additional paints on the candidate and three on the baseline. The extended run increased the sample to 12 launches per client per series. The same drawing phase then took 2.811 and 3.134 ms versus 2.646 and 2.739 ms. Wheel totals changed by +5.1% and -6.3%. One extended click series exceeded 10%, the other did not. These distributions vary by launch. Adding phase percentiles would misstate total latency.

The [display-list comparison](../tools/premium/wheel_scene.py) serializes every command field and owned byte for the first down and up steps. Both clients produced identical output, SHA-256 `f8a9787d20fb79f1e66740446573d46fe4a8b791c54a56f19f4c8a21d7aa1424`. The Windows renderer source is unchanged from v0.2.0. This rules out additional paint commands for those two replayed poses. The evidence cannot isolate the cause of the earlier physical-display tail.

## What the previous desktop measurements show

On Windows 11 build 26200, Intel Iris Xe, 60 Hz and 96 DPI, the [earlier packaged build](../benchmarks/030/paired-package.json) took 20.410 ms at the median and 34.130 ms at p95 from posting a wheel event to observing the expected pixel. The tagged 0.2.0 comparison took 20.320 and 26.823 ms. The p95 increase was **27.2%**. Five of 60 candidate observations took at least 30 ms, three down and two up, across three launches. None of 60 baseline observations did. One baseline launch needed a retry.

The [offline audit](../tools/premium/wheel_report.py) verifies the recorded summaries and keeps binary revisions separate. With 60 observations, nearest-rank p95 selects the fourth slowest. Omitting one paired launch at a time gives changes from +19.6% to +43.9%. Resampling the five launch pairs with replacement gives a much wider central 95% range of -7.8% to +62.0%. Neither establishes a repeatable effect size.

In a [separate instrumented run](../benchmarks/030/wheel.json), p95 from BLOOD dispatch through return from presentation was 15.088 ms on the candidate and 14.763 ms on 0.2.0. The desktop observations were 34.583 and 26.325 ms. Two events took 2.299 and 4.104 ms internally but 32.679 and 36.021 ms to observe. Internal timing excludes delivery before dispatch, presentation after the call returns and the cost of the observer.

Stationary desktop GetPixel reads alone had median durations of 16.708, 17.261 and 16.585 ms across the three complete continuous runs. The previous harness slept for 61 to 67 ms, read the prior pixel and then posted the wheel. A blocking read may align the post with the display cycle. Subtracting separate percentiles cannot isolate that effect.

The [short probe](../tools/premium/wheel_phase.py) checks foreground ownership and visibility before sampling. The [fresh-process variant](../tools/premium/wheel_observer.py) is available with `--diagnose-wheel` in compare.py and wheel.py. Its synthetic clock tests passed. An unobstructed repeat on the original laptop with OS delivery and compositor timing would be needed to explain the original result.

## Headless dispatch and scene construction

The [replay driver](../tools/premium/headless_wheel.py) builds a separate release executable for each source tree with BLOOD 0.0.25 and x86-64 code generation. It substitutes a console entry point for Atlas and supplies no window, graphics or platform services. The [fixture](../tools/premium/atlas_wheel.blood.in) uses the real application, two moves, wheel dispatch, drawing, hit tests and semantic construction. Each process warms up 128 times, then alternates 4,096 wheel changes at 1200 by 800 DIPs in the 60-card matched configuration. Six rounds cover the six orders of three clients. All produced 65 commands down, 64 up and 19 semantic nodes, with zero BLOOD heap allocations in the timed loops.

[Final run](../benchmarks/030/model-scroll-turn.json) on the same Windows laptop. Entries are medians of twelve per-process percentiles in **microseconds**, two cycles of the six possible orders. The ranges overlap. Neither application startup nor native rendering is included.

| Source | Dispatch p95 | Scene p95 | Total p50 / p95 / p99 | Range of total p95 | Redraws at top edge |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tagged 0.2.0 | 0.20 | 6.15 | 3.60 / 6.30 / 7.10 | 3.30 to 25.20 | 128 of 128 |
| Previous local 0.3.0 | 0.15 | 8.15 | 3.75 / 8.40 / 10.55 | 3.60 to 19.70 | 128 of 128 |
| Release candidate | 0.10 | 5.65 | 3.65 / 5.75 / 6.40 | 3.60 to 17.80 | 0 of 128 |

An [earlier six-round run](../benchmarks/030/model-scroll.json) before the last Atlas focus cue change returned 9.35, 12.05 and 9.30 microseconds respectively at p95. CPU costs are far smaller than the desktop tail. No comparable desktop timing follows from these numbers. The matched configuration forces reduced motion, skips redundant preference and refresh queries, avoids inactive tint tracks and computes the unfiltered extent directly. The OS query savings are outside this headless measurement.

## First movement and settling

The normal client uses six photos and motion. In a separate replay the wheel arrives at 20 ms. Previously the 180 ms tween began at paint, leaving the old position in the first frame. The new [scroll transition](../src/animation.blood) takes an immediate 8 DIP step toward a 96 DIP target, then eases the remaining distance from the input timestamp. At 24 ms it draws **11.272 DIPs** of travel at both 60 and 120 Hz. At the next simulated wake the positions were 24.120 and 17.824 DIPs respectively. Both reach 96 DIPs and retire their wakes by 250 ms. The grid uses original content coordinates, avoiding spurious retargets caused by rounding during subtraction and addition of scroll offsets.

The offscreen Direct2D check of the matched client sampled pixel (580,656) as RGB (93,38,17), then (247,247,242), then (93,38,17) on reversal. The software bitmap bypasses desktop presentation. [Regression tests](../examples/atlas.blood) also cover fractional takeover and edge rejection. [Frame tests](../tests/feedback_tests.blood) verify that a scroll under a stationary pointer updates the highlighted row in the same paint and keeps press identity.

## Reproduce without windows

Use Python 3.11 or later, BLOOD 0.0.25 and LLVM on PATH. Keep a clean checkout of tag v0.2.0 at `../SaltyUI-references/salty-020`. Run these from the repository root.

~~~powershell
python -B tools/premium/wheel_report.py
python -B tools/premium/candidate.py --release
python -B tools/premium/headless_wheel.py --rounds 12
python -B tools/premium/wheel_scene.py
python -B tools/premium/offscreen.py --atlas
python -B -m unittest discover -s tests/tools -p 'test_wheel*.py'
~~~

The optional `--previous` adds the local snapshot at `../SaltyUI-references/salty-030-prewheel`. Its library came from the original candidate tar with SHA-256 starting `ab2440870b`. Its Atlas source was preserved before editing. The driver checks both digests. That unpublished snapshot is local to this comparison. The default two-client run needs only the tagged baseline and this checkout. The bitmap check needs Windows and FFmpeg.
