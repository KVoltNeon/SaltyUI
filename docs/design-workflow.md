# From a Rune reference to an approved SaltyUI experience

[Current gate](../BOARD.md) · [Agent rules](../AGENTS.md) · [Experiment record](engineering/README.md) · [Validation](validation.md)

Apply this process to new UI experiences and substantial redesigns. Fix known defects and maintain releases directly. The two user decisions below belong to the person commissioning the design. An agent review, a passing score or an earlier approval of the plan cannot substitute for either decision.

## 1. Establish the brief

Study the [pinned Rune checkout](../upstream.lock.json) first. Check its instructions, API index, controls, examples, motion, typography, materials, input and inspection tools. Record which behavior was read in source and which was observed. Keep framework-specific notes with the evaluator.

Write a short product brief describing people, tasks, scope, platform, quality goal and allowed resources. Give the designer room to choose identity, composition, icons, choreography and details. Separate the creative brief from setup instructions and evaluator checks. Keep the exact brief, inputs, versions, initial tool access, model, effort and budget. Record deviations, including extra assets, build preparation or human help.

> Build an original desktop [product] for [people] using [framework]. Make [core tasks] feel natural. Aim for the visual quality, responsiveness and attention to detail of a finished consumer application. Choose the visual identity and interactions. Deliver a runnable app with [content and platform constraints].

## 2. Preserve independent work

- Start a new designer session rooted at a clean, pinned Rune checkout under the sibling references directory. Use a neutral working path. Disable inherited conversation, saved memory and project-specific startup instructions from other projects. Verify the initial prompt, working root and loaded instructions. Do not supply SaltyUI context, prior demos, comparison fixtures, evaluation answers or the reason for the reference.
- Check the agent's inputs and observable file accesses. If isolation fails, label the run contaminated, keep it out of independent results and restart cleanly. A shared machine does not establish a security boundary.
- Save a complete initial draft before compiler or rendering feedback. Save the first unaided submission after the agreed build and preview budget, including failures, repair counts and actual help. Version later critiques and revisions separately. Label an exploratory run without matched budgets as design work only.
- Keep each run's evidence private from other blind authors. Store brief, provenance, immutable stage copies, runnable builds and captures outside the framework checkout. Keep attribution and asset permissions with the bundle. Never add Rust to the SaltyUI build.

## 3. Refine and show the reference

Ask a separate critic to use the running experience or inspect real captures and recordings. Give them the product goals without the author's rationale. Ask for reproducible findings, severity, affected frames and a way to verify each fix. Review hierarchy, type, spacing, icon family, contrast, layering, empty states, clipping, redundant decoration, legibility and purposeful motion. Return concrete observations to the designer and retest the changes.

Walk real tasks from discovery through completion, cancellation and return. Check each action's hover, press, release, cancel, keyboard focus, disabled state and semantic result where applicable. Try rapid input, mid-flight reversal, resizing, long content, scrolling under a still pointer and reduced motion. Check shared elements, velocity, occlusion, hit targets during movement, stagger and the order in which related surfaces settle. Record deliberate stillness. Extra motion can make a task harder.

**Gate A.** Show the user the runnable Rune build, a short walkthrough, full-resolution stills, real-time recordings, controls, tested environment and open limitations. Mark missing evidence. Stop for explicit approval. Revise Rune as needed. Before approval do not build even a blind SaltyUI version of this experience.

After approval, identify the approved build by revision or digest in BOARD.md. Freeze source, lockfile, original inputs, art and font provenance, theme values, window sizes, DPI, renderer, startup state, input traces and timing. Preserve both native recordings and controlled samples of key frames. Label their different scopes. Reopen approval if the target changes.

## 4. Measure two different outcomes

