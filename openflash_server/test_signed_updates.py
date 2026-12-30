"""Real local signed publication / install / recovery. No production files or credentials."""
from concurrent.futures import ThreadPoolExecutor
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from cryptography.hazmat.primitives.asymmetric import rsa

import openflash_update as client
from openflash_server import store
from openflash_server.test_access_http import update_center


class SignedUpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.src = root / "source"
        self.local = str(root / "client")
        self.enterContext(patch.dict(os.environ, {"NO_PROXY": "127.0.0.1,localhost"}))
        self.enterContext(patch.object(store, "DATA_ROOT", root / "center"))
        self.enterContext(patch.object(store, "ENV_FILE", root / "empty"))
        self.enterContext(patch.object(store, "_SESSION_CACHE", {"key": self.key}))
        modulus = self.key.public_key().public_numbers().n.to_bytes(256, "big")
        self.enterContext(patch.object(client, "PUBLIC_N_B64", base64.b64encode(modulus).decode()))
        base = self.enterContext(update_center())
        self.enterContext(patch.object(store, "PUBLIC_BASE", base))
        self.enterContext(patch.object(client, "UPDATE_BASE", base))
        self.tree = self.src / "keypatch"
        (self.tree / "devices").mkdir(parents=True)
        (self.tree / "devices" / "__init__.py").write_text("# registered\n")
        (self.tree / "KEY.txt").write_text("ignored test fixture")
        self.windows = "9.1.2-r12"

    def content(self, version):
        (self.tree / "common.py").write_text("# " + version)
        result = store.build_content_pack(self.src, version=version)
        store.publish_content(version, "lab", "admin")
        return result

    def test_content_roundtrip_parallel_retry_rollback_and_local_cache(self):
        root = Path(client.content_root(self.local))
        self.content("lab.1")
        manifest = client.fetch_manifest("windows", self.windows)
        with ThreadPoolExecutor(3) as pool:
            results = list(pool.map(lambda _: client.install_content_pack(
                manifest, "windows", self.windows, self.local), range(3)))
        self.assertEqual(sum(bool(result["changed"]) for result in results), 1)
        self.assertFalse((root / "lab.1" / "keypatch" / "KEY.txt").exists())
        self.assertEqual(client.active_content_version(self.local), "lab.1")
        manual = root / "local-files"
        manual.mkdir()
        (manual / "untouched").write_bytes(b"marker")
        for version in ("lab.2", "lab.3"):
            self.content(version)
            client.install_content_pack(client.fetch_manifest("android", "4.4.1"), "android", "4.4.1", self.local)
        store.rollback_content("lab.1", "lab")
        manifest = client.fetch_manifest("windows", self.windows)
        self.assertEqual(client.install_content_pack(manifest, "windows", self.windows,
                                                     self.local)["previous"], "lab.3")
        self.assertEqual((root / "lab.1/keypatch/common.py").read_text(), "# lab.1")
        self.assertEqual((manual / "untouched").read_bytes(), b"marker")
        with patch.object(client.sys, "path", list(client.sys.path)):
            self.assertEqual(client.activate_content(self.local), "lab.1")
        (root / "lab.1/keypatch/common.py").write_text("# incomplete")
        with patch.object(client.sys, "path", list(client.sys.path)):
            original = client.sys.path[:]
            self.assertEqual(client.activate_content(self.local), "")
            self.assertEqual(client.sys.path, original)

    def test_damaged_local_pack_repair_keeps_previous_files_and_survives_interruption(self):
        self.content("lab.1")
        manifest = client.fetch_manifest("windows", self.windows)
        root = Path(client.content_root(self.local))
        client.install_content_pack(manifest, "windows", self.windows, self.local)
        target = root / "lab.1"
        module = target / "keypatch/common.py"
        module.write_text("# damage")
        state = client.check_updates("windows", self.windows, root=self.local)
        self.assertEqual(state["damaged_content"], "lab.1")
        self.assertEqual(state["current_content"], "")
        self.assertEqual(state["content_update"]["version"], "lab.1")
        before = (root / "current.json").read_bytes()
        move = os.replace

        def interrupted(src, dst):
            if Path(src).name == "tree" and Path(dst) == target:
                raise OSError("interrupted repair")
            return move(src, dst)

        with patch.object(client.os, "replace", side_effect=interrupted):
            with self.assertRaisesRegex(OSError, "interrupted repair"):
                client.install_content_pack(manifest, "windows", self.windows, self.local)
        self.assertEqual(module.read_text(), "# damage")
        self.assertEqual(before, (root / "current.json").read_bytes())
        self.assertTrue(client.install_content_pack(manifest, "windows", self.windows, self.local)["changed"])
        self.assertEqual(module.read_text(), "# lab.1")
        self.assertEqual(next((root / "_recovery").rglob("common.py")).read_text(), "# damage")
        self.assertIsNone(client.check_updates("windows", self.windows, root=self.local)["content_update"])
        (target / "openflash-pack.json").write_bytes(b"unrelated")
        with self.assertRaisesRegex(ValueError, "已保留原目录"):
            client.install_content_pack(manifest, "windows", self.windows, self.local)
        self.assertEqual((target / "openflash-pack.json").read_bytes(), b"unrelated")

    def test_publisher_matches_client_allowlist_for_actual_runtime_tree(self):
        files = store._collect_content(Path(__file__).resolve().parents[1])
        self.assertTrue(all(client._valid_pack_member(f) for f in files))
        self.assertIn("keypatch/devices/v1midf.py", files)
        self.assertIn("keypatch/devices/v1mids.py", files)
        self.assertIn("keypatch/families/v860ii_ttl.py", files)
        self.assertIn("keypatch/families/v860ii_check.py", files)
        for name in ("KEY.txt", "devices/dir/sub.py", "odd-file.py", "dev/tmp.py", "verify_x3.py"):
            self.assertFalse(store._is_content_file("keypatch/" + name))

    def test_signed_runtime_loads_all_devices_without_desktop_sources(self):
        repo = Path(__file__).resolve().parents[1]
        version = "local.integration.1"
        store.build_content_pack(repo, version=version)
        store.publish_content(version, "lab", "admin")
        manifest = client.fetch_manifest("windows", self.windows)
        client.install_content_pack(manifest, "windows", self.windows, self.local)
        with patch.object(client.sys, "path", list(client.sys.path)):
            self.assertEqual(client.activate_content(self.local), version)
            path = Path(client.sys.path[0])
        self.assertEqual(path, Path(client.content_root(self.local)) / version / "keypatch")
        # A fresh interpreter must not pick up an omitted module from this checkout.
        check = """
from pathlib import Path
import hashlib, sys
sys.path[:0] = [sys.argv[1], str(Path(sys.argv[1]).parent)]
from devices import DEVICE_IDS, load, list_load_errors
assert len(DEVICE_IDS) >= 127
for device in DEVICE_IDS:
    module = load(device)
    assert module is not None, list_load_errors()
    assert module.DEVICE["id"] == device
    if device in ("v860iin", "v860iic", "v860iin_g3"):
        stock = Path(sys.argv[2]) / module.DEVICE["image"]
        if stock.is_file():
            raw = stock.read_bytes()
            assert hashlib.sha256(raw).hexdigest() == module.DEVICE["sha256"]
            output, _ = module.apply(raw, 0x6B21)
            assert output and output != raw
"""
        run = subprocess.run([sys.executable, "-I", "-S", "-X", "utf8", "-c", check, str(path), str(repo)],
                             cwd=self.local, capture_output=True, encoding="utf8", timeout=90)
        self.assertEqual(run.returncode, 0, run.stderr[-1200:])
        valid, detail = store.validate_keypatch_tree(path.parent)
        self.assertTrue(valid, detail)
        # Import errors can pass compileall, and must still block publication.
        module = path / "devices" / "v860iin.py"
        self.assertTrue(module.is_file())
        module.write_text('raise RuntimeError("missing test dependency")\n', encoding="utf8")
        valid, detail = store.validate_keypatch_tree(path.parent)
        self.assertFalse(valid, detail)
        self.assertIn("v860iin", detail.lower())

    def test_reject_invalid_extra_members_and_failed_rollback_preserves_current(self):
        first = self.content("lab.1")
        client.install_content_pack(client.fetch_manifest("android", "4.4.1"), "android", "4.4.1", self.local)
        next_pack = self.content("lab.2")
        packs = store.DATA_ROOT / "content/packs"
        archive = packs / next_pack["filename"]
        with zipfile.ZipFile(archive, "a") as zf:
            zf.writestr("keypatch/extra.py", "# not in signed file list")
        manifest = client.fetch_manifest("android", "4.4.1")
        manifest["content"]["sha256"] = store.sha256_file(archive)
        with self.assertRaisesRegex(ValueError, "unlisted"):
            client.install_content_pack(manifest, "android", "4.4.1", self.local)
        self.assertEqual(client.active_content_version(self.local), "lab.1")
        self.assertFalse((Path(client.content_root(self.local)) / "lab.2").exists())
        (packs / first["filename"]).write_bytes(b"incomplete")
        with self.assertRaisesRegex(ValueError, "changed"):
            store.rollback_content("lab.1", "lab")
        self.assertEqual(store.current_content()["version"], "lab.2")
        with patch.object(client, "_download_to") as download:
            for version in ("../outside", "bad/name", "current.json", "C:/temporary"):
                manifest["content"]["version"] = version
                with self.assertRaises(ValueError):
                    client.install_content_pack(manifest, "android", "4.4.1", self.local)
            download.assert_not_called()

    def test_core_signed_roundtrip_and_damaged_retry_keeps_old_download(self):
        for platform, filename, version, current in (("windows", "Studio-9.1.exe", "9.1.2-r12", "9.1.2-r7"),
                                                      ("android", "Studio-4.4.apk", "4.4.1", "4.4.0")):
            with self.subTest(platform=platform):
                data = b"non-executable fixture " + platform.encode()
                store.store_core_release(platform, version, data, filename, version_code=20)
                updates = Path(client.openflash_root(self.local), "updates")
                downloaded = client.download_core_update(platform, current, root=self.local)
                self.assertEqual(Path(downloaded["path"]).read_bytes(), data)
                self.assertFalse(client.download_core_update(platform, version, root=self.local)["available"])
                public = store.DATA_ROOT / "core" / platform
                (public / filename).write_bytes(b"!" * len(data))
                with self.assertRaisesRegex(ValueError, "sha256"):
                    client.download_core_update(platform, current, root=self.local)
                self.assertEqual((updates / filename).read_bytes(), data)
                with self.assertRaisesRegex(ValueError, "changed"):
                    store.publish_core(platform, version, "lab", "admin")

    def test_core_must_match_platform_version_and_signature(self):
        version = self.windows
        store.store_core_release("windows", version, b"fixture", "lab.exe")
        path = store.DATA_ROOT / "core/windows/openflash-core-windows.json"
        original = path.read_bytes()
        with patch.object(client, "_download_to") as download:
            for mutation in ("missing", "wrong_platform", "wrong_version"):
                record = json.loads(original)
                del record["signature"]
                if mutation == "wrong_platform":
                    record["platform"] = "android"
                if mutation == "wrong_version":
                    record["core"]["version"] = "9.1.2-r9"
                if mutation != "missing":
                    record["signature"] = store.sign_bytes(store.canonical_json(record))
                path.write_text(json.dumps(record))
                with self.assertRaises(ValueError):
                    client.download_core_update("windows", "9.1.2-r7", root=self.local)
            download.assert_not_called()

    def test_failed_core_publish_and_duplicate_upload_do_not_replace_active_files(self):
        public = store.DATA_ROOT / "core/windows"
        old = store.store_core_release("windows", "1.0", b"original", "old.exe")
        snapshot = {f.name: f.read_bytes() for f in public.iterdir()}
        for version, filename in (("1.0", "new.exe"), ("2.0", "old.exe"), ("2.0", "OLD.EXE")):
            with self.assertRaisesRegex(ValueError, "已存在"):
                store.store_core_release("windows", version, b"different", filename)
        with patch.object(store, "sign_bytes", side_effect=ValueError("offline signer")):
            with self.assertRaisesRegex(ValueError, "offline signer"):
                store.store_core_release("windows", "2.0", b"new", "new.exe")
        replace = os.replace

        def interrupted(src, dest):
            if Path(dest).suffix == ".json":
                raise OSError("interrupted file write")
            return replace(src, dest)

        with patch.object(store.os, "replace", side_effect=interrupted):
            with self.assertRaisesRegex(OSError, "interrupted"):
                store.store_core_release("windows", "2.0", b"new", "new.exe")
        self.assertEqual({f.name: f.read_bytes() for f in public.iterdir()}, snapshot)
        self.assertEqual(len(store.list_core()["windows"]), 1)
        self.assertEqual(store.core_manifest_for("windows")["sha256"], old["release"]["sha256"])
        store.store_core_release("windows", "2.0", b"new", "new.exe")
        store.publish_core("windows", "1.0", "lab", "admin")
        self.assertEqual(store.core_manifest_for("windows")["filename"], "old.exe")
