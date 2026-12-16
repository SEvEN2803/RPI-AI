"""Audio: Aufnahme per arecord (RAW → WAV), Wiedergabe, Signaltöne."""
import array
import math
import os
import shutil
import signal
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

from config import CFG

RATE = 16000  # Hz, Mono, S16_LE


def _trim_silence(raw: bytes, threshold: int = 500, keep_ms: int = 150) -> bytes:
    """Schneidet leise Ränder ab (einfacher Pegel-Threshold)."""
    samples = array.array("h")
    samples.frombytes(raw[: len(raw) - (len(raw) % 2)])
    n = len(samples)
    if n == 0:
        return b""
    peak = max(500, max(abs(s) for s in samples[::40]) if n > 40 else 500)
    thr = max(threshold, peak // 12)
    start, end = 0, n
    while start < n and abs(samples[start]) < thr:
        start += 1
    while end > start and abs(samples[end - 1]) < thr:
        end -= 1
    if start >= n:
        return b""
    margin = int(RATE * keep_ms / 1000)
    start = max(0, start - margin)
    end = min(n, end + margin)
    return samples[start:end].tobytes()


class Recorder:
    """Zeichnet per arecord auf, bis stop() aufgerufen wird."""

    def __init__(self) -> None:
        self._proc: subprocess.Popen | None = None
        self._raw_path: str | None = None

    @property
    def active(self) -> bool:
        return self._proc is not None

    def start(self) -> None:
        if self._proc:
            return
        if not shutil.which("arecord"):
            raise RuntimeError("arecord nicht gefunden (Paket 'alsa-utils' installieren)")
        fd, name = tempfile.mkstemp(suffix=".raw")
        os.close(fd)
        self._raw_path = name
        self._proc = subprocess.Popen(
            [
                "arecord", "-q",
                "-f", "S16_LE", "-r", str(RATE), "-c", "1",
                "-D", CFG["audio_in_device"],
                "-d", str(max(1, CFG["max_record_sec"])),
                "-t", "raw", name,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def stop(self) -> str | None:
        """Beendet Aufnahme, liefert WAV-Pfad (Trim + Konvertierung) oder None."""
        if not self._proc or not self._raw_path:
            return None
        self._proc.send_signal(signal.SIGINT)
        try:
            self._proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self._proc.kill()
            self._proc.wait()
        self._proc = None
        raw_path = Path(self._raw_path)
        self._raw_path = None
        try:
            data = raw_path.read_bytes() if raw_path.exists() else b""
            if len(data) < RATE:  # kürzer als 0,5 s → zu kurz
                return None
            trimmed = _trim_silence(data)
            if len(trimmed) < RATE // 2:
                return None
            wav_path = raw_path.with_suffix(".wav")
            with wave.open(str(wav_path), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                w.writeframes(trimmed)
            return str(wav_path)
        except Exception:
            return None
        finally:
            raw_path.unlink(missing_ok=True)


# ---------------------------------------------------------------- Wiedergabe
_play_proc: subprocess.Popen | None = None


def play_wav(path: str, block: bool = True) -> subprocess.Popen | None:
    """Spielt eine WAV-Datei ab (paplay oder aplay). Liefert den Prozess."""
    global _play_proc
    if not Path(path).exists():
        return None
    cmd = None
    if CFG["audio_out_cmd"]:
        cmd = CFG["audio_out_cmd"].format(file=path)
        proc = subprocess.Popen(cmd, shell=True)
    else:
        if shutil.which("paplay"):
            cmd = ["paplay", path]
        elif shutil.which("aplay"):
            cmd = ["aplay", "-q", path]
        else:
            return None
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    _play_proc = proc
    if block:
        try:
            proc.wait()
        finally:
            if _play_proc is proc:
                _play_proc = None
    return proc


def stop_playback() -> None:
    global _play_proc
    if _play_proc and _play_proc.poll() is None:
        _play_proc.terminate()
        try:
            _play_proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            _play_proc.kill()
    _play_proc = None


# ---------------------------------------------------------------- Signaltöne
def beep(freq: int = 880, ms: int = 90, vol: float = 0.22) -> None:
    """Kurzer Sinus-Ton als Rückmeldung (rein aus der stdlib erzeugt)."""
    if not CFG["audio_cues"]:
        return
    n = int(RATE * ms / 1000)
    fade = min(300, n // 4)
    buf = array.array("h")
    for i in range(n):
        v = vol * 32767 * math.sin(2 * math.pi * freq * i / RATE)
        if i < fade:
            v *= i / fade
        elif i > n - fade:
            v *= (n - i) / fade
        buf.append(int(v))
    fd, path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(buf.tobytes())
        play_wav(path, block=False)
    except Exception:
        pass
    finally:
        # kleine Verzögerung, damit die Datei nicht zu früh gelöscht wird
        try:
            if _play_proc and _play_proc.poll() is None:
                _play_proc.wait(timeout=2)
            Path(path).unlink(missing_ok=True)
        except Exception:
            pass
