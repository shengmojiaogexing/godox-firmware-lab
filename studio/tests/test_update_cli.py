"""Offline checks for the core version sent by the updater CLI."""
import io
import http.client
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import openflash_update as updater


class UpdateCliTests(unittest.TestCase):
    def check_version(self, argv, platform, expected, env=None):
        with patch.dict(updater.os.environ, env or {}, clear=True), \
                patch.object(updater, "check_updates", return_value={"ok": True}) as check, \
                patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(updater._main(["--check", *argv]), 0)
            check.assert_called_once_with(platform, expected, updater.CHANNEL, root=None)

    def test_windows_default(self):
        self.check_version([], "windows", updater.CORE_VERSION_WINDOWS)

    def test_android_default(self):
        self.check_version(["--platform", "android"], "android", updater.CORE_VERSION_ANDROID)

    def test_version_overrides(self):
        env = {"OPENFLASH_CORE_VERSION": "4.3.3"}
        self.check_version(["--platform", "android"], "android", "4.3.3", env)
        self.check_version(["--core", "9.1.2-r5"], "windows", "9.1.2-r5", env)

    def test_service_errors_close_responses_and_recover_from_incomplete_reads(self):
        url = "https://example.test/service"
        for status, error in ((403, ValueError), (429, updater.AccessUnavailable),
                              (503, updater.AccessUnavailable)):
            stream = io.BytesIO(b'{"ok":false}')
            with patch.object(updater.urllib.request, "urlopen",
                              side_effect=HTTPError(url, status, "service", {}, stream)):
                with self.assertRaises(error) as raised:
                    updater._access_request("verify", {})
                self.assertIs(type(raised.exception), error)
                self.assertTrue(stream.closed)
        with patch.object(updater.urllib.request, "urlopen",
                          side_effect=http.client.IncompleteRead(b'{"ok":')):
            with self.assertRaises(updater.AccessUnavailable):
                updater._access_request("verify", {})
            with tempfile.TemporaryDirectory() as root:
                result = updater.access_status(root)
                self.assertTrue(result["unavailable"])
                self.assertFalse(result["authorized"])

    def test_download_retries_service_outage_but_not_missing_files(self):
        url = "https://example.test/package"
        with tempfile.TemporaryDirectory() as root, patch.object(updater.time, "sleep"):
            dest = Path(root) / "package"
            dest.write_bytes(b"existing")
            for status in (403, 404, 503):
                stream = io.BytesIO(b"unavailable")
                responses = [HTTPError(url, status, "service", {}, stream), io.BytesIO(b"complete")]
                with patch.object(updater.urllib.request, "urlopen", side_effect=responses) as calls:
                    if status == 503:
                        updater._download_to(url, str(dest))
                        self.assertEqual(calls.call_count, 2)
                        self.assertEqual(dest.read_bytes(), b"complete")
                    else:
                        with self.assertRaises(HTTPError):
                            updater._download_to(url, str(dest))
                        self.assertEqual(calls.call_count, 1)
                        self.assertEqual(dest.read_bytes(), b"existing")
                    self.assertTrue(stream.closed)
                    self.assertEqual(list(Path(root).iterdir()), [dest])

    def test_large_download_retries_transient_timeout_and_reports_progress(self):
        class Response:
            def __init__(self, chunks):
                self.chunks = iter(chunks)
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, _size):
                return next(self.chunks, b"")

        with tempfile.TemporaryDirectory() as root:
            path = str(Path(root) / "installer.exe")
            progress = []
            with patch.object(updater.urllib.request, "urlopen",
                              side_effect=[TimeoutError("slow first byte"), Response([b"installer", b""])]) as get:
                self.assertEqual(updater._download_to("https://example.test/installer.exe", path,
                                                       timeout=1, retries=1, progress=progress.append), path)
                self.assertEqual(get.call_count, 2)
            self.assertEqual(Path(path).read_bytes(), b"installer")
            self.assertEqual(progress, [9])

    def test_download_retries_discard_partial_bytes(self):
        class Response:
            def __init__(self, chunks):
                self.chunks = iter(chunks)
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, _size):
                return next(self.chunks, b"")

        with tempfile.TemporaryDirectory() as root:
            path = str(Path(root) / "installer.exe")
            failing = Response([b"partial"])
            def interrupted(_size):
                if not getattr(interrupted, "read_once", False):
                    interrupted.read_once = True
                    return b"partial"
                raise TimeoutError("connection stopped")
            failing.read = interrupted
            with patch.object(updater.urllib.request, "urlopen",
                              side_effect=[failing, Response([b"complete", b""])]) as get:
                updater._download_to("https://example.test/installer.exe", path, timeout=1, retries=1)
                self.assertEqual(get.call_count, 2)
            self.assertEqual(Path(path).read_bytes(), b"complete")
            self.assertFalse(list(Path(root).glob("*.part.*")))

    def test_oversized_download_is_not_retried(self):
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, _size):
                return b"too large"

        with tempfile.TemporaryDirectory() as root:
            path = str(Path(root) / "installer.exe")
            with patch.object(updater.urllib.request, "urlopen", return_value=Response()) as get:
                with self.assertRaisesRegex(ValueError, "download too large"):
                    updater._download_to("https://example.test/installer.exe", path,
                                         max_bytes=2, timeout=1, retries=2)
                get.assert_called_once()
            self.assertFalse(Path(path).exists())
            self.assertFalse(list(Path(root).glob("*.part.*")))

    def test_changed_digest_same_version_is_never_silently_accepted(self):
        manifest = {"content": {"version": "r10", "sha256": "a" * 64, "url": "unused"}}
        with patch.object(updater, "fetch_manifest", return_value=manifest), \
                patch.object(updater, "current_pointer", return_value={"version": "r10", "sha256": "b" * 64}), \
                patch.object(updater, "active_content_dir", return_value="exists"), \
                patch.object(updater, "_download_to") as download:
            with tempfile.TemporaryDirectory() as root:
                self.assertFalse(updater.check_updates("windows", "10", root=root)["ok"])
                with self.assertRaisesRegex(ValueError, "同一版本"):
                    updater.install_content_pack(manifest, "windows", "10", root=root)
                download.assert_not_called()

    def test_bundled_rules_win_over_older_automatic_pack_on_desktop_and_mobile(self):
        marker = "a" * 40
        old = {"version": "2026.12.26-aaaaaaa", "commit": marker}
        self.assertTrue(updater.bundled_rules_are_newer(old))
        self.assertTrue(updater.bundled_rules_are_newer({**old, "version": old["version"] + "-2"}))
        self.assertFalse(updater.bundled_rules_are_newer({**old, "version": "manual-rollback"}))
        self.assertFalse(updater.bundled_rules_are_newer({**old, "version": "2099.01.01-aaaaaaa"}))
        self.assertFalse(updater.bundled_rules_are_newer({**old, "commit": "b" * 40}))
        with tempfile.TemporaryDirectory() as root:
            base = Path(root, "openflash/content")
            (base / old["version"] / "keypatch").mkdir(parents=True)
            updater._write_json_atomic(str(base / "current.json"), old)
            with patch.object(updater, "fetch_manifest", return_value={"content": old}):
                for platform in ("windows", "android"):
                    result = updater.check_updates(platform, "10.0", root=root)
                    self.assertTrue(result["ok"])
                    self.assertEqual(result["skipped_older_content"], old["version"])
                    self.assertIsNone(result["content_update"])
                    self.assertEqual(updater.active_content_dir(root), "")
                    self.assertEqual(updater.current_pointer(root), old)

    def test_checkout_prefers_source_only_for_an_older_auto_snapshot(self):
        commit = "a" * 40
        with tempfile.TemporaryDirectory() as root, patch("subprocess.run") as git:
            Path(root, ".git").mkdir()
            with patch.object(updater, "current_pointer", return_value={"version": "manual", "commit": commit}):
                self.assertFalse(updater.checkout_supersedes_pack(root))
                git.assert_not_called()
            with patch.object(updater, "current_pointer", return_value={"version": "2026.12.26-aaaaaaa", "commit": commit}):
                git.return_value.returncode = 1
                self.assertFalse(updater.checkout_supersedes_pack(root))
                git.return_value.returncode = 0
                self.assertTrue(updater.checkout_supersedes_pack(root))
