"""Run the iT32 V1.18 preset entry points in the locally rebuilt ARM image.

Usage: python verify_storage.py /path/to/preset.bin
The actual firmware handles snapshots, journaling, compaction and group updates.
Only the hardware-facing flash routines, scheduler and radio are simulated.
No device is connected and the input file is read-only.
"""
from pathlib import Path
import hashlib
import sys
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import (
    UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_PRIMASK,
    UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP,
)

FIELDS, SAVE, APPLY, DELETE, CLEAR, READ_ALL, SET_ALL = range(0x08094000, 0x0809401C, 4)
BASE, JOURNAL, SIZE = 0x0800C000, 0x0800B000, 4096
MODE, POWER, FEC, EXTRA = 0x20000AFA, 0x1000FF20, 0x20000B26, 0x1000FFA0
ZOOM, MODEL = 0x1000FD80, 0x1000FC90
REGS = UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
PIN = '5224dc87280c61d3552e1e2ce20cbc498bfaea83e9aaf84a3208d46da1aa2185'


class Board:
    def __init__(self, image, mount=1, sector=None):
        self.u = u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        u.mem_map(0x08000000, 0x100000)
        u.mem_map(0x10000000, 0x10000)
        u.mem_map(0x20000000, 0x30000)
        u.mem_map(0x40023000, 0x1000)
        u.mem_write(BASE, image)
        u.mem_write(JOURNAL, sector if sector is not None else b"\xff" * SIZE)
        self.mount = mount
        self.busy = False
        self.writes = self.erases = 0
        self.fail_at = None
        self.radio = []
        self.drop_at = None
        self.active = 0xFFFF
        for addr, value in ((0x200000BC, 3 if mount else 1), (0x200000C9, mount),
                            (0x20000828, 3), (0x20000829, 5), (0x2000082B, 17),
                            (0x20000AF9, 1), (ZOOM + 34, 100)):
            self.put(addr, value)
        self.put(MODEL, 0x1105 | ((3 if mount else 1) << 16) | mount << 24, 4)
        self.put(MODEL + 104, 2)
        self.ready = True
        for pc in (0x19E80, 0x19DA8, 0x19DBC, 0x17D68, 0x2A204,
                   0x8B058, 0x533FC, 0x9F5FC, 0x9F600, 0x8D326, 0x36C28):
            u.hook_add(UC_HOOK_CODE, self.hardware, begin=0x08000000 + pc, end=0x08000000 + pc)

    def put(self, addr, value, size=1):
        self.u.mem_write(addr, value.to_bytes(size, 'little'))

    def get(self, addr, size=1):
        return int.from_bytes(self.u.mem_read(addr, size), 'little')

    def sector(self):
        return bytes(self.u.mem_read(JOURNAL, SIZE))

    def hardware(self, u, address, size, _):
        # See storage.ld for the ROM entry points. The NOR stub accepts one
        # aligned word per operation and reports a failed program at fail_at.
        pc = address - 0x08000000
        r0, r1, r2, r3 = (u.reg_read(r) for r in REGS)
        result = 0
        if pc == 0x19E80:
            self.busy = True
        elif pc == 0x19DA8:
            self.busy = False
        elif pc == 0x19DBC:
            if not self.busy or r0 != 2 or r1 % 4 or not JOURNAL <= r1 <= JOURNAL + SIZE - 4:
                raise AssertionError(("invalid program", r0, hex(r1)))
            if self.fail_at == self.writes or self.get(r1, 4) != 0xFFFFFFFF:
                result = 1
            else:
                self.put(r1, r2, 4)
                self.writes += 1
        elif pc == 0x17D68:
            u.mem_write(JOURNAL, b"\xff" * SIZE)
            self.erases += 1
        elif pc == 0x2A204:  # device settings, outside the preset journal
            u.mem_write(JOURNAL + 0x800, bytes(u.mem_read(0x200011A8, 80)))
        elif pc == 0x8B058:  # group availability supplied by the panel
            result = self.active << 1
        elif pc == 0x9F600:  # power_ready
            result = int(self.ready)
        elif pc == 0x8D326:  # checked_a9
            self.radio.append((r1, r2, r3))
            result = int(len(self.radio) != self.drop_at)
        u.reg_write(UC_ARM_REG_R0, result)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    def call(self, entry, *args):
        u = self.u
        sp, stop = 0x2002E000, 0x2002FC00
        u.reg_write(UC_ARM_REG_SP, sp)
        u.reg_write(UC_ARM_REG_LR, stop | 1)
        for reg, val in zip(REGS, args):
            u.reg_write(reg, val)
        try:
            u.emu_start(entry | 1, stop, count=1500000)
        except Exception as exc:
            raise AssertionError(('emulation error', hex(entry), hex(u.reg_read(UC_ARM_REG_PC)))) from exc
        if u.reg_read(UC_ARM_REG_PC) != stop or u.reg_read(UC_ARM_REG_SP) != sp:
            raise AssertionError(("entry did not return", hex(entry), hex(u.reg_read(UC_ARM_REG_PC))))
        if u.reg_read(UC_ARM_REG_PRIMASK) or self.busy:
            raise AssertionError(("incomplete transaction", hex(entry)))
        return u.reg_read(UC_ARM_REG_R0)

    def stage(self, value):
        for i in range(5):
            self.put(MODE + i, (i + value) % 2 + 1)
            self.put(POWER + i, 28 + i + value % 60)
            self.put(FEC + i, (10 + value + i) % 37)
        for i in range(12):
            self.put(EXTRA + 2 * i, 1 + ((i + value) % 2))
            self.put(EXTRA + 2 * i + 1, 32 + i + value % 50)
        self.put(ZOOM + 32, 0xFFFF, 2)
        for i in range(16):
            self.put(ZOOM + i, (value + i) % 10)
            self.put(MODEL + 40 + i, (value + i) % 3)
            self.put(MODEL + 56 + i, 20 + (i + value) % 80)
        self.put(0x20000AE8, value % 2)
        self.put(0x20000AE9, value % 10)

    def live(self):
        def data(address, size):
            return bytes(self.u.mem_read(address, size))
        n = 4 + self.mount
        return ((data(MODE, n), data(POWER, n), data(FEC, n), data(EXTRA, 24)),
                (data(ZOOM, 16), data(ZOOM + 32, 2)),
                (data(MODEL + 40, 32), data(0x20000AE8, 2) if self.mount else b''))


class StorageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not getattr(cls, "image", None):
            raise unittest.SkipTest("pass the rebuilt iT32 preset.bin to verify_storage.py")
        if hashlib.sha256(cls.image).hexdigest() != PIN:
            raise AssertionError("wrong input, use the pinned preset-page build")

    def test_masks_slots_and_cold_boot(self):
        for mount in (0, 1):
            for mask in range(1, 8):
                board = Board(self.image, mount)
                for slot in range(8):
                    with self.subTest(mount=mount, mask=mask, slot=slot):
                        board.stage(2 + slot)
                        self.assertEqual(board.call(SAVE, slot, mask), 0)
                        count = board.writes
                        self.assertEqual(board.call(SAVE, slot, mask), 0)
                        self.assertEqual(board.writes, count, "saving identical contents wore the journal")
                        boot = Board(self.image, mount, board.sector())
                        boot.stage(17)
                        original = boot.live()
                        self.assertEqual(boot.call(FIELDS, slot), mask)
                        self.assertEqual(boot.call(APPLY, slot), 0)
                        expected = tuple(bank if mask & (1 << i) else original[i]
                                         for i, bank in enumerate(board.live()))
                        self.assertEqual(boot.live(), expected)
                        self.assertEqual(boot.writes, 0)
                        self.assertEqual(boot.call(DELETE, slot), 0)
                        erased = Board(self.image, mount, boot.sector())
                        self.assertEqual(erased.call(FIELDS, slot), 0)
                        self.assertNotEqual(erased.call(APPLY, slot), 0)
                        self.assertEqual(erased.call(DELETE, slot), 0)
                        self.assertEqual(erased.writes, 0)

    def test_unavailable_fields_and_bounds(self):
        board = Board(self.image)
        board.stage(3)
        self.assertEqual(board.call(READ_ALL), 0)
        for slot, mask in ((8, 1), (255, 7), (0, 0), (0, 8), (0, 255)):
            self.assertNotEqual(board.call(SAVE, slot, mask), 0)
        self.assertNotEqual(board.call(SET_ALL, 1), 0)
        board.put(0x20000828, 2)
        self.assertNotEqual(board.call(SAVE, 0, 4), 0)
        self.assertEqual(board.writes, 0)
        self.assertEqual(board.call(SAVE, 0, 3), 0)
        self.assertEqual(board.call(FIELDS, 0), 3)

    def test_interrupted_save_and_all_shoot(self):
        board = Board(self.image)
        board.stage(3)
        self.assertEqual(board.call(SAVE, 4, 7), 0)
        count = board.writes
        self.assertEqual(board.call(SET_ALL, 0xA5), 0)
        self.assertEqual(board.call(SET_ALL, 0xA5), 0)
        self.assertEqual(board.writes, count + 3)
        # Each combined snapshot is two records of 12 words. The group flag
        # consumes three. Interrupt each word with the previous value committed.
        for entry, args, words in ((SAVE, (4, 7), 24), (SET_ALL, (0,), 3)):
            for pos in range(words):
                with self.subTest(entry=hex(entry), failed_word=pos):
                    failed = Board(self.image, sector=board.sector())
                    failed.stage(9)
                    failed.fail_at = pos
                    self.assertNotEqual(failed.call(entry, *args), 0)
                    boot = Board(self.image, sector=failed.sector())
                    self.assertEqual(boot.call(READ_ALL), 0xA5)
                    self.assertEqual(boot.call(APPLY, 4), 0)
                    self.assertEqual(boot.live(), board.live())
                    boot.stage(9)
                    self.assertEqual(boot.call(entry, *args), 0)
                    retry = Board(self.image, sector=boot.sector())
                    self.assertEqual(retry.call(READ_ALL), 0xA5 if entry == SAVE else 0)
                    self.assertEqual(retry.call(APPLY, 4), 0)
                    self.assertEqual(retry.live(), boot.live() if entry == SAVE else board.live())

    def test_rollover_keeps_all_slots(self):
        board = Board(self.image)
        expected = {}
        for n in range(45):
            board.stage(n)
            if n == 2:
                self.assertEqual(board.call(SET_ALL, 0xA5), 0)
            self.assertEqual(board.call(SAVE, n % 8, 7), 0)
            expected[n % 8] = board.live()
            boot = Board(self.image, sector=board.sector())
            self.assertEqual(boot.call(READ_ALL), 0xA5 if n >= 2 else 0)
            for slot, value in expected.items():
                self.assertEqual(boot.call(APPLY, slot), 0, (n, slot))
                self.assertEqual(boot.live(), value)
        self.assertGreater(board.erases, 1)

    def test_clear_needs_both_radio_frames_and_keeps_saved_slots(self):
        board = Board(self.image)
        board.stage(3)
        board.call(SAVE, 1, 7)
        sector, previous = board.sector(), board.live()
        board.ready = False
        self.assertNotEqual(board.call(CLEAR), 0)
        self.assertEqual(board.live(), previous)
        self.assertEqual(board.radio, [])
        board.ready, board.drop_at = True, 4
        self.assertNotEqual(board.call(CLEAR), 0)
        self.assertEqual(board.radio, [(0xB1, 1, 10), (0xBC, 255, 10), (0xB1, 1, 11), (0xBC, 255, 11)])
        self.assertEqual(board.get(POWER + 1), 70)
        self.assertEqual(board.get(POWER + 2), previous[0][1][2])
        board.active &= ~1
        board.radio.clear()
        board.drop_at = None
        self.assertEqual(board.call(CLEAR), 0)
        self.assertEqual(board.radio[:2], [(0xB1, 1, 11), (0xBC, 255, 11)])
        self.assertEqual(len(board.radio), 30)
        self.assertEqual(board.live()[0][1], bytes([70]) * 5)
        self.assertEqual(board.get(ZOOM + 32, 2), 0)
        self.assertEqual(board.sector(), sector)
        self.assertEqual(board.call(APPLY, 1), 0)
        self.assertEqual(board.live(), previous)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python verify_storage.py /path/to/preset.bin")
    StorageTests.image = Path(sys.argv[1]).read_bytes()
    unittest.main(argv=[sys.argv[0]], verbosity=2)
