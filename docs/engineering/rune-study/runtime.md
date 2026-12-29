# Runtime and input audit

Passes 1 and 2 use the two [protocol pins](protocol.md). Rune paths below start at the sibling checkout's `crates/`. SaltyUI paths start at this repository root. Evidence is source inspection on Windows, including test bodies and documented examples. No execution of either runtime, measurements, assistive client sessions or platform certification in these passes. All predicted outcomes require replay.

## Pass 1. Runtime contracts

| Area | Rune | SaltyUI |
| --- | --- | --- |
| State and ownership | `rune-host/src/app/spec.rs:22-55` separates initial state, shared state during view, mutable state in events and transactions. Setup attaches a cross-thread wake. Poll runs before routing and can run again after handlers at the same clock, bounded to four follow-ups. `rune-runtime/src/runtime/api/update.rs` exposes explicit updates and conditional commits. | `src/app.blood` gives view a read-only app and mutable frame. Dispatch mutates the single app and emits owned requests. `src/state.blood` supplies versioned store handles, polled watches and per-frame path identity. `src/actions.blood` encodes owned messages on the view. `src/view_check.blood` includes role and message in identity. `src/transaction.blood` protects the published frame on failed mounts. Application mutations already made by event handlers survive a rejected view. |
| Windows and lifetime | `rune-host/src/window/spec.rs:76-105` gives each keyed window its app, tree, focus and clock. Services can be shared. The native creation callback is skipped headlessly. `app/shared_runtime/headless_lifecycle.rs` distinguishes close request and completion. | `src/app.blood:399-511` gives each window a frame and stable index despite compact storage. One application owns shared data. First successful presentation triggers Ready, so a view must already be drawable. A close can be vetoed. Accepted close cancels this handle's timers, closes and detaches, dropping animation deadlines. Deferred cleanup closes survivors on failure. Handle ownership ends at close per `src/window.blood`. |
| Scheduling and work | `rune-core/src/latest.rs:25-46,165-198` debounces a replaceable request, suppresses stale replies and wakes the UI to take the result once. Running native work can finish after supersession. The web path shares the UI thread. State can outlive a window, so cancel on close when needed. `rune-host/src/window/surface/pacing.rs` separates poll and motion deadlines. | `src/work.blood` scopes a portable one-result channel, closes delivery on cancellation and joins on scope exit. The app owns polling. `docs/work.md` schedules another 16 ms timeout while pending. `src/effects.blood` replaces a timer by window and token, combines deadlines with fractional animation waits and yields a native turn between due callbacks. A blocked worker delaying scope exit is distinct from stale result delivery. |
| Input and focus | `rune-runtime/src/runtime/input/` exposes key repeat, touch identifiers, cancellation and pointer capture in `api.rs`. `keys.rs:128-167` checks composition before shortcut capture, menus and keymap. `keymap/route.rs` walks the focused chain and replays buffered prefixes. `rune-el/src/el/focus/group.rs` offers axis, wrapping and remembered items. | `src/window.blood` carries pointer position, button/key, modifiers, text, time and scale. `src/app.blood` tracks one press, hover, pending focus and one top popup per frame. `src/popup.blood` replaces background input and semantic targets, routes nonmodal Tab to neighbors and restores focus. `src/keymap.blood` offers chord matching to consumers. The desktop packet lacks a dedicated contact ID and explicit key-repeat flag. |
| Host services and presentation | `rune-shell/src/file_dialog.rs:1-9` supports deferred answer callbacks and scripted selection or cancellation. See the sibling clipboard, native_menu and credentials modules. `rune-host/src/lib.rs` lists desktop adapters. `rune/README.md:65-113` describes Linux Vulkan/CPU fallback, Windows DX12, Apple Metal and optional features. Disabling layer effects can flatten transformed or blurred output. Check actual binary features before a visual comparison. | `src/effects.blood:100-159` runs clipboard, menu, open, save and file reads in the UI command loop. Empty dialog paths yield no reply. Cut gets a success reply after copying. `native/desktop_linux.c` and `native/desktop_mac.m` include GTK and AppKit services, IME and semantics. `docs/render.md` describes scene replay, Direct2D target recovery and optional software-to-hardware handoff with fresh uploads. Web and mobile READMEs scope those bridges to Lights. |
| Tests and measurement | `rune-runtime/src/runtime/api/frame.rs` exposes headless stepping, settle, next wake and motion trace. `rune-host/src/app/headless_stepper/stepper.rs:264-333` exposes elapsed steps, timings, resize and RGBA readback. | `src/replay.blood:91-110` takes explicit paints, coalesces invalidations in between and records commands, semantic counts, focus and updates. Effects require injected replies. `src/inspection.blood` and `src/interaction.blood` expose revision-aware control lookup and interaction. The Windows bitmap driver is separate. A command count cannot measure presentation latency. |

