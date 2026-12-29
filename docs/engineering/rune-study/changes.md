# Local candidate and regression scope

The [independent review](review.md) approved bounded engineering work. Three Astra 6.3 High implementers reviewed each other's changes. The coordinator integrated the Gallery, palette and focus repairs. Preserve the original [six reproduction cases](../../visual-review-0.4.md) as the historical failure record.

## What changed

| Area | New behavior | Evidence and limits |
| --- | --- | --- |
| Composition | The offline catalog describes element builders. A named preview edits and reverses a typed card. Blank action names and contradictory IDs reject the frame with a location. | [Authoring tests](../../../tests/element_authoring_tests.blood), [compiled recipes](../../../tests/consumer/recipes.blood.in), [catalog checks](../../../tests/tools/test_catalog.py). A typed card uses a View inside an element. Discoverability on a fresh product remains open. |
| Input | A closing picker blocks the covered region without creating a tab stop. The optional current-value helper accepts edits before repaint. Vesper routes seek keys and rejects an outdated track identity. | [Picker](../../../tests/picker_tests.blood), [bindings](../../../tests/binding_tests.blood), [Vesper](../../../examples/library.blood). The default change helper still resolves against a committed snapshot. |
| Motion and measurement | Growing elements measure wrapped controls at allocated widths. Opt-in matched elements move in window coordinates and guarded replacements can withhold input until settled. | [Motion tests](../../../tests/element_motion_tests.blood) and [policy limits](../../motion.md). A transfer still draws inside its destination clip. Rounded guards check an element's outer box against individual masks. They do not compute combined curved intersections or inspect every nested View target. |
| Focus | A disclosure restores the trigger's keyboard ring on the same commit as accessible focus, including reduced motion. Gallery reveals actions and restores header and final-action focus when Tab wraps. Reset affects only the spring. | [Reflow](../../../tests/reflow_tests.blood), [Gallery](../../../examples/gallery.blood). The restored ring uses the trigger's saved rectangular clip and style. Occluding siblings and transformed ancestors remain unverified. |
| Contrast | Disabled buttons exchange foreground and fill together. Hover still animates. | [Palette tests](../../../tests/control_polish_tests.blood). The transition must never fall below the lower endpoint contrast. The light disabled palette itself measures about 3.17 to 1. This test does not establish a 4.5 to 1 minimum. |

## Reproduction

The commands below record the historical Windows x64 run on BLOOD 0.0.25 and LLVM 23.1.6. Matching the archive requires the exact working sources after the first fixes and before the .26 port. Neither a clean c7ead93 checkout nor the current tree reproduces that source. Compare against the frozen candidate in a separate empty output folder. For current regression checks use [the .26 instructions](../../validation.md). The optional external probe is a disposable source export with an extra test-only paint inspector. Its source and test live in `../SaltyUI-references/study-evidence/save-probe`. Run `blood test examples/preferences.blood -k "check exact" --engine vm` there to check the actual Save color pair in both themes, 36 samples each at 860 by 560. The scene test inspects paint commands before rasterization.

~~~powershell
python -B tools/check_changed.py --plan
python -B tools/check_changed.py --run
blood test tests/element_authoring_tests.blood tests/element_motion_tests.blood tests/binding_tests.blood tests/picker_tests.blood tests/control_polish_tests.blood tests/reflow_tests.blood examples/gallery.blood examples/library.blood
python -B tools/release/package.py --output build/candidate-replay
~~~

The 9 focused checks passed, including 396 BLOOD tests, 84 Python tests, the standalone consumer and affected example builds. The candidate runtime TAR has SHA-256 `a21223da2dd0a24fda846af3c98da0a8d9e9d63885845be3fdb4bafb40fb162d`. The starter ZIP has SHA-256 `52c8e9acde72473408da3c16c0af87d2367181d12086be1973e180049bc3c8ed`. Rebuilds of the source archive should use the same package inputs.

## Issues caught during integration

The final `python -B tools/check_changed.py --all --run --keep-going` passed all 25 checks on the same Windows host, including all 396 BLOOD and 84 Python tests, the 12 existing studio examples and serial native checks. The full run builds demos inside build-smoke. The earlier split baseline had a separate headless demo build. The first combined desktop run stopped at the old Gallery assertion that Reset should change the theme. [Windows smoke](../../../tools/windows_smoke.py) now requires the exact original spring position with the dark canvas intact, then separately checks the appearance switch returns the light canvas and preserves that position. Both runs used the same desktop settings. No macOS, Linux or device result is implied.

The first combined run overlapped edits and found an incomplete mask declaration and a private method that could not be called from the picker. A shared free function now serves both input barriers. Later native checks caught a test calling a private method and a sample that expected a hover track to retire too early. Separate motion settlement from hover retirement. Check the default engine even when VM tests pass.

Cross-review tested one step past the happy path. On the compact Gallery, Tab after Reset skipped the header. Vesper could reach 214 seconds of a 213-second track or apply the previous duration to a new song. The regression tests now include both keyboard wrap directions, end-of-track timing and changes before repaint.
