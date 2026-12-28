#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
node mobile/build.mjs ios-arm64
node mobile/build.mjs ios-sim-arm64
out=mobile/out/ios-sim-arm64
app="$out/Lights.app"
mkdir -p "$app"
cp mobile/ios/Info.plist "$app/Info.plist"
xcrun --sdk iphonesimulator clang -target arm64-apple-ios17.4-simulator \
  -isysroot "$(xcrun --sdk iphonesimulator --show-sdk-path)" \
  -fobjc-arc -Wall -I mobile mobile/ios/main.m "$out/liblights.a" \
  -framework UIKit -framework CoreGraphics -framework Foundation -o "$app/Lights"
plutil -lint "$app/Info.plist"
codesign --force --sign - "$app"
codesign --verify "$app"
file "$app/Lights"
if [[ "${CI:-}" == true || "${SALTY_IOS_SMOKE:-}" == 1 ]]; then
  python3 mobile/ios/smoke.py "$app"
fi
