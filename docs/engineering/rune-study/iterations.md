# Desktop study iteration log

## Gate A and inputs

On 2026-12-29 the user approved all three runnable designs. The frozen executable digests, walkthroughs and scripts are under `../SaltyUI-references/Rune review/<product>/review` in `trace.json` and `tour.json`. The user ended design iteration before the independent critique. Retain the approved builds. This is an exploratory run with one author per product in each condition. No estimate of framework superiority follows from six apps.

Windows x64, 96 DPI. Evidence paths below are relative to `../SaltyUI-references/study-evidence`. The keys north, relay and folio identify Luma, Bloom Studio and Harbor respectively. The Rune source is pinned to 4db55851. The local SaltyUI starter ZIP starts with 52c8e9ac and contains the a21223da runtime. BLOOD 0.0.25, LLVM 23.1.6. Inter Variable and its license come from assets/sona. The reference uses Inter static fonts. Expect differences in glyphs, metrics and rasterization.

## Trial preparation

1. A separate ephemeral session found no project instructions or prior project context under the neutral work root. The first offline SDK bootstrap lacked Clang. Adding the local LLVM bin directory to the process path fixed the starter build. No user settings changed.
2. Three independent Astra High sessions used the original briefs and media, local starter and own working directory. Each had a 28 minute budget with ten builds and sixteen preview calls. The launcher disabled saved memories, inherited conversation, web and subagents. A neutral drive mapping kept neighboring project paths out of the prompt. This is cooperative isolation on a shared host. Check command records, startup messages, draft timestamps and tool outputs before accepting an attempt. Exclude attribution-only matches from design leakage after manual inspection.
3. The supplied media was identical. The standard starter also contains its own atlas examples. Rune used its built-in headless renderer. SaltyUI used a separate graphics observer with a serial private desktop queue. Absolute elapsed time includes different compiler and capture overhead. Preserve failed attempts and distinguish test infrastructure from app failures.

## Capture and replay

1. **Reject a plausible false pass.** PrintWindow on a hidden Direct2D starter showed empty blocks. A desktop copy could return an unrelated surface. A color range test passed both. Neither path is reliable evidence for SaltyUI. Direct2D software alone did not fix PrintWindow. Check a known subject and asserted state change before trusting images.
2. **Read the app target.** A separate preview build copies pixels from the software Direct2D target before EndDraw to a private memory map. Creating the DIB on the mapping failed with Windows error 87. A local DIB followed by a checked copy succeeded. Verify stable sequence and expected dimensions on read. The authoring executable and runtime archive remain unchanged. Only the extra preview build uses this graphics instrumentation. Scripted cursor, posted events and held frames show state changes. They cannot measure input latency or display cadence.
3. **Replay reversals.** Run `reference-clock.py` from the evidence directory with the sibling directory mapped to R. Each approved program replays its own input using --snap at scale one. The main action starts at 200 ms, reverses at 350 ms and repeats at 1000 ms. Inspect the actual 60 Hz timestamps in clock.log. At 316 ms the hero is in flight, the thread is entering, and daily bars are rising. At 400 ms the photo and panel are retreating and the chart is rebuilding. At 916 ms the initial view has returned. The second entry settles by the last sample. These are separate headless samples.
4. **Fix consumer replay.** The WIC runner could stage a downstream source tree but omitted its assets and offered clicks only. Add an explicit assets directory, output directory and virtual key pairs. Avoid copying the whole client or assuming that a key produces text input. The starter rendered its lake image and focus state at 480 by 458. The independent 280 by 80 reveal fixture moved and settled with Escape during movement. Ten replay unit tests and all ten focused checks passed. The saved output is under trial-wic. Revert the optional flags if they stop serving independent clients.

### Minimal repeat

From the repository with BLOOD, Clang and FFmpeg on PATH, use a downstream starter with its default photo counter.

