# What changed for BLOOD authors?

These local Windows x64 trials use BLOOD 0.0.26, compiler build `2be6ca2d`, and LLVM 22.1.8. Paths to trial evidence below are relative to the sibling `SaltyUI-references/study-evidence` folder. Keep the first attempts, matched reproductions and component trials separate. The design decision is in [iterations.md](iterations.md).

## Matched code before fresh authors tried it

| Task | Earlier implementation | Trial | Non-whitespace bytes before and after |
| --- | --- | --- | ---: |
| One typed card body | View visual button | Named element with a typed press | 455 to 407 |
| Show a reversible panel | Explicit spring, placement, clip and input gate | Named layer with `.shown` | 602 to 293 |
| Keep the viewport anchored | Manual scroll application | Measured column | 780 to 469 |

The typed card still costs more than a numeric press at 356 bytes. A numeric key remains useful when the program already owns a stable identity. For repeated controls, use the record identity in the action. Reusing a key for a different record while a control is held can redirect the release. See wave1.md, wave2.md and wave3.md for source boundaries and tradeoffs. These are controlled slices. A whole app also needs model logic, tests, artwork and keyboard behavior.

The language trial used whole-value clones for parsed icons, vector equality for buffers and swaps for retained publication state. Later passes shared path diagnostics, sliced active order ranges and used option ownership transfer. Reducing repeated code must preserve guarded press cancellation and malformed-action handling. See language-lab/results.md and size-review/results.md. The three later refactors removed 25 BLOOD lines and 13 catalog lines. Public API descriptions and icon coverage remain checked.

## What failed between paints

1. **Initial installation.** The packaged SDK exposed stale editor input and hidden subtree validation failures. After the first fixes, a queued field edit reached the right editor. Tab followed by Down before paint, focus followed by End, and nested column reflow still failed. The fourth run and the installed archive `6762ee28` passed the same 39 probes. See wave-review/report.md.
2. **Crossing rows.** Both first list submissions passed their own tests and allowed a click through the padding of an opaque moving row. An initial blanket barrier broke a static overlay rollback test. Restricting coverage to moving faces fixed that test but missed a stationary cover over a moving button. The final check considers motion on either side, respects guarded ancestor clips and keeps the list as the wheel destination. Independent button releases are tracked separately. Manual drawing and translucent overlays still require explicit input policy. See probe-verification/findings.md, cover-repo.log, cover-repo2.log and input-review/report.md.
3. **Selection change.** Holding a switch, changing the selected item and releasing edited the wrong record in one submitted inspector. The version that included the record ID in the message canceled the stale press. Both packages support message-based identity. The starter now explains when to use it and when to resolve a path again after unmount.
4. **Competing navigation.** Wheel followed by End before the next paint lost the first jump even with reduced motion. A changed layout property could not encode the order. A command sent from the event handler now orders the jump relative to wheel and focus. The migrated external test passed all eight cases, including repeated jumps. Keep layout-time reveal for startup and newly inserted rows. See order-retest.log and [scrolling](../../element-scroll.md).
5. **Independent review.** The first expanded suite passed 32 of 45 checks. The pointer changes passed 40, leaving five focus-order failures. Updating focus fallback and preserving command order brought the unchanged suite to 45 on both engines. Follow-up checks found an unchanged focus request that moved a later frame and a captured thumb that cleared the composition shortcut guard. Both have focused regressions. The desktop processes immediate host replies in sequence. Recorded clipboard replies arrive as later events and may see a different focus. See command-review/report.md and wave3.md.

## Starter friction

A draft used `note_row`, colliding with a helper in the starter's own namespace. Putting examples in `desk.recipes` let the identical draft check and build. Its headless assertion still held an old key across unmount. The author's corrected source passed 12 tests. See recipe-results.log, recipe-draft-full.log and recipe-final-full.log. Keep draft failures in first-attempt results.

Repeated list implementations drew their own star. The icon set now supplies matching outline and fill paths. The installed contact sheet checks both, and the software Direct2D capture in star-proof/out shows 16, 20, 24 and 28 DIP glyph boxes. The missing-icon negative fixture now introduces a synthetic wedge. Its original synthetic star became a real shipped icon. During that replay a plain rectangular fill failed for lack of a radius. The default is now zero. The same source built and rendered with the default.

