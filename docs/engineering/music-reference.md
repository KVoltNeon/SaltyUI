# Music reference setup

This is an exploratory design run. It has no fixed matched iteration budget. Use new matched trials before drawing conclusions about independent authoring.

The reference uses pinned Rune at `51fd90cb` and Rust 1.99.1 on Windows x64. The designer received a product brief in a new session rooted in a separate checkout with saved memory disabled. A coordinator warmed the build cache and supplied generated artwork to the designer's creative brief. Keep these inputs and assistance in the provenance for any later comparisons.

## Open experiment · Workspace setup

Two preliminary session launches failed before development. One could not execute commands and the other could not enforce its requested writable paths. A fresh session could read and write the separate checkout. These failures belong to setup, outside the app's repair count. A neutral path and disabled memory isolate context. They do not enforce filesystem access controls.

For the next reference, compare the same launch procedure with a short preflight. Verify the source pin, neutral working root, applicable instructions, write access to a disposable file and compiler availability before handing over a long creative brief. Use the same authorized permission scope. Stop if isolation is in doubt.

Measure time to usable workspace, failed starts and preflight cost, including a fresh project. Adopt only if total setup time falls without losing isolation or hiding failed starts. Roll back by removing the optional preflight. No speedup has been established.

## Review build

The local root is `../SaltyUI-references/music-studio/` relative to the framework repository. The Rune-only session used GPT-6.3 Astra at high effort. Its brief is in `brief.txt`, first source in `rune/first-draft/sona/`, early executable in `review/draft.exe`, and independent iteration in `rune/examples/hello/examples/sona/`. The designer and reviewer worked from separate copies. The early review branch received further changes independent of the designer's later edits. Do not count this as a matched trial.

The first review build is `Sona/Sona.exe`, SHA-256 `4E8B7DE95098FFC8E96F2D46FC5D5371DB725ABD560B3CCE4708E1D8E68AA325`. The user requested a second Rune pass. Keep the review build and its supplied `source/` together. Follow its README to rebuild and replay. It uses the pinned Rust toolchain and optimized Rune libraries. SaltyUI builds do not depend on this workspace.

- **Scope.** The review version passed ten application tests on Windows x64. From the pinned checkout with the supplied source staged as described in the README, run `cargo test --locked --offline -p hello --example sona -- --test-threads=1` with a populated cache. The local review tests used the same test-profile libraries through rustc. See `Sona/evidence/current-tests.log`. Warnings about unkeyed siblings on layout changes remain open.
- **Design review.** The first compact layout clipped release controls and obscured library labels. At 600 by 490 the revised stills show the header controls, library labels and three upcoming tracks. The review also prompted brighter slider rails. No claim about all contrast or keyboard states.
- **Motion.** The first recording showed a delay on entering Now Playing. A later capture showed other sleeves during resizing. The review version isolates each cover texture, uses album-colored gradients and morphs the transport glyph. The native walkthrough shows the resulting player, queue, radio dial and album navigation. The page uses a fade and scale. A continuous cover-to-sleeve transition remains open.
- **Evidence.** The native recording used a 1320 by 860 Windows client at 96 DPI, NVIDIA GeForce RTX 4060 Laptop GPU, DX12. Replay with `python -B evidence/record.py Sona.exe evidence/tour.json replay` in a fresh review folder on an unobstructed desktop. The capture recorded 612 samples in about 20.4 seconds. This does not establish high-refresh pacing, other scales, screen reader behavior, reduced motion or cross-platform support.

**Next trial.** Compare still-only review with an early native walkthrough on the same build, then on an unseen application. Measure capture and review time plus defects found before handoff. Keep live approval evidence in either condition. The earlier discovery of transition defects may justify the added recording time. Reuse the small recorder only if the evidence supports doing so.

## Second review

The user approved `Sona-v2/Sona.exe` on 2026-12-28 local time, SHA-256 `EE0CEF26306E8FCD5D44BDB3D0510597C829282D4E871DFE713B6D22C7227C55`. This iteration builds on the first review and incorporates the independent designer's later live slider work. It is a supervised refinement. It gives no new evidence about blind authoring.

The read-only archive `approved-EE0CEF26.zip` has SHA-256 `6881a09cf31d6e0abbb88de2ba08d2cffd7d604845cea8a21fa95e0a0de63a09`. Verify it before extraction. Its 46 entries include `Approval.md`, `SHA256SUMS`, the build inputs and recordings. The supplied source and executable matched the reviewed package byte for byte. The lockfile and manifests matched Rune revision `51fd90cb4d27dcfc0317040b0ed0053e9c358b75` after normalizing line endings. Personal session data stays separate. Changing this target reopens Gate A.

