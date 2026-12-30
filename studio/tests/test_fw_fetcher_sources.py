"""Official source metadata and archive member regression coverage."""
from __future__ import annotations

import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

import studio.fw_fetcher as fetcher


class OfficialSourceTest(unittest.TestCase):
    def test_registered_downloads_are_pinned_and_board_specific(self):
        sources = fetcher.get_sources()
        manual = set(fetcher._device_ids()) - set(sources)
        self.assertEqual(manual, {"ad100proii", "ad600bm_g3", "v860iin_g3"})
        for did, source in sources.items():
            with self.subTest(device=did):
                mod = fetcher._load_device(did)
                self.assertIn(source["sha256"], (mod.DEVICE["sha256"], mod.DEVICE.get("alternate_sha256")))
                self.assertEqual(source["expected_filename"], Path(mod.DEVICE["image"]).name)
                self.assertTrue(source["urls"])
                self.assertEqual(bool(source["rar_sha256"]), any(
                    urlsplit(url).path.lower().endswith(".rar") for url in source["urls"]))
                for link in [*source["urls"], source["page_url"]]:
                    self.assertEqual(urlsplit(fetcher._encode_url(link)).scheme, "https")
        self.assertNotIn("https://www.godox.com.cn/Downloads/Godox_iT32_V1.18.zip", sources["it32_wz"]["urls"])
        self.assertIn("godox.com/", sources["it32r"]["urls"][0])
        for invalid in ("http://www.godox.com/file.zip", "https://www.godox.com.example.org/file.zip",
                        "https://www.godox.com@example.org/file.zip", "file:///test"):
            with self.assertRaises(ValueError):
                fetcher._encode_url(invalid)

    def test_force_rechecks_the_server_and_preserves_another_revision(self):
        early, latest = b"old file" * 1024, b"new file" * 1024
        first, second = [hashlib.sha256(x).hexdigest() for x in (early, latest)]
        info = {"id": "camera", "image": "devices/camera/firmware/dual.bin",
                "sha256": first, "alternate_sha256": second, "firmware_version": "V9.1.2"}
        module = SimpleNamespace(DEVICE=info)
        entry = {"urls": ["https://www.godox.com/sample.zip"], "sha256": second, "version": "V1.14"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(fetcher, "REPO", tmp), \
                patch.object(fetcher, "_load_device", return_value=module), \
                patch.object(fetcher, "_load_sources", return_value={"camera": entry}), \
                patch.object(fetcher, "_download_to_temp") as download:
            dst = Path(tmp, info["image"])
            dst.parent.mkdir(parents=True)
            dst.write_bytes(early)
            before = fetcher._build_device_status("camera", module, entry)
            self.assertEqual((before["matches"], before["different_revision"], before["version"]), (True, True, "V1.14"))
            self.assertEqual(fetcher.fetch_one("camera")["status"], "already_ready")
            download.assert_not_called()
            archive = Path(tmp, "test.zip")
            download.return_value = str(archive), entry["urls"][0]
            for payload in (b"bad", latest):
                with zipfile.ZipFile(archive, "w") as z:
                    z.writestr("renamed.bin", payload)
                outcome = fetcher.fetch_one("camera", force=True, crawl_fallback=False)
                self.assertEqual(outcome["ok"], payload == latest)
                self.assertEqual(dst.read_bytes(), early if payload != latest else latest)
            self.assertEqual(Path(tmp, outcome["backup"]).read_bytes(), early)
            self.assertFalse(fetcher._build_device_status("camera", module, entry)["different_revision"])
            backup = fetcher.install_firmware(str(dst), early, first, info)
            self.assertEqual(Path(tmp, backup).read_bytes(), latest)
            self.assertEqual(dst.read_bytes(), early)
            Path(tmp, outcome["backup"]).write_bytes(b"damaged")
            with patch.object(fetcher, "_crawl_fallback_urls") as crawl:
                outcome = fetcher.fetch_one("camera", force=True)
                self.assertFalse(outcome["ok"])
                self.assertIn("备份", outcome["error"])
                self.assertEqual(dst.read_bytes(), early)
                crawl.assert_not_called()

    def test_changed_rar_does_not_reach_external_unpacker(self):
        src = fetcher.get_sources()["v860iin"]
        with tempfile.TemporaryDirectory() as tmp, patch.object(fetcher, "_extract_with_external") as unpack:
            path = Path(tmp, "firmware.rar")
            path.write_bytes(b"Rar!\x1a\x07\x00" + b"changed" * 40)
            with self.assertRaisesRegex(ValueError, "RAR"):
                fetcher.read_official_archive(str(path), path.name, src, src["sha256"], src["expected_filename"], tmp)
            unpack.assert_not_called()

    def test_unregistered_rar_is_not_sent_to_system_tools(self):
        source = fetcher.get_sources()["x3pron"]
        with tempfile.TemporaryDirectory() as tmp, patch.object(fetcher, "_extract_with_external") as unpack:
            path = Path(tmp, "unknown.rar")
            path.write_bytes(b"Rar!\x1a\x07\x00" + b"unregistered")
            for name in ("unknown.rar", "mirror.zip"):
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, "RAR"):
                    fetcher.read_official_archive(
                        str(path), name, source, source["sha256"], source["expected_filename"], tmp)
            unpack.assert_not_called()

    def test_damaged_zip_falls_back_to_second_mirror_without_system_tools(self):
        payload = b"known input"
        digest = hashlib.sha256(payload).hexdigest()
        module = SimpleNamespace(DEVICE=dict(image="devices/test/firmware/app.bin", sha256=digest))
        urls = ["https://www.godox.com/first.zip", "https://www.godox.com.cn/second.zip"]
        source = dict(urls=urls, expected_filename="app.bin", sha256=digest)
        with tempfile.TemporaryDirectory() as tmp, patch.object(fetcher, "REPO", tmp), \
                patch.object(fetcher, "_load_device", return_value=module), \
                patch.object(fetcher, "_load_sources", return_value={"test": source}), \
                patch.object(fetcher, "_extract_with_external") as unpack, \
                patch.object(fetcher, "_download_to_temp") as download:
            first, second = Path(tmp, "first.zip"), Path(tmp, "second.zip")
            first.write_bytes(b"PK\x03\x04incomplete")
            with zipfile.ZipFile(second, "w") as z:
                z.writestr("app.bin", payload)
            download.side_effect = [(str(first), urls[0]), (str(second), urls[1])]
            result = fetcher.fetch_one("test", crawl_fallback=False)
            self.assertTrue(result["ok"], result)
            self.assertEqual(result["url"], urls[1])
            self.assertEqual(Path(tmp, module.DEVICE["image"]).read_bytes(), payload)
            unpack.assert_not_called()

    def test_nested_archives_skip_unregistered_rar_and_try_remaining_zips(self):
        payload = b"verified nested input"
        digest = hashlib.sha256(payload).hexdigest()
        inner = io.BytesIO()
        with zipfile.ZipFile(inner, "w") as z:
            z.writestr("firmware/app.bin", payload)
        with tempfile.TemporaryDirectory() as tmp, patch.object(fetcher, "_extract_with_external") as unpack:
            outer = Path(tmp, "outer.zip")
            with zipfile.ZipFile(outer, "w") as z:
                z.writestr("unknown.rar", b"Rar!\x1a\x07\x00unregistered")
                z.writestr("broken.zip", b"PK\x03\x04incomplete")
                z.writestr("good.zip", inner.getvalue())
            member = fetcher.read_official_archive(str(outer), outer.name, {}, digest, "app.bin", tmp)
            self.assertEqual(member, (payload, "firmware/app.bin"))
            unpack.assert_not_called()

    def test_registered_rar_inside_zip_is_checked_against_the_selected_model(self):
        payload = b"matched image"
        digest = hashlib.sha256(payload).hexdigest()
        archive = b"Rar!\x1a\x07\x00registered"
        source = {"rar_sha256": [hashlib.sha256(archive).hexdigest()]}

        def extract(path, directory):
            self.assertEqual(Path(path).read_bytes(), archive)
            Path(directory, "app.bin").write_bytes(payload)

        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(fetcher, "_extract_with_external", side_effect=extract) as unpack:
            path = Path(tmp, "download")
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("irrelevant.rar", b"Rar!\x1a\x07\x00other")
                z.writestr("official.rar", archive)
            path.write_bytes(b"PK00" + path.read_bytes())
            member = fetcher.read_official_archive(str(path), path.name, source, digest, "app.bin", tmp)
            self.assertEqual(member, (payload, "app.bin"))
            unpack.assert_called_once()

    def test_listing_fallback_reaches_page_sixteen_and_prefers_manufacturer_version(self):
        def page(url, timeout):
            index = int(url.rsplit("/", 1)[1])
            return [{"full_title": "X3 Pro-N", "version": "V1.14" if index == 16 else "V9.1.2",
                     "download_url": "https://www.godox.com/%d.zip" % index}], \
                   ("https://www.godox.com/%d" % (index+1) if index < 16 else None)
        with patch.object(fetcher, "_candidate_listing_pages", return_value=["https://www.godox.com/1"]), \
                patch.object(fetcher, "_fetch_listing_cached", side_effect=page) as request:
            result = fetcher._crawl_fallback_urls("x3pron", {"model": "X3 Pro-N", "version": "V9.1.2"},
                                                  {"version": "V1.14"}, set())
        self.assertEqual(request.call_count, 16)
        self.assertEqual(result[0], "https://www.godox.com/16.zip")

    def test_listing_recognizes_domestic_suffixes_and_integer_versions(self):
        page = "https://www.godox.com.cn/firmware-G3/"
        for title, model, version in (("iT32R_V1.02", "IT32R", "V1.02"),
                                      ("V1midS_V1.00", "V1MIDS", "V1.00"),
                                      ("X1R-N 固件 V22", "X1RN", "V22"),
                                      ("X1T-F 固件 V07", "X1TF", "V07")):
            with self.subTest(title=title):
                html = f'<div class="item"><div class="tit">{title}<a href="/file.zip"></a></div></div>'
                rows, _ = fetcher._parse_listing_page(html, page)
                self.assertEqual(rows[0]["version"], version)
                self.assertEqual(fetcher._normalize_model_key(rows[0]["full_title"]), (model, ""))

    def test_fallback_does_not_stop_at_an_identically_named_board(self):
        sources = fetcher.get_sources()
        for model, other in (("x1rn", "x1rn_g1"), ("x1rs_g1", "x1rs")):
            source = sources[model]
            wrong = sources[other]["urls"][0]
            moved = "https://www.godox.com.cn/Downloads/new-link.zip"
            root = source["page_url"]
            def listing(url, timeout):
                row = {"full_title": source["title"], "version": source["version"],
                       "download_url": wrong if url == root else moved}
                return [row], root + "next" if url == root else None
            with self.subTest(model=model), patch.object(fetcher, "_fetch_listing_cached", side_effect=listing):
                meta = fetcher._device_meta(model, fetcher._load_device(model))
                candidates = fetcher._crawl_fallback_urls(model, meta, source, set(source["urls"]))
                self.assertEqual(candidates, [moved])

    def test_x3pron_source_sha_and_domestic_member_name(self):
        source_path = Path(fetcher.HERE) / "official_sources.json"
        sources = json.loads(source_path.read_text(encoding="utf-8"))
        self.assertEqual(
            sources["x3pron"]["sha256"],
            "33b4c23add2be953e98f543a408ea182daea10bbc25ba57acd4964c6f66d0e56",
        )
        mod = fetcher._load_device("x3pron")
        meta = fetcher._device_meta("x3pron", mod)
        self.assertEqual(fetcher._download_digest(mod, meta, sources["x3pron"]),
                         sources["x3pron"]["sha256"])
        self.assertEqual(fetcher._download_digest(mod, meta, {"sha256": "a" * 64}), meta["sha256"])
        self.assertNotEqual(meta["sha256"], sources["x3pron"]["sha256"])
        payload = (b"X3 Pro N V1.14 fixture\n") * 8192
        expected = hashlib.sha256(payload).hexdigest()
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as zf:
            zf.writestr("domestic/X3pro_N_app_v1.14.bin", payload)
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(io.BytesIO(archive.getvalue())) as zf:
                result = fetcher._match_from_zip_obj(
                    zf, expected, "X3pro_N_v1.14_app.bin", tmp, 0
                )
        self.assertIsNotNone(result)
        self.assertEqual(result[1], "domestic/X3pro_N_app_v1.14.bin")
        self.assertEqual(result[0], payload)


if __name__ == "__main__":
    unittest.main()