## Custom drawing and replay

The canvas proposals were rejected on matched code size. The smaller registration experiment instead pairs pointer and semantic registration. The first matched version cut the number of registration calls in half, saved 257 non-whitespace bytes across six sites and matched 89 paired frames. The integrated experiment reused that logic for stock controls. See controls-lab/report.md and controls-lab/landing/report.md.

Exposing the existing desktop measurement loop for offscreen use removed 147 app lines from three experimental copies. All 75 fixed samples matched. Deleting the tables without measuring matched none. Some first editor and thread interactions slowed down, so the approved builds retain their original metrics. See metrics-lab/report.md. Replay with the same fonts and provider. Headless pixel agreement does not establish display latency.

## Independent retrospective

The six original second-package traces in ship-check26 reported the software observer even though the recorder was disabled. The driver still tried to replace an obsolete PrintWindow string. The executable hashes matched, the posted actions matched each scenario and each state provided MSAA names. Preserve the original traces and the accompanying correction. The revised ship-live.py records the capture mode, queue wait and execution duration separately, verifies the binary and actions, and checks for failed name reads. These name reads do not validate a screen reader or the pixels.

All six applications passed the corrected run on the private Windows desktop. The trace set in ship-live-1798550594410002900 explicitly records MSAA labels with no screen capture. Compare each executable hash to the corresponding file in the second review.

The independent reviewer reproduced all 106 paired image comparisons across the two submissions. Luma's 400 ms reversal error rose from 2.654 to 21.173 on the 0 to 255 scale despite similar final states. This is separate from the repaired jump after closing the settled editor. Keep intermediate times in the comparisons.

On four held-out finance records, the diagnostic caught 44 of 44 injected faults in a median 9.8 ms per four unmodified records. Exit and launch checks caught 12, and checking for name files caught 24. All three missed plausible but incorrect names. The review cost about nine minutes. Any time saved is unknown. Keep the check optional. No change to isolation or approvals follows from this experiment. See retrospective/report.md and the scripts verify.py, audit.py --check and pixels.py in the sibling study evidence.

The follow-up crop trial reproduced all 12 accepted samples exactly. Matching the tap duration and clock changed the 400 ms error by only 0.019. Fading the selected card during reversal brought the error down to 6.257 but made the photo flash almost black. The approved version keeps the photo visible and maintains crop continuity. Keep that version. See crop-lab/report.md, held.jpg and direct.jpg.

## Later input and cost probes

An independent series of 30 matched pairs per workload compared native code size, host CPU and BLOOD allocations. The measured registration helper saved 97 client bytes and added roughly 0.46 microseconds per frame of 48 controls with no extra warm allocations. The mixed executable grew 1,536 bytes. The interval for the combined CPU change ranged from a reduction of 8.1% to an increase of 2.4%. No overall speedup is established. These measurements exclude native presentation and raster cost. See consumer-cost/README.md and results.md for exact build identities, timing windows and hardware.

The same trial found stale input after a row moved between two inline lists. A role check alone accepted the old row in its new parent before paint. The regression in element_motion_tests.blood failed on that assertion. Each published list now records its range of semantic entries. The model and displayed list must both own the item, and a transfer cancels a held press. The focused 45-case native run passed. The cost trial also raised moving embedded controls and disjoint rounded masks for independent follow-up.

## Fifteen matched authoring pairs

Five pairs per brief compared the original study starter `a21223da` with `6762ee28`. Both used BLOOD 0.0.26, with a workspace pin adaptation for the original. The authors received each package's documentation and the same brief, eight-minute target, five-build limit and three previews. The later package still had the shared recipe namespace. It predates the star, ordered jump, moving-padding and test guidance fixes. Each percentage is the median of paired changes. Compact bytes exclude whitespace. Positive size changes mean the later version took more code.

| Scope | Application bytes | Nonblank lines | Authored test bytes | Time to first successful build |
| --- | ---: | ---: | ---: | ---: |
| Reorderable rows | +8.2% | +3.8% | +27.1% | +0.5 s |
| Inspector | +7.9% | -3.0% | +15.4% | +9.7 s |
| Activity history | -20.4% | -32.1% | +8.1% | +18.5 s |
| All pairs | -1.5% | -4.5% | +21.7% | +9.2 s |

