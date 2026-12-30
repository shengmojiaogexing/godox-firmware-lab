"""Bind the center-contact input and settings on the 168 x 96 M0 boards.

Only EXTI0_1's bit 0 reaches this selector. Keep the original debounce,
C mount auxiliary check, ready check, lamp controls and manual RF writer.
The cable on bit 2 and optical input on bit 1 do not enter the selector.
"""
from __future__ import annotations

import hashlib
import struct

from . import speedlite_menu_code as blob

BASE = 0x08003000
CENTER = 16
# Native record bit 1 is already taken by the protocol/range format. Use
# odd parity in the other half of the code space. Exclude all old records,
# erased storage and their one-bit neighbours. Index by flags[3:0], NO-OPT.
RECORDS = bytes(v for v in range(256) if not v & 2 and v.bit_count() % 2
                and all((v ^ old).bit_count() > 1 for old in (0, 1, 0xA4, 0xA5, 0xFF)))[:32]
# SHA-256 of each former renderer interior, after its replacement entry
# and before its return, alignment and literal pool.
_STANDARD = "ef89e49063c93379c43fedf3f47d9aa4e108af3ef65b8e658de101f707ef6baa"
_BODIES = (
    "9bbb897b5d475bcd63f1cf110e04fd4bc4f615910be6687b27fb964427137ad3",
    _STANDARD,
    "e7859421691d2acd33ac12555f1f0ba439b3e6b7b18889b9ac9d1fcf01fc49f2",
    _STANDARD,
    _STANDARD,
)


def bind(rom, spec, ext, start, draw_sites, bl):
    from .speedlite_menu import word
    from .shoot_speedlite import _fields
    from speedlite_cm0_native_ttl import _dec_ldr_pc

    def raw(addr, n):
        return rom[addr - BASE:addr - BASE + n]

    def literal(at):
        val = _dec_ldr_pc(rom, at)
        if not val:
            raise ValueError(f"Expected literal at {at:#x}")
        return val[1]

    mount = spec["id"][-1]
    irq = word(rom, BASE + (16 + 5) * 4) & ~1
    busy = irq + (0x14 if mount in "fp" else 0x12)
    block = literal(busy)
    if (raw(irq, 2) != b"\xf8\xb5" or literal(irq + 2) != 0x40010400
            or raw(busy + 2, 4) != b"\x00\x78\x00\x28" or not 0x20000100 <= block < 0x20002000):
        raise ValueError(f"Unexpected {spec['id']} EXTI0_1 input")
    # C first tests PB8, then the same PC0 fallback as the other boards.
    resume = irq + (0x26 if mount == "c" else 0x24)
    setup = mount in "sno"
    port = 0x48000400 if mount == "c" else 0x48000800
    if mount == "o":
        port = literal(irq + 0x1C)
    if mount == "c":
        if literal(irq + 0x20) != port:
            raise ValueError("Unexpected C input gate")
    elif not 0x20000100 <= literal(resume) < 0x20002000:
        raise ValueError("Unexpected contact lock")
    offsets = blob.OFFSETS
    code = bytearray(blob.CODE)
    blocks = ("pin_irq", "pin_manual", "pin_toggle", "pin_codes", "pin_lookup")
    sites = [address + 12 for address, *_ in draw_sites]
    starts = dict(zip(blocks, sites, strict=True))

    def ptr(name, value):
        struct.pack_into("<I", code, offsets["cfg_" + name], value)

    def call(label, src, dst):
        off = offsets["op_" + label]
        site = start + off if not src else starts[src] + off - offsets[src]
        code[off:off + 4] = bl(site, starts[dst])

    call("accept", None, "pin_toggle")
    call("lookup", None, "pin_lookup")
    starts["pin_slot"] = starts["pin_codes"] + 32
    call("slot", "pin_manual", "pin_slot")
    call("edge_check", "pin_irq", "pin_manual")
    call("menu_check", "pin_toggle", "pin_manual")
    ptr("meter", ext["nttl_ttl_ram"] - 1)
    ptr("cooldown", block - 14)
    ptr("choice", spec["settings_base"] + 15)
    ptr("port", port)
    ptr("continue", resume | 1)
    ptr("camera", spec["cfn_idx_ram"] + 1)
    ptr("group", ext["sa_gmode"] - 1)
    ptr("shoot", ext["opt_flag_addr"] + 1)
    ptr("records", starts["pin_codes"])
    ptr("map", starts["pin_codes"])
    struct.pack_into("<H", code, offsets["op_setup"], 0x4607 if setup else 0xBF00)  # mov r7,r0
    pro = ext["fs0f_kind"] == "pro"
    arrays, _ = _fields(rom, ext["fs0f_hook_site"] + (8 if pro else 6), True, pro)
    delta = 0 if mount == "c" else arrays[5] - arrays[3]
    if delta not in (0, 0x43, 0x44):
        raise ValueError("Unexpected group enable mask")
    struct.pack_into("<H", code, offsets["op_active"], 0x2100 | delta)
    code[offsets["pin_codes"]:offsets["pin_slot"]] = RECORDS
    patches = [(busy, raw(busy, 4), bl(busy, starts["pin_irq"]), "Center contact input")]
    for i, (label, following) in enumerate(zip(blocks, blocks[1:] + ("pin_end",), strict=True)):
        at = sites[i]
        n = 56 if i else 80
        body = bytes(code[offsets[label]:offsets[following]])
        if (at & 3 or hashlib.sha256(raw(at, n)).hexdigest() != _BODIES[i]
                or len(body) > n + 4 or (len(body) > n and raw(at + n, 4) != b"\xf0\xbd\0\0")):
            raise ValueError(f"Unexpected {spec['id']} renderer at {at:#x}")
        patches.append((at, raw(at, len(body)), body, f"Center contact {label}"))
    return code[:offsets["pin_irq"]], patches