The user called out disconnected artwork, page motion, premature search navigation, rename alignment and delayed slider feedback. The player now shares a matched sleeve between layouts, retains the previous scroll position and updates drag feedback through live bindings. The reference uses the same pinned Rune with optimized perf-profile libraries. Use `Sona-v2/README.md` for replay and build steps.

- On Windows x64, 17 application tests plus a drag probe passed. They cover reversal during motion, compact reduced motion, search and scroll restoration, dialog bounds and next-frame slider positions. See `evidence/v2-optimized.log`.
- In the same optimized harness at 1320 by 860, each 120-move drag dropped from 120 view builds to zero. Median elapsed microseconds per pointer move plus simulated frame fell from 1654 to 216 for seek, 1654 to 205 for volume and 657 to 230 for waveform. These are individual local runs. They exclude input delivery, GPU presentation and display latency.
- `evidence/Cover.mp4` shows the actual optimized Windows client at 96 DPI on DX12, NVIDIA GeForce RTX 4060 Laptop GPU. It includes opening, closing and reversal. The recorder took 221 samples in 7.34 seconds. `evidence/Tour.mp4` uses Rune's offscreen tooling and a fixed 60 Hz timeline from the same source. It shows slider movement, search and navigation. Neither capture measures display pacing. `evidence/Rename.png` shows the corrected input.

**Next trial.** The desktop replay mixed posted drag events and physical cursor updates, producing spurious volume jumps. The fixed Rune input trace gave consistent positions and exposed the seek label covering playback controls. For the next reference compare scripted reversal and drag checks followed by live review with live review alone. Track review minutes, reproducible defects, false alarms and escaped issues. Retain live approval in both cases. Drop the scripted step if it adds time without finding issues. No workflow speedup is claimed.

## Independent SaltyUI design

On 2026-12-28 the user requested a separate review of the first independent design. Rove lives under `../SaltyUI-references/studio-01/`. The executable in `Rove/` has SHA-256 `6d96148dc0228b41c9b601bf4738a9cdc9fef4f497dc7e698143bcdb565c61fc`. The read-only `Rove-author-submission.zip` has SHA-256 `f22c5fc0e49540e28325bba915f33e20acdaff47f2c13eab063b01b74c2ebf64`. It preserves the brief, source, first draft, logs, failed builds, previews, submission and offline starter. Extract outside the framework repository to reproduce it.

- **Setup.** A fresh ephemeral Codex CLI session used GPT-6.3 Astra on high with saved memory and external memory import disabled, user config ignored and a clean working root mapped to `T:\app`. The agent received the original product brief with the framework name changed, a warmed local 0.4.0 starter from `5bdf7b4`, BLOOD 0.0.25 and public documentation. Neither initial instructions nor observed operations contained Sona or the comparison workspace. The shared host was not a filesystem sandbox. The coordinator provided four original image generations to the agent's own art brief, exported as 30 JPEG assets, with no design corrections or code assistance.
- **Timing and repairs.** The session ran from 19:37:13 to 20:00:15 local time. The initial source was saved at 19:47:24 before the first build. The third build succeeded at 19:47:59 after an optional byte vector type and integer range needed clarification. Seven app builds total. See `Rove/BUILD.md` and `Rove/evidence/build-*.log`. The agent iterated freely. Cold start, active authoring time and first visible frame latency are unknown. Both original runs were exploratory. No comparative authoring result follows from these times or the polished reference.
- **Verification.** Copy the submitted desk and assets directories into a fresh extraction of `packages/SaltyUI-Starter-v0.4.0.zip`. Run `blood run salty.blood -- offline`, `blood test` and `blood build desk.main -o check.exe`. The coordinator reproduced seven passing tests, four for Rove and three starter recipes, and a successful build. The native recording at `review/Walkthrough.mp4` used the submitted binary with no prior session at 1320 by 920, Windows x64, 96 DPI. Replay from review with `python -B record.py run/Rove.exe tour.json walkthrough-repeat` using a fresh disposable app copy at run, Python and FFmpeg. It sampled 640 times in 21.32 seconds. Screen refresh rate, high DPI, screen readers and complete interaction coverage remain unverified.
- **Next experiment.** The starter's offscreen preview path was hard to reproduce from the bundle. Window visibility blocked early preview attempts. Compare a minimal single-window preview recipe with the existing starter on fresh tasks. Count first valid captures, retries, setup time and invalid captures. Keep ownership checks and native review. Retire the recipe if it hides occlusion or adds work without improving first previews.

## SaltyUI reproduction

