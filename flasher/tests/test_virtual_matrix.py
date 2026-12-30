"""Replay all available images through the real protocol drivers and virtual bootloaders.

OPENFLASH_TEST_IMAGES may name extra fixture directories separated by os.pathsep.
Run python -m flasher.tests.test_virtual_matrix --write-index <new.tsv> to
provide the same private vectors to both Android test suites on this machine.
No hardware discovery, writes or network operations. Timing and USB power are not modeled.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import sys
import unittest

from flasher.engine import flash_firmware
from flasher.firmware_probe import inspect_firmware
from flasher.tests.test_flasher import MockG1XmegaDevice, MockG2Stm32DfuSeDevice, MockG3HidDevice
from flasher.usb_transport import DeviceInfo


def images():
    stock = Path(__file__).resolve().parents[2] / "devices"
    paths = set(stock.glob("*/firmware/*"))
    for extra in os.environ.get("OPENFLASH_TEST_IMAGES", "").split(os.pathsep):
        if extra:
            base = Path(extra).resolve(strict=True)
            paths.update(base.rglob("*") if base.is_dir() else [base])
    return sorted(p for p in paths if p.is_file() and p.suffix.lower() in {".bin", ".dfu", ".fri"})


def write_index(target):
    rows = []
    for path in images():
        if any(ch in str(path) for ch in "\t\r\n"):
            raise ValueError(f"Unsupported TSV filename: {path!r}")
        fw = inspect_firmware(path)
        if not fw.valid:
            raise ValueError(f"{path.name}: {fw.errors}")
        rows.append("\t".join((str(path), fw.format_id, str(fw.payload_size),
                               str(fw.base_addr or 0), fw.sha256,
                               hashlib.sha256(fw.payload).hexdigest())))
    if not rows:
        raise ValueError("No firmware fixtures found")
    with Path(target).open("x", encoding="utf-8", newline="\n") as output:
        output.writelines(row + "\n" for row in rows)
    print("Desktop / Android firmware vectors:", len(rows))


class VirtualMatrix(unittest.TestCase):
    def replay_image(self, path):
        fw = inspect_firmware(path)
        self.assertTrue(fw.valid, fw.errors)
        self.assertGreater(fw.payload_size, 0)
        dev = DeviceInfo("virtual", fw.protocol, fw.expected_vid, fw.expected_pid, "mock",
                         "mock://fixture", fw.target_mcu, g3_v2=fw.g3_is_v2_container,
                         g3_device_id=fw.model_hint if fw.g3_is_v2_container else "")
        if fw.protocol == "G1":
            tx = MockG1XmegaDevice(flash_size=0x20000)
        elif fw.protocol == "G2":
            tx = MockG2Stm32DfuSeDevice()
        else:
            tx = MockG3HidDevice(v2_mode=dev.g3_v2, device_id=dev.g3_device_id)
        # Passing a transport is essential. This intentionally exercises the write
        # path; dry_run=True would skip all frame generation and verification.
        result = flash_firmware(fw, dev, verify=True, transport=tx)
        self.assertEqual(result["bytes_written"], fw.payload_size)
        if fw.protocol != "G3":
            self.assertEqual(result["verified"], fw.payload_size)
        if fw.protocol == "G1":
            self.assertTrue(tx.erased and tx.app_started and tx.zero_dnload_after_start)
            start = fw.base_addr or 0
            self.assertEqual(tx.flash[start:start + fw.payload_size], fw.payload)
        elif fw.protocol == "G2":
            self.assertTrue(tx.left_dfu)
            self.assertEqual(tx.leave_addr, fw.base_addr)
            for target in fw.g2_targets:
                for element in target["elements"]:
                    offset = element["address"] - tx.flash_base
                    self.assertEqual(tx.flash[offset:offset + element["size"]], element["data"])
        else:
            self.assertEqual(tx.reconstructed_flash(fw.payload_size), fw.payload)
        return fw.format_id

    def test_all_available_images(self):
        paths = images()
        if not paths:
            self.skipTest("No private firmware fixtures")
        results = Counter()
        with ThreadPoolExecutor(max_workers=6) as pool:
            jobs = [(path, pool.submit(self.replay_image, path)) for path in paths]
            for path, job in jobs:
                with self.subTest(image=path.name):
                    results[job.result()] += 1
        self.assertEqual(sum(results.values()), len(paths))
        print("Virtual bootloader payloads:", dict(results), flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--write-index":
        write_index(sys.argv[2])
    else:
        unittest.main()
