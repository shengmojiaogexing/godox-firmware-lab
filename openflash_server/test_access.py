"""Test the real Studio HTTP gate against an isolated authorization store."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

import openflash_update as client
from openflash_server import store
from studio import server


class AccessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for target, attr, value in ((store, "DATA_ROOT", self.root / "db"), (server, "REPO", str(self.root))):
            change = patch.object(target, attr, value)
            change.start()
            self.addCleanup(change.stop)
        store.init_db()

    def test_rotation_and_close(self):
        first = store.access_rotate(True, "admin", "admin", "546820728")
        for platform in ("windows", "android"):
            token = store.access_verify_code(first["code"], platform, "a")["token"]
            self.assertTrue(store.access_check(token, platform, "a")["authorized"])
            self.assertFalse(store.access_check(token, platform, "b")["authorized"])
        store.access_set_open(False, "admin", "admin")
        self.assertTrue(store.access_check(token, "android", "a")["authorized"])
        with self.assertRaisesRegex(ValueError, "未开放"):
            store.access_verify_code(first["code"], "windows", "b")
        second = store.access_set_open(True, "admin", "admin")
        self.assertNotEqual(first["code"], second["code"])
        self.assertFalse(store.access_check(token, "android", "a")["authorized"])
        with self.assertRaisesRegex(ValueError, "授权码不正确"):
            store.access_verify_code(first["code"], "android", "a")
        self.assertNotIn("code", store.access_snapshot())
        with self.assertRaises(ValueError):
            store.access_rotate(True, "admin", "admin", "bad")
        self.assertEqual(store.access_snapshot()["epoch"], second["epoch"])

    def test_flasher_requires_access_before_dispatch(self):
        httpd = server.make_server("127.0.0.1", 0, str(self.root / "builds"))
        self.addCleanup(httpd.server_close)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.shutdown)

        def request(route, body=None):
            url = "http://127.0.0.1:%d/api/" % httpd.server_port + route
            try:
                with urllib.request.urlopen(url, None if body is None else json.dumps(body).encode(), timeout=5) as r:
                    return r.status, json.load(r)
            except urllib.error.HTTPError as exc:
                return exc.code, json.load(exc)

        def transport(route, payload):
            return {"verify": store.access_verify_code, "check": store.access_check}[route](**payload)

        with patch.object(client, "_access_request", transport), patch.object(httpd, "get_flasher_manager") as mgr:
            for path in ("devices", "drivers", "drivers/install", "inspect", "pack-v2",
                         "scan-match", "direct-flash", "start"):
                st, res = request("flasher/" + path, None if path in ("devices", "drivers") else {})
                self.assertEqual(st, 403)
                self.assertTrue(res["access_required"])
            mgr.assert_not_called()
            self.assertEqual(request("generate", {})[0], 403)
            self.assertEqual(request("android-trigger/info")[0], 200)
            self.assertEqual(request("access/verify")[0], 404)
            first = store.access_set_open(True, "admin", "admin")
            self.assertEqual(request("access/verify", {"code":"wrong"})[0], 403)
            self.assertTrue(request("access/verify", {"code":first["code"]})[1]["authorized"])
            self.assertNotIn(first["code"], Path(client.access_file(self.root)).read_text())
            store.access_set_open(False, "admin", "admin")
            self.assertTrue(request("access")[1]["authorized"])
            self.assertEqual(request("flasher/start", {})[0], 400)
            store.access_set_open(True, "admin", "admin")
            self.assertFalse(request("access")[1]["authorized"])
            self.assertEqual(request("flasher/start", {})[0], 403)
            self.assertEqual(request("generate", {})[0], 403)


if __name__ == "__main__":
    unittest.main()