```powershell
python -B tools/premium/offscreen.py --app "$starter/desk/main.blood" --factory 'library()' --assets "$starter/assets" --width 480 --height 458 --times-ms 0 200 300 400 800 --click 200 222 368 --key 300 27 --out ../SaltyUI-references/study-evidence/trial-wic
```

## Unaided attempts

All three authors archived the draft before the first invocation. The visible command records had zero matches for unrelated projects or the approved apps. All three independently chose custom drawing for the main layout. The messaging and finance apps use Field. All three use the framework animation clock and transition_from. None of the app modules call the row or column constructors. Exclude the unchanged starter recipes from source counts. The exercise gives no evidence that the new composition helpers alone change the author's default approach.

| Product | First successful build | First still | Builds passed / total | Preview runs | Seconds to handoff | App lines | Source bytes | Dev EXE bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Rove | 654 s | 675 s | 3 / 9 | 12 | 1433 | 1138 | 47988 | 567808 |
| Aster Studio | 608 s | 638 s | 5 / 8 | 15 | 1480 | 1414 | 63413 | 675328 |
| Folio | 530 s | 545 s | 4 / 5 | 13 | 1328 | 1296 | 56525 | 665600 |
| Luma | 624 s | unverified | 4 / 4 | 16 | 1329 | 1982 | 65323 | 67185664 |
| Bloom Studio | 668 s | unverified | 4 / 5 | 16 | 1370 | 2698 | 87603 | 65275392 |
| Harbor | 702 s | unverified | 3 / 4 | 16 | 1348 | 2836 | 87336 | 64320512 |

Build times above are elapsed from session start, including design time. Preview counts include rejected invocations. Read each manifest and timeline alongside its HOWTO. These dev executables use different build settings. The Rune builds embed images and the SaltyUI builds require files on disk. File sizes do not represent deployment cost or performance.

1. **Draft replay.** All three SaltyUI drafts independently reproduced their first parse failure in fresh workspaces. See `rerun-drafts.py` and the three `*-draft-recheck/build.txt` files. Rove compared a value to an unparenthesized struct literal in an if condition. Aster and Folio omitted separators between match arms. The two-line syntax guidance and selection example in the starter were added after the trials started, outside the pinned workspaces. All three branches passed a scratch consumer test. Measure unaided effect on fresh work before crediting the change.
2. **Rove.** The first pass lost the mountain peak at wide sizes and drew a redundant focus outline. The author adjusted crop and focus, separated the two grid rows during motion, added zoom and pan, and retested Favorites, return, interrupted drags and reduced motion. Its gradients are artistic adjustments. They cannot substitute for a graph or per-channel tone edits in the approved reference.
3. **Aster Studio.** A 715 pixel height exposed an overlap between the last conversation and profile. After the spacing fix the author retested the sidebar, keyboard popovers, interrupted switches and thread drafts. A jump to a reply needed its own highlight. A quick toolbar press could expose the bookmark without toggling it. The last pass checked a stable target and keyboard activation. An isolated hover remains weaker evidence than a native pointer.
4. **Folio.** The receipt stayed open after a filter-changing correction. A drag from June 7 through 19 selected 15 purchases totaling $1,636.54. The author added a keyboard range, peak annotation and shortcuts. Repeated pointer-leave events disrupted tooltip retention on the private desktop. A short grace period made the probe pass. Keep that workaround out of framework defaults until physical-pointer tests distinguish OS behavior from synthetic events.
5. **Fresh replay.** `collect.py blind original` used the final walkthrough supplied by each author. All three standard builds and observed copies are kept separately. All six observed processes, including compact and wide resizes, exited with status zero. A clean exit alone does not establish correct task behavior. The `*-blind-frozen/Timeline.md` files index every build and preview with links to the exact input JSON. The neighboring images and event traces preserve failures as well as successes.

## Anonymous design review

One independent judge saw the brief, stills at three sizes and two randomized videos per task. The judge sampled every 12 frames plus adjacent transition frames before the coordinator opened judge-map.json. Scores measure visible qualities of different designs. These are single judgments without uncertainty estimates. Do not pool them to rank frameworks. Check the raw decision in the sibling panel/verdict.md. The weighted scores use the six dimensions of the [design workflow](../../design-workflow.md), each out of five.

