"""Offline checks for the core version sent by the updater CLI."""
import io
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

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
