"""FastAPI-Server: Web-UI, Chat-API, virtueller Knopf, GPIO-Knopf."""
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import CFG
from app import button as button_mod
from app import llm, stt, tts
from app.pipeline import pipeline

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
button_handler: button_mod.ButtonHandler | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global button_handler
    button_handler = button_mod.ButtonHandler(pipeline.press, pipeline.release)
    print(f"[Button] {button_handler.detail}")
    if not (CFG["web_username"] and CFG["web_password"]):
        print("[Security] Web-Login ist deaktiviert. Nur in einem vertrauenswürdigen Heimnetz betreiben.")
    print(f"[LLM]    {llm.backend_status()}")
    print(f"[TTS]    {tts.available()}")
    yield
    if button_handler:
        button_handler.close()


app = FastAPI(title=CFG["app_name"], lifespan=lifespan, docs_url=None, redoc_url=None)


@app.middleware("http")
async def optional_basic_auth(request, call_next):
    """Optional LAN password; configure both WEB_USERNAME and WEB_PASSWORD to enable."""
    username, password = CFG["web_username"], CFG["web_password"]
    if username and password:
        auth = request.headers.get("authorization", "")
        try:
            scheme, credentials = auth.split(" ", 1)
            import base64
            decoded = base64.b64decode(credentials, validate=True).decode("utf-8")
            supplied_user, supplied_pass = decoded.split(":", 1)
        except (ValueError, UnicodeDecodeError):
            supplied_user, supplied_pass, scheme = "", "", ""
        if (
            scheme.lower() != "basic"
            or not secrets.compare_digest(supplied_user.encode("utf-8"), username.encode("utf-8"))
            or not secrets.compare_digest(supplied_pass.encode("utf-8"), password.encode("utf-8"))
        ):
            return Response(
                content="Anmeldung erforderlich", status_code=401,
                headers={"WWW-Authenticate": 'Basic realm="Pi Assistent", charset="UTF-8"'},
            )
    return await call_next(request)


class ChatIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    source: str = "web"


class TtsIn(BaseModel):
    text: str = Field(max_length=4000)


# ------------------------------------------------------------------ Web-UI
@app.get("/")
async def index():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/sw.js")
async def service_worker():
    return FileResponse(WEB_DIR / "sw.js", media_type="application/javascript")


@app.get("/manifest.webmanifest")
async def webmanifest():
    return FileResponse(WEB_DIR / "manifest.webmanifest", media_type="application/manifest+json")


# ------------------------------------------------------------------ API
@app.get("/api/status")
def status():
    pstat = pipeline.status()
    return {
        "app": CFG["app_name"],
        "state": pstat["state"],
        "button": button_handler.detail if button_handler else "–",
        "button_available": bool(button_handler and button_handler.available),
        "llm": llm.backend_status(),
        "stt": "Groq Whisper" if CFG["groq_api_key"] else ("Vosk" if Path(CFG["vosk_model"]).exists() else "–"),
        "tts": tts.available(),
        "style": CFG["answer_style"],
        "auth_enabled": bool(CFG["web_username"] and CFG["web_password"]),
        "integrations": {
            "calendar": Path(CFG["google_credentials_file"]).exists() and Path(CFG["google_token_file"]).exists(),
            "keep": bool(CFG["keep_email"] and CFG["keep_master_token"]),
            "teams": bool(CFG["azure_client_id"] and Path(CFG["teams_token_file"]).exists()),
            "webuntis": bool(CFG["webuntis_server"] and CFG["webuntis_school"] and CFG["webuntis_username"] and CFG["webuntis_password"]),
        },
        "last_reply": pstat["last_reply"],
    }


@app.post("/api/chat")
def chat(body: ChatIn):
    text = (body.text or "").strip()
    if not text:
        return JSONResponse({"error": "Leere Nachricht"}, status_code=400)
    reply = pipeline.ask(text)
    return {"reply": reply, "state": pipeline.status()["state"]}


@app.post("/api/chat/clear")
def clear_chat():
    pipeline.clear_history()
    return {"ok": True}


@app.post("/api/stt")
def api_stt(file: UploadFile = File(...)):
    data = file.file.read(25 * 1024 * 1024 + 1)
    if len(data) > 25 * 1024 * 1024:
        return JSONResponse({"text": "", "error": "Audiodatei ist größer als 25 MB"}, status_code=413)
    if not data:
        return JSONResponse({"text": "", "error": "Leere Audiodatei"}, status_code=400)
    try:
        text = stt.transcribe_upload(data, file.filename or "audio.webm")
    except Exception as e:
        return JSONResponse({"text": "", "error": str(e)}, status_code=500)
    return {"text": text}


@app.post("/api/tts")
def api_tts(body: TtsIn):
    path = tts.synthesize(body.text or "")
    if not path:
        return JSONResponse({"error": "TTS nicht verfügbar"}, status_code=501)
    try:
        audio = Path(path).read_bytes()
        return Response(content=audio, media_type="audio/wav")
    finally:
        Path(path).unlink(missing_ok=True)


@app.post("/api/speak")
def api_speak(body: TtsIn):
    """Antwort über den Lautsprecher des Pi vorlesen (z. B. nach Sprachfrage)."""
    ok = pipeline.speak_text(body.text or "")
    if not ok:
        return JSONResponse({"error": "TTS nicht verfügbar"}, status_code=501)
    return {"ok": True}


@app.post("/api/button/{action}")
def api_button(action: str):
    """Virtueller Knopf (press/release) – Test ohne GPIO."""
    if action == "press":
        pipeline.press()
    elif action == "release":
        pipeline.release()
    else:
        return JSONResponse({"error": "unbekannt"}, status_code=400)
    return {"state": pipeline.status()["state"]}


# Statische Dateien (CSS/JS) – nach den API-Routen mounten
app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


def main():
    import uvicorn

    uvicorn.run("app.main:app", host=CFG["web_host"], port=CFG["web_port"], log_level="info")


if __name__ == "__main__":
    main()
