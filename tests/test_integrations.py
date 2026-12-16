import unittest
from unittest.mock import patch

from app.tools import run_tool
from app.tools import weather_tool, wikipedia_tool
from config import CFG


class ToolIntegrationTest(unittest.TestCase):
    def test_weather_requires_a_location(self):
        previous = CFG["weather_location"]
        try:
            CFG["weather_location"] = ""
            self.assertIn("Ort nennen", weather_tool.run({}))
        finally:
            CFG["weather_location"] = previous

    def test_weather_formats_mocked_forecast(self):
        class FakeResponse:
            def __init__(self, data): self.data = data
            def raise_for_status(self): pass
            def json(self): return self.data

        geo = {"results": [{"name": "Wien", "admin1": "Vienna", "latitude": 48.2, "longitude": 16.37}]}
        forecast = {
            "current": {"temperature_2m": 18.0, "relative_humidity_2m": 52,
                        "apparent_temperature": 18.2, "wind_speed_10m": 7,
                        "weather_code": 1},
            "current_units": {"temperature_2m": "°C"},
            "daily": {"temperature_2m_min": [12], "temperature_2m_max": [22],
                      "precipitation_probability_max": [10]},
        }
        with patch("app.tools.weather_tool.requests.get", side_effect=[FakeResponse(geo), FakeResponse(forecast)]):
            result = weather_tool.run({"location": "Wien"})
        self.assertIn("Wetter in Wien", result)
        self.assertIn("18.0°C", result)
        self.assertIn("22°C", result)

    def test_wikipedia_formats_mocked_search(self):
        class FakeResponse:
            def raise_for_status(self): pass
            def json(self):
                return {"query": {"pages": {"1": {
                    "title": "Raspberry Pi", "extract": "Ein Einplatinencomputer.",
                    "fullurl": "https://de.wikipedia.org/wiki/Raspberry_Pi",
                }}}}
        with patch("app.tools.wikipedia_tool.requests.get", return_value=FakeResponse()):
            result = wikipedia_tool.run({"query": "Raspberry Pi"})
        self.assertIn("Raspberry Pi: Ein Einplatinencomputer.", result)
        self.assertIn("https://de.wikipedia.org", result)

    def test_unknown_tool_is_reported(self):
        self.assertIn("Unbekanntes Werkzeug", run_tool("not_a_tool", {}))


if __name__ == "__main__":
    unittest.main()
