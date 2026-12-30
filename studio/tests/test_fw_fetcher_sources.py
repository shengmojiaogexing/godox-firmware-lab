"""Official source metadata and archive member regression coverage."""
from __future__ import annotations

import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import studio.fw_fetcher as fetcher


class OfficialSourceTest(unittest.TestCase):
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
