# Handoff board

SaltyUI is an independent BLOOD framework. Windows is the first integration target. No upstream parity or performance claim has been established.

## In progress

| Area | Owner | Exit condition |
| --- | --- | --- |
| Architecture and native integration | Core | Close, resize, input, repaint, resource teardown and independent examples on real Windows |
| Rune inventory and drawing | Graphics | Pinned declarations, examples, notices, scene commands and native text |
| GPUI inventory and input | Interaction | Pinned companion crates, examples, notices, layout and input tests |
| Toolchain and host services | Platform | Verified download, compiler probes, clipboard, dialogs, accessibility and controls |

## Pending verification

Each backend needs native builds, screenshot and event fixtures, IME sessions, assistive technology checks, DPI and multi-display tests, long sessions, resource counts and same-machine comparisons. The board tracks milestones. Source rows record individual coverage and unresolved gaps separately.
