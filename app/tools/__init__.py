"""Werkzeug-Registry: dispatchet Tool-Aufrufe an die Integrationen."""
from __future__ import annotations

MAX_RESULT = 4000


def run_tool(name: str, args: dict) -> str:
    try:
        if name == "calendar":
            from . import calendar_tool
            out = calendar_tool.run(args)
        elif name == "news":
            from . import news_tool
            out = news_tool.run(args)
        elif name == "keep":
            from . import keep_tool
            out = keep_tool.run(args)
        elif name == "teams":
            from . import teams_tool
            out = teams_tool.run(args)
        elif name == "weather":
            from . import weather_tool
            out = weather_tool.run(args)
        elif name == "wikipedia":
            from . import wikipedia_tool
            out = wikipedia_tool.run(args)
        elif name == "webuntis":
            from . import webuntis_tool
            out = webuntis_tool.run(args)
        else:
            out = f"Unbekanntes Werkzeug: {name}"
    except Exception as e:
        out = f"Fehler bei {name}: {e}"
    out = str(out)
    return out if len(out) <= MAX_RESULT else out[:MAX_RESULT] + " …(gekürzt)"
