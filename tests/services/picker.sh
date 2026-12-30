#!/usr/bin/env bash
# Linux: xvfb-run -a dbus-run-session -- bash tests/services/picker.sh
# Linux without a display: bash tests/services/picker.sh --headless
# macOS: bash tests/services/picker.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p build
case "$(uname -s)" in
  Linux)
    for probe in font_linux image_linux ime_linux picker_atk; do
      if [[ ${1:-} == --headless && $probe == picker_atk ]]; then break; fi
      # shellcheck disable=SC2046
      clang "tests/services/$probe.c" -o "build/${probe//_/-}" \
        $(pkg-config --cflags --libs gtk+-3.0 atk pangocairo pangoft2 fontconfig harfbuzz freetype2) -lm
      "./build/${probe//_/-}"
    done
    ;;
  Darwin)
    clang -fobjc-arc tests/services/picker_appkit.m -o build/picker-appkit \
      -lobjc -framework Cocoa -framework CoreGraphics -framework CoreText -framework QuartzCore
    ./build/picker-appkit
    ;;
  *) echo "Picker native probe requires Linux or macOS" >&2; exit 2 ;;
esac
