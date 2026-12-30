"""Offline publication invariants, including concurrent drafts."""
import gc
import sqlite3
import tempfile
import unittest
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from openflash_server import store


class ReleaseStoreTests(unittest.TestCase):
    def test_connection_api_commit_rollback_and_release(self):
        with tempfile.TemporaryDirectory() as work, patch.object(store, "DATA_ROOT", Path(work)):
            store.init_db()
            with closing(store.db()) as con, con:
                con.execute("INSERT INTO state(key,value) VALUES('sample','before')")
            with self.assertRaisesRegex(ValueError, "aborted"):
                with store.db() as failed:
                    failed.execute("UPDATE state SET value='after' WHERE key='sample'")
                    raise ValueError("aborted")
            with self.assertRaises(sqlite3.ProgrammingError):
                failed.execute("SELECT 1")
            self.assertEqual(store.state_get("sample"), "before")

    def test_same_version_is_immutable(self):
        with tempfile.TemporaryDirectory() as work, patch.object(store, "DATA_ROOT", Path(work)), \
                patch.object(store, "sign_bytes", return_value="test-only"):
            store.init_db()
            tree = Path(work) / "keypatch"
            (tree / "devices").mkdir(parents=True)
            (tree / "devices" / "__init__.py").touch()
            source = tree / "common.py"
            source.write_bytes(b"# first")
            def build(_):
                try:
                    return store.build_content_pack(Path(work), version="abc")
                except ValueError as error:
                    self.assertIn("版本已存在", str(error))
                    return None
            with ThreadPoolExecutor(2) as pool:
                created = list(filter(None, pool.map(build, range(2))))
            self.assertEqual(len(created), 1)
            store.publish_content("abc", "test", "admin")
            before = store.current_content()
            source.write_bytes(b"# changed")
            self.assertIsNone(build(None))
            self.assertEqual(store.current_content(), before)
            package = Path(work) / "content" / "packs" / before["filename"]
            self.assertEqual(store.sha256_file(package), created[0]["sha256"])
            gc.collect()
