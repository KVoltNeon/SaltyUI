# Saved state, notifications, live tuning and script watches

Linux x86_64, BLOOD 0.0.27. Source and fixture comparison against
`rune_study` 4db55851 under `crates/`. No Rune binary, native effects or
interactive comparisons. All four capabilities remain open.

## Persistence and recovery

Use `SavedState.new` for opaque bytes and one `SavedStateBuffer` per window.
Pass runtime events to `prepare_restore`. Deliver immediately on true, or
consume buffered data once with `take_initial` when installing the handler.
Use `encode_dev_state_payload` and `decode_dev_state_payload` for browser
reload snapshots. Compared `rune-host/src/app/{saved_state,dev_state}.rs`
with `rune/src/app/{saved_state,dev_state}_tests.rs`. Four tests cover the
256 KiB inclusive cap, empty vs invalid initialization, invalid runtime
events preserving pending bytes, ownership, replacement and isolation.
The browser cases cover padded RFC 4648, all byte values in a 3 MiB payload,
the 4 MiB encoded boundary and all 14 malformed samples. Staged bundle
routing, versioned envelopes and integrity checks, storage keys, host hooks
and startup order, unsaved edits, preferences, directories and crash recovery
remain open.

## System notifications and shell integration

Use `click_from_url_with_scheme` before dispatch and inspect the resulting
`NotificationClick` for action, input and activation token. Map raw Apple
and Windows settings via `NotificationPermission`. Five tests compare
`rune-notify/src/{protocol,model,permission,windows,tests}.rs` for scheme
and host validation, decoded path rejection, sorted arguments, click fields
and permission fallbacks. Merge Linux `LauncherEntryState.from_wire` reports
with local state and call `to_wire` or `progress_fields`. Two cases compare
`rune-shell/src/taskbar/linux.rs` and `rune/src/taskbar/linux_tests.rs`
for saturating counts, invalid ranks, progress priority and clamping.
Normalize raw progress before equality comparisons. Native permissions,
delivery, identity, dispatch, D-Bus and other shell services remain open.

## Registration and live tuning

Use `collect_parts` with explicit module parts and `merge_parts` with name
and join callbacks. Keep a `Knobs.new()` per window. Use `change` for single
steps or `checkpoint` before repeated `set` calls. Six tests compare
`rune-register/src/{lib,tests}.rs` and `rune-knobs/src/{lib,state,tests}.rs`
for module order, first matches, footer placement, finite bounds, snapping,
undo and redo branches, sparse keep and revert. Additional checks cover
window isolation and the 100-entry history limit. Linker discovery, scene
and window wiring, panel UI, disabled builds, presets, group reset and
disk persistence remain open.

## Scripting and hot reload

Feed normalized paths and monotonic milliseconds to `ScriptDebounce.notify`.
On `take_due`, snapshot sources and pass a stable content revision to
`ScriptWatch.begin_save` and `finish_save`. Supply diagnostics and a
transactional swap callback to `poll`. Five tests compare
`rune-psychoscript/src/{watch,watch_tests,lifecycle,reload_tests}.rs`
for extension filtering, 40 ms quiet time and 500 ms cap, prewarming,
supersession, deduplication, retry, retained live revision on rejection,
redraw and bounded diagnostics. The host owns snapshots and rollback.
Filesystem watching, worker scheduling, compiler, VM, bindings, render
validation, state transfer, dylib compatibility and timing remain open.

## Reproduce

From the SaltyUI checkout, the grouped run passed 22 of 22 with no skips
or refusals. The four new modules map to a broad check, so the checker
uses an isolated copy of just those modules and tests with the same
workspace, compiler wrapper, lint configuration and a minimal package
without native dependencies. The following assumes the reserved team
directory under `parity-050` and Bash.

~~~bash
export PATH="$PWD/build:$PATH" BLOOD_JOBS=1
limit=../SaltyUI-references/parity-050/limited
files=(persistence_recovery registration_live_tuning system_notifications_shell scripting_hot_reload)
paths=()
tests=()
for name in "${files[@]}"; do
    paths+=("src/$name.blood" "tests/${name}_tests.blood")
    tests+=("tests/${name}_tests.blood")
done
"$limit" ./blood.sh test "${tests[@]}"
python -B tools/reference_space.py --reserve-mb 25
d=../SaltyUI-references/parity-050/team8
mkdir -p "$d"/{src,tests}
cp workspace.blood blood.sh .envrc blood-lint.json "$d"
echo 'Package { name: "salty", version: "0.5.0" }' >"$d/package.blood"
cp --parents "${paths[@]}" "$d"
for mode in plan run; do
    "$limit" python -B tools/check_changed.py --root "$d" --jobs 1 --"$mode" --brief --paths "${paths[@]}"
done
~~~

Isolated result was 3/3 checks passed, including 22/22 tests.

[Combined check, lint and test results](rune-parity.md#parallel-model-comparisons) cover the integrated sources.
