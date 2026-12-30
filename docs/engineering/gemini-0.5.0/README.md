# Gemini reviews for SaltyUI 0.5.0

These 18 source reviews came from Gemini Neon Extra High on M3Arch. The reviewers used the working copy on `dev/0.5.0` over `e63c26f` and the Rune study pin `4db55851`. Line numbers refer to that working copy. The files preserve the reviewers' original findings and test drafts.

**All proposed tests are unexecuted.** Reproduce each claim against the current source and pinned Rune before adopting a fix. Use the [capability matrix](../rune-parity.md) for measured coverage.

## Windows handoff

Use [BLOOD 0.0.26](../../toolchain.md) and the [validation guide](../../validation.md#running-checks-after-an-edit). Start with A01, A04 and A05 for clipboard ownership, overlay input and composing text. A06 covers Linux ATK. Windows accessibility needs its own MSAA check. Run GUI tests serially on an unobstructed 96 DPI desktop.

| Report | What to check |
| --- | --- |
| [A01](A01.md) | Queued paste and cut across focus changes and field replacement |
| [A02](A02.md) | Virtual table precision, fractional scale and changes to row count |
| [A03](A03.md) | Wheel input and focus during tree collapse and reopening |
| [A04](A04.md) | Repeated Escape, closing overlays, recycled triggers and compact bounds |
| [A05](A05.md) | Bidirectional movement and preedit at line wraps |
| [A06](A06.md) | GTK and ATK roles for progress, description lists and toolbars |
| [C01](C01.md) | Accordion focus, scrolling and disabled headers |
| [C02](C02.md) | Loading indicators, clipping, redraws and reduced motion |
| [D01](D01.md) | Split pane constraints, drag reversal and cancellation |
| [D02](D02.md) | Sorting across groups, edge scrolling and removal during a drag |
| [G01](G01.md) | Wrapped text and selection in callouts and description lists |
| [G02](G02.md) | Swipe interruption, scroll ownership and hidden actions |
| [G03](G03.md) | Avatar fallbacks, badges and accessibility names |
| [G04](G04.md) | Back navigation, app bars and changing viewport width |
| [G05](G05.md) | Toast expiry with keyboard focus and pointer movement |
| [G06](G06.md) | Nested menus, disabled commands and direct presses |
| [G07](G07.md) | Standalone radio buttons and keyboard group behavior |
| [G08](G08.md) | Shortcuts, modifiers, composition and recording |