| Design | Motion | Composition | Interaction | Type and icons | Materials | Responsive | Weighted / 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Luma | 4.5 | 4.5 | 5 | 4.5 | 4.5 | 4.5 | 4.60 |
| Rove | 4.5 | 4 | 4.5 | 4.5 | 4.5 | 4 | 4.35 |
| Bloom Studio | 4 | 4 | 4 | 4.5 | 4.5 | 4 | 4.13 |
| Aster Studio | 3.5 | 4.5 | 5 | 4 | 4 | 4.5 | 4.23 |
| Harbor | 3.5 | 4.5 | 4.5 | 4.5 | 5 | 4.5 | 4.30 |
| Folio | 4 | 4.5 | 5 | 4 | 4 | 4 | 4.30 |

Luma made it easier to compare the collection. Rove briefly drew overlapping titles around frame 50 and crowded captions at the smallest size. Aster restored separate drafts well but doubled the outgoing and incoming content at frames 134 and 263. The photo viewer opened abruptly. Finance tied, with recovery favoring Folio and visual scanning favoring Harbor. Harbor's amounts crossed during reorder at frames 84 and 285. The Rune history wheel action did not visibly move the feed in the supplied clip. Check scroll explicitly during reproduction. This review did not establish latency, assistive access, reduced motion, interruption or keyboard equivalence.

## Reproduction inputs

The user approved the original artwork. The separate extract-art.py operation exports Harbor's procedural coast illustration directly from its original painter and the Bloom portraits and stamps from their vector definitions. Harbor uses the exported coastal images. Both Bloom reproductions draw portraits and stamps using BLOOD vector and icon commands. The extra PNGs shipped beside the source are unused. No Rust build dependency enters SaltyUI. Neither the exports nor the approved source or screens belong in the independent attempts.

### First reproduction and blind Gate B

The first builds use the frozen pre-migration public package. Each `*-match-frozen/iterations.md` records the engineer's corrections and retests. The exact client error is the arithmetic mean of absolute RGB channel differences across the named image, 0 to 255. It can hide a large defect in a small region. The independent judge saw anonymous paired media, with the orientation key kept outside the review workspace. In this draw all three references happened to be on the left. Controls and scripts were identical per pair. The judge's HOLD decisions apply even where both builds share the defect.

| Application | BLOOD lines and bytes | Launch | Compact | Wide | Mid-entry at 316 ms | Reversal at 400 ms | Match / 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Luma | 1791 / 76674 | 0.723 | 1.048 | 0.654 | 2.708 | 2.654 | 4.95 |
| Bloom Studio | 2175 / 101096 | 1.209 | 2.346 | 1.501 | 3.823 | 6.516 | 4.42 |
| Harbor | 2054 / 79132 | 1.021 | 1.844 | 1.074 | 0.966 | 0.968 | 4.95 |

1. **Luma.** The first histogram trapped on an integer overflow. Widening intermediate color math restored editor entry. Optical corrections reduced launch error from 1.970 to 0.723. The controlled entry tests still missed a crop jump when exiting a fully settled editor. The judge saw approximately 1.4x scale on adjacent frames 321 and 322 in Rune and 317 and 318 in SaltyUI. Add a direct exit check from rest plus the entire edit, compare, toggle favorite, next, previous and Escape path.
2. **Bloom Studio.** The author corrected baselines, reduced face aliasing, restored thread drafts, and retargeted the moving pane. History still measured 30.614 because the approved recording stayed at the latest message after the wheel step, while the reproduction revealed older posts. Require both a scroll and an observed return, with logged offsets and input. Preserve functional scrolling.
3. **Harbor.** The first layout pass only had top panels. The next pass drew the full table before it handled input. A static check would have missed that distinction. The final tour moved $428 from Shopping to Travel and kept the filtered subtotal at $477.50. The judge saw crossing amounts overprint on frame 284 in Rune and frames 273 to 275 in SaltyUI. Test the entire reorder at frame resolution.
4. **Verification boundary.** Each standard GUI subsystem executable, including the three independent attempts, ran its own private desktop walkthrough with exit code zero and live MSAA names. See ship-check.py and shipped.log. A successful name read does not verify a screen reader or IME. The 53 paired comparisons include the native desktop observer and separate WIC clock samples. For films pairs.py matches event starts by piecewise interpolation. Source recordings use a scripted cursor and held frames. Fixed-clock samples differ in click hold duration and sampling frequency. The last sparse photo sample still reported an active animation. No runtime claim follows from any of these measurements.

