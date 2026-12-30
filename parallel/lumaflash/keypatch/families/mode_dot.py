"""Mode row bounds and radio binding for 168 and 160 pixel dial panels."""
from __future__ import annotations

import struct

import antireplay
import mode_link

BASE = 0x08003000
FAST = 0
BACK = 16
RECEIVE = 36
BODY = 80
EXTRA = BODY + len(antireplay.emit_speck64_128_thumb1())


def guards(rom, start, dial, dec, inc):
    from .cm0_speedlite import _t_bl

    site = start + len(dial.CODE)
    for addr, label in ((inc - 2, FAST), (dec, BACK)):
        old = rom[addr-BASE:addr-BASE+4]
        if label == FAST:
            if old[:2] not in (b"\x11\x70", b"\x0a\x70", b"\x01\x70") or old[3] not in (41, 42):
                raise ValueError("Unexpected forward menu bound")
        elif old[1] not in (32, 33, 35) or old[2:] not in (
                b"\x11\x70", b"\x10\x70", b"\x08\x70", b"\xfb\xe7"):
            raise ValueError("Unexpected backward menu bound")
        yield addr, old, _t_bl(addr, site + label)


def attach(code, rom, start, dial, *, key, secure, station, digest, mode, fifo,
           sync, inc, previous=0):
    from .cm0_speedlite import _dec_bl
    from .trigger_cm0_m4 import _Thumb1Asm
    from speedlite_cm0_native_ttl import _dec_ldr_pc

    tick = struct.unpack_from("<I", rom, 60)[0] & ~1
    inc_tick = _dec_bl(rom, tick+2)
    clock = _dec_ldr_pc(rom, inc_tick)[1]
    if not 0x20000100 <= clock < 0x20001700 or clock & 3:
        raise ValueError("Unexpected millisecond clock")
    # Both native encoders store the cursor before a conditional branch.
    # Keep the original branch and flags, excluding LINK outside TX.
    site = start + len(dial.CODE)
    a = _Thumb1Asm(site)
    a.raw(rom[inc-BASE-2:inc-BASE])
    a.push(0x11f)
    a.bl(start + dial.OFFSETS["mode_limit"])
    a.emit16(0x9c00 | (rom[inc-BASE+1] & 7))
    a.cmp_reg(4, 0)
    a.pop(0x11f)
    a.nop()
    a.label("back")
    a.push(0x11f)
    a.bl(start + dial.OFFSETS["mode_wrap"])
    if not previous:  # V860 II-N G3 continues after the original STRB.
        a.ldr_lit(0, 0x08005179)
        a.emit16(0x9005)
    else:
        a.nop()
        a.nop()
    a.pop(0x11f)
    a.raw(bytes(8))
    a.label("receive")
    a.cmp_imm(0, 0x50)
    a.bne("ordinary")
    a.cmp_imm(1, mode_link.FIRST)
    a.blo("ordinary")
    a.cmp_imm(1, mode_link.FIRST + mode_link.LENGTH)
    a.bhs("ordinary")
    a.bl(start + dial.OFFSETS["mode_rx"])
    a.pop(0x1f8)
    a.label("ordinary")
    if previous:
        a.ldr_lit(3, previous | 1)
        a.emit16(0x4718)
    else:
        a.ldr_lit(3, 0x20000434)
        a.cmp_imm(0, 0x50)
        a.bx_lr()
    veneer, labels = a.finish()
    if len(veneer) > BODY or labels["back"] != site+BACK or labels["receive"] != site+RECEIVE:
        raise ValueError("Dial radio veneer layout")
    material = antireplay.derive_master_key_128(key, salt=mode_link.DOMAIN)
    struct.pack_into(
        "<9IHBB", code, dial.OFFSETS["radio_profile"], (site+BODY) | 1, *material,
        mode, fifo, clock, sync | 1, int(digest[:4], 16), station if secure else 0, 3 if secure else 2,
    )
    code.extend(veneer.ljust(BODY, b"\xff"))
    code.extend(antireplay.emit_speck64_128_thumb1())
