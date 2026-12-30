"""Closed, board-specific code budgets for the 64 KiB panels.

The LED and USB builds leave as few as zero bytes after the last page.
Specialize the boot clock routine for the *only* oscillator request, and
share the DMA channel selection. Retain the existing entries and ABI.
Never scan for erased-looking bytes in executable code. The original
routines, caller, stack arguments and HAL tick must match on installation.
"""
from dataclasses import dataclass
from hashlib import sha256
import struct

from . import mode_clock_code, mode_clock_f0_code, mode_dma_code, mode_dma_f0_code
from .cm0_speedlite import _dec_bl
from .panel_image import BASE

F, R = 0x08000000, 0x20000000
# DMA IRQ, oscillator setup, single BL, HAL tick (offsets from F/F/F/R).
BOARDS = {
    "xproc": (0x8094, 0x8CF8, 0xDEA2, 0x004),
    "xprof": (0x7964, 0x85C0, 0xBE9E, 0x004),
    "xpron": (0x7A44, 0x86A0, 0xC29E, 0x1D4),
    "xproo": (0x7C74, 0x8910, 0xBC86, 0x0F4),
    "xpros": (0x7A84, 0x86E0, 0xBECE, 0x0B8),
    "xprop": (0x7998, 0x8624, 0xC1C6, 0x100),
    "v350c": (0x6CC8, 0x792C, 0xE3B2, 0x120),
    "tt350c": (0x6C44, 0x78A8, 0xE242, 0x114),
    "tt350f": (0x6774, 0x73D0, 0xC116, 0x000),
    "v350f": (0x67BC, 0x7418, 0xC262, 0x22C),
    "tt350n": (0x6094, 0x6CF0, 0xBFBA, 0x004),
    "tt350s": (0x68EC, 0x7548, 0xC19A, 0x000),
    "tt350o": (0x6970, 0x760C, 0xBE96, 0x004),
    "tt350p": (0x679C, 0x7428, 0xC252, 0x230),
    "v350o": (0x69C0, 0x765C, 0xC012, 0x004),
    "v350s": (0x6998, 0x75F4, 0xC32A, 0x12C),
    "v350n": (0x6108, 0x6D64, 0xC13A, 0x004),
}
DMA = (
    "657bc5442fe629ec607ba493d873c90bd442969f16bb878bdfcd454fba98f062",
    "ac8b2476cdf8d2553980441e8ed5a4e8f3620a826ff1f14e8b909aa8277baca5",
)
ARGS = (
    "925a7be30182069785171df2f2a672d0df9c68621fc33d587bb2051521b4f982",
    "a23656319f4638ffb1987488c795179dfab311a1b522668515cb323b5bfc6c85",
)
CLOCK = (
    "0df3956e63183753e3b03e16b19e85be2f8eee6e829f922e972511f3c41c1155",
    "34d56b89a382606a9b467f7d441f0f55951e669b420128fdf44d3f3241213715",
    "19f93c79da0a0a6430f1925fd72fee054fbb67dfdad9c9c35c688360ab030b58",
)


@dataclass
class Region:
    address: int
    size: int
    code: bytes

    @property
    def cursor(self):
        return self.address + len(self.code)

    def put(self, code):
        start = self.cursor
        self.code += code
        if len(self.code) > self.size:
            raise ValueError(f"Radio section {self.address:#x} needs {len(self.code)} / {self.size}")
        return start

    def span(self):
        return slice(self.address - BASE, self.address + self.size - BASE)

    def image(self):
        return self.code.ljust(self.size, b"\xff")


def banks(did, rom=None):
    irq, osc, call, tick = BOARDS[did]
    f0 = did.endswith("p")
    dma = mode_dma_f0_code if f0 else mode_dma_code
    clock = mode_clock_f0_code if f0 else mode_clock_code
    for target in (dma, clock):
        if sha256(target.CODE).hexdigest() != target.SHA256:
            raise ValueError("Invalid compact HAL adapter")
    stub = struct.pack("<I", 0x2000ABC0)
    if clock.CODE.count(stub) != 1:
        raise ValueError("Missing HAL tick")
    small = Region(F + irq, 640 if f0 else 636, dma.CODE)
    large = Region(F + osc, 966 if f0 else 1086, clock.CODE.replace(stub, struct.pack("<I", R + tick)))
    if rom is not None:
        offset = F + call - BASE
        args = rom[offset-(30 if f0 else 20):offset]
        body = rom[large.span()]
        # Two L0 literal addresses (system speed and calibration) vary
        # by board. Neither is reached for the HSI/LSI argument mask.
        checked = body if f0 else body[:1016] + body[1024:]
        if (sha256(rom[small.span()]).hexdigest() != DMA[f0]
                or sha256(args).hexdigest() != ARGS[f0]
                or sha256(checked).hexdigest() != CLOCK[2 if did.endswith("o") else f0]):
            raise ValueError(f"{did}: unexpected DMA or oscillator layout")
        callers = []
        for i in range(0, len(rom)-3, 2):
            if rom[i+1] & 248 != 240:
                continue
            dest = _dec_bl(rom, BASE + i)
            if dest == large.address:
                callers.append(BASE + i)
            if dest and (small.address < dest < small.address + small.size or
                         large.address < dest < large.address + large.size):
                raise ValueError(f"{did}: branch into HAL block")
        if callers != [F + call] or struct.pack("<I", large.address + 1) in rom:
            raise ValueError(f"{did}: oscillator profile is not unique")
    return large, small


def bus_region(rom=None):
    """V350-C has no tail even in a plain build. Fold two more startup
    requests, retaining the boot error branches and the stock frequency
    and SysTick functions. TT350-C has room for an appended menu.
    """
    from . import mode_bus_code as target
    from .cm0_dfuse import t_bl

    irq, osc, caller, tick = BOARDS["v350c"]
    start = F + osc - 856
    call = F + caller + 26
    data = target.CODE
    if sha256(data).hexdigest() != target.SHA256 or target.OFFSETS["peripheral"]:
        raise ValueError("Invalid V350-C bus clocks")
    for before, after in (
        (0x2000ABC0, R + tick), (0x2000ABE0, R + 0x11C),
        (0x0800ABB1, F + 0x78A9), (0x0800ABA0, F + 0xFB54), (0x0800AB91, F + 0x7519),
    ):
        slot = struct.pack("<I", before)
        if data.count(slot) != (2 if before == 0x2000ABC0 else 1):
            raise ValueError("Missing V350-C clock binding")
        data = data.replace(slot, struct.pack("<I", after))
    region = Region(start, 712, data)
    old = start + 352
    if rom is not None:
        pos = F + caller - BASE
        if (sha256(rom[region.span()]).hexdigest() !=
                "bd4040b7bdd8d425359ce4677226a7b52691f63e73d9398112794af18bd4a94c"
                or sha256(rom[pos-20:pos+50]).hexdigest() !=
                "78e16a7da8b10aeb4a93c09b5916e1ca96bcfa19a4c28812c7e37327443f3883"):
            raise ValueError("Unexpected V350-C bus profile")
        entries = [(BASE+i, _dec_bl(rom, BASE+i)) for i in range(0, len(rom)-3, 2)
                   if rom[i+1] & 248 == 240]
        inside = [(site, dest) for site, dest in entries if dest and start <= dest < start+712]
        if inside != [(call, old), (call+20, start)] or any(
            struct.pack("<I", pc+1) in rom for pc in (start, old)
        ):
            raise ValueError("Unverified V350-C bus caller")
    return region, (call, t_bl(call, old), t_bl(call, start + target.OFFSETS["bus"]))