The complete anonymous decision is in the sibling fidelity-first/verdict.md. Keep the original targets unchanged. The next pass tests explicit corrections for the shared motion defects on the migrated package. Record these intentional deviations from the reference.

## Second blind review

On 2026-12-29 a fresh reviewer inspected only anonymous A/B media, writing its first observations before seeing the follow-up. The user delegated the decision for this session. The judge approved the observed paths in all three pairs. The scores use the same weights as the first review. Motion contributes 25%, composition and interaction 20% each, type and icons 15%, materials and responsive layout 10% each.

| Experience | Standard executable SHA-256 prefix | SaltyUI archive | Side | Motion / 5 | Total / 5 |
| --- | --- | --- | --- | ---: | ---: |
| Luma | 9246adb9d2 | 240593b5 | A | 4.8 | 4.925 |
| Bloom Studio | 61607789a4 | 6762ee28 | B | 4.6 | 4.840 |
| Harbor | 37bb3a7d50 | 240593b5 | A | 4.7 | 4.900 |

All three revisions use BLOOD 0.0.26. The sibling folder SaltyUI review 26 includes the paired films, 53 comparisons, the frozen independent attempts, source, GUI subsystem executables and iteration logs. The unmodified references remain in Rune review. Use study-evidence/versions.json, orientation-second.json and fidelity-second/verdict.md to connect the evidence. The original .25 comparison and the first decision remain available.

1. Luma preserves the editor crop through the first frame of Escape. The revised transition interpolates it into the collection instead of switching fits on exit. A 60 Hz controlled replay covers 500 ms plus rest on two routes, a direct Escape and a full edit, comparison and keyboard tour. Minor differences remain in the histogram, glyph edges and panel timing.
2. Bloom Studio exposed two independent issues. A posted wheel arrived after a tracked pointer left the private desktop. The revised recorder refreshes the pointer twice immediately before each wheel for both apps. Seven reference images were byte identical, while History now showed prior messages. The unchanged reference moved 100 DIPs per detent. The 70 DIP setting in the first reproduction missed by 180 DIPs over six detents. With the corrected distance and adaptive duration the History mean absolute channel error fell from 32.855 to 1.275 on the 0 to 255 scale. The feed returned to the same newly sent message with focus intact. All 17 native tests passed, including interrupted return, fractional deltas and reduced motion. The thread reversal and the floating jump button still differ slightly.
3. Harbor now fades and contracts only changing rows, swaps the hidden slots and reveals the new ranking. The reviewer inspected every sample through 350 ms. No amounts crossed. Travel reached $947.38, Shopping $505.94 and the filtered subtotal stayed at $477.50. The colored chart segments still briefly merge during the reorder.

The fixes to crop and amount overlap deliberately correct visible reference defects. This is a delegated design review. Physical input, continuous resizing, assistive technology and live frame delivery remain separate work. Desktop walkthroughs use posted input on a private 96 DPI Windows desktop. The software observer and the offscreen Direct2D samples use different clocks. Replay tools and evidence live in the sibling study-evidence directory. See wheel-audit/README.md, scroll26-trial5.log, refine-collect.py, refine-clock.py, tick.py, pairs.py, source-blind.py and extra-review.py. The first automated observer run for Harbor lacked the generated replay driver. The repeated run is recorded in folio-retry.log.

