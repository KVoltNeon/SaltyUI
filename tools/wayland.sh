#!/usr/bin/env bash
# Run inside a throwaway Xvfb display. The X11 backend gives Weston a virtual
# input seat. A seatless compositor triggers gdk_seat_get_keyboard in GTK 3.
set -euo pipefail
export XDG_RUNTIME_DIR="$(mktemp -d)"
export WAYLAND_DISPLAY=salty-ui-test
weston --backend=x11-backend.so --socket="$WAYLAND_DISPLAY" --idle-time=0 \
  --scale=2 --width=960 --height=540 > build/weston.log 2>&1 &
compositor=$!
trap 'kill "$compositor" 2>/dev/null || true; cat build/weston.log' EXIT
for _ in {1..100}; do
    if test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY"; then break; fi
    kill -0 "$compositor"
    sleep 0.1
done
test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY"
export GDK_BACKEND=wayland
export G_DEBUG=fatal-criticals
timeout 20s ./build/probe
timeout 20s ./build/scale2
timeout 20s ./build/fairness
