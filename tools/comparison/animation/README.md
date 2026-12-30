# Managed animation comparison

[Observation record](../../../benchmarks/animation-lifecycle.json) · [SaltyUI fixture](trace.blood.in) · [Rune fixture](rune.rs.in) · [GPUI fixture](gpui.rs.in)

## Run outside the framework build

Use the clean [locked sources](../../../upstream.lock.json) at ../SaltyUI-references/rune and ../SaltyUI-references/gpui. Install the upstream Rust toolchains and the BLOOD 0.0.27 native prerequisites. With the BLOOD and LLVM binaries on PATH, run from the repository root.

~~~powershell
python -B tools/comparison/animation/compare.py
~~~

The [runner](compare.py) rejects dirty or unpinned checkouts. It builds a temporary standalone BLOOD application and Rune libraries in a sibling scratch folder. It stages one GPUI integration test exclusively in the external checkout, runs Cargo with its upstream lockfile and headless test support, then removes the unchanged test source. Rust is only needed for this optional comparison. There is no Rust step in SaltyUI's build or release package.

The default command checks the recorded host, compilers, matching observations and known differences. The 0.0.27 driver will report a compiler mismatch against the retained 0.0.25 evidence. Use --write only to record a new run after reviewing host and input changes. The Windows 11 x64 build 26200 run used BLOOD 0.0.25, Rune's rustc 1.99.1 and GPUI's rustc 1.100.0. Both references ran without a physical display or native application window. Times are injected.

## Rune

[Rune motion](https://github.com/anomalyco/rune/tree/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-motion/src) exposes separate spring tracks and scene presence. The test compares them with the corresponding Frame declarations. The fixture extends the [114 earlier scalar observations](../rune/README.md) with interruption and element lifetime checks.

- A spring with period 0.4 s and bounce 0.2 starts at zero and targets 100. At 100 ms, change the destination to 20. Compare position and velocity immediately before and after the change, then again at 175 ms. At reversal Rune returned 52.570545 and 602.8034 units/s. SaltyUI returned 52.57054 and 602.80347 units/s. Both preserved the pre-interruption values.
- A 240 by 50 opacity layer enters over 160 ms with Enter easing. It leaves immediately afterward over 110 ms with Exit easing. Compare alpha and retention at 80 and 160 ms, at dismissal and 55, 109, 110 and 111 ms after dismissal. At 109 ms both retained the layer with alpha near 0.0149. At 110 ms both had retired it.

All ten sample pairs matched. Absolute tolerances are 0.0001 for position and alpha, 0.001 for velocity and zero for mounted state. This measures an isolated spring and a single presence transition. Rune also supports nested transition composition, independent effect channels and matched scene geometry, which these cases do not exercise.

## GPUI

The upstream [animation element](https://github.com/zed-industries/gpui/blob/ae352876787d0f3ec39592b7ba8fc6186eb4700e/crates/gpui/src/elements/animation.rs) runs in its test dispatcher. The spring uses stiffness 100, damping 2 and mass 1, equivalent to a period of 0.62831853 s and bounce 0.9. The probe mounts a keyed element at zero, targets 100, advances 50 ms, returns the target to zero, advances 5 ms, unmounts, and remounts at 72 after 20 ms. It replaces the spring with a 200 ms linear one-shot transition, enables reduced motion at 100 ms, then simulates two further 10 ms frame advances.

| Observation | GPUI | SaltyUI |
| --- | --- | --- |
| Mount and remount | 0 then 72 | 0 then 72 |
| Just before and immediately after retarget | 11.84536 | 11.845359 |
| 5 ms after reversal | 14.099476, two callbacks | 14.099476, zero due wakes |
| One-shot start, midpoint, reduced endpoint | 0, 0.5, 1 | 0, 0.5, 1 |
| Next two frame advances | One callback then zero | Zero due wakes both times |

All ten poses matched within 0.0001. Eight of ten combined pose and scheduling records matched. A GPUI callback counts a queued request delivered by simulate_next_frame. A SaltyUI wake counts a deadline due at the sampled timestamp. The BLOOD fixture explicitly paints even before the nominal 60 Hz deadline to inspect the same elapsed time. Direct mount, target or preference changes use zero as a placeholder for the callback column because they do not poll a frame. Treat the two scheduling differences as observable differences in these harnesses. The outputs do not measure compositor smoothness or input latency.

## BloodUI clock

Run `python -B tools/comparison/animation/bloodui.py` with BLOOD 0.0.27 on PATH and a clean checkout of [BloodUI at 8e129c5](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/animation.blood) in ../SaltyUI-references/BloodUI. The [driver](bloodui.py) builds one release executable in a temporary sibling workspace. It compiles the unmodified BloodUI animation source, SaltyUI motion and timeline sources and a [shared fixture](bloodui.blood.in). No Cargo, Rust, native UI or additional packages are needed.

On Windows 11 x64 build 26200, BLOOD 0.0.25 (#02fef4fd) produced identical progress and completion flags on **46 of 48 samples**. A start at 40 ms and a 200 ms traversal gave these results on both implementations.

| Case | At 40 ms | At 140 ms | At 240 ms | At 440 ms |
| --- | --- | --- | --- | --- |
| Linear | 0 | 0.5 | 1, done | 1, done |
| Quadratic | 0 | 0.25 | 1, done | 1, done |
| Repeating quadratic | 0 | 0.25 | 0 | 0 |
| Zero duration | 1, done | 1, done | 1, done | 1, done |

The two differences were the zero-duration case at 0 and 39 ms. BloodUI waits for its start, returning 0 and incomplete. SaltyUI's [Timeline](../../../src/timeline.blood) intentionally skips delays when duration is zero, returning 1 and complete. The driver checks these differences explicitly. It checks progress within 0.000001 and completion exactly on the other pairs.

For the repeating quadratic, the fixture alternates order across 12 timed batches after one warm-up per library. Each batch samples 200,000 timestamps generated by `(i * 17 + batch) % 837` ms and accumulates a checked sum. BloodUI's median was 5.735 ns per sample (range 4.156 to 6.613). SaltyUI's was 8.776 ns (7.510 to 14.139). These are elapsed loop times per sample during concurrent host validation. They include timestamp generation, SaltyUI's conversion to nanoseconds and accumulation. They exclude rendering, deadline handling, UI construction and input. The timings are descriptive and are never test thresholds.

BloodUI's separate [deadline test](https://github.com/Mail-0/BloodUI/blob/8e129c536e8def87f799469c1e4cc00bcd188736/gpui_conformance_tests.blood#L317-L334) checks the instant just before and exactly at a wake. SaltyUI's [own tests](../../../tests/render/animation_tests.blood) cover independent 60 and 120 Hz clocks, a 100 ms stall, superseded deadlines, interruption, reduction and removal. The paired executable only compares sampling.
