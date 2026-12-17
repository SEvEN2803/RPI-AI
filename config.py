"""Zentrale Konfiguration – liest .env aus dem Projekt-Root."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _load_dotenv(path: Path) -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv(path)
        return
    except ImportError:
        pass
    if path.exists():  # minimaler Fallback ohne python-dotenv
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv(ROOT / ".env")


def env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


def env_bool(key: str, default: bool = False) -> bool:
    v = os.environ.get(key, "").strip().lower()
    if v in ("1", "true", "yes", "on"):
        return True
    if v in ("0", "false", "no", "off"):
        return False
    return default


CFG = {
    # --- LLM (Cloud, kostenlos) ---
    "groq_api_key": env("GROQ_API_KEY"),
    "llm_model": env("GROQ_LLM_MODEL", "openai/gpt-oss-120b"),
    # --- STT ---
    "stt_model": env("GROQ_STT_MODEL", "whisper-large-v3-turbo"),
    "vosk_model": env("VOSK_MODEL_DIR", str(ROOT / "models" / "vosk-model-small-de-0.15")),
    # --- Lokaler LLM-Fallback ---
    "ollama_url": env("OLLAMA_URL", "http://127.0.0.1:11434"),
    "ollama_model": env("OLLAMA_MODEL", "qwen3.5:0.8b"),
    # --- TTS (lokal) ---
    "piper_bin": env("PIPER_BIN", "piper"),
    "piper_model": env("PIPER_MODEL", str(ROOT / "models" / "de_DE-thorsten-medium.onnx")),
    "espeak_fallback": env_bool("ESPEAK_FALLBACK", True),
    # --- Knopf (GPIO) ---
    "button_enabled": env_bool("BUTTON_ENABLED", True),
    "gpio_pin": int(env("GPIO_PIN", "17")),
    # --- Audio ---
    "audio_in_device": env("AUDIO_IN_DEVICE", "default"),
    "audio_out_cmd": env("AUDIO_OUT_CMD", ""),  # leer = auto (paplay/aplay)
    "audio_cues": env_bool("AUDIO_CUES", True),
    "max_record_sec": int(env("MAX_RECORD_SEC", "60")),
    # --- Web-UI ---
    "web_host": env("WEB_HOST", "0.0.0.0"),
    "web_port": int(env("WEB_PORT", "8000")),
    "web_username": env("WEB_USERNAME", ""),
    "web_password": env("WEB_PASSWORD", ""),
    # --- News (RSS, Österreich/Allgemein) ---
    "news_feeds": [
        u.strip()
        for u in env(
            "NEWS_FEEDS",
            "https://rss.orf.at/news.xml,"
            "https://www.derstandard.at/rss,"
            "https://rss.orf.at/oesterreich.xml",
        ).split(",")
        if u.strip()
    ],
    "weather_location": env("WEATHER_LOCATION", ""),
    "weather_timezone": env("WEATHER_TIMEZONE", "Europe/Vienna"),
    # --- Google Kalender ---
    "google_credentials_file": env("GOOGLE_CREDENTIALS_FILE", str(ROOT / "credentials" / "client_secret.json")),
    "google_token_file": env("GOOGLE_TOKEN_FILE", str(ROOT / "credentials" / "token.json")),
    # --- WebUntis ---
    "webuntis_server": env("WEBUNTIS_SERVER", ""),
    "webuntis_school": env("WEBUNTIS_SCHOOL", ""),
    "webuntis_username": env("WEBUNTIS_USERNAME", ""),
    "webuntis_password": env("WEBUNTIS_PASSWORD", ""),
    # --- Google Keep (inoffiziell) ---
    "keep_email": env("KEEP_EMAIL", ""),
    "keep_master_token": env("KEEP_MASTER_TOKEN", ""),
    # --- Microsoft Teams (Graph) ---
    "azure_client_id": env("AZURE_CLIENT_ID", ""),
    "azure_tenant": env("AZURE_TENANT_ID", "common"),
    "teams_token_file": env("TEAMS_TOKEN_FILE", str(ROOT / "credentials" / "teams_token.json")),
    "teams_team_id": env("TEAMS_TEAM_ID", ""),
    "teams_channel_id": env("TEAMS_CHANNEL_ID", ""),
    # --- Verhalten ---
    "answer_style": env("ANSWER_STYLE", "verbose"),  # verbose | short
    "app_name": env("APP_NAME", "Pi Sprachassistent"),
}


def is_pi() -> bool:
    try:
        return "Raspberry Pi" in Path("/proc/device-tree/model").read_text(errors="ignore")
    except Exception:
        return False
