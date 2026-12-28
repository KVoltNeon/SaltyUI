#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
test -n "$sdk" || { echo "Set ANDROID_HOME to the Android SDK." >&2; exit 1; }
if [[ -z "${ANDROID_NDK_HOME:-}" ]]; then
  ANDROID_NDK_HOME="$(find "$sdk/ndk" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)"
  export ANDROID_NDK_HOME
fi
tools="$(find "$sdk/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)"
jar="$(find "$sdk/platforms" -name android.jar | sort -V | tail -1)"
node mobile/build.mjs android-arm64
out="$PWD/mobile/out/android-arm64"
readelf --dyn-syms --wide "$out/liblights.so" > "$out/symbols.txt"
grep -F JNI_OnLoad "$out/symbols.txt"
grep -F sui_web_step "$out/symbols.txt"
mkdir -p "$out/lib/arm64-v8a" "$out/classes"
cp "$out/liblights.so" "$out/lib/arm64-v8a/"
javac -encoding UTF-8 -source 8 -target 8 -classpath "$jar" -d "$out/classes" mobile/android/Lights.java
javap -s -p "$out/classes/org/saltyui/lights/Lights.class" | grep -F '(Ljava/nio/ByteBuffer;IIIFFFFF)I'
"$tools/d8" --lib "$jar" --min-api 28 --output "$out" "$out"/classes/org/saltyui/lights/*.class
"$tools/aapt2" link -I "$jar" --manifest mobile/android/AndroidManifest.xml -o "$out/resources.apk"
(
  cd "$out"
  zip -q -0 resources.apk classes.dex lib/arm64-v8a/liblights.so
  "$tools/zipalign" -f -P 16 4 resources.apk aligned.apk
  # A single-use local debug identity. Never access user or distribution credentials.
  keydir="$(mktemp -d)"
  trap 'rm -f "$keydir/test.jks"; rmdir "$keydir"' EXIT
  keytool -genkeypair -keystore "$keydir/test.jks" -alias lights -keyalg RSA -keysize 2048 \
    -validity 30 -dname "CN=Local Lights Test" -storepass android -keypass android >/dev/null
  "$tools/apksigner" sign --ks "$keydir/test.jks" --ks-pass pass:android --out Lights.apk aligned.apk
  "$tools/apksigner" verify --verbose Lights.apk
)
