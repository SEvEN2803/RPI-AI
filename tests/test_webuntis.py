import sys
import types
import unittest
from datetime import datetime
from unittest.mock import patch

from app.tools import webuntis_tool
from config import CFG


class FakePeriod:
    def __init__(self, data):
        self._data = data
        self.start = datetime(2026, 12, 16, 8, 0)
        self.end = datetime(2026, 12, 16, 8, 50)
        self.code = data.get("code")


class FakeSession:
    def __init__(self, **kwargs):
        self.config = kwargs
        self.login_result = None
        self.periods = []
        self.logged_out = False

    def __enter__(self): return self
    def __exit__(self, *_): self.logged_out = True
    def login(self): self.login_result = {"personId": 1, "personType": 5}
    def my_timetable(self, **kwargs): return self.periods


class WebUntisToolTest(unittest.TestCase):
    def setUp(self):
        self.old = {key: CFG[key] for key in (
            "webuntis_server", "webuntis_school", "webuntis_username", "webuntis_password"
        )}
        CFG.update({
            "webuntis_server": "https://grg21oe.webuntis.com",
            "webuntis_school": "grg21oe",
            "webuntis_username": "student",
            "webuntis_password": "never-return-this-secret",
        })

    def tearDown(self):
        CFG.update(self.old)

    def test_missing_credentials_returns_configuration_hint(self):
        CFG["webuntis_password"] = ""
        result = webuntis_tool.run({"action": "today"})
        self.assertIn("WEBUNTIS_PASSWORD", result)

    def test_reports_api_login_issue_without_exposing_password(self):
        fake_module = types.SimpleNamespace(Session=lambda **kwargs: (_ for _ in ()).throw(ValueError("bad")))
        with patch.dict(sys.modules, {"webuntis": fake_module}):
            result = webuntis_tool.run({"action": "today"})
        self.assertNotIn("never-return-this-secret", result)
        self.assertIn("nicht erreichbar", result)

    def test_formats_personal_timetable_and_substitution_notes(self):
        instance = FakeSession()
        instance.periods = [FakePeriod({
            "su": [{"name": "Mathematik"}],
            "ro": [{"name": "A204"}],
            "te": [{"name": "M. Beispiel"}],
            "code": "irregular",
            "substText": "Raumänderung",
        })]
        fake_module = types.SimpleNamespace(Session=lambda **kwargs: instance)
        with patch.dict(sys.modules, {"webuntis": fake_module}):
            result = webuntis_tool.run({"action": "today"})
        self.assertIn("Mathematik", result)
        self.assertIn("Raum A204", result)
        self.assertIn("Vertretung/Änderung", result)
        self.assertIn("Raumänderung", result)

    def test_invalid_action_is_rejected(self):
        result = webuntis_tool.run({"action": "create"})
        self.assertIn("unterstützt hier", result)


if __name__ == "__main__":
    unittest.main()
