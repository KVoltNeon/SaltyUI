# SaltyUI 0.5.1 release retrospective

## Test identities on Windows x64

Repeat the [0.5.0 trial](release-0.5.0.md) with BLOOD 0.0.30. Run `blood test --json` twice on the twelve [Studio](../../examples/studio/) app paths excluding `shared.blood`, then twice on [line selection](../../tests/line_selection_tests.blood). Count the declarations in the tested checkout. Line selection grew from 13 at `bcc1073` to 15 before these runs.

| Suite | Passed per run | First / second seconds | Duplicate substitutions detected per run |
| --- | ---: | ---: | ---: |
| Studio | 13 | 20.13 / 8.34 | 13/13 |
| Line selection | 15 | 7.03 / 5.22 | 15/15 |

The same compiler hash (`02e05402` prefix) appeared in all four reports. Each path and namespace-qualified name multiset matched the declarations. All 56 observations reported `Complete` and `ran=1`. No skips, refusals or retries. Replacing each result in turn with its previous neighbor, wrapping at zero, preserved the counts and broke every identity comparison. No real substitutions occurred.

All four runs disabled verdict caching because BLOOD could not verify native link inputs. Keep the existing summary checks and replays. A separate package with no native links tested two uniquely named integer assertions in `main.blood`. The first attempt omitted integer types and the compiler refused both tests. After adding a `u64` suffix to the first operand of each sum, the initial `blood test --json` executed both in 1.872 seconds and the repeat used both cached verdicts in 0.101 seconds. Both reported the same two paths and names, `Complete` and `ran=1`. Check the per-choice `cached` flag as well as the aggregate execution count. A cached observation can describe an older execution. Repeat on another host before adding a gate.

## What the brief output preserves

On Windows with Python 3.14.10 at `bcc1073`, compare `python -B tools/check_changed.py --plan --paths src/media_viewer.blood` with and without `--brief`, then repeat on `src/line_selection.blood`. UTF-8 bytes with LF fell from 1,462 to 334 and 1,495 to 359. Both retained check names, test paths, skipped names and the milestone reminder.

Reuse [the brief lint fixture](../../tests/tools/test_check_changed.py) with eight advice lines on each side of one warning, then 13 warnings numbered 21 through 33. Compare the [current excerpt](../../tools/check_changed.py), the last 2,000 characters of the final twelve lines, and returning all filtered lines plus the advice note when they fit in 2,000 characters. Times are median microseconds per call over five runs of 100.

| Excerpt | Complete warnings, matched / fresh | Bytes, matched / fresh | µs, matched / fresh |
| --- | ---: | ---: | ---: |
| Current at trial start | 1 / 12 | 104 / 812 | 12.33 / 17.48 |
| Tail only | 0 / 0 | 2,000 / 2,000 | 0.39 / 0.40 |
| All when they fit | 1 / 13 | 104 / 872 | 10.73 / 19.82 |

Adopted the third variant with regression coverage for all 13 warnings and overflow. Reject tail only. Keep the complete log because the third variant still showed 12 of 40 on overflow. Recheck on a real lint failure. The two offline processes took 0.82 seconds combined with no retries or human corrections. Synthetic output sizes cannot establish billed usage or authoring time.
