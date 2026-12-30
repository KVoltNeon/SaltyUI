# BLOOD toolchain

[blood-lang.org](https://blood-lang.org/) identifies [anomalyco/blood](https://github.com/anomalyco/blood) as its compiler. This build uses [v0.0.26](https://github.com/anomalyco/blood/releases/tag/v0.0.26), source revision [5e39bf1df33b6f948a10ad29dc8060682bf0233d](https://github.com/anomalyco/blood/tree/5e39bf1df33b6f948a10ad29dc8060682bf0233d). Keep the compiler outside the project. Its [MIT notice](../tools/toolchain/BLOOD-LICENSE) accompanies the toolchain scripts. Preserve it when redistributing code from the runtime. See also [upstream third-party notices](https://github.com/anomalyco/blood/blob/5e39bf1df33b6f948a10ad29dc8060682bf0233d/THIRD-PARTY-NOTICES.md).

## Shared build cache

On Linux and macOS, run `./blood.sh test` or `./blood.sh build salty.hello.main -o hello` from the checkout root. The launcher uses BLOOD on PATH or the executable named by `SALTY_BLOOD`. The launcher, `build.ps1`, `tools/check_changed.py`, and the web and mobile builds default to `BLOOD_CACHE_MAX_GB=2`. An explicit nonempty setting takes precedence. Desktop CI sets the same limit.

This is a [shared cache threshold](https://github.com/anomalyco/blood/blob/5e39bf1df33b6f948a10ad29dc8060682bf0233d/docs/compiler-workflow.md#the-cache). BLOOD can evict eligible entries from other checkouts and aims for about 1.7 GiB after crossing 2 GiB. A native build can trigger cleanup after linking. Checking code or emitting IR alone can leave the cache above the threshold, as can active or excluded files. Preview manual cleanup with `./blood.sh cache prune --dry-run`.

### Bare commands on Linux

To apply the same default to bare `blood` commands across projects, run this once as your Linux user from the checkout root, then open a new terminal.

~~~sh
./tools/toolchain/setup-cache.sh
~~~

Check with `printenv BLOOD_CACHE_MAX_GB` and `blood cache prune --dry-run`. The default is `2`. An existing nonempty value wins. The script detects `$SHELL` or accepts `bash`, `zsh` or `fish` as an argument. Repeat for each shell you use.

The script prints each affected file. It adds one line marked `# SaltyUI` to [Bash](https://man7.org/linux/man-pages/man1/bash.1.html#INVOCATION)'s `.bashrc` and selected login profile, [Zsh](https://zsh.sourceforge.io/Doc/Release/Files.html)'s `.zshenv` or a [fish](https://fishshell.com/docs/current/language.html#configuration-files) snippet in `conf.d`. It never loads checkout code at startup. To undo, remove the marked lines and restart the shell with the variable unset.

For this checkout only, [hook direnv into your shell](https://direnv.net/docs/hook.html), review [`.envrc`](../.envrc) and run `direnv allow` once. For a single POSIX session, use `. ./.envrc`. The launcher needs no setup.

## Install and verify

Use 64-bit Windows, Clang 16 or later, lld-link, Visual Studio C++ Build Tools and a Windows SDK. The [Windows guide](https://github.com/anomalyco/blood/blob/5e39bf1df33b6f948a10ad29dc8060682bf0233d/docs/windows-bootstrap.md) describes the experimental target, CPU settings and prerequisites. Run PowerShell in the repository root.

~~~powershell
$blood = & .\tools\toolchain\install.ps1
& .\tools\toolchain\verify.ps1 -Blood $blood
~~~

Select a working LLVM installation on the process PATH before running the probe. BLOOD warns that Clang 23.1.6 can miscompile optimized loops. The Windows probe below uses [LLVM 22.1.8](https://github.com/llvm/llvm-project/releases/tag/llvmorg-22.1.8).

If the first native build reports `could not start clang.exe`, select a trusted LLVM installation in the current PowerShell window. Use the actual path on your machine and keep `lld-link.exe` beside `clang.exe`.

~~~powershell
$env:BLOOD_CC = 'D:\LLVM\bin\clang.exe'
.\build.ps1 -Demos hello -Jobs 1
~~~

The installer uses Windows curl.exe and tar.exe to install the x86-64 archive alongside this checkout under SaltyUI-references\blood-0.0.26. It leaves the user PATH intact. Use -Destination to select a different installation or -Archive to use a previously downloaded ZIP. Existing installations are checked for the expected compiler binary and standard library path. For a full archive verification use a fresh destination.

| Input | Expected SHA-256 |
| --- | --- |
| [blood-0.0.26-windows-x86_64.zip](https://github.com/anomalyco/blood/releases/download/v0.0.26/blood-0.0.26-windows-x86_64.zip) | 99ce754484151e748bb0a02d67c5e2889c25ba56f1b1a805a28bc4d96d3f3cbb |
| bin\blood.exe | 580804f535ec219689eb722b37f3d7e0c6d2265040b2dc7744290341782568a4 |

## Upgrading a workspace

The [0.0.26 release notes](https://github.com/anomalyco/blood/releases/tag/v0.0.26) raise the minimum workspace pin. In a client made from the v0.3.0 starter, change `toolchain: "0.0.25"` to `toolchain: "0.0.26"` in the root `workspace.blood`. Keep member manifests free of toolchain fields. Updating the library does not change the workspace or its compiler. Keep 0.0.25 alongside 0.0.26 for unmodified published starters and recorded comparisons.

Run `blood --version`, `blood check`, `blood lint` and `blood test` before rebuilding the application. Clear any `BLOOD_DB` inherited from another workspace. On Windows the bundled `blood rewrite` command requires Linux or macOS. Review pattern matches by hand, especially shorthand fields that used to match a constant. Write `{ CONST: CONST }` to test the value explicitly.

## Desktop deployment

The BLOOD toolchain produces Windows console subsystem executables by default. Use `./tools/windows_gui.ps1` after `./build.ps1` to prepare GUI copies of the interactive applications in `build/gui`. It requires LLVM objcopy and readobj. The console versions remain available for diagnostics. Change the subsystem before any code signing.

Static inspection of local Windows x64 executables with `llvm-readobj --coff-imports` found system DLLs, the Universal CRT and VCRUNTIME140.dll. The [Microsoft Visual C++ x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist) must be available on the destination. No separate compiler or Rust runtime is required to execute the examples. The local editor used AVX instructions. For older CPUs, set `$env:BLOOD_CPU = 'x86-64'` before building as described in the pinned Windows guide. A clean-machine install and older CPU execution are still untested.

## Probe results

On Windows 11 x86-64 build 26200 with PowerShell 7.7 and LLVM 22.1.8, `blood --version` reported `blood 0.0.26 (#2be6ca2d, store vintage #33f2e756)`. A fresh `blood new smoke` package passed check, lint and one test. The release build printed its greeting. The [isolated ABI probe](../tests/toolchain/) passed type checking and lint, ran its one native test, linked the probe and executed the Unicode round trip. This covers the native boundary on this host only.

### Previous 0.0.25 probe

On Windows 11 x86-64 build 26300, Clang and LLD 23.1.6, Visual Studio 18 Build Tools and SDK 10.0.26100.0, the archive produced Blood 0.0.25 (#02fef4fd, store vintage #e480e909). A generated package passed its test, compiled a native Windows executable and printed a greeting. The [isolated ABI probe](../tests/toolchain/) passed check, lint, one test, release build and execution with exit code 0. It sends CJK and supplementary Unicode scalar values through Win32 UTF-8 to UTF-16 conversion and back using a C++ source in the package manifest. Repeat the probe after changing compiler, architecture or SDK. Its temporary package has no Rust, Cargo or UI framework dependencies.

## Native boundary

The [FFI guide](https://github.com/anomalyco/blood/blob/5e39bf1df33b6f948a10ad29dc8060682bf0233d/docs/guide/ffi.md) defines the C calling convention. Slices lower to pointer plus size_t. Counts for byte slices are bytes. C++ functions use C linkage and never retain borrowed BLOOD buffers. Calls through an extern service require an explicit provider in the entry or test. The package allowlist bounds which symbols can be named. This is a trusted native code boundary.

No compiler blocker was observed in this probe. The result covers the tested Windows x86-64 setup only. The probe does not test windowing, interactive behavior, other targets or upstream performance.
