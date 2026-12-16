"""Roter Knopf am GPIO (gpiozero). Modus: halten = sprechen."""
import queue
import threading

from config import CFG, is_pi


class ButtonHandler:
    """Verdrahtet den GPIO-Taster an die Pipeline-Callbacks.

    Auf einem Nicht-Pi (Dev/Preview) oder ohne gpiozero wird der Knopf
    deaktiviert – die Web-UI bietet dann einen virtuellen Taster.
    """

    def __init__(self, on_press, on_release) -> None:
        self._on_press = on_press
        self._on_release = on_release
        self.available = False
        self.detail = "nicht aktiv"
        self._btn = None
        self._events: queue.Queue[str | None] = queue.Queue()
        self._worker: threading.Thread | None = None
        if not CFG["button_enabled"]:
            self.detail = "deaktiviert (.env)"
            return
        if not is_pi():
            self.detail = "Web-UI (kein Pi erkannt)"
            return
        try:
            from gpiozero import Button

            self._btn = Button(CFG["gpio_pin"], pull_up=True, bounce_time=0.03)
            self._btn.when_pressed = self._press
            self._btn.when_released = self._release
            self._worker = threading.Thread(target=self._run_events, daemon=True)
            self._worker.start()
            self.available = True
            self.detail = f"GPIO{CFG['gpio_pin']}"
        except Exception as e:
            self.detail = f"Fehler: {e}"

    def _press(self) -> None:
        self._events.put("press")

    def _release(self) -> None:
        self._events.put("release")

    def _run_events(self) -> None:
        while True:
            event = self._events.get()
            if event is None:
                return
            try:
                (self._on_press if event == "press" else self._on_release)()
            except Exception as e:
                print(f"[Button] Callback-Fehler: {e}")

    def close(self) -> None:
        try:
            if self._btn:
                self._btn.close()
        except Exception:
            pass
        if self._worker:
            self._events.put(None)
            self._worker.join(timeout=2)
