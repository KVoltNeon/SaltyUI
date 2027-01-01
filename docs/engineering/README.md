# Engineering record

[Release checklist](../../BOARD.md) · [Method](../design-workflow.md#6-improve-how-the-work-gets-done)

Keep a short, versioned record per release. Link small reproducible cases and point to large evidence by relative path and digest. Keep blind inputs outside the checkout. Start a new entry when a result supersedes an earlier one. Retain the reason for rejecting a change.

| Cycle | Decision record | Follow-up |
| --- | --- | --- |
| 0.5.1 | [Release retrospective](release-0.5.1.md) | Recheck executed and cached test identities, brief diagnostics and review effort. |
| 0.5.0 | [Release retrospective](release-0.5.0.md) · [El authoring and independent review](authoring-0.5.0.md) · [Rune capability matrix](rune-parity.md) · [Gemini source reviews](gemini-0.5.0/README.md) | Recheck cached test identities, desktop appearance and keyboard behavior on Windows and macOS. |
| 0.4.0 | [Release verification and retrospective](release-0.4.0.md) | Compare test identity with counts on a held-out suite. |
| Three-product study | [Audit](rune-study/README.md), [review](rune-study/review.md), [reproductions](rune-study/iterations.md) and [authoring trials](rune-study/authoring-trials.md) | Keep c7ead93 as the control. Track initial builds, accessible actions and retargeting through interruptions. See the [retrospective](rune-study/authoring-trials.md#retrospective). |
| Music reference, exploratory | [Setup and first observations](music-reference.md) | Check the cost of preparing an isolated designer workspace. |
| Sona v2 reproduction | [Native replay and framework changes](music-reference.md#saltyui-reproduction) | Test whether stock play and pause controls transfer to a fresh brief without custom animation code. |
| Sona performance | [Locked builds and rotating desktop runs](music-reference.md#performance-replay) | Exercise a changing element inside a scrolling clip. Require an actual reuse count and raw pixel comparison. |
| Motion across apps | [Framework review against pinned Rune](motion-review.md) · [Reversal results](music-reference.md#reversal-and-playback-cpu) | Test discovery in a fresh non-media brief. Track manual matching between scroll areas. |

## 0.5.0 agent workflow trial

On Arch Linux x86-64 with BLOOD 0.0.27, the three startup files fell from 63,246 to 10,497 bytes against `46bf817`. Keep the [subsystem rows](../agent-routes.md) on demand and use [focused Rune lookup](../agent-map.md) for one capability. Full audit counts stayed at 50 missing and 142 partial.

Compare `python -B tools/check_changed.py --jobs 1 --run --paths src/wheel_picker.blood` with and without `--brief` under the [local limiter](../../BOARD.md). The same three commands and 97 tests passed in 1.6 s each, printing 23,787 versus 767 bytes. The held-out `src/details.blood` pair passed 51 tests each, printing 23,655 versus 684 bytes (5.6 and 1.1 s in run order). Cache warmth confounds timing. Bytes measure potential context, not billed usage. Keep verbose mode for streaming. Tail-only output lost planning context, so retain skipped names and one full log. Recheck on Windows at release.

The direct Linux compiler missed GTK headers. The existing wrapper passed all five wheel cases on retry. The 9.1 GiB in parity study targets included retained executables. Reject blanket deletion. Removing verified Cargo intermediates in two targets and a separate cache probe reclaimed 2,515,779,584 bytes. All 65 retained output files matched prior SHA-256 hashes.

**Storage follow-up.** On this Linux host the next cleanup reduced 61.70 GB to 2.47 GB active plus 7.08 GB archived (9.54 GB combined before rounding). GNU tar compared all seven compressed groups against their originals. A streamed copy of `team-b/tables/REPORT.md` matched byte for byte. Keep the read-only baseline. N01 through N12 share only identical read-only Git packfiles by hard link. Pack hashes, HEAD and working tree status matched before and after. Use the [storage check](../agent-map.md#disk-use) and [local archive location](../../BOARD.md#preserve-for-later-work). Windows usage remains unmeasured.

### ChatGPT Pro efficiency

Start small. Use the [routing map](../agent-map.md) for one gap, inspect the relevant symbols and run `python -B tools/check_changed.py --jobs 1 --plan --brief --paths FILE`. Use the same selection with `--run` after editing. Read only the failing section of `build/checks.log` before a retry. For parallel work, assign separate files, share one compiler queue and hand off changed paths, evidence and open questions. Keep blind trials separate. Finish with the [required validation](../validation.md).

In the Windows 0.5.0 trial, replaying a failing BLOOD 0.0.27 lint log (56,495 bytes, five warnings, 159 advice lines) showed one complete warning in the old 2,005-byte excerpt. Counting advice separately kept all five in 1,895 bytes. The full log and exit code stay intact. Recheck with `python -B tests/tools/test_check_changed.py -k brief` and a fresh failure. Compare elapsed time, retries, missed issues, user corrections and available plan usage for matched tasks. Output size alone cannot establish subscription savings. Revert any shortcut that hides a failure or weakens review.

On Windows x64, compare `--jobs 1 --plan` with and without `--brief` for `--paths src/image_zoom.blood src/media_viewer.blood src/line_selection.blood src/syntax.blood`. The same three checks and nine test paths took 1,934 versus 533 UTF-8 bytes with LF endings. A second case, `--paths src/shortcut.blood`, retained the same three checks and three test paths in 355 versus 1,467 bytes. Absolute paths affect the full output. Linking prior slider evidence from the board kept the three startup files at 12,243 bytes combined, down from 12,332 at `a654002`.

### Windows reference storage

On Windows 11 x64 at `33439e3`, Python 3.14.10 indexed 193 paths comprising 277,553 files and 17,919 directories. See `../SaltyUI-references-archive/windows-33439e3/README.md` from the repository root. Keep the matching compressed build backups in `../SaltyUI-references/cache-backup-33439e3/`. They count toward the active budget. The three BLOOD compilers, LLVM, pinned Rune source, shared target, team drafts, zoom probe and wheel histories stayed active.

The first ZIP stored each distinct object once. Grouping similar binaries, symbols and system images inside it reduced the evidence from 8,689,641,168 to 5,877,248,879 bytes with the same manifest. The final ZIP SHA-256 is `684f981a822886a7727abcc9b92a7e9a4cbbfa04ecf9eb99080dbd0e038a2e70`. Run the adjacent `restore.py verify` to check all three ZIPs. Recovery trials checked all 1,160 files of `locale-native-win027`, 29 linked duplicates, a separate 310-character path, metadata and overwrite refusal. The tool restores hard links among selected files. Copies recovered separately from a live Git repository have independent file identities.

`python -B tools/reference_space.py` reported 111.312 GB before and 8.997 GB active after cleanup. The 5.877 GB archive brought the combined total to 14.874 GB. That exceeds the combined target by 4.874 GB. Keep the verified builds and shared caches. The local desktop launcher also needs `parity-050-windows/rows-match-final-win027/monitor.py` and `parity-050-windows/editor-next-win027/display2/native/window_win.cpp`. Both were restored and checked against the manifest.

The [targeted lookup](../agent-map.md#disk-use) returned the same file counts and logical sizes as `restore.py list parity-050-windows` for all 179 indexed cases. The full list used 11,221 UTF-8 bytes with LF endings. Single lines for `rows-match-final-win027`, `locale-native-win027` and `table-history-win027` used 76, 85 and 72 bytes. Use the full list for deeper paths. Neither lookup verifies the data.

## Parallel port trial

On Linux with BLOOD 0.0.27 the [viewer and editor run](rune-parity.md#viewer-and-editor-comparison) shared one probe. Nine additional medium Astra leads each took one feature and assigned three more to medium workers. All ten groups used separate module and test files. Workspace parsing exposed unrelated in-progress edits even for a single test path. Eight temporary compiler workspaces added about 167 MB of disposable cache. The final shared run covered the same 175 new tests and 27 dependency tests in one invocation. Keep distinct ownership, one compiler queue and a final combined run. Prefer grouped test files after sources parse over repeated isolated copies. Preserve isolated design trials. Wall time and usage savings remain unmeasured.

For the [single slider](rune-parity.md#slider-trace), one Linux release build served 12 width, theme and mode combinations. An independent stock capture matched the 45 wide light continuous frames, trees and semantics. Reuse the binary for these cases. Keep other controls unverified and reject direct timing comparisons across unlike capture paths.

Extending that slider run to 72 combinations exposed a missed final live edit on every release despite matching displayed values. Compare ordered callbacks, numeric accessibility ranges and rendered frames separately. Run `./blood.sh check` before replaying tests after moving a definition. A cross-file method failure took over two minutes through the test runner and seconds through the checker. Reuse optimized drivers only after verifying batch outputs. Keep the [performance boundaries](rune-parity.md#slider-trace) explicit. Subscription savings remain unmeasured.

The [slider renderer trial](rune-parity.md#slider-rendering-and-gpu-cost) rejected a fast Rune driver after its disabled control differed in every test frame. Verify layer support on a small trace before timing a reference. Compare the worst frame as well as the mean. One change improved the exact pixel count while increasing peak error from 24 to 85. Retain an uncached control until every optimized capture agrees with it. Reuse the same release executable for wall time and separate GPU timestamp runs.

The [slider scale trial](rune-parity.md#slider-density-and-live-input) reused 270 old frames to validate a new capture driver before adding scales and titles. Compare logical positions, physical edges, label ink and callbacks separately. Rounding only the center failed at fractional scales. Keep render time and input-to-visible latency as separate checks. An extra GTK queue delay reversed the original offscreen ranking. Test an immediate redraw in isolation before limiting it to captured slider movement. For static caption trials reuse one executable, vary the pen phase and score the title strips first. A finer outline alone made the result worse. Retain only changes that survive the full interaction trace.

## Entry template

- **Scope and baseline.** Name the release, task, pin, environment, model, tool budget and fixed quality checks. Identify comparable prior work.
- **Evidence.** Record first build, preview and approval times, retries, human help, recurring work and escaped defects. Mark missing measurements unknown. Link the case and command.
- **Hypothesis.** Name the expensive step, its likely cause, a simpler alternative and the proposed change. State what result would justify adoption before running the trial.
- **Trial.** Compare the prior procedure and candidates. Include failures, overhead, independent review and an unseen case. Separate quality from speed.
- **Decision.** Adopt, reject, revert or keep open. State why, scope, tradeoffs, rollback and when to recheck. What should the next agent do differently?
- **Retrospective.** Which previous changes helped? What failed again? What can we remove? Did the evaluation itself pay for its cost? Link the next board item.