All 30 authors produced a successful build and a preview. First build success fell from 14/15 to 9/15. Three later drafts encountered the `note_row` recipe collision. Other failures included guessed event types and test-only names. Removing comments and string contents brought the median app difference to -0.2%. All ten row implementations drew their own star. Every later inspector used `.shown`, but three earlier apps already used View reveal. Replacing a manual animation saved more code than replacing an existing reveal. The largest consistent benefit was measured scrolling. The whole-app 30% target was missed on every brief.

A separate judge reviewed 524 stills from 71 preview runs in random sample order. The judge had the briefs and input steps, with package names and sources withheld. Mean scores below are out of five. The scores cover the visible states only. They cannot establish animation quality, physical input, keyboard behavior or runtime efficiency.

| Package | Composition | Styling | Affordances | Consistency |
| --- | ---: | ---: | ---: | ---: |
| Earlier | 4.73 | 4.33 | 4.67 | 5.00 |
| Later | 4.53 | 4.47 | 4.47 | 4.93 |

The judge favored a persistent cue for opening a row, unclipped focus rings, legible toggle text throughout transitions and a visible count when a message arrives out of view. The results do not establish a general visual or speed advantage. The later starter changed examples, guidance and behavior together. Authored content and tests also differed. Only one pair per brief received the initial independent behavior checks. Two final runtime sources differed from their last observed sources.

Reproduce the tables with author-costs/method.md, the frozen probes.jsonl registry and join-scores.py. The reviewer worked in the separate Components directory. Keep the exact sample map from Components-map.txt alongside the scores. A fresh report randomizes the order again. Build times include parallel machine load and a shared private desktop queue. No claim is made about time to independently verified completion.

## Corrections after the independent review

**Rebuilding the first drafts.** Run `python -B recheck-authors.py author-replays lean-pin` in the study directory. The replay rebuilt the 30 preserved drafts on `33f7ff18`, replacing only unmodified starter recipes. It compiled 13/15 earlier and 12/15 later drafts. All 30 final sources passed their native tests, 259 checks including starter tests. The two groups had guessed `EventKind` once each. The other failures were a fixed array used as a growable vector, an unknown `panic` and an attempted move from a read parameter. The replay did not reproduce the recipe name collision. A saved draft can differ from the author's first build input, and this comparison changes the runtime. Keep the original first build results above.

**Transition contrast.** The early preview of sample 001 had almost white text on a pale surface. A controlled hovered close reproduced those colors 28 ms into the animation, at 1.035:1. That timestamp belongs to the controlled reproduction. The captured frame's paint time is unknown. The later source made the trigger palette switch instantly and measured above 5.71:1. Sample 029 kept a fixed accent in the final observed version. An experimental fallback maintained at least 4.50:1 across 4,240 header samples by allowing black or white ink, at the cost of abrupt changes and another public option. Keep the [toggle guidance](../../motion.md#keep-a-toggle-readable). The patch remains a local experiment in ink-lab/REPORT.md.

**Moving controls.** A moving button embedded in a View could still be activated through opaque padding. Two disjoint rounded clips could also hide a live target. Both cases now have regression tests. The frozen 45 input probes passed under the VM and optimized native builds. Another 75 focused native checks passed. A partially visible embedded View is still evaluated as a unit, with rectangular hits. In the 144-tile moving overlap probe, warm allocations per frame fell from 754 to 610 against the immediate predecessor. The optimized consumer grew by 2,560 bytes. The older comparison did not show a general recording speedup. See consumer-cost/paint/README.md for the exact workload and limits.

**Input between paints.** The starter guide now shows how to drive a click, Space and Enter through the same frame. A shared replay helper saved 526 compact bytes across three tests before charging the example. The direct example costs less on one-off tests and adds no dependency. Two tests reproduced a held switch activating the wrong item when the selection changed before release. In a private copy, binding the action to the item's ID passed the four checks in author-costs/fixture/README.md.

