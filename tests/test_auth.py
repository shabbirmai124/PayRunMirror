"""HTTP contract tests using temporary credentials and no real payroll data."""

import json
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import server


class AccessControl(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = patch.object(server, "HOME", Path(temp.name))
        home.start()
        self.addCleanup(home.stop)
        env = patch.dict(server.os.environ, {"PM_POSTGRES": ""})
        env.start()
        self.addCleanup(env.stop)
        server.init()
        self.path = server.HOME / "accounts.json"
        self.accounts = json.loads(self.path.read_text())
        self.key = self.accounts["reviewer:analyst"]
        self.client = TestClient(server.app)
        self.addCleanup(self.client.close)

    def headers(self, account="reviewer:analyst"):
        return {"Authorization": "Bearer " + self.accounts[account]}

    def test_credentials_and_rotation(self):
        for headers in (
            {},
            {"Authorization": "Basic invalid"},
            {"Authorization": "Bearer invalid"},
        ):
            response = self.client.get("/api", headers=headers)
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.headers.get("www-authenticate"), "Bearer")
            self.assertEqual(response.headers["cache-control"], "no-store")
        original = self.headers()
        response = self.client.get(
            "/api", headers={"Authorization": "bearer " + self.key}
        )
        self.assertEqual(response.json()["user"], "reviewer:analyst")
        self.assertNotIn(self.key, response.text)
        self.assertNotIn("set-cookie", response.headers)
        self.accounts["reviewer:analyst"] = secrets.token_urlsafe(32)
        self.path.write_text(json.dumps(self.accounts), encoding="utf-8-sig")
        self.assertEqual(self.client.get("/api", headers=original).status_code, 401)
        self.assertEqual(
            self.client.get("/api", headers=self.headers()).status_code, 200
        )

    def test_ambiguous_credentials_fail_closed(self):
        headers = [*self.headers().items(), *self.headers("manager:lead").items()]
        self.assertEqual(self.client.get("/api", headers=headers).status_code, 401)
        self.accounts["manager:lead"] = self.key
        self.path.write_text(json.dumps(self.accounts))
        response = self.client.get("/api", headers=self.headers())
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(self.key, response.text)

    def test_origin_and_public_shell(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        for origin, status in [
            ("http://testserver", 200),
            ("null", 403),
            ("http://testserver:123", 403),
        ]:
            result = self.client.get(
                "/api", headers=self.headers() | {"Origin": origin}
            )
            self.assertEqual(result.status_code, status)

    def test_auth_before_body_parsing(self):
        for path, headers, expected in [
            ("/api/import", {}, 401),
            ("/api/import", self.headers("manager:lead"), 403),
            ("/api/import", self.headers("employee:E00001"), 403),
            ("/api/unknown", {}, 401),
        ]:
            with self.subTest(path=path, status=expected):
                response = self.client.post(path, headers=headers, content=b"{")
                self.assertEqual(response.status_code, expected)

    def test_denied_actions_never_load_a_run(self):
        for account, action in [
            ("employee:E00001", "Approve"),
            ("employee:E00001", "Accepted"),
            ("manager:lead", "Open"),
            ("manager:lead", "Request"),
            ("reviewer:analyst", "Approve"),
            ("reviewer:analyst", "Request"),
        ]:
            with self.subTest(account=account, action=action):
                with patch.object(server, "load", wraps=server.load) as read:
                    response = self.client.post(
                        "/api/unknown",
                        headers=self.headers(account),
                        json={"action": action, "note": "Review note"},
                    )
                    self.assertEqual(response.status_code, 403)
                    read.assert_not_called()
