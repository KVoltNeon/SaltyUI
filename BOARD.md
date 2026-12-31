# SaltyUI handoff board

The user's standing goal is a complete 1:1 port of Rune to BLOOD under the SaltyUI name. Use the [pinned Rune source](upstream.lock.json) and [capability audit](docs/engineering/rune-parity.md) to choose work. Implement the missing capabilities first, then finish the partial capabilities. At the start of this effort 56 were missing and 136 were partial. Treat the counts as a baseline and run `python -B tools/inventory/rune_study.py` for the current status. Keep the port independent of Rust, preserve attribution and avoid SaltyUI-only behavior. The existing desktop milestone and exact replay subsets do not establish full parity. GPUI is a separate comparison.

[Source evidence](inventory/README.md) · [API](docs/api.md) · [Native captures](docs/screens/README.md) · [Platform checks](docs/validation.md) · [Measurements](docs/benchmarks.md) · [Pinned inputs](upstream.lock.json)

## 0.5.0 development

**Windows pause point** · Six previously missing rows have tested subsets in this checkpoint. Resume the missing work with the [zoom controller](src/zoom_pan.blood) comparison and checked-in regressions, then the wheel comparison and ANSI log implementation. See the sibling `SaltyUI-references/parity-050-windows` studies. The extended `wheel-histories-win027` probe found differences in 773 of 3,204 samples beyond the earlier exact replay. Preserve those cases for the scrolling work. Rerun the full Windows suite with GUI checks serially on DISPLAY2 before milestone review.

