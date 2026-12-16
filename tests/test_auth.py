import asyncio
import base64
import unittest

from starlette.responses import Response

from app.main import optional_basic_auth
from config import CFG


class Request:
    def __init__(self, headers):
        self.headers = headers


class BasicAuthTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.username = CFG["web_username"]
        self.password = CFG["web_password"]
        CFG["web_username"] = "pi"
        CFG["web_password"] = "test-secret"

    def tearDown(self):
        CFG["web_username"] = self.username
        CFG["web_password"] = self.password

    async def next_response(self, _request):
        return Response("ok", status_code=200)

    async def test_rejects_missing_credentials(self):
        result = await optional_basic_auth(Request({}), self.next_response)
        self.assertEqual(result.status_code, 401)

    async def test_accepts_valid_basic_credentials(self):
        encoded = base64.b64encode(b"pi:test-secret").decode("ascii")
        result = await optional_basic_auth(Request({"authorization": f"Basic {encoded}"}), self.next_response)
        self.assertEqual(result.status_code, 200)
