"""Offline desktop/Android parity with the real generated Chaquopy sources.

Run with python -m unittest studio.tests.test_mobile_matrix -v. No network or USB.
CI checks the entire catalog. Local, registered stock images enable full builds.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[2]


def mobile_run(source: Path, work: Path):
    # -I -S prevents the desktop source tree, site packages and active packs
    # from making a missing Android module appear to exist.
    sys.path.insert(0, str(source))
    os.environ["OPENFLASH_DATA_DIR"] = str(work / "data")
    import mobile_studio_api as api

    rows = json.loads(api.list_devices_json())
    outputs = {}
    for item in json.loads((work / "inputs.json").read_text(encoding="utf8")):
        device = item["id"]
        raw = Path(item["image"]).read_bytes()
        variants = []
        for container in (False, True) if item["extra"] else (False,):
            result = api.generate_firmware(device, raw, 0x6B21, options_json=json.dumps(item["options"]),
                                           make_container=container)
            if not result["ok"]:
                raise RuntimeError(f"{device}: {result['error']}")
            payload = bytes(result["bytes"])
            if hashlib.sha256(payload).hexdigest() != result["sha256"] or result["size"] != len(payload):
                raise RuntimeError(f"{device}: incorrect mobile digest or size")
            variants.append([result["filename"], result["sha256"]])
        if api.generate_firmware(device, raw[:-1], 0x6B21)["ok"]:
            raise RuntimeError(f"{device}: accepted truncated stock")
        outputs[device] = variants
    (work / "mobile.json").write_text(json.dumps([rows, outputs]), encoding="utf8")


class MobileMatrix(unittest.TestCase):
    def test_g3_container_consistency(self):
        from flasher.firmware_probe import pack_g3_v2_container, unpack_g3_v2_container
        from studio.server import g3_container

        raw = b"\x00\x01" + bytes(range(256))
        for name in ("V480S.bin", "V480S_测试.bin", "x" * 65535):
            with self.subTest(name=name[:12]):
                blob = g3_container.build(raw, name)
                self.assertEqual(blob, pack_g3_v2_container(raw, name))
                self.assertEqual(g3_container.unpack(blob), unpack_g3_v2_container(blob))
                self.assertEqual(g3_container.unpack(blob)["payload"], raw)
        for build in (g3_container.build, pack_g3_v2_container):
            for name in ("", "  ", "V480S\x00.bin", "V480S\n", "灯" * 21846):
                with self.assertRaises(ValueError):
                    build(raw, name)
            with self.assertRaises(ValueError):
                build(b"", "V480S.bin")
        valid = g3_container.build(raw, "V480S.bin")
        for unpack in (g3_container.unpack, unpack_g3_v2_container):
            self.assertIsNone(unpack(raw))
            with self.assertRaises(ValueError):
                unpack(g3_container.MAGIC)
            for offset, replacement in ((0, 255), (-19, 255), (-11, 0), (-10, 0), (-9, 255)):
                damaged = bytearray(valid)
                damaged[offset] = replacement
                self.assertFalse(g3_container.verify(damaged)["ok"])
                with self.assertRaises(ValueError):
                    unpack(damaged)

    def test_registered_devices_and_outputs(self):
        from scripts import sync_android_python
        from studio import server
        from flasher.firmware_probe import inspect_firmware

        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            source = work / "generated"
            with patch.object(sync_android_python, "DST", source):
                sync_android_python.sync()
            (source / "mobile_studio_api.py").write_bytes(
                (ROOT / "android_trigger/app/src/main/python/mobile_studio_api.py").read_bytes())
            self.assertEqual((source / "openflash_update.py").read_bytes(), (ROOT / "openflash_update.py").read_bytes())
            self.assertEqual((ROOT / "android_trigger/app/src/main/python/openflash_update.py").read_bytes(),
                             (ROOT / "openflash_update.py").read_bytes())
            devices = {row["id"]: row for row in server._device_rows()}
            self.assertEqual(set(devices), set(server._device_ids()))
            self.assertGreater(len(devices), 0)
            ready = [d for d, row in devices.items() if row["firmware"]["matches"]]
            inputs, expected = [], {}
            formats = Counter()
            if ready:
                build = server.api_generate({"devices": ready, "key": "6B21", "verify": True,
                                             "auto_fetch": False, "container": True}, str(work / "builds"))
                with zipfile.ZipFile(work / "builds" / build["id"] / "all.zip") as archive:
                    self.assertEqual(len(archive.namelist()), len(set(archive.namelist())))
                    self.assertEqual(len(build["files"]), len(ready))
                    for entry in build["files"]:
                        did = entry["device"]
                        row = devices[did]
                        variants = []
                        self.assertTrue(entry["verify_results"], did)
                        self.assertTrue(all(r["ok"] for r in entry["verify_results"]), did)
                        for name in [entry["filename"], *entry["extra_files"]]:
                            data = archive.read(name)
                            parsed = inspect_firmware(data, filename=name)
                            self.assertTrue(parsed.valid, (did, parsed.errors))
                            self.assertGreater(parsed.payload_size, 0)
                            formats[parsed.format_id] += 1
                            variants.append([name, hashlib.sha256(data).hexdigest()])
                        self.assertEqual(variants[0][1], entry["sha256"], did)
                        expected[did] = variants
                        inputs.append({"id": did, "image": server._resolve(row["firmware"]["path"]),
                                       "options": {o["id"]: o["default"] for o in row.get("options", [])},
                                       "extra": bool(entry["extra_files"])})
            (work / "inputs.json").write_text(json.dumps(inputs), encoding="utf8")
            subprocess.run([sys.executable, "-I", "-S", "-X", "utf8", __file__, "--mobile", str(source), tmp],
                           cwd=work, check=True, timeout=900)
            rows, outputs = json.loads((work / "mobile.json").read_text(encoding="utf8"))
            self.assertEqual(set(devices), {row["id"] for row in rows})
            self.assertEqual(len(devices), len(rows))
            for row in rows:
                did = row["id"]
                with self.subTest(device=did):
                    desktop = devices[did]
                    self.assertEqual(row["role"], desktop["kind"])
                    self.assertEqual(row["version"], desktop["stock_version"])
                    if did in ("v860iin", "v860iin_g3", "v860iic"):
                        wanted = {"v860iin": ("G1", "V1.9", ".fri"),
                                  "v860iin_g3": ("G3", "V2.0", ".bin"),
                                  "v860iic": ("G1", "V1.8", ".fri")}
                        self.assertEqual((row["protocol"], row["version"], row["ext"]), wanted[did])
                    self.assertIn(desktop["original_sha256"],
                                  (row["stock_sha256"], row["alternate_stock_sha256"]))
                    if row["urls"]:
                        self.assertIn(row["official_sha256"], desktop["stock_digests"])
                        self.assertEqual(row["official_sha256"], desktop["firmware"]["official_sha256"])
                        self.assertEqual(bool(row["rar_sha256"]), any(u.lower().endswith(".rar") for u in row["urls"]))
                    controls = {o["id"]: o for o in desktop.get("options", [])}
                    self.assertEqual(set(controls), {opt["id"] for opt in row["options"]})
                    for opt in row["options"]:
                        ref = controls[opt["id"]]
                        if ref.get("desc") or ref.get("description"):
                            self.assertTrue(opt["description"], opt["id"])
                        self.assertEqual(opt["type"], ref.get("type", "bool"))
                        self.assertEqual(opt["default"], ref["default"])
                    if did in expected:
                        self.assertEqual(outputs[did], expected[did])
            print("Catalog:", len(rows), "stock images:", len(ready), "verified exports:", dict(formats))
            if not ready:
                self.skipTest("catalog checked, no local stock images for byte comparisons")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--mobile"]:
        mobile_run(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        unittest.main()
