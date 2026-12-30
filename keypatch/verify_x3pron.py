"""Replay both X3 Pro-N V1.14 shoes, including the standard B6 and the BA path.

Run from the repository root with python keypatch/verify_x3pron.py -v.
OPENFLASH_TEST_X3PRON may contain additional local V1.14 file paths separated
by os.pathsep. Images must match one of the two exact registered inputs.
"""
from __future__ import annotations

import hashlib
import itertools
import os
from pathlib import Path
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_MCLASS, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (
    UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP,
)

from devices import x3pron as device
from families import x3pro_family, x3pro_revision
import verify_hss as tx
import x3pro_native_ttl as native


def _shoe_capture(image, mode, sync, flag, raw=54, iso=30, ack=None, stock=False):
    hs = native.get_spec("x3pron", image_size=len(image)).hs_spec
    shoe = image[device.SHOE_START:]
    cpu = Uc(UC_ARCH_ARM, UC_MODE_MCLASS | UC_MODE_THUMB)
    for base, size in ((0x08000000, 0x10000), (0x20000000, 0x4000), (0x48000000, 0x10000)):
        cpu.mem_map(base, size)
    cpu.mem_write(hs.hs_flash_base, shoe)
    # Run the F0's D0 byte-8 handler instead of placing the flag directly in RAM.
    cpu.mem_write(0x200002E2 + 8, bytes([mode]))
    load_mode = 0x080070B8 if len(image) == device.CURRENT_SIZE else 0x08007200
    cpu.emu_start(load_mode | 1, load_mode + 8, count=8)
    if tx._byte(cpu, hs.mode_ram) != mode:
        raise AssertionError("D0 protocol mode was not transferred to the F0")
    for pin, value in {0x7C: 0, 0x7D: 6, 0x7E: 6, 0x7F: 6, 0x80: 6,
                       0x9F: 26 if sync else 10, 0xA0: raw, 0xAD: iso,
                       0xE3: sync, 0x28: flag, 0xB2: 250}.items():
        tx._put(cpu, 0x20000000 + pin, value)

    spi = hs.spi0_va if stock else hs.spi1_va
    delay = hs.dly0_va if stock else hs.dly1_va
    stream = bytearray()
    release = []
    def peripheral(u, pc, size, ctx):
        if pc == spi:
            stream.append(u.reg_read(UC_ARM_REG_R0) & 255)
            u.reg_write(UC_ARM_REG_R0, stream[0] if ack is None else ack)
        elif pc != delay and pc not in hs.b6_noop_stubs:
            return
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    def gpio(u, kind, address, size, value, ctx):
        if address in (0x48000018, 0x48000418):
            release.append((address, value))

    cpu.hook_add(UC_HOOK_CODE, peripheral)
    cpu.hook_add(UC_HOOK_MEM_WRITE, gpio, begin=0x48000000, end=0x480007FF)
    sp, sentinel = 0x20003000, 0x20003F00
    cpu.reg_write(UC_ARM_REG_SP, sp)
    cpu.reg_write(UC_ARM_REG_LR, sentinel | 1)
    cpu.emu_start(hs.b6_fn_va | 1, sentinel, count=25000)
    if cpu.reg_read(UC_ARM_REG_PC) != sentinel or cpu.reg_read(UC_ARM_REG_SP) != sp:
        raise AssertionError("hot shoe did not return with its original stack")
    return bytes(stream), cpu.reg_read(UC_ARM_REG_R0), release


class Revisions(unittest.TestCase):
    def test_profiles_are_independent_and_size_alone_never_authorizes_a_patch(self):
        for spec, veto in ((device.SPEC, True), (device.CURRENT_SPEC, False), (device.SPEC, True)):
            hs = native.get_spec("x3pron", image_size=spec.image_size).hs_spec
            self.assertEqual(device.SHOE_START + hs.hs_img_size, spec.image_size)
            self.assertIs(hs.nikon_fp_veto, veto)
            self.assertTrue(hs.hs_cave_va + hs.hs_cave_size <= hs.spi1_va)
            self.assertTrue(hs.cave2_va + hs.cave2_size <= hs.dly1_va)
            with self.assertRaisesRegex(ValueError, "sha256"):
                device.apply(bytes(spec.image_size), 0x5261)


