#!/usr/bin/env bash
# Einrichtung auf dem Raspberry Pi (Raspberry Pi OS 64-bit, Bookworm empfohlen)
# Aufruf:  ./setup_pi.sh [--with-ollama]
set -euo pipefail
cd "$(dirname "$0")"

if [ "$(id -u)" -eq 0 ]; then
  echo "Bitte ohne sudo als normaler Pi-Benutzer starten; das Skript fragt sudo bei Bedarf selbst ab."
  exit 1
fi
if [ "$(getconf LONG_BIT)" != "64" ]; then
  echo "Dieses Setup benötigt ein 64-Bit-Betriebssystem (getconf LONG_BIT meldet $(getconf LONG_BIT))."
  exit 1
fi

echo "== 1/6 Systempakete =="
sudo apt-get update
sudo apt-get install -y python3-venv python3-pip python3-gpiozero python3-lgpio alsa-utils espeak-ng ffmpeg unzip curl

echo "== 2/6 Python-Umgebung =="
python3 -m venv --system-site-packages venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

echo "== 3/6 Piper (Sprachausgabe, lokal) =="
./venv/bin/pip install piper-tts || echo "Hinweis: piper-tts nicht installierbar – prüfe README (Alternativpaket piper1-gpl)"
mkdir -p models
PIPER_MODEL="models/de_DE-thorsten-medium.onnx"
PIPER_CONFIG="${PIPER_MODEL}.json"
if [ ! -s "$PIPER_MODEL" ] || [ ! -s "$PIPER_CONFIG" ]; then
  echo "Lade deutsche Stimme herunter (Piper, Thorsten medium) …"
  tmp_model="${PIPER_MODEL}.download"
  tmp_config="${PIPER_CONFIG}.download"
  rm -f "$tmp_model" "$tmp_config"
  voice_url="https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/medium"
  if curl --retry 3 --retry-delay 2 -L --fail -o "$tmp_model" \
      "${voice_url}/de_DE-thorsten-medium.onnx" \
      && curl --retry 3 --retry-delay 2 -L --fail -o "$tmp_config" \
      "${voice_url}/de_DE-thorsten-medium.onnx.json"; then
    mv "$tmp_model" "$PIPER_MODEL"
    mv "$tmp_config" "$PIPER_CONFIG"
  else
    rm -f "$tmp_model" "$tmp_config"
    echo "Piper-Stimme konnte nicht geladen werden. Prüfe die Internetverbindung und starte ./setup_pi.sh erneut."
    exit 1
  fi
fi

echo "== 4/6 Vosk (Offline-Transkription als Fallback, optional) =="
if [ ! -d models/vosk-model-small-de-0.15 ]; then
  curl -L --fail -o /tmp/vosk.zip "https://alphacephei.com/vosk/models/vosk-model-small-de-0.15.zip" || true
  if [ -f /tmp/vosk.zip ]; then
    unzip -q -o /tmp/vosk.zip -d models || true
    rm -f /tmp/vosk.zip
  fi
fi

if [ "${1:-}" = "--with-ollama" ]; then
  echo "== 5/6 Ollama (lokal LLM als Fallback) =="
  curl -fsSL https://ollama.com/install.sh | sh
  ollama pull qwen3.5:0.8b || ollama pull qwen3:1.7b || echo "Modell-Pull schlug fehl – siehe README"
else
  echo "== 5/6 Ollama übersprungen (mit --with-ollama nachrüstbar) =="
fi

echo "== 6/6 .env + systemd =="
if [ ! -f .env ]; then
  cp .env.example .env
  echo "→ .env angelegt! Jetzt ausfüllen (GROQ_API_KEY etc.) und danach neu starten."
fi
if [ -d /etc/systemd/system ] && [ "$(id -u)" != "0" ]; then
  sed -e "s|__DIR__|$PWD|g" -e "s|__USER__|$(whoami)|g" \
      systemd/voice-assistant.service | sudo tee /etc/systemd/system/voice-assistant.service >/dev/null
  sudo systemctl daemon-reload
  sudo systemctl enable voice-assistant
  echo "systemd-Dienst installiert. Start mit:  sudo systemctl start voice-assistant"
fi

echo
echo "Fertig! Nächste Schritte:"
echo "  1. .env ausfüllen (GROQ_API_KEY, ggf. Keep/Teams/Google) – siehe README"
echo "  2. ./run.sh  (oder systemd-Dienst starten)"
echo "  3. Web-UI öffnen: http://<pi-ip>:8000"