**Focus during entry.** Rebuilding Bloom on `33f7ff18` failed one of its 17 native tests. The search field closed correctly, but the Details close button began offscreen. A repeated focus request was discarded while that button was still absent from the tab order. The new dispatch test held the button offscreen for two frames and failed on the first renewal. The fix permits a repeated request for a missing target while keeping a live target idempotent. All 42 focus checks and all 17 Bloom tests then passed on `bb151960`. The application no longer replays focus commands already applied by dispatch. No release claim follows from this trial.

## Custom controls and measured labels

Three fresh pairs per task compared `8cb8aa94` against `627cde47`. Only the second SDK offered both `Frame.control_target` and `draw_measured`. Both shipped the star icons. Build budgets, starter documentation access and Windows environment matched the earlier trial. The medians count UTF-8 bytes in application code and authored tests separately. A second source review reassigned four test-only layout helpers that the first counter classified as application logic. The final column shows the independent judge's mean affordance rating out of five.

| Task | SDK | App bytes | Test bytes | First build, s | Affordance |
| --- | --- | ---: | ---: | ---: | ---: |
| Star toggles | Earlier | 3,197 | 3,036 | 120.1 | 4.33 |
| Star toggles | Both helpers | 3,215 | 2,696 | 118.1 | 4.33 |
| Measured counter | Earlier | 2,614 | 2,477 | 122.4 | 3.33 |
| Measured counter | Both helpers | 2,446 | 2,188 | 118.6 | 3.67 |

Each submitted native suite passed one task test and ten shared recipes. Independent probes exercised all twelve final sources. Every toggle used element actions, and all six authors drew custom stars. None used the new registration method. The toggle brief alone gives no evidence for its discovery. Single click, Space, disabled controls and semantic state passed. A second unmarked Space down before release triggered five toggles again. Whether this reproduces physical repeat depends on the host.

All three authors with measured replay used it in their tests. The other three seeded metrics explicitly. Across 64 sampled frames per counter, all 18 resting widths matched desktop advance plus padding within 0.001 DIP. The resting status gap was 12 DIPs in every case. Tests included a 34 ms interruption and reduced motion. The 101 stills from 20 preview runs showed no serious visual defects. Several counters looked like static photo captions. The judge did not see video or inspect the implementations.

See the sibling study's custom-coverage/report.md and source.tsv, custom.jsonl, custom-reports/20261229-071501-5fd481/judge-join.tsv and the anonymous DeskCases/verdict.md. The source table supersedes the initial size split. Three authors per condition and different illustrations are insufficient to attribute timing, size or preference to an individual API.

## Isolating the starter guide

Both starters contained the same runtime `33f7ff18`, workspace, catalog, sources and assets. Only README.md changed. The revised guide pointed to the star variants, explained hand-painted control registration and showed a burst of input before repaint. Three fresh pairs repeated the star task and three more built interactive seven-day bar charts. Median changes below compare the two authors in each registered pair before combining pairs.

| Task | App bytes | Non-whitespace characters | Time to last event | First build success, earlier to revised |
| --- | ---: | ---: | ---: | ---: |
| Custom star toggles | -176 | -147 | -21.7 s | 3/3 to 3/3 |
| Activity chart | -512 | -291 | -1.1 s | 3/3 to 1/3 |

All six chart authors found `control_target`. Only the three using the new guide consistently checked the result before painting and asserted that no repaint occurred during rapid input. Keep the public method and guidance for direct drawing. Two guide authors passed borrowed weekday slices where a caption needed an owned string. Both fixed their builds by cloning the slice. The guide now covers this distinction. No star author used the stock variants. That brief explicitly requested custom painting, so a natural favorite action is a better test of discovery.

The twelve final suites passed 16 authored checks and 120 repeated starter tests. All single gestures passed the supplemental probes. Two charts at minimum width lacked room for a second adjacent focus halo. Both had room for one. The independent critic reviewed 148 stills from 24 runs. A goal message conflicted with the chart during one intermediate state in sample 012. Differences in repeated-key handling, labels and tests prevent a general speed or quality claim. See guide-coverage/report.md, guide-coverage/guide_minus_lean.tsv, guide.jsonl and TrialPanels/verdict.md in the sibling study.

## Small SDK changes prompted by the trials

