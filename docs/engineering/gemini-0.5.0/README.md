# Gemini reviews for SaltyUI 0.5.0

These 18 source reviews came from Gemini Neon Extra High on M3Arch. The reviewers used the working copy on `dev/0.5.0` over `e63c26f` and the Rune study pin `4db55851`. Line numbers refer to that working copy. The files preserve the reviewers' original findings and test drafts.

**The original drafts are unexecuted.** The Windows follow-up used independent tests against the working source. The [capability matrix](../rune-parity.md) tracks the remaining differences. A passing regression case establishes only the behavior under test.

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

## Windows follow-up on 933bc0f

The following cases replace the draft snippets for regression testing. Run `blood test tests/NAME.blood --engine native` from the workspace, substituting each linked test path. See the [pinned Windows comparisons](../authoring-0.5.0.md#windows-comparison-of-existing-controls) for the independent reference, sample schedule and measured differences.

| Review | Reproduction and remaining scope |
| --- | --- |
| A01 | [Command queue](../../../tests/command_queue_tests.blood) covers replacement with the same numeric key, focus changes and popovers. Tagged replies retain their original owner. Direct paste still reaches the active editor. |
| A02 | [Table](../../../tests/table_tests.blood) checks clipped headers, fractional scroll, shrinking content and reveal limits. Read the new target key after a virtual row leaves the mounted slice and returns. |
| A03 | [Tree](../../../tests/tree_tests.blood) checks wheel ownership across closing rows, stale releases and disabled ancestors. The intermediate masks and moving hit regions still differ. |
| A04 | [Overlay input](../../../tests/element_popup_tests.blood) exercises Escape repeats, replacement at the same trigger, slider capture and compact bounds. [GTK input](../../../tests/services/ime_linux.c) checks repeat delivery separately. |
| A05 | [Text area](../../../tests/text_area_tests.blood) covers paragraph direction across soft wraps, queued moves, preedit and trailing spaces. The original proposed traversal order did not hold on the pinned renderer. Hard-line vertical movement remains open. |
| A06 | [Progress](../../../tests/loading_tests.blood), [ATK](../../../tests/services/picker_atk.c) and [MSAA](../../../tests/services/ime_win.cpp.in) separate an absent numeric range from a spoken value. Toolbar and description-list reading order still need live assistive technology. |
| C01 | [Disclosure](../../../tests/disclosure_tests.blood) checks revealing unlocked headers and retaining an accessible name through scrolling and reordering. |
| C02 | [Loading](../../../tests/loading_tests.blood) checks due and early rejected paints, rounded clips, reduced motion, radar opacity and wake cadence. Pixel equality remains open. |
| D01 | [Split pane](../../../tests/split_pane_tests.blood) covers constrained reversal, nested grips, lost capture, repeated press and rollback. |
| D02 | [Sortable](../../../tests/sortable_tests.blood) covers delayed release, removed handles, locked groups and empty destinations with zero height. |
| G01 | [Details](../../../tests/details_tests.blood) keeps the last grapheme visible and selectable. [Static text](../../../tests/static_text_tests.blood) checks selection identity on page replacement. |
| G02 | [Swipe row](../../../tests/swipe_row_tests.blood) checks a wheel interruption, a second grab before paint and cancellation without stale activation. |
| G03 | [Button content](../../../tests/services/button_content_tests.blood) covers badges, fallback content and names. Keep decoder and host image coverage separate. |
| G04 | [Page navigation](../../../tests/page_navigation_tests.blood) checks retained external focus and restoring an incoming editor when a toolbar disappears. |
| G05 | [Toast](../../../tests/toast_tests.blood) checks keyboard pause, hover, window focus and expiry when a fourth notification hides a focused card. |
| G06 | [Menu bar](../../../tests/menubar_tests.blood) and [menu](../../../tests/menu_tests.blood) cover preview promotion, blocked parent commands, arrows and narrow rows. |
| G07 | [Radio](../../../tests/segmented_tests.blood) covers a standalone hidden caption, description layout and sibling recovery without activation. |
| G08 | [Keymap](../../../tests/keymap_tests.blood) checks modifier-only input, prefix expiry, retained preedit and cancellation. A shortcut recorder remains missing. |

### Review method

The first broad run overlapped changes to the source. A transient compile error could invalidate later checks. Subsequent comparisons used a fixed source snapshot, then replayed each new regression first on that source and then on the proposed change. Keep test helpers and examples available in both workspaces. A missing helper, private field or new API on the older source counts as an unavailable result. Only an executed assertion establishes a failing baseline.

Second review exposed cases that the first green runs missed, including a toast timer paused behind three newer cards and a held button crossing a popup modality change. Conversely, a table assertion expected the retired key of an unmounted row. The corrected case requires a fresh key and rejects the stale target. Compare live row identity separately from the data identifier. Raw captures, rejected attempts and diagnostics stay under `../SaltyUI-references/parity-050-windows/` on the Windows host.
