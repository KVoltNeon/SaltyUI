# Rune comparison protocol

Compare SaltyUI c7ead93613c6e7f8e1bac2cb39ef9a27803235d0 with anomalyco/rune 4db55851f18452a370df9d319540199819501983 (dev HEAD at intake, sibling rune-4db55851). Use the separate rune_study pin. Historical inventory and the old checkout still refer to 51fd90cb. Do not project old observations onto either new build.

## Audit assignments

| File | Pass 1, map Rune contracts | Pass 2, trace consumer paths on both | Pass 3, challenge |
| --- | --- | --- | --- |
| authoring.md | Architecture, types, composition, styling API, setup, catalog, guide, examples, macros, tools, AI, inspection, diagnostics, packages and ecosystem | Install, discover, build, edit, debug, ship, identify manual work and friction | Check visual findings against public API access |
| visual.md | Layout, reflow, lists, widgets, design defaults, themes, assets, type, icons, graphics, layering, effects, motion | Compose, resize, interrupt, reverse, rest, test clipping and shared identity | Check runtime findings against visible behavior |
| runtime.md | State, events, ownership, windows, scheduling, tasks, focus, input, IME, accessibility, services, host and renderer support, performance, tests | Trace keyboard, semantic and pointer actions through redraw and teardown | Check authoring findings against runtime invariants |

Three Sol 6.2 High investigators. Record precise source paths, test commands and observed scope. Distinguish source, execution, hypotheses and open topics. Include strengths and counterexamples. Give each proposed change a symptom, smallest intervention, severity and falsifiable test. A fresh Astra 6.3 High reviewer checks the synthesis before any upgrades. Three Astra High implementers work in separate areas and review each other's changes. No demo-specific features in the library.

## Trial design

Preserve the unmodified local package, candidate and reference independently. Follow [design workflow](../../design-workflow.md). Freeze briefs, supplied resources and budgets before authoring. Save drafts before feedback, unaided outcomes including failures, independently critiqued revisions and subsequent corrections separately. Verify isolation. One author per product per condition is exploratory. Use five fresh attempts per brief and condition for a later pilot and keep one transfer case unseen. Measure authoring, preference, reference fidelity and runtime separately. Keep critical failures open regardless of weighted score.

Test three desktop products, a photo workspace, messaging and finance. Freeze scenarios before review. Collect actual captures and native recordings at 96 DPI, serially. Judge anonymized results on the six dimensions and weights in the design workflow, with ties allowed. Also report task success, responsiveness, input safety, keyboard and semantics, reduced motion, defects, build and preview effort, repairs, source and binary size, hand drawing and timers. Record missing evidence. Defer dedicated runtime profiling and optimization until reproduction approval. No SaltyUI trial of the products before explicit Rune approval. Keep the release hold.
