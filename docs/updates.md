# Using SaltyUI in another project

The [photo counter](../tests/consumer/starter.blood.in) demonstrates a wrapping toolbar, reversible appearance switch and searchable selection. Keep its generated lock and cache together.

Download [SaltyUI v0.5.1](https://github.com/KVoltNeon/SaltyUI/releases/download/v0.5.1/SaltyUI-v0.5.1.zip). Extract it to an empty directory. Open `App` to develop a project. The full source and tests are in `Framework`. Windows executables are in `Windows`. Use [BLOOD 0.0.30](toolchain.md). Install the native development tools for [Windows](toolchain.md), [macOS](macos.md) or [Linux](linux.md). The updater runs in BLOOD and uses the system `curl` for downloads.

## First build

Run from the directory containing `workspace.blood`. The app includes a cached copy of the exact framework archive, so this step works offline with the toolchain installed.

~~~sh
blood run salty.blood -- offline
blood check
blood test
blood build desk.main -o counter.exe
~~~

On macOS or Linux use `-o counter` and open `./counter`. On Windows open `counter.exe`. Clicking the button increments the count.

Keep these files in your app repository.

| Path | Purpose |
| --- | --- |
| [workspace.blood](../tests/consumer/workspace.blood.in) | Lists the app and library and pins BLOOD at the workspace root. |
| [desk/package.blood](../tests/consumer/package.blood.in) | Depends on `../salty`. The runner needs `.Fs` and the library needs `allow_ffi` for trusted native calls. |
| [desk/main.blood](../tests/consumer/starter.blood.in) | Your application and its headless tests. |
| [desk/recipes.blood](../tests/consumer/recipes.blood.in), `components.json`, `assets/atlas/` | Tested recipes, the matching component catalog and sample photos. |
| `assets/Inter.ttc`, `assets/Inter-LICENSE.txt` | The starter's private typefaces for Windows and Linux and their license. |
| [salty.blood](../tools/release/salty.blood.in) | The updater. Review changes to this script separately from dependency updates. |
| `salty.lock` | A specific release tag and SHA-256 of its library archive. |
| `.gitignore` | Excludes generated `salty/`, downloaded `.salty-cache/` and build output. |

For an existing workspace, add the `salty` member and reproduce the path dependency relative to your app package. Keep the existing entry point and any other dependencies. Check the [independent client](../tests/consumer/README.md) for capability and entry requirements.

## Pin a release

Commit the app's `salty.blood` and `salty.lock` in the app workspace root. The sample app pins v0.5.1 and the SHA-256 of its library TAR. Existing apps keep their committed version until you run `update`. The framework's [test lock](../tools/release/salty.lock) stays on v0.1.0 to check that older pins still work.

Run these steps in order and **stop if any command fails**. Substitute your app's entry point and output name for the counter.

~~~sh
blood run salty.blood -- sync
blood test
blood build desk.main --release -o counter.exe
~~~

`sync` restores the locked files after local development. The compiler's `--release` flag alone still builds whatever is staged. Reserve `update` for deliberate version changes.

## Switch between releases and local development

To try the 0.5.1 checkout from a published starter, first [update the app's workspace pin](toolchain.md#upgrading-a-workspace) to BLOOD 0.0.30. Keep the committed `salty.lock` intact for local testing. To reproduce the original build, restore the workspace pin and select BLOOD 0.0.27 for v0.5.0, 0.0.26 for v0.4.0 or 0.0.25 for v0.3.0 and v0.2.0.

| Goal | Run at the app workspace root |
| --- | --- |
| Prepare a fresh clone or CI build | `blood run salty.blood -- sync` |
| Require a cached release | `blood run salty.blood -- offline` |
| Try the included framework sources | `blood run salty.blood -- local ../Framework` |
| Pin v0.5.1 | `blood run salty.blood -- update v0.5.1` |
| Return to the committed version after a local experiment | `blood run salty.blood -- sync` |

Local mode copies the library sources, native bindings, manifest and notices into the generated member. Run it again after editing the checkout, then rebuild the app. The local snapshot remains active until another staging command replaces it. It leaves the pin unchanged.

The updater refuses to replace an unmanaged or locally edited `salty/` directory. Move that directory aside and keep any work you need. Make framework changes in your separate checkout. Use a single updater at a time per workspace.

## Upgrade and roll back

1. Start with the current lock committed. Read the [release notes](https://github.com/KVoltNeon/SaltyUI/releases) and choose an explicit version. For v0.5.1, [migrate the workspace to BLOOD 0.0.30](migration.md#working-with-051) and test the existing app first.
2. Run `blood run salty.blood -- update v0.5.1` with your chosen tag. Review `git diff -- salty.lock`. An update fetches SHA256SUMS from the selected GitHub release and verifies the archive. A normal sync trusts the committed digest. It never follows main or searches for the newest version.
3. Run `blood check`, `blood test`, rebuild the app and exercise the changed UI. Commit the lock with any necessary app changes.
4. To discard **only an uncommitted pin change**, restore the previous `salty.lock` from version control and run sync. For a committed upgrade, revert the upgrade commit, sync and rebuild. Use offline if the previous archive is cached.

Updating the lock replaces the library only. Get the matching recipes, photos and component catalog from the new ZIP's `App` directory. If you adopt the starter's private fonts, keep `assets/Inter.ttc` and `assets/Inter-LICENSE.txt` together. Preserve your own application edits.

An installed application changes when its developer rebuilds and redistributes it. No update agent runs inside the application.

## What the download contains

`SaltyUI-v0.5.1.tar` contains only the BLOOD library, platform bindings, member manifest and attribution files. The app includes this archive, its digest and the updater. The updater accepts regular files in the release layout and rejects unexpected names, duplicate paths and invalid checksums. New versions are trusted through the GitHub release you select. The checksums are unsigned. Treat the framework and native sources as trusted code.

The package layout works around two observed BLOOD 0.0.25 limitations. Fetching the original repository root as a Git package checked the example and benchmark host providers as dependencies. The Windows linker then refused the external C++ sources because external packages only accepted lowercase `.c` or `.m`. The [workspace dependency](../tests/consumer/README.md) links those bindings directly.

[Reproduce the release tests](../tools/release/README.md) · [API](api.md) · [Licenses](../NOTICE.md)
