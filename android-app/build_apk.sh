#!/usr/bin/env bash
# Baut die APK manuell (ohne Gradle) mit aapt2 + javac + d8 + apksigner.
# Voraussetzung: ANDROID_SDK_ROOT (Default: ~/android-sdk) mit
#   platforms;android-34  und  build-tools;34.0.0
set -euo pipefail
cd "$(dirname "$0")"

SDK="${ANDROID_SDK_ROOT:-$HOME/android-sdk}"
BT="$SDK/build-tools/34.0.0"
AJ="$SDK/platforms/android-34/android.jar"
[ -f "$AJ" ] || { echo "android.jar fehlt: $AJ"; exit 1; }
[ -x "$BT/aapt2" ] || { echo "build-tools fehlen: $BT"; exit 1; }

rm -rf build
mkdir -p build/classes build/dex

echo "[1/6] Ressourcen kompilieren (aapt2 compile)…"
"$BT/aapt2" compile --dir src/main/res -o build/res.zip

echo "[2/6] APK verlinken (aapt2 link)…"
"$BT/aapt2" link -o build/base.apk -I "$AJ" \
  --manifest src/main/AndroidManifest.xml \
  build/res.zip --auto-add-overlay \
  --min-sdk-version 24 --target-sdk-version 34

echo "[3/6] Java kompilieren…"
javac --release 11 -encoding UTF-8 -cp "$AJ" -d build/classes \
  $(find src/main/java -name '*.java')

echo "[4/6] DEX erzeugen (d8)…"
"$BT/d8" --release --lib "$AJ" --min-api 24 \
  --output build/dex $(find build/classes -name '*.class')

echo "[5/6] classes.dex einbetten + ausrichten…"
JAR="$(command -v jar || true)"
[ -n "$JAR" ] || JAR="$(ls /usr/lib/jvm/*/bin/jar 2>/dev/null | head -1)"
[ -n "$JAR" ] || { echo "jar-Binary nicht gefunden (JDK)"; exit 1; }
cp build/base.apk build/app.apk
"$JAR" -uf build/app.apk -C build/dex classes.dex
"$BT/zipalign" -f 4 build/app.apk build/app-aligned.apk

echo "[6/6] Signieren (Debug-Keystore)…"
if [ ! -f debug.keystore ]; then
  keytool -genkeypair -keystore debug.keystore \
    -storepass android -keypass android -alias androiddebugkey \
    -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=Android Debug,O=Android,C=US"
fi
"$BT/apksigner" sign --ks debug.keystore \
  --ks-pass pass:android --key-pass pass:android \
  --out build/rpi-voice-assistant.apk build/app-aligned.apk
"$BT/apksigner" verify build/rpi-voice-assistant.apk

echo
OUT_APK="$(cd .. && pwd)/android-app/rpi-voice-assistant.apk"
cp build/rpi-voice-assistant.apk "$OUT_APK"
echo "FERTIG: $OUT_APK"
ls -lh "$OUT_APK"
