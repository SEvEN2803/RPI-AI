"""Pipeline: Knopf → Aufnahme → STT → LLM → TTS → Lautsprecher."""
import threading
import time
from pathlib import Path

from app import audio_io, llm, stt, tts


class Pipeline:
    def __init__(self) -> None:
        self.state = "idle"  # idle | recording | processing | speaking
        self.last_reply = ""
        self.last_user_text = ""
        self._lock = threading.Lock()
        self._conversation_lock = threading.Lock()
        self._rec = audio_io.Recorder()
        self.history: list[dict] = []

    # ------------------------------------------------------------ Knopf
    def press(self) -> None:
        with self._lock:
            if self.state == "speaking":
                audio_io.stop_playback()
                self.state = "idle"
            if self.state != "idle":
                return
            try:
                self._rec.start()
            except Exception as e:
                print(f"[Pipeline] Aufnahme nicht möglich: {e}")
                return
            self.state = "recording"
            audio_io.beep(880, 90)

    def release(self) -> None:
        with self._lock:
            if self.state != "recording":
                return
            wav = self._rec.stop()
            self.state = "processing"
        if not wav:
            with self._lock:
                self.state = "idle"
            audio_io.beep(330, 120)
            return
        threading.Thread(target=self._process_wav, args=(wav,), daemon=True).start()

    # ------------------------------------------------------------ Verarbeitung
    def _process_wav(self, wav: str) -> None:
        try:
            text = stt.transcribe(wav)
            if not text:
                self.last_reply = ""
                audio_io.beep(330, 140)  # nichts verstanden
                return
            self.last_user_text = text
            print(f"[Pipeline] Erkannt: {text}")
            reply = self._ask_llm(text, speak_hint=True)
            self._speak(reply)
        finally:
            Path(wav).unlink(missing_ok=True)
            with self._lock:
                if self.state in ("processing", "speaking"):
                    self.state = "idle"

    def _speak(self, reply: str) -> None:
        if not reply:
            return
        audio_file = tts.synthesize(reply)
        if not audio_file:
            return
        try:
            with self._lock:
                self.state = "speaking"
            audio_io.play_wav(audio_file, block=True)
            audio_io.beep(660, 70)
        finally:
            Path(audio_file).unlink(missing_ok=True)
            with self._lock:
                if self.state == "speaking":
                    self.state = "idle"

    # ------------------------------------------------------------ Web-UI
    def ask(self, text: str) -> str:
        """Textfrage aus der Web-UI (ohne automatische Sprachausgabe)."""
        reply = self._ask_llm(text, speak_hint=False)
        self.last_reply = reply
        return reply

    def _ask_llm(self, text: str, speak_hint: bool) -> str:
        # Keep the short conversation history consistent when web and GPIO are used together.
        with self._conversation_lock:
            self.history.append({"role": "user", "content": text})
            self.history = self.history[-14:]
            try:
                reply = llm.generate(self.history)
            except Exception as e:
                reply = f"Interner Fehler: {e}"
            self.history.append({"role": "assistant", "content": reply})
            self.history = self.history[-14:]
        self.last_reply = reply
        print(f"[Pipeline] Antwort: {reply[:120]}…")
        return reply

    def clear_history(self) -> None:
        with self._conversation_lock:
            self.history.clear()
        self.last_reply = ""
        self.last_user_text = ""

    def speak_text(self, text: str) -> bool:
        """Liest einen Text über den Pi-Lautsprecher vor und räumt die WAV-Datei auf."""
        audio_file = tts.synthesize(text)
        if not audio_file:
            return False
        try:
            audio_io.play_wav(audio_file, block=True)
            return True
        finally:
            Path(audio_file).unlink(missing_ok=True)

    def status(self) -> dict:
        return {
            "state": self.state,
            "last_reply": self.last_reply,
            "last_user_text": self.last_user_text,
        }


# Globale Singleton-Instanz
pipeline = Pipeline()
