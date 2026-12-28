# Windows text input verification

Run the following from the repository root on an interactive Windows desktop.

~~~powershell
& .\tests\services\ime.ps1
~~~

The [PowerShell runner](../tests/services/ime.ps1) prints the configured languages and input methods, stages the current library and native sources in a temporary directory and builds a short-lived [BLOOD application](../tests/services/ime.blood.in). Pass `-Blood` to select an installed BLOOD 0.0.25 executable. The [test-only Windows bridge](../tests/services/ime_win.cpp.in) checks the class, thread and process owning the test window before sending an allowlisted message or reading the input context. It uses no system-wide input simulation, keyboard layout changes or clipboard operations.

## What the probe observes

| Step | Observation |
| --- | --- |
| 2, 3 | Start the desktop service and open one probe window. |
| 4 | Two consecutive UTF-16 surrogate units received through WM_CHAR produce one U+1F98A text event. |
| 5 to 7 | Simulated focus loss followed by focus gain clears a pending high surrogate. The lone low surrogate becomes U+FFFD. |
| 8 | A pointer down acquires capture. Releasing the probe's own capture results in a cancellation event. |
| 9, 14 | WM_IME_CHAR for U+754C and a supplementary character are translated through the Unicode window procedure into UTF-8 text events. |
| 10, 15 | Set composition and candidate coordinates twice through Desktop.ime. Read back the form styles and physical coordinates with IMM32. Unavailable forms produce a skip. |
| 11, 16 | Try setting a composition string on a new probe-local input context. Check GCS_COMPSTR against the text actually reported by Windows. Empty or unavailable preedit is reported explicitly. |
| 12, 13 | A composition change with no GCS flags clears preedit. A separate end message also produces an empty composition event. |
| 17 | A filtered Backspace control interrupts a pending surrogate pair. |
| 18, 19 | `VK_PROCESSKEY` (0xE5) from an active IME is suppressed from `KeyDown`/`KeyUp`, while `WM_SYSKEYDOWN` delivers Alt-modified keys. |
| 20, 21 | Normal pointer press/release produces no spurious `Cancel` event, and secondary button release preserves primary capture until primary release. |
| 22 | Focus loss during an active composition emits an empty `Composition` event before `Blur`. |
| 23, 24 | Simulated `WM_DPICHANGED` (both null and valid `RECT`) survives and preserves rounded IMM32 coordinates; non-finite coordinates and invalid handles are ignored. |
| 25 | `WM_IME_COMPOSITION` with `GCS_RESULTSTR` clears preedit and emits one atomic `Text` event when available without duplicate `WM_CHAR` output. |
| 26 | Sending `WM_SYSCHAR` for a non-space Alt shortcut produces neither a `Text` nor a `Menu` event. |
| 27 | Repeated non-`SuiEvent` Win32 `WM_TIMER` messages during `next_event(80)` do not reset or starve the wait deadline. |
| 28 | A message-only window continuously posts work to itself. The same 80 ms wait must expire in 70 to 260 ms before all 80 messages have run. |
| 29 | Use the bottom left of a shaped caret after an emoji and a combining sequence. Check the available IMM32 forms against its rounded coordinates. |

The [Win32 procedure](../native/window_win.cpp) distinguishes preedit from committed text, reads `GCS_RESULTSTR` atomically when present, clears active preedit on focus loss, persists logical IME coordinates for `WM_DPICHANGED`, and suppresses `VK_PROCESSKEY`. Windows documents cancellation when WM_IME_COMPOSITION carries no GCS flags. Applications drawing their own composition text must clear it in this case. See [WM_IME_COMPOSITION](https://learn.microsoft.com/en-us/windows/win32/intl/wm-ime-composition) and [WM_IME_CHAR](https://learn.microsoft.com/en-us/windows/win32/intl/wm-ime-char). The probe checks state transitions through [next_event](../src/window.blood), without replacing the window procedure or the IMM32 API.

## Local scope

The probe passed the available checks in Windows PowerShell 5.1 and PowerShell 7.7 with BLOOD 0.0.25. It temporarily clears BLOOD_DB for the staged build and restores it afterward. The filtered-control case initially failed because the host carried a pending high surrogate across Backspace. The host now discards the pending unit at that boundary. The cancellation case checks the no-flags transition independently of the end message.

Windows 11 x86-64 build 26300 had one configured input method, US English `0409:0000409`, and one loaded keyboard layout. No Chinese, Japanese or Korean input method was configured. At 96 DPI, composition style CFS_POINT and candidate style CFS_CANDIDATEPOS use rounded physical coordinates: `(32, 48)` and `(62, 103)` for logical requests `(32, 48)` and `(61.5, 102.875)`. These are [candidate form readbacks](https://learn.microsoft.com/en-us/windows/win32/api/imm/nf-imm-immgetcandidatewindow). They do not verify a visible candidate menu, and the `WM_DPICHANGED` step is a simulated message on the current display rather than a physical multi-monitor transfer.

[ImmSetCompositionStringW](https://learn.microsoft.com/en-us/windows/win32/api/imm/nf-imm-immsetcompositionstringw) returned success on the isolated context, but the subsequent GCS_COMPSTR read returned zero bytes. The empty-string path ran. The nonempty preedit check was skipped. Further work requires an actual composing input method to check marked ranges, candidate selection, result-string commit without duplication, real cancellation on focus transfer, and positioning at multiple display scales.
