"""Carry the iT32's Shoot choice to a detachable X5.

The shoe has no display. Use bit 4 of the ratio byte in the existing
24-byte dock exchange. All seven decoders use its low nibble and bits
5..7 only. Read the last checksum-accepted mirror, never the UART buffer.
The command, packet size, checksum, ID and Direct EV flag stay intact.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from native_ttl_rx import t16_bl
from trigger_native_ttl import _T1Asm

from .it32_direct import _SLOTS
from . import x5_code, x5_center

_FLASH = 0x08000000
_RAM = 0x20000000
_CAVES = {"it32": 0x080ABFA0, "it32r": 0x0809E740, "it32_wz": 0x080A6200}


@dataclass(frozen=True)
class Shoe:
    accepted: int
    role: int
    mode: int
    groups: int
    prep: tuple[int, ...]


# The normal and HSS preparations call the same radio writer. For C
# there are three paths (M, mixed and TTL); S has a manual shortcut.
SHOES = (
    Shoe(0x31C, 0x133, 0x128, 0x149, (0x6570, 0x6658)),
    Shoe(0x474, 0x135, 0x128, 0x14D, (0x69C4, 0x6AA8)),
    Shoe(0x417, 0x17C, 0x171, 0x192, (0x5FB0, 0x6098)),
    Shoe(0x232, 0x150, 0x142, 0x169, (0x6EC4, 0x6EF4, 0x7070)),
    Shoe(0x390, 0x119, 0x10E, 0x12F, (0x7BF2, 0x7CC0, 0x84C4)),
    Shoe(0x46C, 0x137, 0x12A, 0x263, (0x69E0, 0x6AAA)),
    Shoe(0x232, 0x150, 0x142, 0x169, (0x6FE8, 0x7018, 0x7194)),
)


def _dock(d):
    from .cm4_proii import EXT_RAM_SHOOT, _ThumbAsm

    addr = _CAVES[d]
    a = _ThumbAsm(addr, addr + 64)
    a.and_i(0, 0, 0x1F)  # displaced mask on the next byte (Multi bitmap)
    a.push([0, 1])
    a.ldrb_i(1, 13, 16)  # [original SP + 8]
    a.and_i(1, 1, 0xEF)
    a.ldr_lit(0, EXT_RAM_SHOOT if d == "it32_wz" else 0x1000FF84)
    a.ldrb_i(0, 0)
    a.cmp_i(0, 1 if d == "it32_wz" else 0xA5)
    a.bcc16("ne", "store")
    a.orr_i(1, 1, 0x10)
    a.label("store")
    a.strb_i(1, 13, 16)
    a.pop([0, 1])
    a.bx_lr()
    return a.build()[0]


def _shoe(d, i, addr, delay):
    s = SHOES[i]
    brand, _, _, send, _ = _SLOTS[i]
    send += _FLASH
    # C has A-D in 0..3. Other shoes reserve slot 0 for local use.
    # The WZ host fills only the first four slots of the dock frame.
    first = int(brand != 1)
    end = 4 if d == "it32_wz" else 4 + first
    a = _T1Asm(addr)

    def load(reg, ram):
        a.ldr_lit(reg, _RAM + ram)
        a.ldrb_imm(reg, reg)

    def pause():
        a.movs(0, 200)
        a.bl(delay)

    def prop(key):
        a.mov(0, 4)
        a.movs(1, key)
        a.bl(send)
        pause()

    a.push(0x1F8)
    a.bl(send)  # B3, including its original sync bit
    load(0, s.accepted + 9)
    a.lsls(0, 0, 27)
    a.bcc("bpl", "return")
    load(0, s.role)
    a.cmp_imm(0, 3)
    a.bcc("bne", "return")
    load(0, s.mode)
    a.lsls(0, 0, 30)
    a.lsrs(0, 0, 30)
    a.cmp_imm(0, 2)
    a.bcc("bhs", "return")  # Multi has its own BD/BE/BF sequence
    pause()
    a.movs(4, first)
    a.ldr_lit(5, _RAM + s.groups)
    a.mov(6, 5)
    a.adds_imm8(6, 6)
    a.label("group")
    a.ldrb_reg(7, 5, 4)
    a.movs(2, 1)
    a.cmp_imm(7, 0)
    a.bcc("bne", "mode")
    if first:
        # The single-meter shoes have only A's gain. Never reuse a
        # previous photographer's TTL gain on a different group.
        a.cmp_imm(4, first)
        a.bcc("beq", "meter")
        a.movs(7, 2)
        a.b("mode")
    a.label("meter")
    a.movs(2, 0)
    a.label("mode")
    prop(0xB1)
    a.cmp_imm(7, 0)
    a.bcc("beq", "next")
    a.movs(2, 0xFF)
    a.cmp_imm(7, 1)
    a.bcc("bne", "off")
    a.ldrb_reg(2, 6, 4)
    a.label("off")
    prop(0xBC)
    a.label("next")
    a.adds_imm8(4, 1)
    a.cmp_imm(4, end)
    a.bcc("blo", "group")
    a.label("return")
    a.pop(0x1F8)
    return a.finish()[0]


_S_TRANSPORT = {
    "status": (288, "9d16f33a219ae248fd22506cef775767bdcdfed995257ef83f90705870bd94fb"),
    "hello": (76, "51b0dcaf98ab36ef1139e61f103d2109b37c86de8c8fa72d7d61da47c69803a2"),
}


def _transport(sub, payload):
    # Verify the whole old routine (including literals) before reusing its space.
    for name, va, code in x5_code.TRANSPORT[1]:
        at = sub.file_off + va - sub.sub_base
        size, digest = _S_TRANSPORT[name]
        previous = payload[at : at + size]
        if len(code) > size or hashlib.sha256(previous).hexdigest() != digest:
            raise ValueError(f"Unknown X5 S dock routine {name}")
        yield at, previous[:len(code)], code, f"X5 S dock {name}"


def patches(spec, base, payload, key=None, tx_id=0):
    d = spec.device_id
    if d not in _CAVES or len(spec.x5_subs) != len(SHOES):
        raise ValueError("unknown dock layout")
    yield from _transport(spec.x5_subs[4], payload)
    addr = _CAVES[d]
    code = _dock(d)
    at = spec.pogo_id_va + 0x70
    yield addr - base, b"\xff" * len(code), code, "iT32 Shoot to X5"
    yield at - base, bytes.fromhex("00f01f00"), t16_bl(at, addr), "X5 dock Shoot bit"
    for i, sub in enumerate(spec.x5_subs):
        yield from x5_center.patches(d, i, sub, payload, key, tx_id)
        start = sub.sub_base + sub.sub_len - 0x140
        code = _shoe(d, i, start, sub.delay_va)
        if len(code) > 132:
            raise ValueError(f"{sub.name} Shoot overflow")
        rel = sub.file_off - sub.sub_base
        yield rel + start, b"\xff" * len(code), code, f"X5 {sub.name} All-Shoot"
        for site in SHOES[i].prep:
            va = _FLASH + site
            yield (
                rel + va,
                t16_bl(va, _FLASH + _SLOTS[i][3]),
                t16_bl(va, start),
                f"X5 {sub.name} B3",
            )