- [x] [Windows editor replay](docs/engineering/authoring-0.5.0.md#windows-final-paragraph-and-preedit-replay) · Matched the 693 original and 345 additional steps with TextArea wrapping, including final-paragraph arrows and combining-mark preedit. Retained the off-screen paragraph and queued-key tests.

- [ ] **Review next work session** · All work from the 12 Neon XHigh Rune parity sessions (N01 through N12) is pending review. Check `../SaltyUI-references/parity-050/neon-xhigh-20261230-1915/README.md` for interrupted sessions, saved IDs and any drafts. No changes have been integrated or approved.

**Linux handoff** · [18 reviews and regression cases](docs/engineering/gemini-0.5.0/README.md#windows-follow-up-on-933bc0f) · [Windows control comparisons](docs/engineering/authoring-0.5.0.md#windows-comparison-of-existing-controls) · [Validation](docs/validation.md#running-checks-after-an-edit)

Continue on `dev/0.5.0` with [BLOOD 0.0.27](docs/toolchain.md). The Linux checkout fast-forwarded from `933bc0f` to `b2ea9f5`. The [Linux baseline](docs/validation.md#linux-after-the-windows-sync) passed all 1,122 tests and four GTK probes. Run builds, captures and checks serially with `../SaltyUI-references/parity-050/limited` and `--jobs 1` on this machine. Exit 75 means defer until the desktop has enough memory. At the Windows checkpoint 142 capability rows are partial and 50 are missing. Every row remains open. The [Linux replay](docs/engineering/authoring-0.5.0.md#linux-control-replay) records the tested subsets and the largest outstanding differences.

Match the pinned Rune controls without adding SaltyUI-only behavior. The [Windows tree remount replay](docs/engineering/authoring-0.5.0.md#windows-glyph-masks-and-tree-edges) matches all 438 distinct-ID, 396 timing, 228 End/Home and 144 double-click samples. Per user direction, releasing a held press over the same live child after reopening selects it, as in Rune. All 4,429 [painted and accessibility rectangles](docs/engineering/authoring-0.5.0.md#windows-row-accessibility-and-visual-comparison) match their respective Rune bounds within 0.01 DIP. The [Windows retained scrolling and layer replay](docs/engineering/authoring-0.5.0.md#windows-retained-scrolling-and-layer-precision) now matches all 704 table and tree frames, 76 held-press frames and 192 shape frames byte for byte. Keep the static Inter faces for neutral controls and Inter Variable for Sona. Future coverage should include other wheel distances and arbitrary retargets. Recheck Linux at both frame densities and keep the 1,908-frame focus and selection baseline. Live input methods and covered toast targets remain open.

[Rune control comparison](docs/engineering/authoring-0.5.0.md#rune-control-comparison) · The original neutral-controls comparison remains at `../SaltyUI-references/duel/parity/index.html`. The [capability audit](docs/engineering/rune-parity.md) tracks the separate Rune study pin `4db55851`. Unknown coverage is missing.

The Linux control study lives in `../SaltyUI-references/parity-050/`. The original source and all 544 BLOOD, 23 focused and 10 integration checks are preserved in `baseline/`. The [v04 snapshot](docs/validation.md#local-050-checks) passed 750 BLOOD tests, 24 focused checks and 11 Linux integration checks. A later packaged client passed 27 recipes. See the [measured follow-up](docs/engineering/authoring-0.5.0.md#measured-control-follow-up) for segmented controls, nested menus and focus. The latest context-menu comparison matched focus and commands over 1,536 frames. Rendering, table and tree motion, editor direction changes, selection-specific actions and host accessibility remain open. These control fixtures leave the design approvals below unchanged.

[El authoring](docs/authoring.md) · [Migration](docs/migration.md#working-with-050) · [Engineering review](docs/engineering/authoring-0.5.0.md) · [Local checks](docs/validation.md#local-050-checks)

The starter and five former View demos use El. Existing View and Frame APIs remain supported. Use [multi-size previews](docs/authoring.md#preview) before and during the primary action. The [queue reversal](docs/engineering/authoring-0.5.0.md#follow-up-from-downstream-use) caught a failure that endpoint comparisons missed. Linux validation and local rollback checks passed. Before publication, run Windows and macOS checks and compare the migrated demos at compact and wide sizes. The published download remains v0.4.0.

## v0.4.0 release

The user's 2026-12-29 release request supersedes the earlier holds below. [Release notes](docs/notes-0.4.0.md) · [App and updates](docs/updates.md) · [Windows distribution checks](tools/release/README.md). Use the release branch for validation. Keep the design studies, their approval scopes and the legacy v0.1.0 restore test separate.

[Independent retrospective](docs/engineering/release-0.4.0.md) · Next cycle, check for equal-sized substitutions in a held-out test selection. Keep the existing Studio checks.

## Active study · Photo workspace, messaging and finance

The [three-pass investigation](docs/engineering/rune-study/README.md) and [independent review](docs/engineering/rune-study/review.md) cover local c7ead93 and the separate Rune study pin 4db55851. The control package starts with `e8cd2cc6`. The local candidate starts with `a21223da`. Keep both in the sibling study-evidence folder. The six earlier release blockers have targeted fixes in the candidate. See [regression scope](docs/engineering/rune-study/changes.md). That candidate was held for review.

Use the [design workflow](docs/design-workflow.md) for the new products. Preserve the previous desktop trials, the frozen Sona work and the original Rune inventory pin. No approval for these three experiences carries over from Sona.

Gate A approved by the user on 2026-12-29 for all three frozen builds in `../SaltyUI-references/Rune review/Review.html`. Luma (`9ce9c78d`), Bloom Studio (`2b22a812`) and Harbor (`4a97a4d0`) are identified by executable SHA-256 prefix. Each matches the native tours and resize captures. The user wrapped reference review before independent scoring. The three SaltyUI attempts were frozen before reproduction. See [iteration evidence](docs/engineering/rune-study/iterations.md).

For this study only, the user explicitly delegated remaining design approval to independent blind reviewers on 2026-12-29. Keep these decisions distinct from personal approvals. Preserve the .25 packages and evidence. The study was rebuilt with BLOOD 0.0.26 at the user's request.

The delegated judge approved the three revised reproductions for the recorded paths on 2026-12-29. See [the second review and its limitations](docs/engineering/rune-study/iterations.md#second-blind-review). The local comparison page is `../SaltyUI-references/SaltyUI review 26/Review.html`. Keep the first attempts and previous review unchanged. These approvals cover design on the demonstrated paths. Release validation is separate.

### Latest local builds

Use [the compact review record](docs/engineering/rune-study/iterations.md#compact-applications-and-renewed-blind-review) for the subsequent independent hold and correction of Luma's photo transition. The comparison at `../SaltyUI-references/SaltyUI compact/Review.html` uses the approved light, lean and lean app revisions on runtime `bb151960`. It includes paired states, tours and controls. Retain the neighboring review folders.

Open `../SaltyUI-references/SaltyUI current/README.md` for the Windows executables and app sources rebuilt against local runtime `349b2b80` on BLOOD 0.0.26. The 35 app tests, ten retained recipe tests, 72 offscreen comparisons and 88 desktop actions passed. See [verification scope](docs/validation.md#blood-0026-study-build). The reviewed designs and the rebuilt binaries have separate evidence.

Start with the [authoring trials](docs/engineering/rune-study/authoring-trials.md) when choosing the next improvement. Check both application and SDK size. Test new authoring guidance on fresh work and keep user approvals separate from delegated decisions. The study packs remain local.

## Previous design work · Desktop demo refresh

**Paused on 2026-12-29 at the user's request.** The [element authoring model](docs/authoring.md#compose-a-screen) and panel transitions are in the checkout. Three fresh authors used local runtime `2ce7ef47` in `../SaltyUI-references/composition-study/`. Preserve their submissions and the existing Rune recordings. That runtime passed 25/25 integration checks. The follow-up `e8cd2cc6` fixes pointer focus halos on composed buttons and letter spacing during caption animation. The 372 BLOOD tests passed. The full follow-up validation was stopped before completion.

Eight of twelve paired replays finished. Check the editor and preferences submissions, then check where data and gallery stopped before resuming. The editor offers Open instead of New. Disclose any changed action. Verify both pins, complete the comparison and rerun integration before claiming a milestone. This study remains paused.

The user first requested independent SaltyUI designs, then reviewed the twelve Rune counterparts and preferred their motion and artwork. On 2026-12-29 they requested another blind SaltyUI pass on the updated local package against the same Rune outputs. Preserve the first drafts and Rune builds. Sona stays locked. This is an authoring experiment. The classic demos remain available.

The updated local runtime starts with SHA-256 `de204906efef82d7`. The earlier trial used `6796fba8dd56f3d8`. See the [framework changes and comparison protocol](docs/engineering/motion-review.md). Keep the installed package, independent designs and comparison binaries in the sibling references folder. Run `python -B tools/showcase/studio.py --review` for the repository's twelve studio examples and their controlled interaction checks.

**Second blind review ready.** Open `../SaltyUI-references/field-study/Desktop comparison/Compare.html`. All twelve local builds passed 19 new interaction tests in total. The comparison includes 36 scripted clips and stills. Preserve these builds. The next authoring question is why all twelve designs still used manual scene drawing and none used the new button scope or container reflow. Test a custom painted control and an interrupted panel change on a held-out brief before promoting another helper. See the [findings](docs/engineering/motion-review.md#second-blind-results).

## Desktop music player

**Gates A and B passed on 2026-12-28.** The user approved Rune Sona v2, SHA-256 `EE0CEF26306E8FCD5D44BDB3D0510597C829282D4E871DFE713B6D22C7227C55`, reviewed Rove and approved the [SaltyUI reproduction](docs/sona.md) after the button and dial refinements. Runtime optimization is authorized. This approval covers the reproduction.

The frozen target is `../SaltyUI-references/music-studio/approved-EE0CEF26.zip`. Use a writable copy to replay the app. The archive includes the source, assets, pin, original brief, visual specification, checksums, native recording and scripted samples. Preserve the first review and the live session separately. [Build identity, replay steps and limitations](docs/engineering/music-reference.md#second-review).

**Rove is archived.** Open `../SaltyUI-references/studio-01/Rove/Rove.exe` from its folder or watch `review/Walkthrough.mp4` in the studio directory. [Authoring record and limitations](docs/engineering/music-reference.md#independent-saltyui-design). Keep both studios and reproduction evidence private from future blind authors.

**Approved SaltyUI baseline.** Keep `../SaltyUI-references/sona-performance/approved-414F96DF.zip` read-only. The executable SHA-256 is `414f96df7a35616cc4fbbc5bf21ecb6bb100800bfddfc071cf289879fb7ee1cb`. Preserve the [button and dial review](docs/engineering/music-reference.md#button-and-dial-review) and [interaction refinement](docs/engineering/music-reference.md#interaction-refinement). Compare future candidates against both frozen builds using the [performance replay](docs/engineering/music-reference.md#performance-replay).

[Permanent workflow](docs/design-workflow.md) · [Engineering record](docs/engineering/README.md) · [Authoring trials](docs/ai-ui.md#first-pass-evaluation)

Use this sequence for each new demo. Record decisions with the exact reviewed version, evidence location, date and outstanding exceptions. An unchecked approval blocks the dependent steps.

- [x] Study pinned Rune `51fd90cb` and give an independent designer a clean checkout, fresh context and an open creative brief. The external working directory is `../SaltyUI-references/music-studio/`. Keep the brief and design evidence away from blind authors.
- [x] Preserve the first draft and independent result, obtain independent design criticism, refine interactions and prepare the runnable reference, recording and limitations.
- [x] **User approves Rune.** Freeze the approved source, assets, toolchain, test inputs, motion samples and visual specification.
- [x] Preserve the blind SaltyUI draft, attempts and independent result. Show the runnable submission and its limitations before revealing the reference to any reproduction engineer.
- [x] User authorized reproduction after reviewing Rove. Preserve the blind result unchanged.
- [x] Review the BLOOD reproduction and track visual, motion and authoring gaps.
- [x] **User approves SaltyUI.** The user accepted the controls build and requested a performance comparison with Rune.
- [ ] Use new matched trials for authoring comparisons and test improved defaults and APIs with new authors on an unseen brief.
- [x] Run the first optimization and fidelity pass. The Windows candidate `706ED29B` reduced median scrubbing CPU by 51% and matched all 224 controlled motion frames. See `../SaltyUI-references/sona-performance/Sona-Comparison.html`.
- [x] Measure [cover and record motion](docs/engineering/music-reference.md#cover-motion-and-frame-pacing) on the 144 Hz Windows display. Candidate `CA92A0F2` lifts steady vinyl from 59.1 to 143.2 captured FPS. The visible full suite passed 24/24 including Gallery and all 14 builds.
- [x] [Reversal and playback CPU](docs/engineering/music-reference.md#reversal-and-playback-cpu) candidate `456E6526` matched Rune at 143.99 captured reversal FPS. Steady playback CPU fell from 357 to 164 ms/s. The signed-off visual baseline is unchanged.
- [ ] Investigate the remaining opening CPU difference and shared transitions across clips. Track the intermittent Gallery pixel mismatch and session save reliability separately.

Proposed follow-ups after music include a photo gallery, messaging, settings, a creative tool, a productivity workspace and large data views. Choose each for a distinct interaction challenge.

## Every release · Improve the development workflow

- [ ] Capture comparable task times, attempts, recurring errors, manual work, corrections and missed UI defects. Start with the music reference. Mark unavailable measurements unknown.
- [ ] Ask a fresh reviewer to identify the largest avoidable cost. Test alternatives against the current workflow with fixed quality checks and an unseen case. Include a simpler option.
- [ ] Record evidence, rejected ideas, reversible changes and remaining uncertainty. Recheck prior decisions and the overhead of the review itself. Prune stale rules and tools. Carry one concrete follow-up into the next release and renew this checklist.

## Local 0.4.0 · Build and revise a responsive UI

**Historical release hold.** The earlier candidate passed 24 integration checks and 11 demo checks. The [visual review](docs/visual-review-0.4.md) found six defects despite those passes. The [subsequent fixes and tests](docs/engineering/rune-study/changes.md) cover all six. That candidate was held for review.

[Authoring guide](docs/authoring.md) · [Implementation checklist and tests](docs/ai-ui.md#implementation-checklist) · [Seven historical probes](docs/ai-ui-probes.md) · [Local validation](docs/validation.md#local-040-checks) · [Quick performance checks](docs/quick-perf.md)

The previous release was [v0.3.0](https://github.com/KVoltNeon/SaltyUI/releases/tag/v0.3.0). Start with the [transport recipe](tests/consumer/recipes.blood.in). It binds Save to item 42, changes the playback glyph and closes a queue under a controlled clock. Follow the same heart into an [Atlas card](examples/atlas.blood#L264) or move Save between layouts in [Vesper](examples/library.blood).

- [x] **P0** Direct and keyed buttons share visual content, interaction and one accessible target. Typed bindings and stable IDs keep repeated Save actions local. [Controls](docs/controls.md) · [Binding tests](tests/binding_tests.blood)
- [x] **P0** Filled and outlined icons use validated geometry, theme colors and independent hit bounds. Atlas keeps a 38 DIP heart target during selection. [Icon implementation](src/icons.blood) · [Geometry tests](tests/services/button_content_tests.blood)
- [x] **P0** Invalid mounts identify the path and property and restore committed controls. Regression tests cover the original focus, press, paint, icon, color and hover failures. [Validation](src/view_check.blood) · [Regression tests](tests/authoring_tests.blood)
- [x] **P1** Measured forms, fitted labels and one hover retry support responsive layouts and custom drawing loops. [Layout and capture recipes](docs/flow.md) · [Form tests](tests/flow_tests.blood)
- [x] **P1** Reversible reveals and pulses share the frame clock. Inspect the committed tree, dispatch interactions and sample a Windows bitmap strip. [Motion tests](tests/render/animation_tests.blood) · [Inspection](src/inspection.blood) · [Capture driver](tools/premium/offscreen.py)
- [x] **P2** The [library](examples/library.blood) and [archive utility](examples/console.blood) include application tests. Compare a bounded batch of app-approved edits to an equivalent typed tree. [Edit comparison](tests/edits_tests.blood)
- [x] **P1** [Reading preferences](examples/preferences.blood) combines [segmented choices](docs/segmented.md), [labeled fields and pickers](docs/form-field.md) and a [measured reveal](docs/reflow.md). Check keyboard selection, validation and focus recovery. [Choice tests](tests/segmented_tests.blood) · [Form tests](tests/form_field_tests.blood) · [Reflow tests](tests/reflow_tests.blood)
- [x] **P2** The local starter includes a versioned catalog covering 31 View constructors. The photo counter and three recipe tests passed offline. [Generator](tools/release/catalog.py) · [Catalog tests](tests/tools/test_catalog.py) · [Windows results](docs/validation.md#local-040-checks)
- [x] **Visual review** Compared Vesper's filled Play and Pause beside outlined neighbors at 96 DPI in the dark theme. The review covers silhouette, weight, centering, spacing and pinned Rune source metrics. The original app artwork remains unavailable. [Matched captures and measurements](docs/icon-review.md)
- [ ] **First-pass evaluation** Freeze the published v0.3.0 package and local candidate separately. Run the same briefs in fresh workspaces. Archive initial drafts, unaided submissions, repairs and blind visual preferences separately. [Evaluation protocol](docs/ai-ui.md#first-pass-evaluation)

## Earlier releases

[Release history, validation and original Atlas milestone](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/BOARD.md#v030-published)

## Milestones

| State | Scope | Reproduce or inspect | Next acceptance condition |
| --- | --- | --- | --- |
| Verified | BLOOD 0.0.25 on this Windows x64 host | [Compiler and ABI probe](docs/toolchain.md), [external consumer](tests/consumer/README.md) | Keep native imports and dependencies under review when upgrading. |
| Partial | [Raster images, transformed gradient paths and soft shadows](docs/premium-api.md) | [Atlas](examples/atlas.blood), [Windows probes](tests/premium/verify.py), [layout cache profile](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/benchmarks/atlas-profile.json) | Compare decoding, eviction, device loss and visual baselines across desktop hosts. |
| Verified | Windows interaction for the five original demos | [Smoke suite](tools/windows_smoke.py), [MSAA client](tests/services/accessibility.ps1) | Repeat on actual 125%, 150%, 200% and mixed-scale displays with a screen reader. |
| Verified | Headless event paths and fixed-row boundary tests within the current API | [Replay](tests/replay_tests.blood), [table](examples/data.blood), [layout](tests/layout/layout_tests.blood) | Replay matching end-to-end scenarios with both upstream applications and compare outputs. |
| Verified | Windows x64 reference samples for geometry and motion | [GPUI](tools/comparison/gpui/README.md), [Rune](tools/comparison/rune/README.md) | Extend the 100 rectangle pairs, three ported tests and 114 motion observations to additional types and targets. |
| Partial | [Variable-height lists](docs/row_heights.md) and [keyboard chords](docs/keymap.md) | [Row and anchor tests](tests/layout/row_heights_tests.blood), [key sequences](tests/keymap_tests.blood) | Compare more upstream cases and integrate pending key replay with platform IME. |
| Partial | Native macOS, Linux X11 and Wayland | [v0.3.0 CI](https://github.com/KVoltNeon/SaltyUI/actions/runs/52374898952), [Linux](docs/linux.md), [macOS](docs/macos.md) | Run interactive service, resize, IME, drag and screen-reader cases on each host. |
| Partial | WebAssembly, UIKit and Android | [Browser](web/README.md), [mobile](mobile/README.md) | Replace the one-example bridge with a general host, then run more than one view on real devices. |
| Partial | Parity matrix | [Rune](inventory/rune/README.md), [GPUI](inventory/gpui/README.md), [summary](inventory/README.md) | Resolve parser recovery, macro expansion, visibility and behavioral contracts. A passing demo cannot verify an upstream subsystem. |
| Partial | Timing and resource measurements | [Benchmark report](docs/benchmarks.md) | Add matched frame and allocator probes to each external build. Explain handle drift and run multi-hour sessions. |

## Open upstream work

The owner column names a code area. No background worker is implied. Check the per-symbol inventory when selecting a task.

| Priority | Owner | Open scope | Evidence needed to close |
| --- | --- | --- | --- |
| 1 | Runtime | Window placement and transfer, typed ownership across stores, weak references, subscriptions, cancellation on drop, foreground scheduling, prepaint, retained damage and incremental updates | Port lifecycle and reentrant dispatch tests. Instrument cancellation, invalidation and teardown. |
| 1 | Text and input | Full IME marked ranges, precise caret anchoring, native edit semantics, rich text, paragraph shaping, bidi selections, font management, variable fonts, key sequence integration with text input, nested contexts, gesture recognizers and drag-out | Compare mixed-script ranges, composition cancellation and native shortcuts against real platform implementations. |
| 1 | Rendering | GPU backend families, resource staging, shader validation, texture and glyph atlases, asynchronous images, cross-host cache behavior, full SVG documents, gradient pixel matching, blur, retained layers, subtree transforms, video surfaces, compute and readback | Exercise device loss and fallback. Compare pixels and timings at fixed scale, theme and font inputs. |
| 1 | Layout and controls | Intrinsic measurement, keyed wrapping and grid integration, cascade, path clipping, managed overlays, deferred row measurement, focus across list edits, trees, tables, tooltips and the remaining control catalogs | Port [Rune widgets](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/inventory/rune/widgets.tsv.xz), [GPUI elements](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/inventory/gpui/gpui-elements.tsv.xz) and [Zed UI](https://github.com/KVoltNeon/SaltyUI/blob/e63c26fa74bf858551b63367bb15ed945164a903/inventory/gpui/zed-ui.tsv.xz) in separately testable groups. |
| 1 | Services | Full accessibility trees and actions, native UIA, platform menus, rich clipboard formats, file panels, notifications, native views, displays, portals and internationalization | Test with assistive technology and real file and clipboard transactions in isolated user profiles. |
| 2 | Platforms | Native renderer parity per host, FreeBSD support, Android device behavior, iOS device lifecycle and general web input | Run native CI with a combined platform and capability report. Keep known exclusions in the matrix. |
| 2 | Companions | Media, spellcheck, highlighting, Mermaid diagrams, effects, preview tooling, registration, scheduler, language bindings, macros, developer overlays and visual-test utilities | Associate each package with a contract and an executable fixture. Verify any asset redistribution separately. |
| 2 | Examples | Remaining Rune applications and GPUI examples, benchmark and visual scenes | Port sample interactions and failure paths. Compare reference traces and captures, including headless fallbacks. |

## Proposed improvements

These are SaltyUI design ideas. They do not add rows to the upstream denominator.

- Split provider grants by application feature so a counter can run without a filesystem grant.
- Use typed store tokens to reject handles from a different store at compile time.
- Add a versioned, opt-in on-disk replay format with text redaction and deterministic clocks.
- Evaluate a device policy for small windows only after repeatable measurements on other GPUs. Preserve the explicit software setting.

## Working agreement

Read [AGENTS.md](AGENTS.md). Reproduce the baseline first. Branch from a clean working tree. Keep comparison checkouts external. Add tests and a source mapping in the same change. Promote a row only for the contract the test covers. Run the [validation commands](docs/validation.md), regenerate the changed tables and update this board when a milestone changes.
