# BLOOD on Windows

[blood-lang.org](https://blood-lang.org/) identifies [anomalyco/blood](https://github.com/anomalyco/blood) as its compiler. This build uses [v0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25), source revision [427981f4d5a53da52eaa1f70b75170bd23c2de46](https://github.com/anomalyco/blood/tree/427981f4d5a53da52eaa1f70b75170bd23c2de46). Keep the compiler outside the project. Its [MIT notice](../tools/toolchain/BLOOD-LICENSE) accompanies the toolchain scripts. Preserve it when redistributing code from the runtime. See also [upstream third-party notices](https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/THIRD-PARTY-NOTICES.md).

## Install and verify

Use 64-bit Windows, Clang 16 or later, lld-link, Visual Studio C++ Build Tools and a Windows SDK. The [Windows guide](https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/docs/windows-bootstrap.md) describes the experimental target, CPU settings and prerequisites. Run PowerShell in the repository root.

~~~powershell
$blood = & .\tools\toolchain\install.ps1
& .\tools\toolchain\verify.ps1 -Blood $blood
~~~

The installer uses Windows curl.exe and tar.exe to install the x86-64 archive alongside this checkout under SaltyUI-references\blood-0.0.25. It leaves the user PATH intact. Use -Destination to select a different installation or -Archive to use a previously downloaded ZIP. Existing installations are checked for the expected compiler binary and standard library path. For a full archive verification use a fresh destination.

| Input | Expected SHA-256 |
| --- | --- |
| [blood-0.0.25-windows-x86_64.zip](https://github.com/anomalyco/blood/releases/download/v0.0.25/blood-0.0.25-windows-x86_64.zip) | 5a1b0c39c73243f5371d05e60f9f9880255f1d8e3b5069a86c4c77f4bf81b914 |
| bin\blood.exe | 14ed48d623421642edd0cbd16265f00714286f0c1ad4c347a70a129a9a9b8973 |

## Desktop deployment

The BLOOD toolchain produces Windows console subsystem executables by default. Use `./tools/windows_gui.ps1` after `./build.ps1` to prepare GUI copies of the eight interactive applications in `build/gui`. It requires LLVM objcopy and readobj. The console versions remain available for diagnostics. Change the subsystem before any code signing.

Static inspection of local Windows x64 executables with `llvm-readobj --coff-imports` found system DLLs, the Universal CRT and VCRUNTIME140.dll. The [Microsoft Visual C++ x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist) must be available on the destination. No separate compiler or Rust runtime is required to execute the examples. The local editor used AVX instructions. For older CPUs, set `$env:BLOOD_CPU = 'x86-64'` before building as described in the pinned Windows guide. A clean-machine install and older CPU execution are still untested.

## Probe results

On Windows 11 x86-64 build 26300, Clang and LLD 23.1.6, Visual Studio 18 Build Tools and SDK 10.0.26100.0, the archive produced Blood 0.0.25 (#02fef4fd, store vintage #e480e909). A generated package passed its test, compiled a native Windows executable and printed a greeting. The [isolated ABI probe](../tests/toolchain/) passed check, lint, one test, release build and execution with exit code 0. It sends CJK and supplementary Unicode scalar values through Win32 UTF-8 to UTF-16 conversion and back using a C++ source in the package manifest. Repeat the probe after changing compiler, architecture or SDK. Its temporary package has no Rust, Cargo or UI framework dependencies.

The [FFI guide](https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/docs/guide/ffi.md) defines the C calling convention. Slices lower to pointer plus size_t. Counts for byte slices are bytes. C++ functions use C linkage and never retain borrowed BLOOD buffers. Calls through an extern service require an explicit provider in the entry or test. The package allowlist bounds which symbols can be named. This is a trusted native code boundary.

No compiler blocker was observed in this probe. The result covers the tested Windows x86-64 setup only. The probe does not test windowing, interactive behavior, other targets or upstream performance.