On 2026-12-28 the user reviewed Rove and authorized reproduction of the approved Sona v2. Gate B awaits user review. The [SaltyUI demo](../sona.md) uses the same fictional content, supplied images, Inter face, vector geometry and silent clock. Its author had the reference. The earlier blind draft remains archived. No matched authoring advantage or fidelity score is established.

### Review files

All paths in this section are relative to `../SaltyUI-references/sona-replay/` from the repository root. The target is in `../music-studio/approved-EE0CEF26/Sona-v2/` relative to that evidence directory. Keep the approved copy intact.

| File | SHA-256 |
| --- | --- |
| Sona-SaltyUI/Sona.exe | `7eba2e3ff06669b96468f13b6ba0b076ed8e321d81eb62c2bdae706f7fabc43a` |
| Sona-SaltyUI-Windows-x64.zip | `327a6e19dc6b7a2f47365135d6892ba202bacc4c6ecd7257d4880c39c1f9ebce` |
| Comparison.mp4 | `3cfdeb87be0726af94c25755ed3555c477b6aee61bc7512abc45ec76878f7554` |
| Tour-comparison.mp4 | `5440b586dc9f72539f3cb6e03f700a5f6894d7ab55e3ea4a15d7986dd7ab3deb` |

Use BLOOD 0.0.25 with LLVM on Windows 11 x64 build 26300 at 96 DPI. The release build used `blood build salty.sona.main --release -o Sona-console.exe` and `llvm-objcopy --subsystem=windows Sona-console.exe Sona.exe` with the supplied assets next to the executable. After extraction the application launched with a 1320 by 860 client. The 28 ZIP entries passed CRC and file comparisons.

Both comparisons put Rune on the left. Replay from the evidence directory with Python and FFmpeg. Extract a fresh distribution into run1 and another into run2. Keep the desktop clear and run each command separately.

```powershell
python -B record.py run1/Sona-SaltyUI/Sona.exe cover.json repeat-cover
python -B record.py run2/Sona-SaltyUI/Sona.exe inputs.json repeat-tour
```

The short movie pairs two native runs of the same timed window messages. Each recorder collected 221 samples in about 7.35 seconds. Compare `SaltyCover-times.json` and the approved `evidence/Cover-times.json`. The longer movie pairs the approved scripted tour with a 711-sample SaltyUI desktop replay. The 60 Hz encodes repeat frames. These recordings establish neither presentation rate nor physical pointer latency. Two obstructed attempts were discarded.

Run `python -B ../SaltyUI-references/sona-replay/samples.py` from the repository root and repeat with `compact` to regenerate the controlled frames. The script stages the example, renders 12 normal and three compact states plus 66 timed samples, and pairs stills with Rune tooling captures. The Rune Now Playing control capture had the same SHA-256 as the approved still. The motion driver presses at 100 ms, releases at 180 ms and either reverses at 330 ms or clicks collapse from 1000 to 1080 ms.

| Scenario | Observation and residual risk |
| --- | --- |
| Discover, album, library and queue | Matched art and paths. DirectWrite edges, text widths and optical baselines differ in places. Check both sizes in `evidence/*-pair.png`. |
| Play, pause and interruption | `Play.png` puts Rune above SaltyUI. Both glyphs split and settle. The samples differ slightly in timing. A stable key now suffices for stock button icons. |
| Now Playing | The sleeve travels both ways, and the disc rotates behind it. The native replay leads in some frames. At 310 ms the controlled SaltyUI sleeve is smaller, and at 1260 ms it is larger. See `open-comparison.png` and `close-comparison.png`. Keep input timestamps and avoid a fixed delay to align a single run. The record uses a sampled texture and the shadow uses a nested-fill approximation. |
| Scrub, volume, search, rename | The tour exercises both sliders, waveform, album navigation and typed search. The headless tests cover cancellation, focus without immediate navigation and scroll restoration. Rename is a controlled state in `evidence/rename-pair.png`. Hardware media keys, IME inside Sona and screen readers still need hands-on checks. |
| Custom title bar | A 700 by 360 test client exposed seven extra light rows. The fixed client retains only the normal DWM border. Run `python -B hit.py` from the evidence directory to exercise top corners, edge, caption, excluded controls, maximize and restore with the supplied probe. Sona itself uses dark system chrome. Mixed DPI and other platforms remain open. |

**Checks.** `python -B tools/check_changed.py --all --run --keep-going` passed 24 of 24 in 147.3 seconds, including 331 BLOOD tests, 82 Python tests and 14 example builds. See `full.log`. The Sona offscreen command in the walkthrough also completed. No macOS or Linux desktop run was performed. Private font selection currently requires Windows.