- Every first-round star test encoded accessibility flags as numbers. Five encoded the role too. `f.access.find` matches a key, role and exact flags using the same state encoder as the writer. Retain independent numeric ABI checks. Across the six edited tests the change saved 837 bytes including comments, 338 without. The SDK grew by 268 bytes. An inspection label can survive clipping, so check the semantic entry too. See [services](../../services.md), semantic-lab/report.md and semantic-lab/labels/report.md.
- The host can identify an actual repeat. Win32 and AppKit now mark it in the existing packet, preserving packet size. Apps still see raw events. A replay using the marker reduced repeated Space activation from five of six to zero. Unmarked synthetic downs remain independent, including the current GTK 3 path. The study covered 38 direct Win32 message cases. AppKit needs platform verification. See repeat-lab/README.md.
- A later review found two input sequences missing from the first repeat study. Three Space downs before their text echoes could leave two spaces in a newly focused field. Tab during composition could deliver the committed text to a second field. Both failed before the fix. The new tests count outstanding echoes and check that Tab resumes movement after the commit. All eight queued-input checks passed on the default engine. See queued-before.log and queued-after.log.
- The follow-up review also reproduced clipped editor keys colliding with button keys, Tab losing its target under a rounded or clipped ancestor, an outgoing picker reserving a live popup slot and completely masked text publishing a semantic node. See preflight-audit/REPORT.md for the original failures, isolated probes and limits.

## Reducing the implementation

The row constructor, splice and reorder paths now share the leaf initialization and summation logic. Equal-length splices reuse the current tree and update the affected ancestor ranges. The timeline derives both the step and the next wake from one wide quotient and remainder. Generic buffers share storage declarations across animation tracks.

Against the immediate pre-experiment checkout, these three files lost 37 lines and 1,070 bytes. An isolated release probe grew by 1,024 bytes. On 4,093 rows, 800 equal-size replacements used 23 allocations including setup, down from 823. Some short lists took longer to construct. This is a targeted improvement. See idioms-lab/results.md and siblings-confirm.txt, including the rejected variants, fresh-index comparisons and scope of the source-only ZIP measurement.

## Favorites and interrupted delivery summaries

The next 12 independent sessions compared the complete bb151960 and 1dd50606 bundles on Windows with BLOOD 0.0.26. Each brief had three matched pairs. Changes below are medians of the three within-pair differences, newer minus earlier. Test-only helpers count toward test cost. Every final app passed one authored test and ten starter tests.

| Brief | App bytes | Nonwhite app bytes | Test bytes | Time to first build | Session duration | First builds passing, old then new |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| C7 favorite rows | -519 | -312 | -629 | -18.7 s | -37.2 s | 3/3 and 3/3 |
| C8 delivery summary | +295 | +265 | +89 | +7.0 s | -41.7 s | 3/3 and 1/3 |

In C7 all six authors chose the built-in stars when the brief asked for a favorite action. The older custom drawing request had obscured that opportunity. Each author supplied a disabled state, typed actions and an article-specific accessible name. Two C8 drafts again needed an owned copy of a weekday slice. The guide alone did not prevent that mistake.

The anonymous reviewer inspected 144 stills and 24 logs. Average composition scores were equal within both briefs at 4.67/5. C8 affordances fell from 4.67 to 4.00 while consistency rose from 3.67 to 4.33. A detail label could be very faint and some intermediate selection colors lost contrast. Three pairs cannot separate author variation, SDK changes and the guide.

All six C8 authors animated manually. Five used selection to indicate an open row and one relied on the action name. None exposed expanded or collapsed. All three newer tests used `access.find`, so they checked the precise flags the author supplied even when those flags described the wrong state. We added `.expanded(open)` to press targets and demonstrated the matching semantic check in the starter.

An independent keyboard switch with 121 samples per app, 5 ms apart, found ordered targets, matching hit points and semantic bounds. Three cases brought the text box within the nominal focus halo. This measures clearance only. The independent probe also clicked moving targets, which none of the six authored tests did. A marked Space repeat toggled the three older examples twice and the newer ones once. Without the marker all six toggled twice.

See fresh-probes.md, fresh.jsonl, fresh-coverage/report.md and reproduce.md in study-evidence, plus NewCards/verdict.md in the sibling workspace. Keep the two missing working-directory commands, two preview identity warnings, two process failures and two additional author-reported test retries in the record. The launch configuration matched. Bounded command logs cannot establish complete isolation. Human corrections were not counted independently.