**Independent authoring.** Give a fresh SaltyUI author the same original brief, equivalent assets and preparation, public package and documentation only. Match model, effort, time, tools and iteration budget. Keep approved designs and reviewer notes hidden. If the first Rune build was exploratory, rerun both conditions under matched budgets. Follow the [trial protocol](ai-ui.md#first-pass-evaluation) for repeated attempts, blinding, failed builds, edits and held-out tasks. Never compare a polished reference with an unaided draft as evidence of an authoring advantage.

**Reference reproduction.** After archiving the blind result, give a reproduction engineer the approved target. Recreate it 1:1 in BLOOD using the public API. Match content, window, scale, theme, input times, initial state and assets where permitted. Compare synchronized native runs and sample start, intermediate poses, interruption, reversal, exit and rest under a controlled clock. Inspect hit testing, clipping and semantic state as well as pixels. Separate renderer differences from interaction differences. Keep a list of exceptions with evidence and scope.

| Review dimension | Weight | What to look for |
| --- | ---: | --- |
| Motion | 25% | Continuity, coordination, retargeting, rest |
| Composition | 20% | Hierarchy, proportion, rhythm, character |
| Interaction | 20% | Immediate response, cancellation, keyboard and pointer behavior |
| Type and icons | 15% | Optical balance, family, weight, readability |
| Materials | 10% | Light, depth, edges and contrast |
| Responsive behavior | 10% | Narrow, wide and in-between sizes, no lost actions |

Use a 0 to 5 rating per dimension, with 0 missing, 3 usable with visible flaws and 5 meeting the target. Report weighted points out of 100 only for fully reviewed cases. Keep preference, fidelity and authoring results separate. No average excuses broken input, inaccessible controls, missing required motion, jumps, clipping, flicker, lost data or visible stalls. Record and resolve blockers before claiming parity. Unknown coverage stays open.

## 5. Make the next app easier

For each workaround, distinguish a missing capability, a defect, poor defaults, hard-to-find documentation, excess manual code and a product-specific choice. Record the smallest reproducible example. Compare a simpler recipe or discovery improvement with new API surface. Keep one-off styling in examples. Favor coherent, overridable typography, icon geometry, motion, color, material, layout, navigation and interaction defaults. Let reusable controls own animation lifecycle, focus, cancellation and cleanup.

Repeat unaided trials on the original task and an unseen brief with fresh authors. Track build success, time to preview, repairs, invented APIs, manual timers and drawing, lost states, keyboard behavior and blind preferences. Compare what changed when the agent edits a working app, too.

**Gate B.** Present both builds, synchronized comparisons, per-scenario differences, framework changes, independent authoring outcomes and unverified items. Wait for explicit user approval of the reproduction. Then optimize runtime against real workloads and replay the approved interactions to catch visual regressions. Follow [full validation](validation.md) and rebuild affected examples before milestone claims.

## 6. Improve how the work gets done

Use the [engineering record](engineering/README.md) during development and at every release. Track elapsed time to first working build, preview and approval separately. Separate active work, cold builds, warm builds, blocked time and user review. Include tools, token usage when available, retries, interventions and defects that escaped review. Do not store credentials, private conversations or unbounded tool logs in the repository.

1. **During a task**, capture a repeated obstacle with an example. Try a small reversible change to a recipe, tool, prompt, delegation pattern or check. Retest the original failure. Keep controlled trials frozen until their endpoints.
2. **Each release**, ask a fresh reviewer to inspect actual outcomes, including failed attempts. Identify recurring costs and missed defects. Have an experimenter compare the prior workflow, a simpler variant and promising alternatives on the same inputs. Change one variable where possible. Repeat on an unseen case. Keep quality requirements fixed and count evaluation overhead.
3. **Review the review itself.** Recheck previous adoptions against the new release and model. Look for false passes, redundant checks, stale instructions, unused tools and repeated advice. Test removal or consolidation. Keep effective changes with evidence and a rollback path. Revert regressions, record rejected approaches and leave inconclusive trials open. A release can retain the existing process.

Publish a short retrospective in the engineering record, update the board and name the next experiment. Keep stable rules in AGENTS.md and task-specific knowledge behind links. A workflow change cannot authorize itself to weaken approval gates, evidence, isolation, framework boundaries, attribution or release checks.
