# Desktop geometry, portals, hosted views and printing

Linux x86_64, BLOOD 0.0.27. Compared with the source and fixture expectations at
`rune_study` 4db55851f18452a370df9d319540199819501983. Paths below are under
Rune's `crates/`. No Rune build, desktop session, printer or external service was
used. All four rows remain open. Each test file exercises the matching module
under `src/` without host integration.

~~~sh
export PATH="$PWD/build:$PATH" BLOOD_JOBS=1
limit=../SaltyUI-references/parity-050/limited
for module in native_overlay_geometry unix_portals hosted_native_views open_share_print
do
    "$limit" ./blood.sh test "tests/${module}_tests.blood" || exit
done
~~~

## Native overlays

Use `anchor_probe_point` to select a monitor from the parent origin and logical
anchor. Pass the work area and current physical origin to
`rescale_desktop_popup_rect`, with logical width and height in the size point.
Apply `effective_shadow_insets` for transparency before
`expand_physical_rect_for_shadow`. Keep the logical card separate from the
padded surface.

Compared `rune-shell/src/popup/desktop_geometry.rs` and
`rune/src/popup/win32/geometry_tests.rs`. The 1.5x probe yields (-880,245).
At 2x the 200 by 120 card moves to (1520,800) inside 1920 by 1040, giving
parent-relative (-40,0). A 500 by 120 card under a 512 cap gains six pixels
on each side, producing 512 by 132. Also checked invalid work areas, oversized
cards, invalid scales and saturated origins. Initial flip/slide placement,
monitor notifications, native surfaces, pointer passthrough, focus and
dismissal ordering remain open.

## Other Unix hosts and portals

Pass Rune and Winit hints to `resolve_backend_preference`, then try
`unix_backend_attempts` in order until connected. An explicit choice disables
fallback. An unknown Rune hint masks Winit. Compared the branches in
`rune-window/src/unix/mod.rs` and feature gates in `rune-window/src/lib.rs`.
Wayland includes wayland-core. The window gate excludes macOS, iOS, Android
and Redox on Unix. FreeBSD can reach the Unix D-Bus transport gate in
`rune-dbus/src/lib.rs`. The client in `rune-host/src/platform/portal.rs`
requires Linux and dbus.

Build the request path with `portal_request_path`. Give `portal_owner_lost`
the reply owner and subsequent bus signal fields. Compared registry trimming,
watch eligibility, 16 ownership and 27 error cases in
`rune/src/platform/portal_tests.rs` and generic errors in
`rune-dbus/src/{error,wire_tests}.rs`. Portal and generic unavailable lists
have 13 and 11 names respectively. AccessDenied is generic only. Live host
builds, connections, token generation, sessions and cancellation remain open.

## Hosted native views and materials

Use `LinuxSlotMachine` for backing, mapping and occupancy decisions. Same-host
reuse preserves mapping. X11 can reparent while Wayland recreates. Give
`plan_wayland_slot` physical bounds and occluders. Cropped edges round
independently. Under placement disables input and bypasses occlusion until
degraded to Above. Compared `rune-shell/src/native_view/linux/{plan,wayland_plan}.rs`
with `rune/src/native_view/linux/{plan_tests,wayland_under_tests}.rs`.

Compared `rune-shell/src/system_material/mod.rs` and
`rune/src/system_material/{tests,cpu_tests}.rs`. `assign_material_views`
reserves exact owner matches before reuse. `cpu_material_update` rebuilds on
loss of transparency with mounted materials and skips the final unmount.
`material_sync_flag` releases synchronization after four static frames.
El mounting, native handles, focus delivery, destruction, X11 shapes and
stacking, other platforms, vibrancy, painting and transactions remain open.

## Open, share and print

Compared `rune-shell/src/print.rs` and `print_options_defaults_and_clamping`
in `rune/src/print/tests.rs`. Use `PrintOptions.new()` with builder methods
then read `printable_rect_points()` as a bottom-left PDF rectangle in points.
Legal landscape with top, right, bottom and left margins of 10, 20, 30 and
40 yields (40,30,948,572). Checks cover defaults, A4, custom dimension
sanitization, proportional margins retaining one point, control removal and
copy limits of 1 through 999. PDF encoding, rasterization, printer availability
and submission, opening paths and URLs, sharing, cancellation and handoff
remain open.

## Validation scope

All 20 targeted tests passed in the shared checkout using the loop above.
The counts in loop order were 3, 5, 7 and 5. The focused
`tools/check_changed.py --jobs 1 --run --brief --paths` run with those four
test paths stopped at workspace checking in unrelated Markdown and math
files. To separate those errors, the additional isolated check used
`--root build/team7-check` with the same package, workspace, native sources,
wrapper, lint configuration, tracked BLOOD sources, existing ANSI, chart,
clip timeline, diff, dock and node graph sources, and these four modules and
test files. This comparison covers pure decisions and geometry only.
The isolated run passed BLOOD check, lint and all 20 tests.

[Combined check, lint and test results](rune-parity.md#parallel-model-comparisons) cover the integrated sources.
