# SaltyUI 0.4.0 release retrospective

## What changed

The first release pass kept separate app and Windows downloads. The user asked for everything together. One ZIP now contains the full Git tree, an offline example and all 12 public Windows apps. The updater still needs its stable TAR URL. The old validation command tried to open the former demos filename after packaging changed. The replacement command compared all three directories and exercised every demo. Keep the public filename in the workflow and release procedure aligned.

The starter's changing caption had become invisible to the external count check. Its accessible name now includes the count and action. The MSAA client activates it, chooses Coastal path and requires the count to persist. The earlier v0.1.0 restore and v0.2.0 rollback checks remain. The previous release now has a direct v0.3.0 upgrade test.

## Studio verification

A fresh reviewer identified Studio replay as the most expensive repeated step. On Windows x64 the earlier study logs showed 133.5 of 198.4 focused seconds and 115.8 of 251.3 integration seconds. The first 0.4.0 focused pass spent 187.0 of 300.6 seconds on it. Concurrent compiles and cache states varied. No earlier Studio run was shown to have skipped tests.

Before the trial we required rejection of every incomplete summary and acceptance of every valid one without dropping checks. The reviewer compared four rules on Python 3.12.10, using the same inputs and ignoring import time. The matched set combined five [runner fixtures](../../tests/tools/test_check_changed.py) with a recorded 13-test pass. The second set had another recorded pass with identical counts and five fresh synthetic three-test selections. All simulated exit statuses were zero. There were no false rejections.

| Rule | False passes, matched | False passes, second set | Median microseconds per verdict |
| --- | ---: | ---: | ---: |
| Exit status | 3 | 4 | 0.043 |
| Positive pass count | 1 | 4 | 0.897 |
| Shared summary parser | 0 | 2 | 4.202 |
| Parser, declared count and zero skips | 0 | 0 | 4.313 |

To reproduce the synthetic cases, use zero listed and failed counts. For picked, executed, passed, skipped, refused and cached use `3 2 2 1 0 0`, `3 2 3 0 0 1`, `2 2 2 0 0 0`, `3 2 2 0 1 0` and `3 3 3 1 0 0`. Only the second passes. The shared parser alone misses underselection and an extra skip. Timings used five runs of 2,000 sweeps across 12 summaries. Reading and counting the 12 files took 1.406 ms at the median of five runs of 40 sweeps.

Adopt the stricter rule only in [Studio](../../tools/showcase/studio.py). It reuses the test names already needed for the report and runs before rendering. [Regression cases](../../tests/tools/test_studio.py) include cached results, omissions and skips. All 13 actual tests passed before replaying 12 apps. Revert the local check if the declaration convention changes and replace it with compiler discovery. Counts cannot detect an equal-sized substitution. The trial gives no estimate of real time saved.

## Cost and next check

Independent review took about 110 seconds including one 1.84-second trial, with no trial retries or human corrections. Model token use and active authoring time are unknown. The prior [authoring experiment](rune-study/authoring-trials.md) improved first drafts from 2/4 to 4/4 but did not establish broad design or speed gains. Keep targeted preview closure for single-window clients. Retain direct name checks because plausible wrong labels escaped earlier trace validation. This review found a real verification gap without another GUI run. Its effect on release duration remains unknown.

Next cycle, compare the count rule with test identity checks on a held-out suite where two equal-sized selections differ by one test. Record overhead, false alarms and missed substitutions before expanding scope.