## Accounting for comparison costs

The post-review audit separates app code from authored tests and unmodified starter tests across all 12 programs. Bloom Studio's .25 count above was corrected. It originally included 11,832 bytes of test code. The two other .25 apps kept their tests in a separate excluded recipe file. See the sibling study-evidence/output-metrics report and reproduce it there with `python -B measure.py --check`.

| Product | Rune app bytes | Revised BLOOD app bytes | Rune nonwhite characters | BLOOD nonwhite characters | BLOOD test bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Luma | 65,323 | 80,675 | 39,455 | 59,762 | 21,545 |
| Bloom Studio | 87,603 | 103,995 | 53,031 | 76,050 | 23,756 |
| Harbor | 87,336 | 82,066 | 48,260 | 59,999 | 17,982 |

Across the three matched applications, the revised BLOOD implementation used 11.0% more source bytes and 39.1% more nonwhite characters. The independently designed apps solve different briefs in detail and stay outside this ratio. Unoptimized executables, embedded fonts, asset bundles, test code and shared library implementation are separate costs. The two repeated opportunities are priming label metrics for deterministic rendering and registering custom controls.

## Framework experiments on BLOOD 0.0.26

The 6762ee28 runtime and starter 12fdba7b passed 39 frozen external dispatch and layout probes in the VM. The Windows x64 focused run passed 17 of 17, including 435 BLOOD tests and 14 demo builds. Full validation passed 25 of 25 in 328.8 seconds on a 1920 by 1080 desktop at 96 DPI. See w3b-plan.log, w3b-run.log and w3b-full.log. The six packaged GUI walkthroughs returned zero and provided live accessibility names in shipped26.log. Later input fixes require a fresh integration run.

A paint-only canvas would have added about 5 KB of framework code. Two matched custom-picker branches required 764 nonwhite bytes in the frozen implementation, 934 using existing scopes, 1,316 using the proposed callback and 1,425 using an owned scene. Both proposals passed their focused rendering probes but failed to simplify the examples. Neither was adopted. The sandbox evidence in wave4.md records callback lifetime restrictions, coordinate translation, gradient, vector and clipping checks, plus the responsive layout limitations.

## Compact applications and renewed blind review

Three engineers reduced the approved apps independently. A first rebuild exposed lost focus in the chat composer after a repeated request before registration. The runtime now preserves that pending request. We reran the original composer tests and pinned all three compact projects to bb151960 on BLOOD 0.0.26. The original approved projects remain separate.

The first compact versions preserved all 72 normal and reduced-motion clock images and 99 follow-up images exactly. Three named desktop states showed small differences. Some inspection trees still disagreed about focus. The earlier offscreen driver ignored a queued focus command that the real host applied. Comparing the actual command loops at 102 original and 48 additional keyboard samples found identical trees, target order and focus. The separate driver comparison still reproduces the earlier observations. See focus-proof/README.md and the three lean comparison reports.

An independent reviewer assessed 297 anonymous images and nine recordings. Both versions of Bloom Studio and Harbor passed. At 400 ms on thread reversal, Bloom Studio's divider was about 25 pixels farther right. Harbor fades rows through a brief gap on recategorization while the reference overlaps moving labels. Neither difference blocked the reviewer. Both photo versions were held despite earlier approval. They agreed with each other but shared the same wrong crop and brightness during reversal. The previous decision and the later hold both stand in the record. See PanelsFinal/verdict.md.

### Luma reversal

We separated the moving rounded mask from the projected photo crop. The new projection starts from the pan, scale and opacity at interruption. It eases into the moving destination over 50 to 120 ms. The title and heart stay on the original tile. Reduced motion settles immediately. A normal editor exit still crops the summit briefly, as it does in the reference.

