"""Real loopback HTTP checks for admin → authorization → Studio and Android.

Only temporary credentials, a temporary SQLite store and local HTTP servers are used.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import http.cookiejar
import json
import os
from pathlib import Path
import secrets
import socket
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import urllib.error
import urllib.request

import uvicorn

import openflash_update as client
from openflash_server import app, store
from studio import server


@contextmanager
def update_center():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        service = uvicorn.Server(uvicorn.Config(app.app, access_log=False, log_level="error",
                                                ws="none", loop="asyncio", http="h11"))
        thread = threading.Thread(target=service.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not service.started:
                if not thread.is_alive() or time.monotonic() > deadline:
                    raise RuntimeError("temporary update center could not start")
                time.sleep(0.01)
            yield f"http://127.0.0.1:{sock.getsockname()[1]}/openflash"
        finally:
            service.should_exit = True
            thread.join(5)


def session():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                       urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def request(opener, base, route, data=None, expected=200):
    body = None if data is None else json.dumps(data).encode()
    req = urllib.request.Request(base + "/api/" + route, data=body, headers={"Content-Type": "application/json"})
    try:
        res = opener.open(req, timeout=10)
    except urllib.error.HTTPError as exc:
        res = exc
    with res:
        if res.status != expected:
            raise AssertionError(f"{route} HTTP {res.status}, expected {expected}")
        if "access" in route and expected == 200:
            if res.headers.get("Cache-Control") != "no-store":
                raise AssertionError(f"missing no-store on {route}")
        return json.load(res)


class AccessHTTP(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = root
        self.password = secrets.token_urlsafe(16)
        self.enterContext(patch.dict(os.environ, {"ADMIN_USER": "lab", "ADMIN_PASSWORD": self.password,
                                                  "NO_PROXY": "127.0.0.1,localhost",
                                                  "OPENFLASH_COOKIE_SECURE": "0"}))
        self.enterContext(patch.object(store, "DATA_ROOT", root / "service"))
        self.enterContext(patch.object(store, "ENV_FILE", root / "no-env"))
        self.enterContext(patch.object(app, "_LOGIN_FAILS", {}))
        self.enterContext(patch.object(app, "_ACCESS_FAILS", {}))
        self.enterContext(patch.object(server, "REPO", str(root / "desktop")))
        self.enterContext(patch.object(server.fw_fetcher, "REPO", str(root / "desktop")))
        self.center = self.enterContext(update_center())
        self.enterContext(patch.object(client, "UPDATE_BASE", self.center))
        self.admin = session()
        request(self.admin, self.center, "admin/login", {"username": "lab", "password": self.password})

    def admin_post(self, verb, payload=None, expected=200):
        return request(self.admin, self.center, "admin/access/" + verb,
                       {} if payload is None else payload, expected)

    def studio(self):
        httpd = server.make_server("127.0.0.1", 0, str(self.root / "desktop" / "builds"))
        self.addCleanup(httpd.server_close)
        threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": .03}, daemon=True).start()
        self.addCleanup(httpd.shutdown)
        return f"http://127.0.0.1:{httpd.server_port}", httpd

    def test_admin_only_invalid_requests_and_no_secret_in_overview_or_audit(self):
        public = session()
        initial = request(public, self.center, "v1/access/status")
        self.assertFalse(initial["open"])
        request(public, self.center, "admin/access/rotate", {}, 401)
        request(public, self.center, "admin/login", [], 400)
        request(public, self.center, "admin/login", {"username": "lab", "password": "输入错误"}, 401)
        editor = {"username": "editor", "password": secrets.token_urlsafe(16)}
        request(self.admin, self.center, "admin/users", editor)
        request(public, self.center, "admin/login", editor)
        for verb in ("open", "close", "rotate"):
            request(public, self.center, "admin/access/" + verb, {}, 403)
        for bad in ([], {"qq_group": "bad"}, {"open": "false"}, {"qq_group": 12345}):
            self.admin_post("rotate", bad, 400)
        self.assertEqual(store.access_snapshot()["epoch"], initial["epoch"])
        fresh = self.admin_post("rotate", {"qq_group": "123456", "expected_epoch": initial["epoch"]})
        self.assertEqual(fresh["qq_group"], "123456")
        for endpoint in ("admin/overview", "admin/access", "v1/access/status"):
            data = request(self.admin, self.center, endpoint)
            self.assertFalse(fresh["code"] in json.dumps(data))
            self.assertNotIn("access_code_hash", json.dumps(data))
        for bad in ([], {}, {"platform": "bogus", "client_id": "a"}, {"platform": "android", "client_id": " "}):
            request(public, self.center, "v1/access/check", bad, 400)
        for value, status in (([], 400), (" ", 400), ("A" * 65, 400), ("X" * 5000, 413)):
            request(public, self.center, "v1/access/verify",
                    {"platform": "android", "client_id": "a", "code": value}, status)
        request(self.admin, self.center, "admin/logout", {})
        self.admin_post("rotate", {}, 401)

    def test_logout_disable_delete_and_password_reset_invalidate_existing_sessions(self):
        editor = {"username": "editor", "password": secrets.token_urlsafe(18)}
        request(self.admin, self.center, "admin/users", {**editor, "username": "lab"}, 400)
        uid = request(self.admin, self.center, "admin/users", editor)["user"]["id"]
        path = f"admin/users/{uid}"
        a, b = session(), session()
        for member in (a, b):
            request(member, self.center, "admin/login", editor)
        jar = next(handler.cookiejar for handler in a.handlers if hasattr(handler, "cookiejar"))
        cookie = next(iter(jar))
        request(a, self.center, "admin/logout", {})
        jar.set_cookie(cookie)
        request(a, self.center, "admin/me", expected=401)
        request(b, self.center, "admin/me")
        request(self.admin, self.center, path, {"disabled": "false"}, 400)
        request(self.admin, self.center, path, {"disabled": True})
        request(b, self.center, "admin/me", expected=401)
        request(b, self.center, "admin/login", editor, 401)
        request(self.admin, self.center, path, {"disabled": False})
        request(b, self.center, "admin/me", expected=401)
        request(b, self.center, "admin/login", editor)
        new_password = secrets.token_urlsafe(18)
        request(self.admin, self.center, path, {"password": new_password})
        request(b, self.center, "admin/overview", expected=401)
        request(b, self.center, "admin/login", editor, 401)
        request(b, self.center, "admin/login", {**editor, "password": new_password})
        with self.admin.open(urllib.request.Request(self.center + "/api/" + path, method="DELETE"),
                             timeout=10) as response:
            self.assertEqual(response.status, 200)
        request(b, self.center, "admin/me", expected=401)

    def test_admin_password_change_does_not_revoke_app_receipts(self):
        fresh = self.admin_post("open")
        receipt = client.authorize_access(fresh["code"], root=str(self.root / "desktop"))
        self.assertTrue(receipt["token"])
        new_password = secrets.token_urlsafe(18)
        with patch.dict(os.environ, {"ADMIN_PASSWORD": new_password}):
            self.admin_post("close", {}, 401)
            self.assertTrue(client.access_allowed(root=str(self.root / "desktop")))
            other = session()
            request(other, self.center, "admin/login", {"username": "lab", "password": new_password})
            request(other, self.center, "admin/access")
        request(self.admin, self.center, "admin/me", expected=401)
        self.assertEqual(store.access_snapshot()["epoch"], fresh["epoch"])
        self.assertTrue(store.access_snapshot()["open"])

    def test_real_desktop_and_android_close_rotate_recover(self):
        base, httpd = self.studio()
        web = session()
        android = self.root / "android"
        self.assertFalse(request(web, base, "access")["authorized"])
        for path in ("builds", "key/presets", "ble/status", "usbc/status", "x3-usb/download/x3c"):
            self.assertTrue(request(web, base, path, expected=403)["access_required"])
        for path in ("firmware/upload", "firmware/fetch", "key/presets", "generate", "flasher/start"):
            self.assertTrue(request(web, base, path, {}, 403)["access_required"])
        self.assertTrue(request(web, base, "devices")["devices"])
        fresh = self.admin_post("open")
        request(web, base, "access/verify", {"code": []}, 400)
        request(web, base, "access/verify", {"code": "invalid"}, 403)
        granted = request(web, base, "access/verify", {"code": " " + fresh["code"] + " "})
        self.assertTrue(granted["authorized"])
        self.assertNotIn("token", granted)
        receipt = Path(client.access_file(server.REPO))
        self.assertFalse(fresh["code"] in receipt.read_text())
        self.assertEqual(set(json.loads(receipt.read_text())), {"token", "epoch", "platform", "client_id"})
        client.authorize_access(fresh["code"], "android", android)
        self.assertTrue(client.access_allowed(android, "android"))
        self.assertFalse(client.access_allowed(android, "windows"))
        self.assertEqual(request(web, base, "builds")["builds"], [])
        self.assertNotIn("code", self.admin_post("open"))
        self.admin_post("close", {"expected_epoch": fresh["epoch"]})
        self.assertTrue(request(web, base, "access")["authorized"])
        self.assertTrue(client.access_allowed(android, "android"))
        request(web, base, "access/verify", {"code": fresh["code"]}, 403)
        self.assertTrue(request(web, base, "access")["authorized"])
        new = self.admin_post("rotate", {"expected_epoch": fresh["epoch"]})
        self.assertFalse(request(web, base, "access")["authorized"])
        self.assertFalse(client.access_allowed(android, "android"))
        request(web, base, "access/verify", {"code": fresh["code"]}, 403)
        with patch.object(httpd, "get_flasher_manager") as get_manager:
            request(web, base, "flasher/direct-flash", {}, 403)
            get_manager.assert_not_called()
            mgr = get_manager.return_value
            mgr.get_job.return_value.to_dict.return_value = {"status": "running"}
            self.assertEqual(request(web, base, "flasher/status/existing")["job"]["status"], "running")
            mgr.cancel_job.return_value = True
            self.assertTrue(request(web, base, "flasher/cancel/existing", {})["cancelled"])
            mgr.cancel_job.assert_called_once_with("existing")
        self.assertTrue(request(web, base, "access/verify", {"code": new["code"]})["authorized"])
        before = receipt.read_bytes()
        with patch.object(client, "UPDATE_BASE", self.center + "/unavailable"):
            self.assertTrue(request(web, base, "access")["unavailable"])
            self.assertTrue(request(web, base, "builds", expected=503)["access_required"])
            request(web, base, "access/verify", {"code": new["code"]}, 503)
        self.assertTrue(before == receipt.read_bytes())
        self.assertTrue(request(web, base, "access")["authorized"])

    def test_rotation_during_packaging_stops_json_and_progress_exports(self):
        base, httpd = self.studio()
        web = session()
        source = self.root / "test.bin"
        source.write_bytes(bytes(64))
        module = SimpleNamespace(
            DEVICE={"id": "sample", "image": str(source), "out_name": "Sample_{key:04X}.bin"},
            apply=lambda raw, key, options=None: (raw, []),
            verify=lambda raw, key, options=None: [(True, "OK")],
        )
        real_zip = server._build_zip

        def rotate_during_packaging(*args):
            path = real_zip(*args)
            self.admin_post("rotate")
            return path

        body = json.dumps({"key": "6B21", "devices": ["sample"], "auto_fetch": False}).encode()
        rows = [{"id": "sample", "firmware": {"matches": True}}]
        with patch.object(server, "_device_rows", return_value=rows), \
                patch.object(server, "_load_device", return_value=module), \
                patch.object(server, "_build_zip", side_effect=rotate_during_packaging):
            for stream in (False, True):
                code = self.admin_post("rotate")["code"]
                request(web, base, "access/verify", {"code": code})
                if stream:
                    req = urllib.request.Request(base + "/api/generate", data=body, headers={
                        "Content-Type": "application/json", "Accept": "application/x-ndjson"})
                    with web.open(req, timeout=15) as res:
                        self.assertEqual(res.headers.get_content_type(), "application/x-ndjson")
                        lines = [json.loads(line) for line in res]
                    self.assertEqual([item["progress"]["phase"] for item in lines[:-1]],
                                     ["queued", "patch", "verify", "package", "confirm"])
                    self.assertEqual(lines[-1]["status"], 403)
                    self.assertNotIn("build", lines[-1])
                    self.assertTrue(lines[-1]["access_required"])
                else:
                    self.assertTrue(request(web, base, "generate", json.loads(body), 403)["access_required"])
                self.assertEqual(list(Path(httpd.builds_dir).iterdir()), [])
                self.assertFalse(request(web, base, "access")["authorized"])

    def test_invalid_code_limits_expire_without_blocking_receipts_or_admin(self):
        issued = self.admin_post("open")
        android = self.root / "android"
        client.authorize_access(issued["code"], "android", android)
        original = Path(client.access_file(android)).read_bytes()
        self.admin_post("close")
        with self.assertRaises(ValueError):
            client.authorize_access(issued["code"], "android", android)
        self.assertFalse(app._ACCESS_FAILS)
        current = self.admin_post("open")
        client.authorize_access(current["code"], "windows", self.root / "windows")
        with patch.object(app, "_ACCESS_ATTEMPTS", 2):
            for _ in range(2):
                with self.assertRaisesRegex(ValueError, "已过期"):
                    client.authorize_access("invalid", "android", android)
            with self.assertRaisesRegex(client.AccessUnavailable, "频繁"):
                client.authorize_access(current["code"], "android", android)
            self.assertEqual(Path(client.access_file(android)).read_bytes(), original)
            self.assertTrue(client.access_allowed(self.root / "windows"))
            request(self.admin, self.center, "admin/me")
            self.assertEqual(len(app._ACCESS_FAILS), 1)
            with app._LOCK:
                for ip, attempts in app._ACCESS_FAILS.items():
                    app._ACCESS_FAILS[ip] = [t - app._ACCESS_WINDOW - 1 for t in attempts]
            client.authorize_access(current["code"], "android", android)
        self.assertTrue(client.access_allowed(android, "android"))
        self.assertFalse(app._ACCESS_FAILS)

    def test_concurrent_rotation_and_stale_close(self):
        first = self.admin_post("open")
        def rotate(_):
            try:
                return store.access_rotate(True, "lab", "admin", expected_epoch=first["epoch"])
            except store.AccessConflict:
                return None
        with ThreadPoolExecutor(4) as pool:
            done = list(filter(None, pool.map(rotate, range(8))))
        self.assertEqual(len(done), 1)
        self.admin_post("rotate", {"expected_epoch": first["epoch"]}, 409)
        self.admin_post("close", {"expected_epoch": first["epoch"]}, 409)
        self.assertTrue(store.access_snapshot()["open"])
        self.assertEqual(store.access_snapshot()["epoch"], first["epoch"] + 1)

    def test_damaged_cache_and_incomplete_service_reply_never_grant_access(self):
        path = Path(client.access_file(self.root))
        path.parent.mkdir(parents=True)
        for raw in ("[1]", "{", '{"platform":"windows","token":"bad"}'):
            path.write_text(raw)
            self.assertFalse(client.access_allowed(self.root))
            self.assertFalse(client.access_status(self.root)["authorized"])
        first = self.admin_post("open")
        client.authorize_access(first["code"], root=self.root)
        before = path.read_bytes()
        with patch.object(client, "_access_request", return_value={"ok": True, "authorized": True}):
            self.assertFalse(client.access_allowed(self.root))
            with self.assertRaises(client.AccessUnavailable):
                client.authorize_access("invalid", root=self.root)
        self.assertTrue(before == path.read_bytes())
        with patch.object(client.os, "replace", side_effect=PermissionError):
            with self.assertRaises(client.AccessUnavailable):
                client.authorize_access(first["code"], root=self.root)
        self.assertTrue(before == path.read_bytes())
        self.assertFalse(list(path.parent.glob("access.json.tmp.*")))


if __name__ == "__main__":
    unittest.main()