**Next authoring experiment.** On a fresh brief with stateful transport controls, compare the old starter with an updated starter and the stable-key recipe. Keep model, time, assets and tool access matched. Count hand-drawn paths, custom timers, build repairs, missing reduced motion and reversals that jump. Retain the recipe only if authors discover it and the result survives interruption without extra repair. The larger open gap is shared navigation, where the example still maintains outgoing content and interaction ownership itself.

## Interaction refinement

On 2026-12-28 the user requested closer typography, shadows, timing and Shortcuts dismissal, then pointed out the static row overlay on Slipstream. Gate B remains open. All paths below are relative to `../SaltyUI-references/sona-detail/`. The refined Windows executable has SHA-256 `707fe0bd001f16d06344b618c9e9146fa5683fdb58f43b0d3d68f05f1cbf5baf`. The 28 files in `Sona-SaltyUI-Refined-Windows-x64.zip` passed CRC and source byte checks. Archive SHA-256 is `ada2fbfaa9edf09a00fb194007f9bdaff3708812d9728681ee1aac35c6f9ab1b`.

- **Row interaction.** The original row chose a static path even though the main transport morphed. The revised row retains its playback key across hover, press, artist links and reversal. The rounded glyph and meter crossfade are a deliberate extension requested by the user. Rune's row uses two static paths. Run `python -B ../SaltyUI-references/sona-detail/row-film.py` from the repository root with BLOOD 0.0.25 and FFmpeg to recreate `Slipstream.mp4`. The enlarged crop uses a controlled 60 Hz clock. Physical pointer movement interfered with posted hover during the native row run, so use the controlled sequence for shape inspection.
- **Shortcuts.** A detached outgoing frame lost text metrics and estimated all key widths. The panel also shrank independently of its contents. Passive frames now share measurement while discarding input. Opening scales the whole card. Dismissal holds the last pose during a 0.24 s spring fade. `Keys.mp4` shows the shared native question-mark, Escape and N sequence, Rune left and SaltyUI right. `Shortcuts-half-speed.mp4` enlarges the dismissal. The earlier sidebar click in the raw script did not open Rune and is excluded. Replay `python -B record.py run/Sona.exe keys.json replay` with a fresh extracted copy, and repeat with `close.json` for the SaltyUI close button and interrupted entry.
- **Type and shadows.** Compare `Hero.png` and `evidence/home-pair.png`. DirectWrite uses grayscale rendering for the private font, with custom display tracking. On this capture the thresholded title and wordmark bounds matched Rune. Some smaller labels still differ by a pixel. The mean absolute RGB channel difference on Discover went from 2.676 to 1.820 on a 0 to 255 scale. Run `python -B compare.py ../sona-replay/evidence` and `python -B compare.py evidence` from the evidence directory with NumPy and FFmpeg. Inspect the shadow profiles as well. Isolating low-alpha fills improves dark edges. Corners remain a sampled approximation.
- **Timing.** Now Playing remains above the browser in both directions, removing a layer-order jump at reversal. Compare the native recordings and `phases.py` samples. Capture phase and intermediate sleeve positions still differ. Use `trace.py` for the controlled clock comparison. No artificial input delay was added. These samples do not measure physical latency.
- **Checks.** On Windows 11 x64 build 26300 at 96 DPI, `python -B tools/check_changed.py --all --run --keep-going` passed 24 of 24 in 151.5 seconds, including 335 BLOOD tests and 14 demo builds. See `full.log`. macOS and Linux rendering remain unverified. Add small controls, nested hover and partially dismissed dialogs to future review traces. The transport alone missed this row-specific defect.

## Button and dial review

The next user review on 2026-12-28 identified the playlist pill, save control and radio corners. The new evidence directory is `../SaltyUI-references/sona-controls/`. The Windows executable SHA-256 is `414f96df7a35616cc4fbbc5bf21ecb6bb100800bfddfc071cf289879fb7ee1cb`. The archive `Sona-SaltyUI-Controls-Windows-x64.zip` has SHA-256 `72219b16060aa41a48e9b4466d96c62913983480eeccb137a7b6153b617a89fe`. All 28 archive entries passed CRC and byte checks.