At the shared 400 ms sample, full-client mean absolute RGB difference from Rune fell from 21.173 to 1.476 on a 0 to 255 scale. The photo position differed by 0.5 pixels and its estimated width by 1.3 pixels. A new blind reviewer assessed 119 anonymous images and three tours. The new version A earned 9.5/10 fidelity, 9/10 motion, 9.5/10 visual design and responsive layout, and 10/10 for observed interaction outcomes. B remained held. Minor texture and panel brightness differences remain. There is no matching Rune sample for every reversal instant or reduced-motion tick. Tour offsets do not measure input latency. See light/north/iterations.md, FinalPhotos/verdict.md and study-evidence/FinalPhotos-map.json.

One visible difference survives approval. The ordinary return peaks near 1,248 pixels of photo width in the Rune recording. The controlled SaltyUI return reaches about 1,135 pixels without hover or 1,167 with hover. The clocks and inputs differ. Compare the settled crops and intermediate frames separately.

### Selected results

| App | BLOOD files | Lines | App bytes | Nonwhite characters | Earlier BLOOD bytes | Rune bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Luma | 10 | 1,888 | 80,465 | 60,286 | 80,675 | 65,323 |
| Bloom Studio | 13 | 2,128 | 99,016 | 72,495 | 103,995 | 87,603 |
| Harbor | 9 | 1,805 | 74,290 | 55,714 | 82,066 | 87,336 |
| Total | 32 | 5,821 | 253,771 | 188,495 | 266,736 | 240,262 |

The photo repair spent much of Luma's first size reduction. Keeping it yielded a net saving of 12,965 application bytes across the three projects, 4.86% below the approved .26 set. The remaining gap to Rune is 5.62% by bytes and 33.9% by nonwhite characters. Rune used 7,516 lines. Formatting, tests, binary size and shared SDK cost need separate comparisons. See study-evidence/size-rollup.py and output-metrics/measurements.md.

The local **SaltyUI compact** review uses the light photo build and lean messaging and finance builds. Keep the neighboring reference and earlier review directories together. The review check covered 53 paired images and 194 links. The private Windows desktop check exercised 32, 31 and 25 scripted actions with live MSAA name samples on the selected GUI executables. See compact-ship.log and the review's selection.json. The user delegated these design decisions to blind agents. Approval covers the demonstrated paths only.

### Replaying the interrupted thread

The retained review shows a divider about 25 pixels too far right at 400 ms. The replay jumped from 316 ms to Escape at 350 ms. The chat app retargets using its last presented progress and speed. The reference had also painted near 333 ms. We rerendered the unchanged BLOOD app on three schedules, preserving the original sparse run and the judge's observation.

| Schedule | Signed divider error at 400 ms | Signed error near 533 ms |
| --- | ---: | ---: |
| Original sparse clock | +22.691 DIP | +2.982 DIP |
| Extra 333 ms paint | +0.394 DIP | -0.096 DIP |
| Matched 60 Hz | -0.004 DIP | -0.0004 DIP |

The additional experiment produced 23 WIC stills with trees. The sparse controls matched their original pixels and trees. At the matched cadence the divider was within 0.009 DIP of all nine measured positions. The replies highlight still looked weaker. At 533 ms the upper photo's mean absolute RGB error increased from 4.99 to 5.27 with the matched clock. Keep the spring and application unchanged. Future captures should paint intervening ticks before comparing a reversal. See thread-probe/report.md and wic-comparison.csv for the exact clocks, coordinates and remaining crop differences.

### Cost of the shared library

Across `src/*.blood` the local runtime has 48 files, 11,079 lines and 464,721 LF-normalized bytes, compared with 47 files, 9,861 lines and 403,762 bytes at c7ead93. Shared BLOOD source therefore grew by 60,959 bytes, about 15.1%, even after the reductions. The new runtime TAR is 727,040 bytes. The starter ZIP including the offline cache is 1,423,751 bytes. The cost of scrolling, typed controls, presence, safety checks and other additions is shared across clients. Keep the app-only and shared totals separate. Reproduce from study-evidence with `python -B size-rollup.py latest-pin`. See [current verification](../../validation.md#blood-0026-study-build) and [authoring results](authoring-trials.md).
