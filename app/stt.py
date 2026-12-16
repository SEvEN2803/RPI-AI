"""Sprache → Text: Groq-Whisper (Cloud) mit Vosk-Fallback (offline)."""
import shutil
import subprocess
import tempfile
import os
from pathlib import Path

from config import CFG

_vosk_model = None  # lazy geladen


def transcribe(wav_path: str) -> str:
    """Liefert den transkribierten Text (leerer String = keine/zu leise Sprache)."""
    text = ""
    if CFG["groq_api_key"]:
        text = _groq(wav_path)
    if text is None:  # Cloud fehlgeschlagen → Fallback
        text = _vosk(wav_path)
    return (text or "").strip()


def _groq(path: str) -> str | None:
    import requests

    try:
        with open(path, "rb") as f:
            r = requests.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": f"Bearer {CFG['groq_api_key']}"},
                files={"file": ("audio.wav", f, "audio/wav")},
                data={"model": CFG["stt_model"], "response_format": "text"},
                timeout=60,
            )
        r.raise_for_status()
        return r.text
    except Exception as e:
        print(f"[STT] Groq fehlgeschlagen ({e}) – versuche lokalen Fallback")
        return None


def _vosk(path: str) -> str | None:
    global _vosk_model
    try:
        from vosk import KaldiRecognizer, Model
    except ImportError:
        print("[STT] Weder Groq-Key noch vosk installiert.")
        return None
    model_dir = Path(CFG["vosk_model"])
    if _vosk_model is None:
        if not model_dir.exists():
            print(f"[STT] Vosk-Modell fehlt: {model_dir} (siehe setup_pi.sh)")
            return None
        _vosk_model = Model(str(model_dir))
    try:
        import wave as wv

        with wv.open(path, "rb") as w:
            rec = KaldiRecognizer(_vosk_model, w.getframerate())
            rec.SetWords(False)
            while True:
                chunk = w.readframes(4000)
                if not chunk:
                    break
                rec.AcceptWaveform(chunk)
        import json

        result = json.loads(rec.FinalResult())
        return result.get("text", "")
    except Exception as e:
        print(f"[STT] Vosk fehlgeschlagen: {e}")
        return None


def transcribe_upload(data: bytes, filename: str) -> str:
    """Für die Web-UI: Browser-Audio (webm/ogg/wav/mp3) transkribieren."""
    suffix = Path(filename or "audio.webm").suffix or ".webm"
    if suffix.lower() != ".wav" and shutil.which("ffmpeg"):
        # Browser-Audio nach WAV 16 kHz Mono konvertieren
        fd_in, in_path = tempfile.mkstemp(suffix=suffix)
        fd_out, out_path = tempfile.mkstemp(suffix=".wav")
        os.close(fd_in)
        os.close(fd_out)
        try:
            Path(in_path).write_bytes(data)
            subprocess.run(
                ["ffmpeg", "-y", "-i", in_path, "-ar", "16000", "-ac", "1", out_path],
                check=True, capture_output=True, timeout=30,
            )
            return transcribe(out_path)
        except Exception as e:
            print(f"[STT] ffmpeg-Konvertierung fehlgeschlagen: {e}")
            return ""
        finally:
            Path(in_path).unlink(missing_ok=True)
            Path(out_path).unlink(missing_ok=True)
    # WAV direkt oder ohne ffmpeg: an Groq senden (akzeptiert webm/ogg/mp3/wav)
    fd, tmp = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    try:
        Path(tmp).write_bytes(data)
        if CFG["groq_api_key"]:
            return _groq(tmp) or ""
        return _vosk(tmp) or ""
    finally:
        Path(tmp).unlink(missing_ok=True)