- **Button comparison.** `Buttons.mp4` puts Rune on the left and SaltyUI on the right, first in real time and then at one third speed. The top shows Deep Focus and the lower row shows Bloom Theory. The Rune tooling build used `--size 1320x860 --scale 1 --scene playlist --video Rune.mp4 --script playlist.json --fps 60 --frames 174`. Repeat for scene album with album.json and RuneSave.mp4. Run `python -B ../SaltyUI-references/sona-controls/controls.py` from the framework root with BLOOD 0.0.25 and FFmpeg for the SaltyUI samples. Neither recording measures live frame rate.
- **Motion.** From the evidence folder, run `python -B motion.py` with NumPy and FFmpeg. Across 174 frames at 60 Hz, the 89 px resting Play pill grows to 105 px for hovered Pause in both. The maximum difference in the thresholded center scan was 2 px for width and 1.5 px for the center of the pencil. The approved source swaps plus and checkmark contours while the background animates. In response to the user, SaltyUI interpolates both strokes as well. Test repeated toggles during the transition and follow the same pattern on artist pages.
- **Rounded corners.** The dial used a rectangular clip on top of rounded gradients. A shared 18 DIP mask now covers the full pad. `Corners.png` combines crops from four separate endpoint frames. With the same NumPy environment, run `python -B corners.py` in the evidence directory. In the four sampled neighborhoods, all 1,371 checked pixels more than one pixel outside the mask retained the exact background RGB (18, 18, 22). macOS, Linux and Canvas mask rendering still need visual checks.
- **Workflow follow-up.** Include a changing-width action with a neighboring control in the next demo trace. Test decorations at all extremes of a draggable control. Check reversal continuity by comparing each animated value and each clipped rectangle against its own preceding sample. Comparing the scalar directly with a clipped rectangle introduced a tiny floating-point difference in the first run.
- **Checks.** Windows 11 x64 build 26300, 96 DPI, BLOOD 0.0.25. All 338 BLOOD tests, 82 Python tests and 14 example builds passed. The full suite remains open. The Gallery GUI smoke test measured 0xea9657 on the left and 0xea9758 on the right and requires exact equality. The software smoke test passed on rerun. Atlas interaction and lifetime and Prism interaction passed separately. See `final.log`, `desktop.log` and `windows-recheck.log`. To repeat the native dial check, extract a fresh copy and run `python -B record.py review/Sona-SaltyUI/Sona.exe native.json Desktop` from the evidence folder. The recording shows all four corner positions. The rounded mask was verified on Windows only.

## Performance replay

On 2026-12-28 the user approved the controls build and authorized optimization. Gate B is closed. Keep the approved source, assets, replay inputs and distribution in the read-only `../SaltyUI-references/sona-performance/approved-414F96DF.zip`, SHA-256 `5295c179b15f80ea158040d862d77fd774b9b5f0be1cdbce2a81744ed0fd2703`. The executable hashes for the three builds start with `EE0CEF26` (Rune v2), `414F96DF` (approved SaltyUI) and `706ED29B` (optimized SaltyUI). The candidate executable SHA-256 is `706ed29bf6306630529937c25f3d2c0c153f3da00d828badc9f688ca6b416f8e`. The 28 entries in `Sona-SaltyUI-Optimized-Windows-x64.zip` passed CRC and byte checks. Archive SHA-256 is `4bbd05a2f1bc364e5b199a2005e81efa09e4db8eaf45af37e648109f3551fe8c`.

### Desktop results

Windows 11 build 26300 x64, 96 DPI, 1320 by 860 client, BLOOD 0.0.25 release. Three completed runs per build, serial and in rotating order. Median process CPU milliseconds per wall second are lower when the app uses less CPU. 1,000 would occupy one logical core. All apps start with fresh session data. Filesystem caches and background load were uncontrolled.

| Measure | Rune | Approved | Optimized |
| --- | ---: | ---: | ---: |
| Discover playback, ms/s | 294 | 239 | 175 |
| Timeline drag, ms/s | 285 | 475 | 231 |
| Now Playing, ms/s | 257 | 294 | 239 |
| Repeated cover transitions, ms/s | 471 | 523 | 482 |
| Playback working set, MiB | 188.2 | 63.3 | 63.5 |
| Private commit after transitions, MiB | 243.7 | 107.9 | 111.2 |
| Start to sampled artwork, ms | 1,064 | 575 | 612 |
| Play release to glyph marker, ms | 85 | 78 | 80 |
| Open marker, ms | 54 | 47 | 46 |
| Close marker, ms | 214 | 194 | 195 |

Run the following from the evidence directory `../SaltyUI-references/sona-performance/` on an unobstructed desktop. Keep a clean copy of the candidate distribution under `Fast/`. Use a new output filename for each repeat. The harness copies each app to a temporary directory, posts client messages to its own window and samples visible pixels. It records the process hash, CPU time, private commit, working set and peak working set. Memory excludes GPU allocations. See `final.jsonl`, `summary.json`, `runs.log` and `Sona-Comparison.html` for raw results, observed ranges and images.

```powershell
python -B native.py repeat.jsonl Locked Fast Rune Fast Rune Locked Rune Locked Fast
python -B resources.py resource-repeat.jsonl Fast
```

