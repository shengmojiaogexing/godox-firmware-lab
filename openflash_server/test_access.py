"""Runtime access code rotation and local authorization invariants."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from openflash_server import store

class AccessTests(unittest.TestCase):
    def test_rotation_and_close(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            old = store.DATA_ROOT
            store.DATA_ROOT = Path(tmp)
            try:
                store.ensure_dirs(); store.init_db()
                first = store.access_rotate(True, "admin", "admin", "546820728")
                self.assertTrue(store.access_verify_code(first["code"], "windows", "a")["ok"])
                store.access_set_open(False, "admin", "admin")
                self.assertFalse(store.access_snapshot()["open"])
                with self.assertRaisesRegex(ValueError, "功能未开放"):
                    store.access_verify_code(first["code"], "windows", "b")
                second = store.access_rotate(True, "admin", "admin", "546820728")
                self.assertNotEqual(first["code"], second["code"])
                with self.assertRaisesRegex(ValueError, "授权码不正确"):
                    store.access_verify_code(first["code"], "windows", "a")
                self.assertTrue(store.access_verify_code(second["code"], "windows", "a")["ok"])
            finally:
                store.DATA_ROOT = old

if __name__ == "__main__":
    unittest.main()