### One clock for height and opacity

Replaying a C8 case with stock `.shown` clipped 70 of 158 visible detail samples. Centering the content alone clipped 84 of 220. A second clock for opacity removed the original clipping but clipped seven samples on resize when layout settled first. We added an optional `fade_after` fraction on the existing presence track. With a 40 DIP slot and 0.75 threshold the centered version had zero clips and zero halo proximity in 92 visible samples, including no clips in the separate resize probe. The defaults remain unchanged. The fraction depends on the space needed by the content.

The single investigator rewrite saved 173 code bytes over the corresponding manual version after removing whitespace and whole-line comments. At 352 DIPs the original wording still shortened in every variant. A shorter equivalent line fit. The 49 native sandbox checks include positive clipping controls, six interruptions, reduced motion and hit alignment. The first probes needed a floating-point tolerance and a distinction between an invisible declaration and an exposed line. See drawer-lab/REPORT.md and metrics.txt for the rejected variants, sample definitions and test commands. Blind author adoption is a separate test.

### Gallery navigation

At 768 by 480 and 360 by 480 the preset field could show just 6 DIPs and Save could disappear from the Tab sequence. Gallery now scrolls a destination into view on keyboard navigation or Find. Unseen controls cannot be activated. The initial crop stays the same until navigation. Forward and reverse paths passed at five window sizes. The Gallery suite passed 10/10 on each of the VM and native engines. These are headless focus, geometry and action checks with redraws. See gallery-fit.md for the exact sizes and remaining desktop limits.

## Independent integration checks

The final review used Windows x64 and BLOOD 0.0.26. Study paths below are local to the sibling study-evidence folder. Existing samples and the authored apps stayed frozen.

### Motion and input

An independently opened child drew at nearly full opacity 10 ms after opening, then dimmed as its parent settled. Replacing a boolean with inherited disclosure opacity restored the expected 0.0191 value. Synchronized fades still apply once. An explicit delay multiplies the inherited fade. The native tests for presence and delayed fades passed 15/15. The first catalog test after adding the option caught the missing default in the test fixture. It now checks the zero default, the expanded modifier and the matching recipe. All eight catalog tests passed.

The reviewer also found a Delete action moving behind opaque padding that still received clicks, and the opposite problem in a masked corner where an invisible drawer swallowed clicks. The frame now compares published hit rectangles while a disclosure is active. It remembers movement through repeated samples, checks guarded ancestor masks and uses the same rules for cancellation. An unchanged target order takes a direct lookup. New targets have no earlier rectangle to compare. An opaque cover moving solely through sampled layout can still require an independent movement test. Keep those paths open. See surface-audit.md.

### Less repeated work

We combined shared row allocation, scroll intent, blocked pointer handling and focus-ring decisions. The proposed four-file simplification removed 42 lines and 1,147 bytes. Review retained the separate Move arm and a comment on the difference between a blocked press and empty space. A shorter View fallback broke catalog extraction and was rejected. The isolated comparison ran 46 VM tests per snapshot, plus differential checks over 3,840 dispatch steps, 5,760 scroll goals, 1,728 child boxes and 400 focus rings. The two tested allocation budgets matched. The source-only ZIP saved 44 bytes. This small compression gain says little about executable size. See reduction-lab/results.md.

Separately, large finite grow weights could overflow during distribution even when the intended width was 100 DIPs. A tiny weight on an exiting drawer could underflow. Three baseline tests reproduced the failures. Widening every operation changed ordinary hit boundaries. A guarded fallback preserved 320 ordinary comparisons while handling the extreme weights. See flex-lab/RESULTS.md.

The first integrated run passed 104 native tests and refused one incorrectly located test file. The corrected run used tests/layout/input_tests.blood and added the four flex cases. All 114 passed in integrated-surface2.log. The expanded keyboard review also found a policy distinction. A control already inside the viewport rectangle and fully masked by a guarded corner is deliberately skipped, while an offscreen control can scroll into view. Keep small actions inset from rounded corners. Both the existing negative and positive tests remain.

### A changed keyboard contract

