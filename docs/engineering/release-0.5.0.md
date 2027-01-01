# SaltyUI 0.5.0 release retrospective

The first [Windows integration pass](../validation.md#windows-viewer-and-editor-integration) encountered five lint warnings and 13 failing BLOOD tests. Studio passed 13 tests and took 452.4 of 1,201.5 seconds, the longest step. The first desktop pass exposed a test host error and two timeouts. Retain the real interactions, the separate Rune pin audit and a frozen release pass. A retry alone cannot explain an intermittent failure.

## Can the runner detect the wrong tests?

The [0.4.0 count check](release-0.4.0.md) rejects an incomplete Studio summary. For this trial the reviewer required zero missed substitutions or false alarms, acceptance of reordered and cached results and independent evidence before adoption.

On Windows x64 with Python 3.14.10 at `24ae807`, an experimenter used the [Studio declaration scan](../../tools/showcase/studio.py) on 12 apps and unittest discovery on [CheckChangedMappingTests](../../tests/tools/test_check_changed.py). The 34 Python method IDs matched recorded verbose successes. The compact BLOOD output supplied only counts, so the initial Studio trial used 13 simulated results.

At each position substitute a test from the other suite, a duplicate neighbor, or the same name under another owner. Keep the successful summary. Also check a complete list, a reversed list with one cached result, an omission, an extra skip and a missing cache count. Compare the parser, the Studio count rule and that rule plus multiset equality by name or by owner and name. Times are median microseconds per verdict across five runs of 100 sweeps excluding discovery.

| Rule at trial start | Studio misses / 39 | Fresh misses / 102 | Studio / fresh µs |
| --- | ---: | ---: | ---: |
| Shared parser | 39 | 102 | 5.57 / 4.94 |
| Studio count | 39 | 102 | 5.91 / 5.24 |
| Plus name | 13 | 34 | 12.00 / 15.86 |
| Plus owner and name | 0 | 0 | 10.38 / 14.43 |

All rules accepted both valid controls. Only the shared parser missed the omission and extra skip. A fresh reviewer reproduced the skip issue. The [updated parser](../../tools/check_changed.py) rejects a positive or missing skip count, missing execution count and duplicate count keys. Keep Studio's expected count. Reject comparing declarations with a report generated from those same declarations.

In a separate Windows trial, BLOOD 0.0.27 `blood test --json` on the twelve `examples/studio/*.blood` app files excluding `shared.blood` reported 13 executed tests, zero cached and zero skipped. Each choice had a complete observation with a positive run count. Comparing the multiset of path and qualified name with the declarations matched all 13 and rejected 13 duplicate-neighbor substitutions. No actual substitution was observed. Before making this a permanent gate, check how independently reported cached identities behave and repeat on another host. Keep the current summary checks and replays if reporting is incomplete.

## Review cost

The offline trial took 3.39 seconds with no retries or human corrections. Warm discovery took 2.61 ms for Studio and 0.60 ms for Python. The independent source review took about 42 seconds. Keep the [brief plan and complete log](README.md#chatgpt-pro-efficiency). The reviewer reproduced the shortcut result and reduced the plan for a fresh `src/media_viewer.blood` case from 1,462 to 334 UTF-8 bytes with LF endings. This measures output size. Billed usage and active authoring time are unknown.
