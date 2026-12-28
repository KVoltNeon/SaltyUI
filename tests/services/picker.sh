#!/usr/bin/env bash
# Linux: xvfb-run -a dbus-run-session -- bash tests/services/picker.sh
# macOS: bash tests/services/picker.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p build
case "$(uname -s)" in
  Linux)
    # shellcheck disable=SC2046
    clang tests/services/picker_atk.c -o build/picker-atk \
      $(pkg-config --cflags --libs gtk+-3.0 atk pangocairo) -lm
    ./build/picker-atk
    ;;
  Darwin)
    clang -fobjc-arc tests/services/picker_appkit.m -o build/picker-appkit \
      -lobjc -framework Cocoa -framework CoreGraphics -framework CoreText -framework QuartzCore
    ./build/picker-appkit
    ;;
  *) echo "Picker native probe requires Linux or macOS" >&2; exit 2 ;;
esac
