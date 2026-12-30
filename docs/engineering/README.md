# Engineering record

[Release checklist](../../BOARD.md) · [Method](../design-workflow.md#6-improve-how-the-work-gets-done)

Keep a short, versioned record per release. Link small reproducible cases and point to large evidence by relative path and digest. Keep blind inputs outside the checkout. Start a new entry when a result supersedes an earlier one. Retain the reason for rejecting a change.

| Cycle | Decision record | Follow-up |
| --- | --- | --- |
| 0.5.0 | [El authoring and independent review](authoring-0.5.0.md) · [Rune capability matrix](rune-parity.md) · [Gemini source reviews](gemini-0.5.0/README.md) | Compare the measured controls and verify desktop appearance and keyboard behavior on Windows and macOS. |
| 0.4.0 | [Release verification and retrospective](release-0.4.0.md) | Compare test identity with counts on a held-out suite. |
| Three-product study | [Audit](rune-study/README.md), [review](rune-study/review.md), [reproductions](rune-study/iterations.md) and [authoring trials](rune-study/authoring-trials.md) | Keep c7ead93 as the control. Track initial builds, accessible actions and retargeting through interruptions. See the [retrospective](rune-study/authoring-trials.md#retrospective). |
| Music reference, exploratory | [Setup and first observations](music-reference.md) | Check the cost of preparing an isolated designer workspace. |
| Sona v2 reproduction | [Native replay and framework changes](music-reference.md#saltyui-reproduction) | Test whether stock play and pause controls transfer to a fresh brief without custom animation code. |
| Sona performance | [Locked builds and rotating desktop runs](music-reference.md#performance-replay) | Exercise a changing element inside a scrolling clip. Require an actual reuse count and raw pixel comparison. |
| Motion across apps | [Framework review against pinned Rune](motion-review.md) · [Reversal results](music-reference.md#reversal-and-playback-cpu) | Test discovery in a fresh non-media brief. Track manual matching between scroll areas. |

## Entry template

- **Scope and baseline.** Name the release, task, pin, environment, model, tool budget and fixed quality checks. Identify comparable prior work.
- **Evidence.** Record first build, preview and approval times, retries, human help, recurring work and escaped defects. Mark missing measurements unknown. Link the case and command.
- **Hypothesis.** Name the expensive step, its likely cause, a simpler alternative and the proposed change. State what result would justify adoption before running the trial.
- **Trial.** Compare the prior procedure and candidates. Include failures, overhead, independent review and an unseen case. Separate quality from speed.
- **Decision.** Adopt, reject, revert or keep open. State why, scope, tradeoffs, rollback and when to recheck. What should the next agent do differently?
- **Retrospective.** Which previous changes helped? What failed again? What can we remove? Did the evaluation itself pay for its cost? Link the next board item.
