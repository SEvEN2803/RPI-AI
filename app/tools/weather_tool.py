"""Wetter über Open-Meteo (kostenlos, ohne API-Key)."""
from __future__ import annotations

import requests

from config import CFG

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
WEATHER_CODES = {
    0: "klar", 1: "überwiegend klar", 2: "teilweise bewölkt", 3: "bewölkt",
    45: "Nebel", 48: "gefrierender Nebel", 51: "leichter Nieselregen",
    53: "mäßiger Nieselregen", 55: "starker Nieselregen", 56: "gefrierender Nieselregen",
    57: "starker gefrierender Nieselregen", 61: "leichter Regen", 63: "mäßiger Regen",
    65: "starker Regen", 66: "gefrierender Regen", 67: "starker gefrierender Regen",
    71: "leichter Schneefall", 73: "mäßiger Schneefall", 75: "starker Schneefall",
    77: "Schneegriesel", 80: "leichte Regenschauer", 81: "Regenschauer",
    82: "starke Regenschauer", 85: "leichte Schneeschauer", 86: "starke Schneeschauer",
    95: "Gewitter", 96: "Gewitter mit leichtem Hagel", 99: "Gewitter mit starkem Hagel",
}


def run(args: dict) -> str:
    location = str(args.get("location") or CFG["weather_location"]).strip()[:100]
    if not location:
        return "Für das Wetter bitte einen Ort nennen oder WEATHER_LOCATION in der .env setzen."
    try:
        geo = requests.get(
            GEOCODING_URL,
            params={"name": location, "count": 1, "language": "de", "format": "json"},
            headers={"User-Agent": "Pi-Assistant/1.0"}, timeout=10,
        )
        geo.raise_for_status()
        places = geo.json().get("results") or []
        if not places:
            return f"Ich finde keinen passenden Ort für „{location}“."
        place = places[0]
        params = {
            "latitude": place["latitude"], "longitude": place["longitude"],
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset",
            "forecast_days": 1,
            "timezone": CFG["weather_timezone"] or "auto",
        }
        response = requests.get(FORECAST_URL, params=params, headers={"User-Agent": "Pi-Assistant/1.0"}, timeout=10)
        response.raise_for_status()
        data = response.json()
        now = data.get("current", {})
        units = data.get("current_units", {})
        daily = data.get("daily", {})
        code = WEATHER_CODES.get(now.get("weather_code"), "wechselhaft")
        city = place.get("name", location)
        region = place.get("admin1")
        label = f"{city}, {region}" if region and region.casefold() != city.casefold() else city
        parts = [
            f"Wetter in {label}: {code}, {now.get('temperature_2m', '–')}{units.get('temperature_2m', '°C')}.",
            f"Gefühlt {now.get('apparent_temperature', '–')}°C, Luftfeuchtigkeit {now.get('relative_humidity_2m', '–')} Prozent, Wind {now.get('wind_speed_10m', '–')} km/h.",
        ]
        if daily.get("temperature_2m_min") and daily.get("temperature_2m_max"):
            parts.append(
                f"Heute zwischen {daily['temperature_2m_min'][0]} und {daily['temperature_2m_max'][0]}°C"
                f"; Regenwahrscheinlichkeit bis {daily.get('precipitation_probability_max', ['–'])[0]} Prozent."
            )
        return " ".join(parts)
    except requests.RequestException as exc:
        return f"Wetterdaten sind gerade nicht erreichbar: {exc}"
    except (KeyError, TypeError, ValueError) as exc:
        return f"Die Wetterdaten konnten nicht gelesen werden: {exc}"