## Pass 2. Trace one action to presentation

**Pointer.** Rune's `rune-runtime/src/runtime/input/pointer/press.rs:525-606` observes primary up, lets raw input, gesture handling, autoscroll and drags claim it, then releases capture. `rune-el/src/el/handlers/press_drag.rs` carries press handlers. Read `rune/src/runtime/input/arena/dispatch_tests.rs` for blur, cancel, disable, removal and modal changes during gestures. SaltyUI's `src/app.blood:270-398` hits the last registered clipped target, focuses it on down and requires a matching primary release. Blur or cancel clears the press. Outside popup down lets the application dismiss the popup and consumes the paired release. The raw event goes to the app first. Returning Quiet permits synthesized activation. Returning Redraw for an unrelated change on Up can consume the click. Explicitly test that handler choice before diagnosing a missed hit. Existing cancellation and replacement cases live in `tests/replay_tests.blood` and `tests/authoring_tests.blood`.

**Keyboard and composition.** Rune defaults to Space down. The release option in `rune-el/src/el/focus.rs:637` arms until key up and cancels on focus changes. Compare both cases in `rune/src/runtime/input/space_release_tests.rs:66-190`. SaltyUI steps Tab before the consumer receives the key, offers activation for Enter and Space and filters a paired Space text echo even after focus transfer. See `tests/dispatch_tests.blood:25-50,85-151`. Input method ownership differs. Rune finishes editable preedit on focus transfer in `rune-runtime/src/runtime/input/focus/set.rs:439-453`. SaltyUI's `src/field.blood:39-68` clears preedit on focus loss and mutates the document on committed text. A Tab delivered during preedit can move focus before the field handles it. Native commit, cancellation and key ordering remain open. The picker IME cases in `tests/picker_tests.blood` cannot certify live CJK behavior.

**Assistive actions.** Rune checks tree generation and live node eligibility at intake and drain for fenced requests. Incremental updates can retain targets. An unfenced entry also exists. See `rune-runtime-a11y/src/a11y/actions.rs:85-170,206-315` and `rune-runtime/src/runtime/api/a11y.rs`. Windows SaltyUI posts a key from MSAA default action in `native/services_win.cpp:416-421`. Dispatch checks current semantic eligibility, falling back to the tab order for an absent semantic key. An enabled semantic button may be invoked without any hit rectangle. Disabled controls fail the check. `src/services.blood:123-145` omits sliders from default actions. The slider publishes a formatted string and role, while `put_accValue` returns E_NOTIMPL. Keyboard stepping remains possible.

**Commit and cleanup.** In Rune an event handler updates state through the runtime turn. Poll can publish queued work before commit. Check the resulting tree after a frame, then drive the next deadline. In SaltyUI the consumer reads the committed route, changes the app and returns the redraw scope. `src/effects.blood` drains commands and dispatches replies before returning to the pump. A close skips remaining commands. `src/app.blood:460-511` measures, commits, presents, updates the IME anchor and publishes accessibility. Closing a window removes frame-local wakes. A separately scoped worker belongs to its caller and may still need explicit cancellation when just one window closes.

### Comparable consumer fragments

Both excerpts condense existing source patterns. They illustrate ownership and require the surrounding fixtures.

```rust
// rune/src/a11y/actions_tests.rs, slider_view
el().key("slider").role("slider").label("Amount")
    .range_value(s.value, s.min, s.max).range_step(s.step)
    .on_step(|s: &mut Slider, d, _| {
        s.value += f64::from(d) * s.step;
    })
```

```blood
// tests/binding_tests.blood, controls_for_input and typed changes
View.slider("level","Level",0.5,.{},0.0,1.0,0.25).on(BindingIntent.Level)
// In event, with focus on the mounted slider
let right = Event { kind: .KeyDown, data: .{ key: 39 } }
let .Some(step) = f.change<BindingIntent>(right) else { assert false; return }
assert step.change is .Range(value) && value == 0.75
```

The Rune example handles a relative step against mutable state. Its test at line 155 also deliberately coalesces equivalent absolute requests on a step-only slider. SaltyUI can use the current model value directly via `Frame.slider_change` in `src/view.blood:302`. The typed route in `src/actions.blood:84-115` supplies the last mounted value instead. The distinction matters for queued input.

## Priorities and bounded tests

