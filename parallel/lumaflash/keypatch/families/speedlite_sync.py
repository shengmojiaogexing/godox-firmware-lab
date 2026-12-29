"""Protect the decoded camera command, through B4 and any HSS FIFO preload."""

from __future__ import annotations

import struct

from speedlite_cm0_native_ttl import _dec_bl, _dec_ldr_pc

from . import speedlite_menu_code as asm
from .speedlite_icons import BASE, SPACE

F = 0x08000000
STATE = 0x20000020  # reserved exception slots 8/9, not radio state or persistent data
# Each group is (camera parser, BL sites). O has two encodings. S can
# enter via the short or long packet handler. PRE-only dispatch is separate.
CAMERA = {
    "v1c": ((0x13854, 0x13F32),),
    "v1s": ((0x12A24, 0xC2AA, 0xFF22),),
    "v1n": ((0x12A0C, 0x1147A),),
    "v1f": ((0x12B48, 0x104B0),),
    "v1o": ((0x123BC, 0x11182), (0x12310, 0x111AA)),
    "v1p": ((0x12AE8, 0x100B8),),
    "v1proc": ((0x13F9C, 0x1467A),),
    "v1pron": ((0x1339C, 0x11DAA),),
    "v1pros": ((0x133A4, 0xC9EA, 0x107B2),),
    "v1prof": ((0x1358C, 0x10DDC),),
    "v1proo": ((0x12E10, 0x11B7E), (0x12D64, 0x11BA6)),
    "v860iiic": ((0x13998, 0x14076),),
    "v860iiis": ((0x12CD4, 0xC47E, 0x10196),),
    "v860iiin": ((0x12D0C, 0x1177E),),
    "v860iiif": ((0x12F2C, 0x10800),),
    "v860iiio": ((0x12724, 0x11502), (0x12678, 0x1152A)),
}
# C/N housekeeping delays *after* main preparation. Stack displacement
# at these calls is exactly the register list of the native parser PUSH.
TAIL = {
    "v1c": (0x13AF0, 0x13BE6),
    "v1proc": (0x14238, 0x1432E),
    "v860iiic": (0x13C34, 0x13D2A),
    "v1n": (0x12C86,),
    "v1pron": (0x13616,),
    "v860iiin": (0x12F86,),
}


def tick(rom):
    vector = struct.unpack_from("<I", rom, 15 * 4)[0] & ~1
    inc = _dec_bl(rom, vector + 2)
    if not inc or rom[inc - BASE + 2 : inc - BASE + 10] != bytes.fromhex(
        "0168491c01607047"
    ):
        raise ValueError("Unexpected SysTick counter")
    return _dec_ldr_pc(rom, inc)[1]


