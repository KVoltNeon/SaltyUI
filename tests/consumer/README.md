# Independent BLOOD consumer

The 0.3.0 [photo counter](starter.blood.in) is compiled from the packaged starter by `python -B tools/release/verify.py`. Its test reverses a switch, filters photos, commits a choice and checks focus and the final wake deadline. The separate `--pinned` verification still uses [the original Counter](main.blood.in) against the v0.1.0 library. The check below continues to verify the minimal Counter and the API guide as local consumers.

This test creates a temporary two-package workspace. The `desk` application uses a local path dependency on `salty`. The only framework inputs are the library declaration, `src/` and `native/`. No example code, test sources, upstream checkouts or Rust tools are required.

From the repository root, run the following in Windows PowerShell 5.1 or PowerShell 7.

~~~powershell
& .\tests\consumer\verify.ps1
~~~

Pass `-Blood C:\path\to\blood.exe` to supply BLOOD 0.0.25. Otherwise the script resolves the [pinned installation](../../docs/toolchain.md). Pass `-Keep` to retain the temporary workspace. Its `counter.exe` opens a small native window with a button. The script itself runs the headless test and links the executable without opening a window.

## Package layout

~~~text
workspace.blood
desk/
    package.blood
    main.blood
salty/
    package.blood
    src/
    native/
~~~

The [workspace template](workspace.blood.in) carries the original toolchain pin. BLOOD 0.0.25 rejects a local path dependency unless both packages belong to a workspace at their common ancestor. It also rejects a member manifest containing the toolchain field with a root-only diagnostic. Both the standalone repository and the sample workspace set this field at the workspace root, so the same library manifest works in either checkout.

The [consumer manifest](package.blood.in) explicitly grants `.Fs` to the application and its local dependency. The [entry](main.blood.in) declares `needs { std.sys.Fs }` because the shared desktop runner can execute file commands, even though this counter sends none. It provides the framework's Desktop, Graphics and Services from the dependency. `allow_ffi: true` authorizes trusted native code. A host capability list does not sandbox that code. The staged framework retains the standalone manifest's capability settings.

## What is checked

1. The compiler rejects removing the direct dependency's FFI permission.
2. The compiler rejects removing the filesystem permission.
3. The intact workspace passes type checking and the consumer passes lint.
4. A separate application implements `salty.Application`. Its headless test paints a button, checks hit testing and semantic registration, then dispatches a press, release and Space key. It verifies two activations and an empty command buffer.
5. A build links `desk.main` as a native Windows executable, using the library's platform bindings through the package dependency.
6. The script then replaces the staged application with the [API guide](../../docs/api.md) example and builds it as `documented.exe`.

The integration test passed on Windows 11 x86-64 with BLOOD 0.0.25 in Windows PowerShell 5.1 and PowerShell 7.7. It covers local workspace consumption. For a cached archive, an explicit GitHub release, a local checkout or an upgrade, see the [BLOOD updater](../../docs/updates.md) and [distribution tests](../../tools/release/README.md).
