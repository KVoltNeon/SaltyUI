# Preparing a release

The app-facing [updater](salty.blood.in) is a BLOOD script. Python 3.11+ is used here to create distribution archives and run maintainer tests. See the [consumer guide](../../docs/updates.md) for normal app builds.

## Create a local starter

From the repository root run `python -B tools/release/package.py --new ../my-app`. Use a new or empty directory. This writes the same files as the portable App.zip from the current checkout, including the offline runtime and component catalog. In the new directory run `blood run salty.blood -- offline`, then `blood test`. The package name stays `desk`. As in Rune, the command initializes Git when available outside an existing repository. Pass `--no-git` to skip this step.

## Verify

Check the [Rune capability matrix](../../docs/engineering/rune-parity.md) with `python -B tools/inventory/rune_study.py` on a host with the pinned study checkout. Record its revision and counts separately from the historical inventory check in `--all`.

To test the [consumer pin](salty.lock), run `python -B tools/release/verify.py --pinned`. This stages the local checkout in a sample app, syncs from a cold cache, compares every staged file with the pinned archive, runs the app test and builds with `--release`. The consumer lock changes only on a deliberate upgrade. New framework packages continue to generate their own starter locks.

To test the current framework checkout, run

~~~sh
python -B tools/release/verify.py
~~~

Pass `--blood PATH` to select a compiler. A temporary workspace tests an offline install, headless activation, a pinned binary, a locally modified source tree, a second binary and restoration. It rejects edited managed files, archive corruption, a changed checksum and an unexpected file. For a simulated upgrade and rollback only, a scratch copy of the updater points at a local file mirror. The test tag has no public release. After publication, add `--published` to retrieve and compare the public framework archive and checksum from a cold cache.

## Package on Windows x64

For the 0.5.1 candidate use `--output build/rc-0.5.1` with the package command and pass the ZIP path in that directory to the checker. Run `python -B tools/release/upgrade.py` with BLOOD 0.0.30 on PATH and the v0.5.0 Git tag available. It reconstructs the historical starter from the tag, checks the old library against its published digest and uses a local file mirror for upgrade and rollback. Repeat with `--from-version v0.4.0`, `--from-version v0.3.0` and `--from-version v0.2.0` for older starters. For all four versions the script raises the compiler pin in a temporary copy of the client to 0.0.30 before the first build. Rollback checks the original lock, application and library files and keeps the new compiler pin.

The Desktop workflow compares SHA-256 of the two-file portable manifest across its Windows, Ubuntu and macOS jobs. The internal App.zip fixture and library are compared before adding the source tree and Windows binaries. Inspect the individual printed SHA-256 values if the manifests differ. After publishing, run both `python -B tools/release/verify.py --published` and `python -B tools/release/upgrade.py --published` from the release checkout. The latter uses the original v0.5.0 starter and unchanged updater with the public download routes in both directions.

For a packaged candidate, supply `python -B tools/release/upgrade.py --candidate build/rc-0.5.1 --sha256 DIGEST` with the approved library SHA-256. This checks the downloaded v0.5.0 starter against its pinned checksum, stages the new TAR from a local mirror in a temporary workspace, runs the existing app test offline and builds the updated client. It then restores the original updater, fetches v0.5.0 over HTTPS from a cold cache and compares the restored lock and each managed file. Verify the v0.5.1 downloads after publication. Repeat both routes for the three earlier starters.

Start with a clean checkout. Update the version in [package.blood](../../package.blood), the docs, examples and release notes together. Run the Desktop workflow on the release revision. Keep the desktop visible and unobstructed for the interactive checks. The ZIP checker currently expects 96 DPI.

~~~powershell
$env:BLOOD_CPU = 'x86-64'
$compiler = & ./tools/toolchain/install.ps1
./build.ps1 -Verify -Smoke -Blood $compiler
./tools/windows_gui.ps1 -Smoke
$distribution = Split-Path -Parent (Split-Path -Parent $compiler)
python -B tools/release/package.py --windows $distribution
python -B tools/release/check_demos.py build/release/SaltyUI-v0.5.1.zip
~~~

With `--windows`, packaging writes one ZIP and the updater TAR to `build/release`. The ZIP includes `App` with its offline cache, `Framework` from the committed Git tree and `Windows` with all GUI executables, artwork and runtime notices. Without `--windows` the command only prepares internal comparison fixtures in `build/portable`. The demo binaries are unsigned. The checker starts only the named demos from a trusted archive, with System32 as the child PATH. It exercises real input, artwork loading, motion and teardown.

Review the files named in SHA256SUMS. Attach exactly those artifacts and SHA256SUMS to the matching GitHub release. Extract the published ZIP in a fresh directory and run the commands in `App`. Never replace an existing release archive to fix a bug. Publish a new patch version so committed digests remain usable.
