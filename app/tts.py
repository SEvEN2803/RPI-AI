"""Text → Sprache: Piper (lokal, deutsch) mit espeak-ng-Fallback."""
import os
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from config import CFG

MAX_CHUNK = 400  # Zeichen pro Synthese-Schritt


def synthesize(text: str) -> str | None:
    """Liefert den Pfad einer WAV-Datei oder None."""
    text = " ".join((text or "").split())
    if not text:
        return None
    chunks = _split(text, MAX_CHUNK)
    files = []
    for c in chunks:
        f = _piper(c) or _espeak(c)
        if f:
            files.append(f)
    if not files:
        return None
    if len(files) == 1:
        return files[0]
    out = _concat_wavs(files)
    for f in files:
        Path(f).unlink(missing_ok=True)
    return out


def _split(text: str, max_len: int) -> list[str]:
    """Teilt Text an Satz-/Wortgrenzen; auch lange Einzelsätze bleiben begrenzt."""
    max_len = max(1, max_len)
    if len(text) <= max_len:
        return [text]
    parts: list[str] = []
    current = ""
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        if len(sentence) > max_len:
            if current:
                parts.append(current)
                current = ""
            words = sentence.split()
            fragment = ""
            for word in words:
                # Preserve unusually long unbroken tokens without exceeding the limit.
                while len(word) > max_len:
                    if fragment:
                        parts.append(fragment)
                        fragment = ""
                    parts.append(word[:max_len])
                    word = word[max_len:]
                candidate = f"{fragment} {word}".strip()
                if len(candidate) > max_len and fragment:
                    parts.append(fragment)
                    fragment = word
                else:
                    fragment = candidate
            if fragment:
                current = fragment
            continue
        candidate = f"{current} {sentence}".strip()
        if len(candidate) > max_len and current:
            parts.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        parts.append(current)
    return [part for part in parts if part]


def _piper(text: str) -> str | None:
    model = CFG["piper_model"]
    if not shutil.which(CFG["piper_bin"]) or not Path(model).exists():
        return None
    fd, out = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        subprocess.run(
            [CFG["piper_bin"], "-m", model, "-f", out],
            input=text.encode("utf-8"),
            check=True, timeout=180,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return out if Path(out).stat().st_size > 44 else None
    except Exception as e:
        print(f"[TTS] Piper fehlgeschlagen: {e}")
        Path(out).unlink(missing_ok=True)
        return None


def _espeak(text: str) -> str | None:
    if not CFG["espeak_fallback"] or not shutil.which("espeak-ng"):
        return None
    fd, out = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        subprocess.run(
            ["espeak-ng", "-v", "de", "-s", "165", "-w", out, text],
            check=True, timeout=60, capture_output=True,
        )
        return out if Path(out).exists() else None
    except Exception as e:
        print(f"[TTS] espeak-ng fehlgeschlagen: {e}")
        Path(out).unlink(missing_ok=True)
        return None


def _concat_wavs(paths: list[str]) -> str | None:
    try:
        first = wave.open(paths[0], "rb")
        params = first.getframes()
        first.close()
        fd, out = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        with wave.open(out, "wb") as w:
            ref = wave.open(paths[0], "rb")
            w.setparams(ref.getparams())
            ref.close()
            for p in paths:
                with wave.open(p, "rb") as r:
                    w.writeframes(r.readframes(r.getnframes()))
        return out
    except Exception as e:
        print(f"[TTS] Zusammenführen fehlgeschlagen: {e}")
        return None


def available() -> str:
    """Kurzstatus für die Web-UI."""
    if shutil.which(CFG["piper_bin"]) and Path(CFG["piper_model"]).exists():
        return "Piper"
    if shutil.which("espeak-ng"):
        return "espeak-ng"
    return "–"