def bind(rom, spec, ext, slots, bl):
    name = spec["id"]
    code = bytearray(asm.CODE)
    names = asm.OFFSETS
    changes = []

    def ptr(label, address):
        struct.pack_into("<I", code, names["cfg_" + label], address)

    def half(label, value):
        struct.pack_into("<H", code, names["op_" + label], value)

    def branch(op, target):
        site = slots[1] + names["op_" + op] - names["shoe_parser"]
        delta = target - site - 4
        if delta & 1 or not -2048 <= delta < 2048:
            raise ValueError("Shoe jump out of range")
        half(op, 0xE000 | ((delta // 2) & 0x7FF))

    def hook(addr, orig, stub):
        changes.append(
            (addr, bl(addr, orig), bl(addr, stub), "Camera exposure " + name)
        )

    pair = name[-1] in "fop"
    ptr("shoe_choice", spec["settings_base"] + 15)
    ptr("shoe_icer", 0xE000E180)
    branch("guard", slots[0])
    for j, (body, *sites) in enumerate(CAMERA[name]):
        ptr(f"parser{j}", F + body + 1)
        for site in sites:
            hook(F + site, F + body, slots[1] + 4 * j)

    segments = [("shoe_guard", "shoe_parser"), ("shoe_parser", "shoe_pair")]
    if pair:
        irq = struct.unpack_from("<I", rom, 21 * 4)[0] & ~1
        read = irq + 0x32
        gpio = _dec_bl(rom, read)
        if not gpio or _dec_ldr_pc(rom, read - 2)[1] != 0x48000800:
            raise ValueError("Unexpected PC0 qualification")
        hook(read, gpio, slots[1] + names["shoe_level"] - names["shoe_parser"])
        at = names["op_read_pc0"]
        code[at : at + 4] = bl(slots[1] + at - names["shoe_parser"], gpio)
        branch("pair", slots[2])
        ptr("shoe_tick", tick(rom))
        ptr("shoe_state", STATE)
        ptr("shoe_shot", ext["nttl_ttl_ram"] - 1)
        segments.append(("shoe_pair", "shoe_tail"))
    elif name in TAIL:
        parser = F + CAMERA[name][0][0]
        n = 8 if name.endswith("n") else 6
        if rom[parser - BASE : parser - BASE + 2] != bytes(
            (0xFE if n == 8 else 0xF8, 0xB5)
        ):
            raise ValueError("Unexpected camera stack layout")
        half("saved", 0x9900 | n)
        half("consumed", 0x9200 | n)
        ptr("shoe_iser", 0xE000E100)
        delay = _dec_bl(rom, F + TAIL[name][0])
        keep = spec["delay_us"]
        if (
            not delay
            or rom[delay - BASE : delay - BASE + 48]
            != rom[keep - BASE : keep - BASE + 48]
        ):
            raise ValueError("Unexpected post-exposure delay")
        ptr("shoe_delay", keep | 1)
        for site in TAIL[name]:
            hook(F + site, delay, slots[2])
        segments.append(("shoe_tail", "shoe_end"))

    for slot, (start, end) in zip(slots, segments):
        part = bytes(code[names[start] : names[end]])
        if len(part) > SPACE:
            raise ValueError("Shoe guard too large")
        offset = slot - BASE
        changes.append(
            (slot, rom[offset : offset + len(part)], part, "Camera IRQ guard " + start)
        )
    return changes


def fast_timer(rom, spec):
    # Timer armed by the one-byte D5 preload (SRX followed by 100).
    cmd = spec["write_cmd"]
    timers = []
    for o in range(0, len(rom) - 14, 2):
        if (
            rom[o : o + 2] == b"\x34\x20"
            and rom[o + 8 : o + 12] == bytes.fromhex("64200870")
            and _dec_bl(rom, BASE + o + 2) == cmd
        ):
            timers.append(_dec_ldr_pc(rom, BASE + o + 6)[1])
    (timer,) = timers
    return timer


def retire(rom, spec, ext, reserve, start, code, bl):
    """Cancel a rejected PC0 main and retire stale high-speed preloads.
    A stale strobe on N would otherwise replace the next normal D5 19.
    """
    names = asm.OFFSETS
    patches = []
    data = bytearray(asm.CODE)
    close, pair, cleanup, finish = reserve
    fast = spec["id"][-1] in "nf"
    irq = struct.unpack_from("<I", rom, 21 * 4)[0] & ~1
    sites = [
        BASE + off
        for off in range(irq - BASE, irq - BASE + 0x190, 2)
        if rom[off - 2 : off] == b"\1\x20"
        and rom[off + 4 : off + 6] == b"\2\x20"
        and rom[off + 10 : off + 12] == b"\xf8\xbd"
    ]
    (addr,) = sites
    ack = _dec_bl(rom, addr)
    if (
        not ack
        or ack != _dec_bl(rom, addr + 6)
        or _dec_ldr_pc(rom, ack + 2)[1] != 0x40010400
    ):
        raise ValueError("Unexpected PC0/PC1 acknowledgement")
    patches.append(
        (addr, bl(addr, ack), bl(addr, close), "Retire only the pending PC0 round")
    )
    pointers = {
        "shoe_ack": ack | 1,
        "shoe_exti": 0x40010400,
        "shoe_command": ext["nttl_ttl_ram"] - 1,
        "guard_state": STATE,
        "guard_tick": tick(rom) if spec["id"][-1] in "fop" else 0,
        "guard_cleanup": cleanup | 1,
        "flush": cleanup | 1,
        "fast_timer": fast_timer(rom, spec) if fast else 0,
    }
    for key, value in pointers.items():
        struct.pack_into("<I", data, names["cfg_" + key], value)
    for src, slot, label, dest in (
        (
            "shoe_close",
            close,
            "retire",
            finish + names["shoe_consumed"] - names["shoe_supersede"],
        ),
        ("shoe_cleanup", cleanup, "shoe_idle", spec["write_cmd"]),
        ("shoe_cleanup", cleanup, "shoe_flush", spec["write_cmd"]),
        ("shoe_cleanup", cleanup, "shoe_length", spec["write_reg"]),
    ):
        off = names["op_" + label]
        data[off : off + 4] = bl(slot + off - names[src], dest)
    jump = names["op_finish"]
    delta = pair - (finish + jump - names["shoe_supersede"] + 4)
    if delta & 1 or not -2048 <= delta < 2048:
        raise ValueError("PC0 close out of range")
    struct.pack_into("<H", data, jump, 0xE000 | (delta // 2 & 0x7FF))
    off = names["op_supersede"]
    if fast:
        code[off : off + 4] = bl(start + off, finish)
    else:
        code[off - 2 : off + 6] = b"\0\xbf" * 4
    labels = (
        "shoe_close",
        "shoe_retire",
        "shoe_cleanup",
        "shoe_supersede",
        "shoe_limit",
    )
    for slot, label, end in zip(reserve, labels[:-1], labels[1:], strict=True):
        piece = bytes(data[names[label] : names[end]])
        if len(piece) > 44:
            raise ValueError("Exposure close overflow")
        patches.append(
            (
                slot,
                rom[slot - BASE : slot - BASE + len(piece)],
                piece,
                "Retire PC0 " + label,
            )
        )
    return patches