1. **P1, lost relative edits.** Source deduction. Repeat the Right event above twice between paints, applying each result to the model. Both reads start at 0.5 and yield 0.75. Two activations likewise invert one committed checked bit. Offer an action lookup that accepts the current value for relative edits, retaining the existing absolute result and immutable frame. Require 1.0 after two steps, 0.5 after Right then Left, original boolean after two toggles and an identical result with a paint after every event. Clamp drags, reject disabled routes and preserve rollback. Include a rejected first edit to rule out speculative changes.
2. **P1, semantic range adjustment.** Add a typed range request and numeric bounds alongside the formatted label. Route by live enabled key through the same reducer, initially in headless tests. Publish each supported operation in its platform adapter only once host dispatch is wired. Test increment, decrement, two identical absolute targets, clamping, invalid floats, replaced nodes and modal occlusion. Verify with a host client per advertised adapter. A keyboard-only test cannot close this gap.
3. **P1, input during focus transfer.** First record preedit, Tab, host result and blur on each supported desktop. If text reaches the wrong field, bind composition to its original key until commit or cancellation. Require exactly one insertion into the owner or a documented cancellation, zero in the neighbor, no shortcut or submit, and correct undo. For held Space add an opt-in release policy only where needed. Repeat down three times, release once and expect one activation. Escape, blur, removal or disable before release must yield zero. Preserve down activation by default.
4. **P2, completion when idle.** The documented one-shot worker needs polling. First add a deterministic latest-request recipe with existing scopes, a generation token, cooperative cancellation and one timer while pending. Hold A, submit B, complete B then A and require one visible B, no later deadline, no delivery to a reopened window and a joined worker. A true idle wake requires a separate host signal and lifetime contract. Measure the residual polling before expanding that boundary.
5. **P2, unresolved dialog cancellation.** A consumer awaiting a reply can remain busy on dismissal. Add an opt-in tagged completion for cancel, error and success. Replay each reply with two windows and a close before completion. Require one terminal outcome per live request, zero writes after cancel and no delivery to a replacement. Slow synchronous file reads remain a separate concern.

## Pass 3. Challenge the authoring recommendations

The [authoring audit](authoring.md) identifies both a label problem and a routing problem. The [control VM diagnostics](README.md#reproduced-on-the-control) confirm the empty label, setter conflict and repeated snapshot reads. Native input frequency remains unknown. Three attempts to disprove the proposed fixes narrow the contract.

- **Identity after rebinding, P1.** Rejecting conflicting builder arguments alone leaves two valid successive declarations with key 6 and different actions. In [element paint](../../../src/element_paint.blood#L34) the positive number is the target. The [View identity check](../../../src/view_check.blood#L142) includes role and payload. Preserve that distinction if extending typed bindings to composed elements. Down on A, commit B under the same logical name, Up over B must invoke neither. Reject B's mount instead and the still-published A must work once. A label-only change with the same action should retain focus. Repeat with a hover measurement retry and a popup.
- **Snapshot lifetime, P2.** [Interaction](../../../src/interaction.blood#L27) checks window index, revision and resolved key. [Snapshot creation](../../../src/inspection.blood#L165) uses the caller's frame index. Two independently created headless frames can both have index 0, revision 1, key 6 and caption Add. Their models can differ. Keep snapshots local to the owning frame in a packaged runner, invalidate them on restart and require rejection of a stale session before forwarding actions. Ordinary application windows already have distinct indices within a run. A revision also stays current across intervening events until commit. Test two consecutive edits with and without a paint between them.
- **Scripted click versus host, P2.** [Click](../../../src/interaction.blood#L52) dispatches both halves before a paint and returns the Up update whenever it is nonquiet. A handler returning All on Down and Redraw on Up loses the first window-wide invalidation in that summary. Compare [the host pump](../../../src/app.blood#L505) and [effect reply merging](../../../src/effects.blood#L185). Preserve All unless Close wins. Test two windows with Down requesting All, Up requesting Redraw, plus a Down close that skips Up. Record separate Down, Paint, Up sequences for target replacement. Semantic activation alone skips hit testing and cannot certify this case.

## Reproduction scope

Run from each checkout with its pinned tools. These are proposed commands. Existing tests exercise narrower cases than the acceptance sequences above.

```powershell
blood test tests/dispatch_tests.blood tests/replay_tests.blood tests/authoring_tests.blood tests/binding_tests.blood tests/picker_tests.blood tests/services/widgets_tests.blood
blood test tests/work_tests.blood
```

```powershell
cargo test -p rune --test runtime_input space_release_tests
cargo test -p rune --test render_suites queued_set_value_requests
cargo test -p rune --test runtime_input unmount_hidden_disabled_inert_and_modal
cargo test -p rune-core --lib latest::tests
```

Check selected test names and nonzero counts. Keep Cargo external to the framework. Headless tests cover model changes, delivery and committed state. Native capture loss, composition, accessibility provider behavior, renderer fallback, DPI, teardown under load and visible frame timing remain separate checks. After reproduction approval, compare the same input timestamps, window size, actual refresh, rendering mode and warm-up state. Record input-to-visible delay, worst frame gaps, wake count at rest, CPU, allocation and device recovery separately. Historical results and renderer features cannot establish relative speed at these pins.
