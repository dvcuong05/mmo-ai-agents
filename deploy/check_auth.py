"""Offline tests. Run via the Docker command in deploy/README.md."""
import json
import secrets
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from unittest.mock import patch

import app
import auth


class LoginTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.email = "test@example.net"
        app.auth = auth
        app.gate = auth.Auth(self.email, tmp.name+"/auth.sqlite")
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.headers = {"Host": auth.HOST, "CF-Connecting-IP": "192.0.2.1",
                        "X-Forwarded-Proto": "https", "Origin": "https://"+auth.HOST,
                        "X-Local": "1", "Content-Type": "application/json"}
        self.pw = secrets.token_urlsafe(20)
        self.data = dict(email=self.email, password=self.pw)
        self.setup = dict(self.data, code=app.gate.issue(), confirm=self.pw)

    def send(self, path, data=None, **headers):
        conn = HTTPConnection(*self.server.server_address)
        conn.request("GET" if data is None else "POST", path,
                     None if data is None else json.dumps(data), self.headers | headers)
        res = conn.getresponse()
        res.read()
        cookie = res.getheader("Set-Cookie")
        if cookie:
            for flag in ("Secure", "HttpOnly", "SameSite=Strict", "Path=/"):
                self.assertIn(flag, cookie)
            self.headers["Cookie"] = cookie.split(";")[0]
        conn.close()
        return res.status

    def test_boundary(self):
        self.assertEqual(self.send("/api"), 401)
        self.assertEqual(self.send("/api", {"action": "run"}), 401)
        self.assertEqual(self.send("/", Host="other"), 403)
        self.assertEqual(self.send("/", **{"X-Forwarded-Proto":"http"}), 403)
        self.assertEqual(self.send("/setup", self.setup, Origin="https://other.net"), 403)
        for override in (dict(email="other@example.net"), dict(confirm="wrong"), dict(code="")):
            self.assertEqual(self.send("/setup", self.setup | override), 401)
        self.assertFalse(app.gate.initialized())

    def test_account(self):
        self.assertEqual(self.send("/setup", self.setup), 200)
        cookie = self.headers["Cookie"]
        self.assertEqual(self.send("/session"), 200)
        self.assertEqual(self.send("/setup", self.setup), 401)
        self.assertEqual(self.send("/logout", {}), 200)
        self.assertEqual(self.send("/session", Cookie=cookie), 401)
        self.assertEqual(self.send("/login", self.data), 200)
        with self.assertRaises(ValueError):
            app.gate.issue()
        new = secrets.token_urlsafe()
        reset = dict(self.setup, code=app.gate.issue(True), password=new, confirm=new)
        self.assertEqual(self.send("/session"), 401)
        self.assertEqual(self.send("/setup", reset), 200)
        self.assertEqual(self.send("/login", self.data), 401)
        self.assertEqual(self.send("/login", self.data | dict(password=new)), 200)

    def test_throttle(self):
        for _ in range(5):
            self.assertEqual(self.send("/login", self.data), 401)
        self.assertEqual(self.send("/login", self.data), 429)

    def test_expiry(self):
        import time
        now = time.time()
        with patch("auth.time.time", return_value=now+901):
            self.assertEqual(self.send("/setup", self.setup), 401)
        self.setup["code"] = app.gate.issue()
        self.assertEqual(self.send("/setup", self.setup), 200)
        with patch("auth.time.time", return_value=now+1500):
            self.assertEqual(self.send("/session"), 200)
        with patch("auth.time.time", return_value=now+1802):
            self.assertEqual(self.send("/session"), 401)


unittest.main()