After the play click, sample Discover for 1.7 s. Post 121 pointer positions across the timeline over 1 s with 150 ms to settle. Open Now Playing, sample 1.7 s, close, then send four N toggles 680 ms apart. Compare the same marker across builds. Each direction has its own threshold at the hero pixel and nine samples per build. These measure visible milestones. Frame pacing, physical latency and GPU time remain unknown. Two preliminary runs encountered window interference. A Rune play marker timed out once in the final series. Rerun from that position and include only completed trials. All three optimized drag results (217 to 285 ms/s) were below the approved range (448 to 611). Other CPU ranges overlap in some comparisons. The 2.4% median transition difference from Rune is small relative to the spread.

### Rendering and interaction checks

- **Allocation and drawing.** Run `python -B ../SaltyUI-references/sona-performance/cpu.py repeat` from the repository. The first label change cut the paused 120-move seek trace from 20,554 to 4,541 BLOOD heap allocations. See `before.txt` and `pass1.txt`. Timing for that experiment was noisy. Reusing tracked DirectWrite layouts and small Direct2D contours alone did not establish a desktop speedup.
- **Background reuse.** A trial boundary immediately above the dock changed on each meter tick. The revised hint precedes the meter or dock. The [rendering contract](../api.md#repeated-backgrounds) requires complete command and byte equality. The timer still runs during a scrub, while pointer moves own redraws and normal animation deadlines remain live. In `resources.jsonl` a disposable copy showed the substituted art, restored the original and resized to 1070 by 760 and back while playing.
- **Fidelity.** From the repository root, run the evidence directory's `dynamic.py`, `samples.py`, `samples.py compact` and `controls.py` with Python, BLOOD and FFmpeg. The first rebuilds both versions, checks that the cache was used and compares 224 raw Windows WIC frames of active playback, timeline, volume, waveform, cover reversal, changed artwork and radio. All matched, including 78 restores. The 81 PNG samples in `evidence/` matched `locked-frames/`. The two 174-frame encodes and four dial PNGs matched the previous controls review exactly. These are fixed-clock comparisons to the approved SaltyUI build. They preserve the previously documented differences from Rune.
- **Feature audit.** Compared the Rune tests, transport shortcuts, navigation, mixer, queue, edit sheets and saved state with the BLOOD implementation and Sona tests. Both clocks are silent. SaltyUI still caps the queue at 1,000 and playlists at 100. Rune writes a temporary session file before replacement. SaltyUI currently writes JSON directly on exit. Preserve this difference as a follow-up for save reliability. The active row and save morphs are deliberate extensions. Small type, shadow and intermediate cover differences remain. No complete cross-platform or physical frame pacing comparison was performed.
- **Workflow.** Keep a frozen executable and source together. Benchmarks should retain failed attempts, rotate process order and include the observed ranges. Include an animated element inside a clipped list in the next cache test. A correct-looking frame alone can pass when the intended optimization never runs.
- **Validation.** The focused plan passed 11/11, including all 14 examples. The first full run exposed a missing graphics fallback in the mobile command bridge. After adding it, both bridge checks passed. The latest `python -B tools/check_changed.py --all --run --keep-going` passed 23/24 including 339 BLOOD tests, 82 Python tests, native recovery and premium pixels. The Gallery software check observed 0xe99657 instead of 0xe99556. A separate `python -B tools/windows_smoke.py` with `SALTY_D2D=software` passed unchanged. See `focused.log`, `full.log`, `all-final.log` and `software-recheck.log`. Keep the release hold until a clean integration run and remaining release checks.

## Cover motion and frame pacing

Windows 11 x64 build 26300, 144 Hz, 96 DPI, 1320 by 860 client pixels. BLOOD 0.0.25 release. Keep the Gate B snapshot and both earlier distributions. New evidence is in `../SaltyUI-references/sona-pacing/`. The candidate executable SHA-256 is `ca92a0f21d41a349868415f2dbeb0757eaf62e8a52010bfb5407d497d6c5d039`. The 28-entry package `Sona-SaltyUI-Pacing-Windows-x64.zip` passed CRC and byte checks. Archive SHA-256 is `7434fa6b7e88a97c7f2dbae315557d4c398c325b28643640d6104cbe52a0eb08`.

### Measured motion

Compare the unchanged native executables EE0CEF26, 706ED29B and CA92A0F2 in `Sona-Frame-Pacing.html`. Windows Graphics Capture timestamps the window surface. Eight horizontal bands sample the interior at two-pixel horizontal steps. Merge repeated timestamps, then count changes in the combined RGB fingerprint. Ignore cursor movement. The result measures distinct captured changes, subject to sampling and capture overhead. It cannot establish physical display scanout or input latency. Desktop Duplication pilots mixed unrelated desktop updates into the timing. The private desktop and fully covered trials could not give matched capture data. Exclude those trials.

| Motion | Build | Samples | FPS | Mean ms | p95 ms | Worst ms | Over 10.42 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Open | Rune v2 | 8 | 143.4 | 6.98 | 6.95 | 20.83 | 0.22% |
| Open | SaltyUI before | 12 | 143.6 | 6.97 | 6.95 | 13.89 | 0.30% |
| Open | SaltyUI candidate | 12 | 143.1 | 6.99 | 6.95 | 13.89 | 0.59% |
| Close | Rune v2 | 8 | 144.0 | 6.94 | 6.95 | 6.95 | 0.00% |
| Close | SaltyUI before | 12 | 143.6 | 6.97 | 6.95 | 13.89 | 0.29% |
| Close | SaltyUI candidate | 12 | 141.7 | 7.06 | 6.95 | 34.72 | 1.05% |
| Reverse | Rune v2 | 6 | 144.0 | 6.94 | 6.95 | 6.95 | 0.00% |
| Reverse | SaltyUI before | 9 | 143.0 | 7.00 | 6.95 | 20.83 | 0.48% |
| Reverse | SaltyUI candidate | 9 | 137.5 | 7.27 | 6.96 | 13.89 | 4.74% |
| Steady vinyl | Rune v2 | 2 | 143.7 | 6.96 | 6.95 | 13.89 | 0.17% |
| Steady vinyl | SaltyUI before | 3 | 59.1 | 16.92 | 20.83 | 27.78 | 98.01% |
| Steady vinyl | SaltyUI candidate | 3 | 143.2 | 6.99 | 6.95 | 13.89 | 0.58% |

Each sample is one timed run of the indicated movement. Pool consecutive intervals within each sample, without crossing a boundary. FPS is 1,000 divided by mean milliseconds. Use nearest-rank percentiles. The long-gap threshold is 1.5 refresh periods. Both ordinary cover directions use the first 400 ms from N, including scheduling. Quick reversals use a 330 ms window and a second N near 185 ms. Steady vinyl spans two seconds of playback after settling. The transport clock stays silent. The 34.72 ms closing interval coincided with a late capture callback in `live-3-Fast.txt`. Keep it in the data. Attribution is uncertain.

### Implementation and checks

- The old 16 ms transport timer kept the record near 60 FPS once the high-refresh cover spring settled. A custom frame request now shares the animation scheduler and stops on pause, direct waveform dragging, removal and reduced motion. Interpolate the record using the frame clock. Retain the timer for track changes. Sampling the meter and timestamp between ticks changed the playlist capture, so that experiment was reverted.
- Limit an isolated shadow's temporary layer to its full sampling envelope plus two DIPs. The Windows graphics backend retains up to three layers per surface for reuse at distinct nesting depths. Deeper groups use temporary layers. Device replacement and destruction release the pool. The spring parameters, retargeting, layer order, masks and shadow sample counts remain unchanged.
- Run `dynamic.py`, `samples.py`, `samples.py compact` and `controls.py` with Python from the repository root, using BLOOD and FFmpeg as in the earlier replay. The corrected candidate matched 224 raw frames, 81 PNGs, both 174-frame encodes and four radio corners. The custom-clock test covers between-tick interpolation and direct manipulation. Fixed-time comparisons protect existing poses. They do not measure native cadence.
- For Windows replay, compile `win.cpp` with Clang, the Windows 10.0.26100.0 SDK cppwinrt include directory, C++20, D3D11, User32 and WindowsApp. Run `python -B live.py repeat 4 Rune Before Fast Fast Rune Before Before Fast Rune` in the evidence directory with clean application folders. Use a new prefix. Analyze with `python -B review.py repeat` and NumPy. Only completed sessions enter the JSON lines file. The frame analysis overrides the earlier color-marker windows in the raw log with the same 400 ms window in both directions.
- **Scope and trade-offs.** The visible run rotated the builds and retained all completed sessions in `live.jsonl` (two Rune, three of each SaltyUI). The last Rune play marker failed twice and a later retry moved offscreen. The three slowest candidate reversals came from the last session, with higher background activity. No causal attribution is available. Opening was already near the display ceiling. Closing and reversal did not improve in this sample. Steady vinyl improved from 59.1 to 143.2 FPS. Median steady playback CPU rose from 134 to 364 ms/s, versus 193 for Rune. Profile this trade-off and rapid interruptions before promoting the candidate.
- **Validation.** Focused checks passed 13/13. Several GUI tests could not read pixels on a private desktop. Running `python -B tools/check_changed.py --all --run --keep-going` on the visible desktop passed all 24 checks, including 341 BLOOD tests, 82 Python tests, all 14 demo builds, both Windows rendering paths and device recovery. See `visible-full.log`. The previous intermittent Gallery mismatch did not recur in this run. Native results on other platforms remain unknown.

## Reversal and playback CPU

On 2026-12-29 the user requested smoother reversals and lower CPU at 144 Hz, followed by a [framework review](motion-review.md). Evidence is under `../SaltyUI-references/sona-smooth/`. Windows 11 x64 build 26300, 96 DPI, 144 Hz, 1320 by 860 clients, BLOOD 0.0.25 release. Candidate `456e6526083ceebee79342561f5e9080670d81fefd1977d27b58826118708c97` is in `Sona-SaltyUI-Smooth-Windows-x64.zip` (SHA-256 `cdb62dbdfb309518bc5183bc65e1f65050648ab352837ed255ca80423c70ea83`, 28 entries checked by CRC and source bytes). Before is CA92A0F2. Rune is the approved EE0CEF26 build.

| Motion | Build | Captured FPS | Mean ms | p99 ms | Worst ms | Gaps over 10.42 ms | Median CPU ms/s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Open | Rune | 143.78 | 6.96 | 6.95 | 13.89 | 1 / 671 | 355 |
| Open | Before | 141.45 | 7.07 | 13.89 | 20.83 | 11 / 668 | 496 |
| Open | Candidate | 143.57 | 6.97 | 6.95 | 13.89 | 2 / 679 | 414 |
| Close | Rune | 143.99 | 6.94 | 6.95 | 6.95 | 0 / 678 | 520 |
| Close | Before | 135.95 | 7.36 | 13.89 | 111.12 | 20 / 642 | 587 |
| Close | Candidate | 143.78 | 6.95 | 6.95 | 13.89 | 1 / 681 | 451 |
| Reverse | Rune | 143.99 | 6.94 | 6.95 | 6.95 | 0 / 421 | 526 |
| Reverse | Before | 132.37 | 7.55 | 20.83 | 55.56 | 23 / 387 | 624 |
| Reverse | Candidate | 143.99 | 6.94 | 6.95 | 6.95 | 0 / 419 | 500 |
| Steady | Rune | 143.99 | 6.94 | 6.95 | 6.95 | 0 / 861 | 305 |
| Steady | Before | 141.65 | 7.06 | 13.89 | 20.84 | 12 / 847 | 357 |
| Steady | Candidate | 143.83 | 6.95 | 6.95 | 13.89 | 1 / 860 | 164 |

- **Replay.** Run `python -B live.py repeat 4 Before Fast Rune Fast Rune Before Rune Before Fast` in the evidence folder. Use a fresh prefix. Follow with `python -B review.py repeat`. The recorded run is `matched.jsonl`. The earlier warm-ups showed that posted clicks could miss the play control. The matched run places the pointer on Play for the click and restores it if stationary. One separate preliminary run failed a return-state check. All nine matched sessions completed. Keep all valid intervals, including the unusually long closing gap in the previous build.
- **Scope.** The same Windows Graphics Capture and eight-band analysis as the preceding run measures changed client frames. CPU uses process time over the full trials, approximately 650 ms per direction, 765 ms per reversal and 2.1 seconds steady. One saturated logical core is 1,000 ms/s. Three sessions per build give twelve samples per direction, nine reversals and three steady samples. CPU varied by session. The small reversal CPU difference against Rune is inconclusive. Hardware scanout and GPU time are unknown.
- **Changes.** Preserve the fractional wait until an animation deadline, borrow the drawing surface for the active thread, and reuse the unchanged stage behind the live record when the controls and their hints cannot overlap it. Rebuild normally on any prefix change. Leave narrow and transitioning layouts on the original path. No spring, sample count, artwork or clock was removed.
- **Rejected.** A second background copy restored inside the browser opacity group changed 24 of 224 controlled frames. Selected mismatches included one-channel rounding differences. Removed that experiment. Keep `experiment-*` and `diff.py` outside the checkout.
- **Visual checks.** Repeat the earlier controlled steps using this folder's `dynamic.py`, `samples.py`, `samples.py compact` and `controls.py`. The final run reported 106 restores with zero differences in 224 raw frames, 81 matching PNGs, two matching 174-frame encodes and four matching dial corners. The HTML report exercised all four charts in headless Edge. Focused checks passed 14/14 including the installed five-test consumer, 344 BLOOD tests and all 14 builds. The first full pass stopped the GUI chain after an Editor close timeout. Keep that attempt in `full.log`.

The unchanged GUI replay passed 10/10 on Windows at 96 DPI. See the evidence folder’s gui-replay.log.
