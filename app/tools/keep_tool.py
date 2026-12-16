"""Google Keep (inoffizielle API via gkeepapi). Risiko siehe README."""
from __future__ import annotations

from config import CFG

_keep = None
_keep_checked = False

SETUP_HINT = (
    "Google Keep ist nicht eingerichtet: KEEP_EMAIL und KEEP_MASTER_TOKEN in der "
    ".env eintragen (Anleitung: README, Abschnitt Google Keep)."
)


def _client():
    global _keep, _keep_checked
    if _keep_checked:
        return _keep
    _keep_checked = True
    if not CFG["keep_email"] or not CFG["keep_master_token"]:
        return None
    try:
        import gkeepapi

        k = gkeepapi.Keep()
        k.authenticate(CFG["keep_email"], CFG["keep_master_token"])
        _keep = k
    except Exception as e:
        print(f"[Keep] Login fehlgeschlagen: {e}")
        _keep = None
    return _keep


def _note_line(n) -> str:
    title = (n.title or "(ohne Titel)").strip()
    body = " ".join((n.text or "").split())[:160]
    return f"- {title}" + (f": {body}" if body else "")


def run(args: dict) -> str:
    keep = _client()
    if not keep:
        return SETUP_HINT
    action = args.get("action", "search")
    limit = int(args.get("limit", 10))
    try:
        keep.sync()
        if action == "create":
            title = args.get("title") or "Notiz"
            text = args.get("text") or args.get("query") or ""
            note = keep.createNote(title, text)
            keep.sync()
            return f"Notiz angelegt: „{title}“"
        if action == "list":
            notes = [n for n in keep.all() if not n.trashed][:limit]
            if not notes:
                return "Keine Notizen gefunden."
            return "Notizen:\n" + "\n".join(_note_line(n) for n in notes)
        # search
        q = (args.get("query") or "").casefold()
        notes = keep.all()
        if q:
            hits = [
                n for n in notes
                if not n.trashed
                and (q in (n.title or "").casefold() or q in (n.text or "").casefold())
            ]
        else:
            hits = [n for n in notes if not n.trashed]
        hits = hits[:limit]
        if not hits:
            return f"Keine Notiz gefunden für „{args.get('query')}“."
        return f"Notizen („{args.get('query')}“):\n" + "\n".join(_note_line(n) for n in hits)
    except Exception as e:
        msg = str(e)
        if "Login" in msg or "Auth" in msg or "sync" in msg.lower():
            return (
                "Google Keep hat die Anmeldung abgelehnt (private API evtl. geändert). "
                "Master-Token erneut holen oder README-Abschnitt Google Keep prüfen."
            )
        return f"Keep-Fehler: {e}"
