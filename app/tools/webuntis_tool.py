"""Read-only timetable and substitution lookup via the WebUntis JSON-RPC API.

The school must allow API login with a direct WebUntis username/password.
Microsoft SSO-only accounts cannot be authenticated by this integration.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any
from urllib.parse import urlparse

from config import CFG


def _configuration_error() -> str | None:
    missing = [
        name for key, name in (
            ("webuntis_server", "WEBUNTIS_SERVER"),
            ("webuntis_school", "WEBUNTIS_SCHOOL"),
            ("webuntis_username", "WEBUNTIS_USERNAME"),
            ("webuntis_password", "WEBUNTIS_PASSWORD"),
        ) if not CFG.get(key)
    ]
    if missing:
        return "WebUntis ist noch nicht eingerichtet. In der .env fehlen: " + ", ".join(missing) + "."
    parsed = urlparse(CFG["webuntis_server"])
    if parsed.scheme != "https" or not parsed.hostname:
        return "WEBUNTIS_SERVER muss eine gültige HTTPS-Adresse sein, z. B. https://grg21oe.webuntis.com."
    return None


def _clean(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("name") or value.get("longName") or value.get("displayName") or "").strip()
    return str(value or "").strip()


def _names(data: dict, key: str) -> str:
    values = data.get(key, []) or []
    if not isinstance(values, (list, tuple)):
        values = [values]
    names = [_clean(value) for value in values]
    return ", ".join(name for name in names if name)


def _period_line(period: Any) -> str:
    data = getattr(period, "_data", {}) or {}
    try:
        start = period.start.strftime("%H:%M")
        end = period.end.strftime("%H:%M")
    except (AttributeError, TypeError, ValueError):
        start = str(data.get("startTime", ""))
        end = str(data.get("endTime", ""))
    subject = _names(data, "su") or _clean(data.get("activityType")) or "Unterricht"
    room = _names(data, "ro")
    teachers = _names(data, "te")
    status = str(data.get("code") or "").strip().lower()
    if status == "cancelled":
        subject = f"ENTFÄLLT: {subject}"
    elif status == "irregular":
        subject = f"Vertretung/Änderung: {subject}"
    info = _clean(data.get("info"))
    notes = _clean(data.get("substText")) or _clean(data.get("lstext"))
    details = [f"{start}–{end}: {subject}"]
    if room:
        details.append(f"Raum {room}")
    if teachers:
        details.append(f"Lehrkraft {teachers}")
    if info:
        details.append(info)
    if notes:
        details.append(notes)
    return " · ".join(details)


def _date_range(action: str, today: date) -> tuple[date, date, str]:
    if action == "tomorrow":
        target = today + timedelta(days=1)
        return target, target, "morgen"
    if action in ("week", "next"):
        end = today + timedelta(days=6)
        return today, end, "die nächsten sieben Tage"
    target = today
    return target, target, "heute"


def run(args: dict) -> str:
    """Read own timetable or substitutions. No write methods are exposed."""
    error = _configuration_error()
    if error:
        return error
    action = str(args.get("action") or "today").strip().lower()
    today = date.today()
    if action not in {"today", "tomorrow", "week", "next", "substitutions"}:
        return "WebUntis unterstützt hier heute, morgen, Woche oder Vertretungen."
    try:
        # Lazy import allows all other integrations to work if the optional
        # WebUntis package was not installed yet.
        from webuntis import Session

        server = CFG["webuntis_server"].rstrip("/")
        with Session(
            server=server,
            school=CFG["webuntis_school"],
            username=CFG["webuntis_username"],
            password=CFG["webuntis_password"],
            useragent="Pi-Assistant/1.0",
        ) as session:
            session.login()
            if not getattr(session, "login_result", None):
                return "WebUntis hat keinen persönlichen Stundenplan für dieses Konto freigegeben."
            if action == "substitutions":
                start, end, label = today, today + timedelta(days=6), "Vertretungen für die nächsten sieben Tage"
                periods = session.my_timetable(start=start, end=end)
                periods = [p for p in periods if getattr(p, "code", None) in ("cancelled", "irregular")]
            else:
                start, end, label = _date_range(action, today)
                periods = session.my_timetable(start=start, end=end)
            lines = [_period_line(period) for period in periods]
            lines = [line for line in lines if line]
            if not lines:
                return f"WebUntis: Für {label} sind keine Stunden eingetragen."
            return f"WebUntis – {label} ({start.strftime('%d.%m.%Y')}):\n" + "\n".join(f"- {line}" for line in lines[:30])
    except ImportError:
        return "Die WebUntis-Bibliothek fehlt. Bitte im Projektordner `./venv/bin/pip install -r requirements.txt` ausführen."
    except Exception as exc:
        # Don't return response bodies or credential-related exception details.
        error_name = type(exc).__name__.lower()
        if any(word in error_name for word in ("credential", "auth", "login", "permission")):
            return "WebUntis-Anmeldung abgelehnt. Prüfe in der .env Benutzername und Passwort für den direkten WebUntis-Login; Microsoft-SSO allein reicht nicht."
        return "WebUntis ist gerade nicht erreichbar oder die Schule erlaubt den API-Zugriff nicht. Prüfe Schulkennung, HTTPS-Server und ob der direkte WebUntis-Login/API-Zugriff freigeschaltet ist."