Replaying the frozen pre-fix queue suite against 8dae7e74 produced 118/119 passes. The failing assertion expects Tab during active composition to switch to the second field and send the pending character there. We kept that assertion intact. The new test in tests/element_scroll_tests.blood requires the original field to receive its own commit, followed by ordinary Tab navigation. An additional test in current-ime.in exercises the exact older application with the new requirement. The older 5c1ac539 package passed 119/120 with this supplement. Only the conflicting historical assertion failed. See compact-audit-command.log and before-reduction-command.log. A replay cannot establish native IME behavior across different platforms.

## Transfer to a second disclosure

Six more paired trials brought the total to 78 independent small submissions. These are separate from the three full applications. Three pairs repeated C8 and three built an unseen C9 preference panel with two switches and a Help button. The control was a6f72e1d and the candidate 5c1ac539. Both already supported `.expanded(open)`. The candidate added delayed presence opacity, one worked example and revised ownership advice. Keep the effects of those changes together.

All twelve authors used the correct expanded state in their first draft and retained it. All six candidate authors chose the delayed disclosure. All six control authors started with manual springs and one later switched to an overlay. All twelve final suites passed the authored test and the ten shared recipes.

| Paired median difference | C8 delivery | C9 preferences |
| --- | ---: | ---: |
| Application bytes | -106 | +213 |
| Application bytes without whitespace | -97 | +101 |
| Authored test bytes | -230 | -243 |
| Application and test bytes together | -103 | +111 |
| First successful build | -31.3 s | -12.4 s |
| Author session | -28.1 s | -31.0 s |
| First builds passing, control then candidate | 1/3 then 3/3 | 3/3 then 3/3 |

These are medians of paired differences. Adding column medians does not recover the paired median of the totals. All three final C9 candidate apps used more source than their controls. Keep the demonstrated pattern. Neither shorter code nor faster completion is established in general.

The independent visual reviewer scored 177 stills and 28 action logs. On C8, average consistency rose from 4.33 to 5 out of 5 while composition, styling and affordances each fell by about a third of a point. C9 styling rose from 4.33 to 4.67. Its other averages matched. Samples 001 and 002 corrected early cropping in later runs. Still images cannot show continuous frame pacing.

The separate technical review sampled 4,596 layouts across both groups with five hit points per target. No tested target, semantic flag or focus comparison disagreed. The traces include a 180 ms interruption, rapid presses before a new paint, ten retargets, a stale release and reduced motion. One detail's moving text box required estimation. The two initial idle checks failed. Pointer controls isolated a second hover animation after layout settled. Keep those failures in the 29/31 supplemental result. All three delayed C8 disclosures maintained at least 5 DIPs of measured space from the focused control. Two manual implementations came inside the nominal 4.75 DIP halo.

Two first builds failed on borrowed slices. Six authors described test retries involving parent size, missing window focus or fractional equality. Three first test shell failures were observable. One compound command concealed a fourth. Three missing working-directory probes, an incomplete compact capture in sample 009 and a preview whose final source could not be confirmed remain flagged. The recorded launch roots and prompt digests matched. Human intervention and time to independently verified completion remain unknown.

See phase-probes.md, phase.jsonl, phase-coverage/report.md, phase-coverage/reproduce.md and the ledger under phase-reports, plus the independent InlinePanels/verdict.md. Keep future test runs blind to these materials.

## Retrospective

A separate reviewer spent about 12 minutes including two setup failures and a cache reset. They found a clipped editor whose numeric key could collide with a direct button, causing the editor's action to fire for that button. A guard on activation alone missed a wrong text binding. We now reserve reachable clipped stops through commit, reject conflicts in either registration order and restore the previous revision, focus, hit targets and actions. A permanently clipped field cannot bind the unrelated button. A new modal can still take ownership. The isolated fix passed 48 VM checks. Integration simplified the stop registration result and passed 54 native checks. See close-retro.md, slot-lab/README.md and integrated-slots.log.

Keep the adversarial tests and sample interrupted states before approving visual equivalence. A repeat of this manual investigation is unnecessary once the release suite covers the original cases. Compare time spent finding distinct failures in the next review. Prior reviews detected capture labeling problems, and the new review caught a routing defect. The net time saved by review remains unknown. Use direct scenario assertions alongside the automatic trace verifier.

