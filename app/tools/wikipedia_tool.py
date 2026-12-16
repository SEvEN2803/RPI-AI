"""Kurze Wissenssuche in der deutschsprachigen Wikipedia."""
from __future__ import annotations

import requests


API = "https://de.wikipedia.org/w/api.php"


def run(args: dict) -> str:
    query = str(args.get("query") or "").strip()[:160]
    if not query:
        return "Bitte nenne ein Thema für die Wikipedia-Suche."
    try:
        response = requests.get(
            API,
            params={
                "action": "query", "generator": "search", "gsrsearch": query,
                "gsrlimit": 1, "prop": "extracts|info", "exintro": 1,
                "explaintext": 1, "inprop": "url", "format": "json",
            },
            headers={"User-Agent": "Pi-Assistant/1.0 (Raspberry Pi home assistant)"},
            timeout=12,
        )
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", {})
        if not pages:
            return f"Ich finde keinen Wikipedia-Artikel zu „{query}“."
        page = next(iter(pages.values()))
        extract = " ".join((page.get("extract") or "").split())
        if not extract:
            return f"Der Artikel „{page.get('title', query)}“ enthält keine Kurzbeschreibung."
        if len(extract) > 900:
            extract = extract[:897].rsplit(" ", 1)[0] + " …"
        return f"{page.get('title', query)}: {extract} Quelle: {page.get('fullurl', 'de.wikipedia.org')}"
    except requests.RequestException as exc:
        return f"Wikipedia ist gerade nicht erreichbar: {exc}"
    except (ValueError, TypeError) as exc:
        return f"Die Wikipedia-Antwort konnte nicht gelesen werden: {exc}"
