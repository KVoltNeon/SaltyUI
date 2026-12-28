# Atlas in Rune

This optional Windows comparison uses the pinned [Rune hello package](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/examples/hello/Cargo.toml) with its default Rune features and workspace release profile. It is independent of the SaltyUI build. Rust and Cargo are needed only for this reference. Keep the clean upstream checkout and all reference binaries outside SaltyUI.

From the SaltyUI root with Rust 1.99.1 and the Windows MSVC development tools installed, prepare the checkout once.

```powershell
$pin = (Get-Content -Raw upstream.lock.json | ConvertFrom-Json).rune.rev
git clone https://github.com/anomalyco/rune.git ..\SaltyUI-references\rune
git -C ..\SaltyUI-references\rune checkout --detach $pin
```

Build and run from the SaltyUI root so the executable can read the seven shared JPEGs in `assets/atlas`.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools\premium\rune\build.ps1
& ..\SaltyUI-references\rune\target\release\examples\salty_premium.exe
```

Use `-Checkout` for a different clean checkout and `-Offline` for a populated Cargo cache. The builder validates the pin, temporarily stages the fixture as an example inside the upstream hello package, uses its locked dependency graph and removes the staged source if unchanged. It leaves upstream tracked files alone.

Run the input check separately on a visible 96 DPI Windows desktop. Python uses only its standard library. Add `--snapshot` for a single client capture under the reference checkout at `target/release/build/atlas-rune.png`.

```powershell
python -B tools\premium\rune\verify.py
```

## Matched workload

The fixture requests a 1200 by 800 client and Segoe UI. It loads all seven JPEGs through Rune's [ImageCache](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-image/src/cache/load.rs#L89) and [waits for decode](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-image/src/image.rs#L275) before the initial frame. It paints visible rows of three out of 60 repeating tiles, with rounded center-cropped photos and a native gradient over the first image. The primary button changes its label and fill. A wheel notch changes the feed offset by 96 logical pixels, with bounds of 0 and 5756. The header stays fixed. The remaining controls are visual placeholders. Font rasterization, gradient interpolation and vector outlines can differ between frameworks.

Both handlers use [Tx.instant](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-el/src/el/tx.rs#L691). The app disables [wheel glide](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-host/src/app/config.rs#L178) to match the single-step input trace. These choices are explicit in the fixture, including when launched without `ATLAS_REDUCED`. Each wheel message follows two synthetic pointer moves within the target window, first one pixel to the side and then to client coordinates (580, 560). This keeps Rune's pointer position current when repeatedly posting wheel messages at the same point. The check reads the composed desktop, checks both button fills, compares three image pixels before and after a 96 pixel translation, reverses that translation and closes the window.

To include this reference in [the common comparison](../compare.py), use `python -B tools/premium/compare.py --apps rune` from the repository root. The fixture and standalone verification script leave renderer settings unchanged. No Rune or WGPU environment overrides were set for the Windows validation. Rune's [CpuFirst::Auto](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-host/src/window/cpu_first.rs#L138-L149) can open an opaque window on the CPU and hand it to the GPU later. On Windows with only software adapters it can stay on the CPU until a frame requires a GPU. Desktop pixel sampling does not identify which renderer produced a given frame. Record any inherited overrides such as `RUNE_CPU_FIRST` or `WGPU_ADAPTER_NAME` separately when repeating the comparison.

## Optional diagnostics

For a separate diagnostic build, the optional `-FrameProfile` flag selects `rune/frame-profile` and writes `salty_premium_profile.exe`. Set `RUNE_FRAME_LOG` to a fresh output path for that run. See [Rune's live frame logger](https://github.com/anomalyco/rune/blob/51fd90cb4d27dcfc0317040b0ed0053e9c358b75/crates/rune-host/src/frame/live_log.rs#L1-L5) for the stage breakdown. The logger records host timings and cannot measure the instant pixels reach the display. The regular benchmark executable omits profiling. The optional profiling build was not exercised in this validation.