class Firmware(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = [Path(__file__).resolve().parents[1] / device.DEVICE["image"]]
        paths += [Path(x) for x in os.environ.get("OPENFLASH_TEST_X3PRON", "").split(os.pathsep) if x]
        cls.images = {}
        for path in paths:
            if not path.is_file() and path == paths[0]:
                continue
            data = path.read_bytes()
            spec = x3pro_revision.image_spec(device, data)
            if hashlib.sha256(data).hexdigest() != spec.sha256:
                raise AssertionError("unrecognized X3 Pro-N image")
            if len(data) not in cls.images:
                cls.images[len(data)] = data, device.apply(data, 0x5261)[0]
        if not cls.images:
            raise unittest.SkipTest("X3 Pro-N firmware is not installed")

    def test_unmodified_standard_metering_and_retry(self):
        for size, (stock, patched) in self.images.items():
            for hs, flag, level, iso in itertools.product((0, 1), (0, 1), (0, 54, 144, 255), (30, 96, 108)):
                with self.subTest(size=size, hs=hs, flag=flag, raw=level, iso=iso):
                    expect = _shoe_capture(stock, 0, hs, flag, level, iso, stock=True)
                    actual = _shoe_capture(patched, 0, hs, flag, level, iso)
                    self.assertEqual(actual, expect)
                    frame, status, _ = actual
                    self.assertEqual((frame[0], frame[-1], len(frame), status), (0xB6, 0xFF, 10, 0))
                    self.assertEqual(frame[1], int(hs and (not flag or size == device.CURRENT_SIZE)))
            self.assertEqual(_shoe_capture(patched, 0, 1, 0, ack=0),
                             _shoe_capture(stock, 0, 1, 0, ack=0, stock=True))

    def test_ba_ack_and_nack_preserve_chip_select_release(self):
        for size, (stock, patched) in self.images.items():
            for ack in (0xBA, 0, 0xFF, 0xB6):
                with self.subTest(size=size, ack=ack):
                    frame, status, released = _shoe_capture(patched, 1, 1, 1, raw=255, ack=ack)
                    self.assertEqual((frame[0], frame[-1], len(frame)), (0xBA, 0xFF, 22))
                    self.assertEqual((sum(frame[:-2]) + 1) & 255, frame[-2])
                    self.assertEqual(status, int(ack != 0xBA))
                    self.assertEqual(released, _shoe_capture(stock, 0, 1, 1, stock=True)[2])
                    if size == device.CURRENT_SIZE:
                        self.assertEqual(released, [(0x48000018, 0x8000), (0x48000418, 0x20)])

    def test_hss_and_ttl_follow_each_stock_hot_shoe(self):
        for size, (stock, patched) in self.images.items():
            radio = tx._Transmitter("x3pron", patched, proto=1, ttl=1)
            for hs, flag in ((1, 1), (1, 0), (0, 1), (0, 0), (1, 1)):
                with self.subTest(size=size, hs=hs, flag=flag):
                    reference = _shoe_capture(stock, 0, hs, flag, stock=True)[0]
                    high = reference[1]
                    fine, status, _ = _shoe_capture(patched, 1, hs, flag)
                    self.assertEqual(status, 0)
                    radio.fifo.clear()
                    radio.feed(fine[:-1])
                    self.assertEqual(radio.state(), (high, 0))
                    self.assertIn(bytes((0xA9, 80, 0xE0, 0x38 | high)), radio.fifo)
                    self.assertEqual(bytes.fromhex("a950c001") in radio.fifo, bool(high))
                    energy = 128 + round(2 * (54 + 2 * (144 - 30 + 6) - (312 if high else 282)) / 3)
                    self.assertIn(bytes((0xA9, 10, 0xE5, energy)), radio.fifo)
                    radio.fifo.clear()
                    radio.fire()
                    self.assertEqual(radio.fifo, [b"\xD5\x19"] * (1 if high else 2))

    def test_five_groups_signed_compensation_full_range_and_bad_frame_recovery(self):
        # A/B/C carry their own meter readings. D/E share A's reading but
        # must use their own compensation. Check the actual SPI parser and
        # RF FIFO, including extremes on both sides of an 8-bit rollover.
        corrections = (-18, 0, 18, -12, 12)
        for size, (_, patched) in self.images.items():
            radio = tx._Transmitter("x3pron", patched, proto=1, ttl=1)
            for index in range(5):
                tx._put(radio.u, radio.native.g_groups + index * 10, 1)
                tx._put(radio.u, radio.native.g_groups + index * 10 + 3, 0xC0)
            for high in (1, 0):
                frame = bytearray(_shoe_capture(patched, 1, high, 0)[0][:-1])
                stale = radio.state()
                radio.fifo.clear()
                radio.acks.clear()
                frame[-1] ^= 1
                radio.feed(frame)
                self.assertEqual((radio.fifo, radio.acks, radio.state()), ([], [], stale))
                limits = itertools.product((0, 54, 128, 255), (0, 96, 97, 108, 255), (-18, 0, 18))
                for level, iso, camera in itertools.chain(((x, 30, -6) for x in range(256)), limits):
                    readings = (level, 255 - level, 128, level, level)
                    frame[3:5] = bytes((iso, camera & 255))
                    frame[10:15] = bytes(x & 255 for x in corrections)
                    frame[15:18] = bytes(readings[:3])
                    frame[-1] = (sum(frame[:-1]) + 1) & 255
                    radio.fifo.clear()
                    radio.acks.clear()
                    radio.feed(frame)
                    self.assertEqual((radio.acks, radio.state()), ([0xBA], (high, 0)))
                    expected = []
                    for group, (raw, correction) in enumerate(zip(readings, corrections), start=10):
                        diff = raw + 2 * (144 - iso - camera - correction) - (312 if high else 282)
                        expected.append(bytes((0xA9, group, 0xE5, min(255, max(0, 128 + round(2 * diff / 3))))))
                    self.assertEqual([p for p in radio.fifo if p[2] == 0xE5], expected,
                                     (size, high, level, iso, camera))

    def test_no_padding_no_cross_revision_and_reversible(self):
        for size, (stock, patched) in self.images.items():
            with self.subTest(size=size):
                spec = x3pro_revision.image_spec(device, stock)
                self.assertEqual(len(patched), size)
                self.assertEqual(x3pro_family._unpatch(spec, patched, 0x5261, led_prog=True), stock)
                self.assertEqual(stock[0x1CC000:device.SHOE_START], patched[0x1CC000:device.SHOE_START])
                without, _ = device.apply(stock, 0x5261, {"native_ttl": False, "group_controls": True})
                self.assertEqual(without[device.SHOE_START:], stock[device.SHOE_START:])
                other_size = device.CURRENT_SIZE if spec is device.SPEC else device.SPEC.image_size
                with self.assertRaises(ValueError):
                    device.apply(stock[:other_size].ljust(other_size, b"\xff"), 0x5261)

    def test_no_shoe_test_paths_and_nikon_shots_through_v860ii(self):
        import verify_v860ii_ttl as rx

        buttons = ((0x08025420, 0x08025432), (0x0803070A, 0x0803071E),
                   (0x0803031A, 0x08030334), (0x080303A0, 0x080303CE))
        for size, (_, patched) in self.images.items():
            boards = {name: rx.board(name) for name in rx.MODELS}
            for proto, mode in itertools.product((0, 1), (0, 1, 2)):
                radio = tx._Transmitter("x3pron", patched, proto, 1, mode=mode)
                radio.call(tx.GROUP_SEND["x3pron"])
                setup = list(radio.fifo)
                copies = 2 if mode == 1 else 1
                for start, end in buttons:
                    radio.fifo.clear()
                    sp = radio.u.reg_read(UC_ARM_REG_SP)
                    radio.u.emu_start(start | 1, end, count=250000)
                    self.assertEqual((radio.u.reg_read(UC_ARM_REG_PC), radio.u.reg_read(UC_ARM_REG_SP)),
                                     (end, sp))
                    if mode == 2:
                        self.assertEqual(list(map(len, radio.fifo)), [12, 12])
                        continue
                    self.assertEqual(radio.fifo, [b"\xd5\x09"] * (2 * copies))
                if mode == 2:
                    continue  # protected transport is exercised in verify_hss
                tests = radio.fifo[::copies]
                for high in (0, 1, 0):
                    frame, status, _ = _shoe_capture(patched, proto, high, 0)
                    self.assertEqual(status, 0)
                    radio.fifo.clear()
                    radio.feed(frame[:-1])
                    properties = radio.fifo[::copies]
                    radio.fifo.clear()
                    radio.fire()
                    fast = bool(high and not proto and not mode)
                    self.assertEqual(radio.fifo, [b"\xd5" if fast else b"\xd5\x19"]
                                     * (1 if high else 2) * copies)
                    if proto:
                        self.assertIn(bytes((0xA9, 80, 0xE0, 0x38 | high)), properties)
                        self.assertIn(bytes((0xA9, 10, 0xE5, 116 if high else 136)), properties)
                    else:
                        self.assertIn(bytes.fromhex("a950c002"), properties)
                    for name, dev in boards.items():
                        with self.subTest(size=size, model=name, proto=proto, mode=mode, high=high):
                            g3 = isinstance(dev, rx.G3)
                            for packet in setup[::copies]:
                                dev.prop(*packet[1:])
                            for test in tests:
                                self.assertEqual(dev.trigger(test[1]), [50] if g3 else [8, 50, 1000])
                                self.assertFalse(dev.pwm)
                            for packet in properties:
                                dev.prop(*packet[1:])
                            self.assertEqual(dev.show(), 2)
                            self.assertEqual(dev.get(0x4A0) if g3 else dev.mem[dev.profile],
                                             1 if proto else 2)
                            self.assertEqual(dev.get(0x438) if g3 else dev.mem[dev.path.flag],
                                             26 if high else 10)
                            # A native fast shot fires on the RF edge. No
                            # second byte is available for the command handler.
                            pulse = dev.trigger(None if fast else radio.fifo[0][1])
                            if high:
                                self.assertEqual(len(dev.pwm), 81 if g3 else 151)
                                if proto:
                                    self.assertEqual(dev.pwm[0], (320, 33) if g3 else (400, 32))
                                else:
                                    self.assertEqual(dev.pwm[0], (320, 47) if g3 else (400, 44))
                            else:
                                self.assertFalse(dev.pwm)
                                if proto:
                                    self.assertEqual(pulse, [56] if g3 else [8, 55, 1000])
                            self.assertEqual(dev.trigger(tests[0][1]), [50] if g3 else [8, 50, 1000])
                            self.assertFalse(dev.pwm)
                            self.assertEqual(dev.trigger(ready=0), [])

    def test_reject_bad_instructions_before_emulating(self):
        for size, (_, patched) in self.images.items():
            hs = native.get_spec("x3pron", image_size=size).hs_spec
            for offset in (device.SHOE_START, size - 1, 0x100,
                           device.SHOE_START + hs.hs_cave_va - hs.hs_flash_base):
                with self.subTest(size=size, offset=offset):
                    damaged = bytearray(patched)
                    damaged[offset] ^= 1
                    checks = device.verify(bytes(damaged), 0x5261)
                    self.assertTrue(any(not ok for ok, msg in checks))
                    self.assertFalse(any("Unicorn" in msg for _, msg in checks))


if __name__ == "__main__":
    unittest.main()
