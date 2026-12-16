"""News aus RSS-Feeds (Standard: österreichische Quellen)."""
from __future__ import annotations

import time
from email.utils import parsedate_to_datetime

import requests

from config import CFG

UA = {"User-Agent": "Mozilla/5.0 (rpi-voice-assistant)"}


def _load_feeds(limit_per_feed: int = 12) -> list[dict]:
    import feedparser

    items: list[dict] = []
    for url in CFG["news_feeds"]:
        try:
            r = requests.get(url, headers=UA, timeout=10)
            r.raise_for_status()
            d = feedparser.parse(r.content)
            for e in d.entries[:limit_per_feed]:
                ts = None
                raw = e.get("published_parsed") or e.get("updated_parsed")
                if raw:
                    ts = time.mktime(raw)
                items.append({
                    "title": (e.get("title") or "").strip(),
                    "summary": _clean(e.get("summary") or e.get("description") or ""),
                    "link": e.get("link", ""),
                    "source": d.feed.get("title", url),
                    "ts": ts,
                })
        except Exception as e:
            print(f"[News] Feed fehlgeschlagen {url}: {e}")
    items.sort(key=lambda x: x["ts"] or 0, reverse=True)
    return items


def _clean(html: str) -> str:
    import re

    text = re.sub(r"<[^>]+>", " ", html)
    return " ".join(text.split())


def run(args: dict) -> str:
    action = args.get("action", "latest")
    limit = int(args.get("limit", 8))
    try:
        items = _load_feeds()
    except ImportError:
        return "feedparser nicht installiert (pip install feedparser)."
    if not items:
        return "Keine News-Feeds erreichbar – Internetverbindung und NEWS_FEEDS prüfen."

    if action == "search":
        q = (args.get("query") or "").casefold()
        if q:
            items = [i for i in items if q in i["title"].casefold() or q in i["summary"].casefold()]
        if not items:
            return f"Keine News-Treffer für „{args.get('query')}“."

    out = []
    for i in items[:limit]:
        head = i["title"]
        if i.get("ts"):
            try:
                head += f" ({time.strftime('%d.%m.%Y %H:%M', time.localtime(i['ts']))})"
            except Exception:
                pass
        line = f"- {head} [{i['source']}]"
        if i["summary"]:
            line += f"\n  {i['summary'][:220]}"
        out.append(line)
    header = f"News (Suche: {args.get('query')}):" if action == "search" else "Neueste News:"
    return header + "\n" + "\n".join(out)
