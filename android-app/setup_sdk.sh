#!/usr/bin/env bash
# Lädt die Android-Toolchain NUR dann herunter, wenn die APK neu gebaut
# werden muss (~700 MB, danach mit ./build_apk.sh verbrauchen und wieder
# löschen, falls Speicher knapp ist).
set -euo pipefail
cd "$(dirname "$0")"
SDK="${ANDROID_SDK_ROOT:-$HOME/android-sdk}"
mkdir -p "$SDK"
cd "$SDK"

if [ ! -x cmdline-tools/latest/bin/sdkmanager ]; then
  part=$(curl -s https://dl.google.com/android/repository/repository2-3.xml \
    | grep -o 'commandlinetools-linux-[0-9]*_latest\.zip' | head -1)
  echo "Lade cmdline-tools ($part) …"
  curl -sS -o cmdtools.zip "https://dl.google.com/android/repository/$part"
  rm -rf tmp && mkdir tmp
  python3 -m zipfile -e cmdtools.zip tmp/
  mkdir -p cmdline-tools/latest
  if [ -d tmp/cmdline-tools ]; then mv tmp/cmdline-tools/* cmdline-tools/latest/; else mv tmp/* cmdline-tools/latest/; fi
  rm -rf tmp cmdtools.zip
  chmod +x cmdline-tools/latest/bin/*
fi

echo "Installiere platform + build-tools …"
yes | cmdline-tools/latest/bin/sdkmanager --sdk_root="$SDK" \
  "platforms;android-34" "build-tools;34.0.0"

echo "Fertig. Jetzt:  ./build_apk.sh"
echo "(Danach Speicher sparen mit:  rm -rf $SDK ~/.android)"
