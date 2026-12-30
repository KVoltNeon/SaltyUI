# Rune motion comparison

The [report](../../../benchmarks/rune-motion.json) records 114 scalar samples from two independent executables on Windows 11 x64. This compares outputs only. It does not measure throughput or establish broad animation parity.

## Reproduce

Use Python 3.10 or newer, Git, Rust 1.99.1 and BLOOD 0.0.27 with its native build prerequisites. Keep the clean Rune checkout outside SaltyUI at the [locked revision](../../../upstream.lock.json). From the repository root run the following on Windows.

```powershell
$env:Path = "C:\Program Files\LLVM\bin;$env:Path"
$env:BLOOD = (Resolve-Path ..\SaltyUI-references\blood-0.0.27\bin\blood.exe).Path
python tools/comparison/rune/compare.py --rune ..\SaltyUI-references\rune
```

The [driver](compare.py) invokes rustc directly on upstream rune-alloc and rune-motion and links the [Rust fixture](motion.rs.in). It compiles [motion.blood](../../../src/motion.blood) and the [BLOOD fixture](motion.blood.in) as a standalone release package. The driver builds both programs in a temporary sibling of the Rune checkout, reads their f32 bit patterns and removes the scratch directory. No Rust artifacts enter the framework package.

The default invocation checks tolerances, source pins and the generated tests. On a matching operating system and compiler pair it also checks the recorded report exactly. Pass `--write` after investigating a change to refresh the report and [golden tests](../../../tests/rune_parity_tests.blood) from the same run. Ordinary BLOOD tests use those checked-in reference samples without Rust, Cargo or a Rune checkout.

## Study pin for 0.5.0

Run `python -B tools/comparison/rune/compare.py --study` with the pinned compilers on PATH. This extracts only the committed Rust toolchain file and two source directories from `../SaltyUI-references/rune-study` at [4db55851](https://github.com/anomalyco/rune/tree/4db55851f18452a370df9d319540199819501983/crates/rune-motion). Use `--rune PATH` for another checkout containing that commit. The fixture, sample times and tolerances stay the same. The command reports differences from the recorded 51fd90cb reference separately from errors against BLOOD. It cannot be combined with `--write`.

On Linux 7.3.9 x86-64, Rust 1.99.1 and BLOOD 0.0.26, both pins passed all 114 samples. None of the study reference values differed from the original report. The maximum absolute BLOOD differences were 0.000003815 in position and 0.000122071 in slope or velocity. Wall times including compilation were 5.4 s for the study run and 5.3 s for the original pin in the same session. These are reproduction costs for one pair of runs. Seven motion source files changed between the pins, including scene and track storage. The scalar fixture does not cover those changes or [the frame clock and color differences](../../../docs/engineering/rune-parity.md#first-paint-of-a-radio-change).

## Coverage

- The [linear and eight named cubic functions](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-motion/src/easing.rs#L25-L69) run on unit-distance, one-second tweens from zero through one second at 125 ms intervals. Linear progress and pre-completion slope are exact. A finished linear track has zero velocity even though the mathematical slope remains one. All eight cubics use absolute tolerances of 0.00001 for progress and 0.0001 for slope. Their maximum observed errors were about 0.000000149 and 0.000000715 respectively.
- The first comparison found that the old `EaseIn` returned 0.25 halfway through, while Rune returned 0.315356791. The updated `EaseIn` uses a cubic Bézier and returned 0.315356821. The quadratic is available as `QuadIn`.
- [Scalar springs](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-motion/src/spring.rs) run on the same timeline with period one and bounce of 0, 0.5 and -0.5. The interrupted track has six observations from rest through a target change from 100 to 20 and eventual settlement. The position and velocity tolerances are 0.0001 and 0.001. The maximum observed errors were about 0.00000382 and 0.0001221. Track activity matched at those six instants.

No claim extends to arbitrary curves, step functions, piecewise interpolation, exact settlement times, or the wider animation runtime.
