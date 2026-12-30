"""Validate both iT32R V1.02 revisions. Set OPENFLASH_TEST_IT32R to extra files."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import unittest

import common
import container
from devices import it32r as lamp


class IT32R(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = [Path(__file__).resolve().parents[1] / lamp.DEVICE["image"]]
        paths += [Path(x) for x in os.environ.get("OPENFLASH_TEST_IT32R", "").split(os.pathsep) if x]
        cls.images = {}
        for path in paths:
            if path == paths[0] and not path.is_file():
                continue
            source = path.read_bytes()
            digest = hashlib.sha256(source).hexdigest()
            if digest not in (lamp.SPEC.file_sha256, lamp.OFFICIAL_SPEC.file_sha256):
                raise AssertionError("unknown iT32R input")
            cls.images[digest] = source
        if not cls.images:
            raise unittest.SkipTest("iT32R firmware is not installed")

    def test_profile_and_exact_container(self):
        for digest, source in self.images.items():
            with self.subTest(digest=digest):
                official = lamp.is_official(source)
                info = common.stock_profile(lamp.DEVICE, digest)
                self.assertEqual(info["sha256"], digest)
                self.assertEqual(info.get("contributor"), "" if official else "T.hiery")
                self.assertEqual("原厂" in info["usage"]["off_state"], official)
                for key in (0x5261, 0x735A):
                    image, log = lamp.apply(source, key)
                    self.assertEqual(len(image), len(source))
                    details = container.verify(image)
                    self.assertTrue(details["ok"])
                    self.assertEqual(details["name"], "iT32R_V1.02.bin")
                    checks = lamp.verify(image, key)
                    self.assertEqual([msg for ok, msg in checks if not ok], [])
                    self.assertTrue(any("全部 7 份内嵌 X5" in msg for _, msg in checks))
                    self.assertEqual(any("X5 Sub#6 normal/HSS" in msg for _, msg in checks), not official)
                    self.assertTrue(log)
                    if official:
                        # Do not write any Test5 UI or TTL extension into erased
                        # factory space, even with a key other than the test default.
                        self.assertEqual(source[0x90350:0x9FF4C], image[0x90350:0x9FF4C])

    def test_unknown_input_and_invalid_output(self):
        for digest, source in self.images.items():
            with self.subTest(digest=digest):
                with self.assertRaises(ValueError):
                    lamp.apply(source[:-1] + bytes([source[-1] ^ 1]), 0x5261)
                image, _ = lamp.apply(source, 0x5261)
                self.assertFalse(all(ok for ok, _ in lamp.verify(image[:-1], 0x5261)))
                self.assertFalse(all(ok for ok, _ in lamp.verify(image, 0x735A)))
                for offset in (0x90350, 0x16F10, 0x1000, 0xA0000):
                    bad = bytearray(image[:lamp.SPEC.payload_size])
                    bad[offset] ^= 1
                    rebuilt = container.build(bytes(bad), lamp.SPEC.embedded_name)
                    checks = lamp.verify(rebuilt, 0x5261)
                    self.assertTrue(any(not ok for ok, _ in checks), hex(offset))
                    self.assertFalse(any("Unicorn" in msg for _, msg in checks))


if __name__ == "__main__":
    unittest.main()
