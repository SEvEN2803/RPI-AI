"""Google Kalender (offizielle API, OAuth)."""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from config import CFG

SCOPES = ["https://www.googleapis.com/auth/calendar"]

_service = None
_service_checked = False

SETUP_HINT = (
    "Google Kalender ist noch nicht eingerichtet: braucht "
    "credentials/client_secret.json (OAuth-Client) und credentials/token.json "
    "(Token holen mit scripts/get_google_token.py) – siehe README."
)


def _get_service():
    global _service, _service_checked
    if _service_checked:
        return _service
    _service_checked = True
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except ImportError:
        print("[Kalender] google-api-python-client nicht installiert")
        return None
    tok_path = Path(CFG["google_token_file"])
    cred_path = Path(CFG["google_credentials_file"])
    if not tok_path.exists() or not cred_path.exists():
        return None
    try:
        creds = Credentials.from_authorized_user_file(str(tok_path), SCOPES)
        if not creds.valid and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            tok_path.write_text(creds.to_json())
        _service = build("calendar", "v3", credentials=creds, cache_discovery=False)
    except Exception as e:
        print(f"[Kalender] Auth fehlgeschlagen: {e}")
        return None
    return _service


def _local_iso(value: str) -> str:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.astimezone()
    return dt.isoformat()


def _fmt_event(ev: dict) -> str:
    start = ev.get("start", {})
    raw = start.get("dateTime") or start.get("date") or ""
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if start.get("date"):  # Ganztägig
            when = dt.strftime("%d.%m.%Y (ganztägig)")
        else:
            when = dt.strftime("%d.%m.%Y %H:%M")
    except Exception:
        when = raw
    loc = f" – {ev['location']}" if ev.get("location") else ""
    return f"{when} | {ev.get('title') or ev.get('summary', '(ohne Titel)')}{loc}"


def run(args: dict) -> str:
    svc = _get_service()
    if not svc:
        return SETUP_HINT

    action = args.get("action", "today")
    now = datetime.now().astimezone()
    days = int(args.get("days", 7))

    try:
        if action == "create":
            title = args.get("title") or args.get("query") or "Termin"
            start = args.get("start")
            end = args.get("end")
            if not start:
                s = datetime.now().astimezone().replace(hour=10, minute=0, second=0, microsecond=0) + timedelta(days=1)
                start = s.isoformat()
                end = (s + timedelta(hours=1)).isoformat()
            body = {
                "summary": title,
                "description": args.get("description", ""),
                "start": {"dateTime": _local_iso(start)},
                "end": {"dateTime": _local_iso(end or start)},
            }
            created = svc.events().insert(calendarId="primary", body=body).execute()
            return f"Termin angelegt: {_fmt_event(created)}"

        if action == "search":
            q = args.get("query") or ""
            res = svc.events().list(
                calendarId="primary", q=q, maxResults=10, singleEvents=True,
                orderBy="startTime", timeMin=now.isoformat(),
            ).execute()
            events = res.get("items", [])
            if not events:
                return f"Keine Kalendereinträge gefunden für „{q}“."
            return "Kalender-Treffer:\n" + "\n".join(f"- {_fmt_event(e)}" for e in events)

        if action == "next":
            time_max = (now + timedelta(days=max(days, 1))).isoformat()
        elif action == "range":
            time_max = (now + timedelta(days=max(days, 1))).isoformat()
        else:  # today
            end_of_day = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            time_max = end_of_day.isoformat()

        res = svc.events().list(
            calendarId="primary", maxResults=15, singleEvents=True,
            orderBy="startTime", timeMin=now.isoformat(), timeMax=time_max,
        ).execute()
        events = [e for e in res.get("items", [])]
        if not events:
            return "Heute keine Termine." if action == "today" else "Keine Termine im Zeitraum."
        label = "Heute" if action == "today" else f"Nächste {days} Tage"
        return f"{label}:\n" + "\n".join(f"- {_fmt_event(e)}" for e in events)
    except Exception as e:
        return f"Kalender-Fehler: {e}"