The starter walkthrough now leads with state, typed events, offline restore, named motion and drawer ownership. The first revision removed 80 words and passed source checks. It followed the last paired trial, so its impact on new authors is unmeasured. A future comparison should hold the API constant while isolating a compiled recipe from prose advice, then test a separate API change on the same brief and a fresh case. Record corrections, first previews, queue time and independent verification time separately from author duration.

### Checking the two preview exceptions

The original recorder filtered for windows wider than 400 pixels on shutdown. At exactly 400 by 304 it recorded all three images but missed the application when closing. On a private desktop, replaying the original client reproduced exit code 1 after 18.021 seconds. Closing every visible window of the process passed but sent three close messages, including two to zero-area windows. Closing only the tracked client sent one message and returned zero after 0.030 seconds. Launch, Open and End remained byte-identical. This was an isolated recorder experiment. The original capture stays incomplete.

In the other case only the test source changed. Independent rebuilds at one stable path produced identical observer executables from both revisions. The archival observer differs by 16 metadata bytes. Retain the original mismatch and distinguish this source check from proof of the recorded run. See phase-recapture/report.md and phase-recapture/gui-check/report.md.

### Replaying the starter

The next guide revision added a window Focus event, repaint and exact accessible-state assertion to the existing example. It documents the space a fully open drawer needs, when detail text becomes accessible, how to label a switch beside a caption and how to compare fractional geometry. The 17 external VM tests included an explicit fractional mismatch, a compact switch and measured entry and exit states. See guide-close.md. The change added 67 words after the previous 80-word reduction.

In a fresh Windows shell the build script selected the local BLOOD compiler but could not find Clang. Using an explicit process-scoped `BLOOD_CC` path to the verified LLVM 22.1.8 installation built Hello and restored the original environment. The [Windows guide](../../toolchain.md) documents that option. The separate local wrapper verifies the two executables. Its checks do not authenticate an entire toolchain. See windows-start/proposal.md and clean-shell-demo-before.log and clean-shell-demo-after.log.

## Guide-only follow-up

The last eight independent submissions brought the small-task total to 86. Two pairs repeated C9 and two built a new C10 project card. Both starters used the same 349b2b80 runtime. Only README.md differed between ZIPs 6c49e482 and f397e9e1. An independent reviewer replayed the preserved first drafts and final suites. The revised group passed 4/4 draft suites and the controls passed 2/4. Both control failures involved window focus. One also needed another DIP of room. Every first app build succeeded. Final suites passed 11 authored tests and 80 executions of shared recipes.

| Revised minus control, median within pairs | C9 settings | C10 project |
| --- | ---: | ---: |
| App bytes | -392.5 | +157 |
| App and test bytes | -270 | +918 |
| First build | -45.7 s | -5.2 s |
| Completion | -16.3 s | -8.9 s |

The revised authors finished earlier in every pair. Together their apps saved 471 bytes and their tests grew 1,767 bytes. The added coverage in one project included a second test. Keep the worked Focus and repaint example. There is no basis for a general source reduction or speed claim from two pairs per brief.

All four project authors tested activation while the target moved across a repaint. Across 3,064 sampled layouts of the eight submissions the supplemental probes found zero misses in 38,300 point checks. The anonymous critic inspected 102 stills across 19 runs. The two settings groups scored equally on each dimension. Mean project composition and styling changed from 5 to 4.5 out of 5. Affordances stayed at 4 and consistency at 5. Keep design assessment separate from successful tests.

Two missing initial directory commands and one incomplete 400 by 316 capture remain flagged. The recorded roots matched and each author reported isolation. The logs include truncated commands and cannot establish complete isolation. The original recorder again timed out on a second compact case. The tracked recorder passed with a single close request. Five fresh frame pairs matched byte for byte. In both replays the archive's Open frame differed at 21 pixels by at most two levels per channel. No video was produced. Preserve the incomplete run. See retest-probes.md, retest-coverage/report.md and reproduce.md, recorder-transfer/report.md and RoundTrip/verdict.md.

Use the local sibling `workshop/preview-26` template for a future Windows starter pilot. It carries the tested tracked-client shutdown and leaves the original scripts intact. The second independent recording and the fresh [starter keyboard check](../../validation.md#blood-0026-study-build) support adoption for single-window previews. Multiple windows and other display scales still need separate checks.
