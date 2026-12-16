"""Microsoft Teams via Graph API: lesen + posten (Device-Code-Login).

Einrichtung: Azure App Registration (kostenlos) – siehe README.
Aufrufbar auch direkt:  python -m app.tools.teams_tool --login
                                     --teams | --read "Team" "Kanal"
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import requests

from config import CFG

GRAPH = "https://graph.microsoft.com/v1.0"
AUTH = f"https://login.microsoftonline.com/{CFG['azure_tenant']}"
SCOPE = (
    "offline_access "
    "https://graph.microsoft.com/Team.ReadBasic.All "
    "https://graph.microsoft.com/Channel.ReadBasic.All "
    "https://graph.microsoft.com/ChannelMessage.Read.All "
    "https://graph.microsoft.com/ChannelMessage.Send"
)

SETUP_HINT = (
    "Teams ist nicht eingerichtet: AZURE_CLIENT_ID in der .env eintragen und "
    "einmal mit `python -m app.tools.teams_tool --login` am Gerät anmelden "
    "(Anleitung: README, Abschnitt Microsoft Teams)."
)


# ---------------------------------------------------------------- Token
def _load_token() -> dict | None:
    p = Path(CFG["teams_token_file"])
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except Exception:
        return None


def _save_token(data: dict) -> None:
    try:
        data["expires_at"] = time.time() + int(data.get("expires_in", 3600))
    except Exception:
        pass
    p = Path(CFG["teams_token_file"])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2))


def _refresh(tok: dict) -> dict | None:
    try:
        r = requests.post(
            f"{AUTH}/oauth2/v2.0/token",
            data={
                "client_id": CFG["azure_client_id"],
                "grant_type": "refresh_token",
                "refresh_token": tok.get("refresh_token", ""),
                "scope": SCOPE,
            },
            timeout=30,
        )
        if r.ok:
            data = r.json()
            data["refresh_token"] = data.get("refresh_token", tok.get("refresh_token", ""))
            _save_token(data)
            return data
    except Exception as e:
        print(f"[Teams] Token-Refresh fehlgeschlagen: {e}")
    return None


def _device_login() -> dict | None:
    client_id = CFG["azure_client_id"]
    if not client_id:
        print(SETUP_HINT)
        return None
    r = requests.post(
        f"{AUTH}/oauth2/v2.0/devicecode",
        data={"client_id": client_id, "scope": SCOPE},
        timeout=30,
    )
    if not r.ok:
        print(f"[Teams] Device-Code-Anfrage fehlgeschlagen: {r.text[:300]}")
        return None
    d = r.json()
    print(f"\n[Teams] Für den Login eingeben:\n  {d.get('verification_uri')}\n"
          f"  Code: {d.get('user_code')}\n")
    interval = int(d.get("interval", 5))
    deadline = time.time() + int(d.get("expires_in", 900))
    while time.time() < deadline:
        time.sleep(interval)
        pr = requests.post(
            f"{AUTH}/oauth2/v2.0/token",
            data={
                "client_id": client_id,
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                "device_code": d["device_code"],
            },
            timeout=30,
        )
        if pr.ok:
            data = pr.json()
            _save_token(data)
            print("[Teams] Login erfolgreich.")
            return data
        err = pr.json().get("error", "")
        if err == "authorization_pending":
            continue
        if err == "slow_down":
            interval += 2
            continue
        print(f"[Teams] Login fehlgeschlagen: {err}")
        return None
    return None


def _token() -> str | None:
    tok = _load_token()
    if not tok:
        tok = _device_login()
        if not tok:
            return None
    expires = int(tok.get("expires_at", 0) or 0)
    if expires and time.time() > expires - 120:
        tok = _refresh(tok) or tok
    # expires_at ggf. selbst ergänzen (wird beim Speichern gesetzt)
    access = tok.get("access_token")
    return access if access else None


# ---------------------------------------------------------------- Graph
def _api(method: str, path: str, token: str, **kw) -> requests.Response:
    return requests.request(
        method, f"{GRAPH}{path}", headers={"Authorization": f"Bearer {token}"}, timeout=30, **kw
    )


def _resolve(token: str, team_name: str | None, channel_name: str | None) -> tuple[str, str]:
    """Findet Team-/Kanal-ID (per env oder Namenssuche)."""
    team_id = CFG["teams_team_id"]
    channel_id = CFG["teams_channel_id"]
    if not team_id:
        r = _api("GET", "/me/joinedTeams", token)
        teams = r.json().get("value", []) if r.ok else []
        if not teams:
            raise RuntimeError("Keine Teams gefunden (Berechtigung Team.ReadBasic.All prüfen).")
        if team_name:
            tn = team_name.casefold()
            match = [t for t in teams if tn in t["displayName"].casefold()]
            team = match[0] if match else teams[0]
        else:
            team = teams[0]
        team_id = team["id"]
    if not channel_id:
        r = _api("GET", f"/teams/{team_id}/channels", token)
        channels = r.json().get("value", []) if r.ok else []
        if channel_name:
            cn = channel_name.casefold()
            match = [
                c for c in channels
                if cn in c["displayName"].casefold()
                or (cn in ("general", "allgemein") and c["displayName"].casefold() in ("general", "allgemein"))
            ]
            channel = match[0] if match else None
        else:
            channel = None
        if channel is None:
            channel = next(
                (c for c in channels if c["displayName"].casefold() in ("general", "allgemein")),
                channels[0] if channels else None,
            )
        if channel is None:
            raise RuntimeError("Kein Kanal gefunden.")
        channel_id = channel["id"]
    return team_id, channel_id


def _clean_html(html: str) -> str:
    import re

    return " ".join(re.sub(r"<[^>]+>", " ", html or "").split())


def run(args: dict) -> str:
    token = _token()
    if not token:
        return SETUP_HINT
    action = args.get("action", "read")
    try:
        if action == "list":
            r = _api("GET", "/me/joinedTeams", token)
            if not r.ok:
                return f"Teams-Fehler: {r.status_code} {r.text[:200]}"
            teams = r.json().get("value", [])
            if not teams:
                return "Keine Teams gefunden."
            return "Deine Teams:\n" + "\n".join(f"- {t['displayName']}" for t in teams)

        team_id, channel_id = _resolve(token, args.get("team"), args.get("channel"))

        if action == "send":
            msg = args.get("message") or args.get("text") or ""
            if not msg:
                return "Keine Nachricht zum Posten angegeben."
            r = _api(
                "POST", f"/teams/{team_id}/channels/{channel_id}/messages", token,
                json={"body": {"contentType": "text", "content": msg}},
            )
            if r.ok:
                return "Nachricht in Teams gepostet."
            return f"Posten fehlgeschlagen: {r.status_code} {r.text[:200]}"

        # read
        limit = int(args.get("limit", 8))
        r = _api(
            "GET",
            f"/teams/{team_id}/channels/{channel_id}/messages?$top={max(limit * 3, 30)}",
            token,
        )
        if not r.ok:
            return f"Lesen fehlgeschlagen: {r.status_code} {r.text[:200]}"
        msgs = [
            m for m in r.json().get("value", [])
            if m.get("messageType") == "message" and m.get("body", {}).get("content")
        ]
        msgs.sort(key=lambda m: m.get("createdDateTime", ""), reverse=True)
        msgs = msgs[:limit]
        if not msgs:
            return "Keine Nachrichten im Kanal."
        lines = []
        for m in msgs:
            when = m.get("createdDateTime", "")[:16].replace("T", " ")
            author = (m.get("from", {}) or {}).get("user", {}).get("displayName", "?")
            lines.append(f"- [{when}] {author}: {_clean_html(m['body']['content'])[:300]}")
        return "Letzte Nachrichten:\n" + "\n".join(lines)
    except Exception as e:
        return f"Teams-Fehler: {e}"


# ---------------------------------------------------------------- CLI
if __name__ == "__main__":
    if "--login" in sys.argv:
        _device_login()
    elif "--teams" in sys.argv:
        t = _token()
        if t:
            print(run({"action": "list"}))
    elif "--read" in sys.argv:
        i = sys.argv.index("--read")
        team = sys.argv[i + 1] if len(sys.argv) > i + 1 else None
        chan = sys.argv[i + 2] if len(sys.argv) > i + 2 else None
        print(run({"action": "read", "team": team, "channel": chan}))
    else:
        print(__doc__ or run({"action": "read"}))
