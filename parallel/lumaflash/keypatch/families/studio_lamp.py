"""Volatile modeling pulses on the older ARM studio heads.

Combine the existing C.Fn section and the output controls under one undo
table. All release hooks are calls to the board's original pin driver.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import struct

from . import lighting, mode_strobe, pack_lamp_code as dual, studio_lamp_code as asm
from .cm0_flash import t_bl
from .panel_section import Section

F, R = 0x08000000, 0x20000000
DISABLED = 0x8000
EXTRA = 960


@dataclass(frozen=True)
class Head:
    sp: int
    state: int
    on: int
    key: tuple[int, int]
    task: tuple[int, int]
    gpio: int
    # First PA7 / PB4 edge in RX, manual/contact and local release paths.
    shots: tuple[int, ...]
    line: tuple[int, ...] = ()
    port: int = 0x48000000
    pin: int = 128
    inter: int = 0
    head: int = 0
    stops: tuple[int, ...] = ()
    connected: int = 0
    timer: int = 0
    enable: tuple[int, ...] = ()
    disable: tuple[int, ...] = ()
    start: int = 0x30EC


# The small RAM record is above the native stack, separate from settings
# and other extensions. The first word of each image fixes the stack top.
HEADS = {
    "ad100": Head(0xCD0, 0xCD8, 0x16A, (0x8F4C, 0x9198), (0xD02C, 0x98F8), 0x7426,
                  (0xC5F6, 0xC6AA, 0xC518, 0x9200, 0x92C8, 0x9CEA, 0x9D4C),
                  timer=0x260, enable=(0x6D74, 0x9966), disable=(0x6DC8, 0x9978, 0x9984)),
    "ad300": Head(0x8F8, 0x900, 0x196, (0x88B0, 0x8A98), (0xC9D0, 0x99FC), 0x6CFA,
                  (0xBE30, 0xBEE2, 0xBD68, 0x9310, 0x93C4, 0x9C3E, 0x9CA0),
                  timer=0x41C, enable=(0x6648, 0x9A40, 0x9A96, 0x9AD2),
                  disable=(0x669C, 0x9AA6, 0x9AE4, 0x9AF0)),
    "ad200": Head(0x8B0, 0x8B8, 0x16F, (0x8A84, 0x8D08), (0xBDEE, 0x9C14), 0x6E9E,
                  (0xC39E, 0xC50A, 0xC400, 0x959C, 0x9650, 0x9E4A, 0x9EAC),
                  (0x9C60, 0x9C6A, 0x9C9A, 0x9CD0), 0x48001400, 1,
                  head=0x1D0, stops=(0x1C2, 0x212)),
    "ad200a": Head(0x750, 0x758, 0x53, (0x8910, 0x8B94), (0xBE30, 0x9A90), 0x6D06,
                   (0xC252, 0xC3BE, 0xC2B4, 0x9408, 0x94BC, 0x9CC6, 0x9D28),
                   (0x9ADC, 0x9AE6, 0x9B16, 0x9B4C), 0x50001C00, 1,
                   head=0x0A, stops=(0xA6, 0x101)),
    "ad200_v1": Head(0x738, 0x740, 0x52, (0x8170, 0x84FC), (0xB5E0, 0x9038), 0x65BA,
                     (0xBA0A, 0xBB76, 0xBA6C, 0x89F0, 0x8AA4, 0x9272, 0x92D4),
                     (0x9084, 0x908E, 0x90BE, 0x90F4), 0x50001C00, 1,
                     head=0x0A, stops=(0x9E, 0xE8), start=0x30F0),
    "ad400": Head(0x1838, 0x1840, 0x126, (0xA184, 0xA488), (0xE6F4, 0xAB4C), 0x8A72,
                  (0xDAF8, 0xDBB0, 0xDA48, 0xA52C, 0xA5C4, 0xAE34, 0xAE9E),
                  (0xAC08, 0xAC4E), inter=0x13EA, stops=(0x17A, 0x174, 0x13D, 0x129)),
    "ad600pro": Head(0x1830, 0x18B0, 0x132, (0x9F1E, 0xA218), (0xE654, 0xA8DC), 0x881E,
                     (0xD966, 0xDA20, 0xD8BE, 0xA2BC, 0xA354, 0xABC0, 0xAC2A),
                     (0xA998, 0xA9DC), inter=0x1296, stops=(0x18A, 0x184, 0x149, 0x135)),
    "ad1200": Head(0x1838, 0x1840, 0x15E, (0xA47E, 0xA740), (0xE802, 0xAE1C), 0x8DCA,
                   (0xDAB2, 0xDB70, 0xD9FC, 0xDA98, 0xA7EC, 0xA878, 0xA892, 0xB100, 0xB16A),
                   (0xAEDA, 0xAF26), 0x48000C00, inter=0x13CA,
                   stops=(0x1E0, 0x1DA, 0x174, 0x161), connected=0x1FE),
    "ad600bm_g3": Head(0xCC8, 0xCD0, 0x120, (0x9F02, 0x9FF0), (0xE044, 0xA740), 0x7E8E,
                       (0xD3BC, 0xD474, 0xD31A, 0xA08C, 0xA124, 0xA954, 0xA9BE),
                       (0xA7A8,), inter=0x13E, stops=(0x132, 0x18B), start=0x30F0),
}


PACK = Head(0x2038, 0x2040, 0x1D7, (0x13C0C, 0xD430), (0x145C4, 0xE968),
            0xB282, (), inter=0x1834, start=0x31A4)
# Only these literals feed release/hold tests. Preserve the cached byte
# used by the display and storage, but avoid a one-task delay at a shot.
INTER = {
    "ad400": (0x188, (0x772C, 0xAD24, 0xDD5C)),
    "ad600pro": (0x198, (0x7544, 0xAAB0, 0xDBCC)),
    "ad1200": (0x1ED, (0x7AC4, 0xDD3C)),
    "p2400": (0x22C, (0x9430, 0x12048)),
}
PACK_LOADS = {
    0xDDA0: ("main", "3548364f"), 0x11B9E: ("main", "3748374f"),
    0xEE14: ("alternate", "33493248"), 0xEF7E: ("alternate", "31492f48"),
    0x11D38: ("alternate", "36493548"),
}


def pack_parts(payload, start):
    if (hashlib.sha256(dual.CODE).hexdigest() != dual.SHA256 or start & 3
            or struct.unpack_from("<I", payload)[0] != R + PACK.sp):
        raise ValueError("Unexpected pack lamp program or stack")
    ops = {}

    def assign(offset, label, old, *, pointer=False):
        addr = F + offset
        dest = start + dual.OFFSETS["lamp_" + label]
        if payload[offset - 0x3000:offset - 0x3000 + 4] != old or addr in ops:
            raise ValueError(f"Unexpected dual modeling site {addr:#x}")
        ops[addr] = struct.pack("<I", dest + 1) if pointer else t_bl(addr, dest)

    assign(PACK.start, "boot", struct.pack("<I", F + 0x30C1), pointer=True)
    for label, (site, target) in (("key", PACK.key), ("key_b", (0x13C18, 0xD488)), ("task", PACK.task)):
        assign(site, label, t_bl(F + site, F + target))
    for site in (0xEADC, 0xEB30, 0xEBD2, 0xEC0E):
        assign(site, "compare", t_bl(F + site, F + 0xABB8))
    for site, (label, pair) in PACK_LOADS.items():
        assign(site, label, bytes.fromhex(pair))
    return dual.CODE, ops


def parts(h, payload, start):
    if h is PACK:
        return pack_parts(payload, start)
    if (hashlib.sha256(asm.CODE).hexdigest() != asm.SHA256 or start & 3
            or h.state < h.sp or struct.unpack_from("<I", payload)[0] != R + h.sp):
        raise ValueError("Unexpected studio lamp program or stack")
    cfg = (R + h.state, F + h.key[1] + 1, F + h.task[1] + 1, F + h.gpio + 1,
           h.port, h.pin, F + h.enable[0] + 1 if h.enable else 0,
           F + h.disable[0] + 1 if h.disable else 0)
    addresses = (h.timer, h.on, h.inter, h.head, h.head + 3 if h.head else 0,
                 *h.stops, *(0 for _ in range(4 - len(h.stops))), h.connected)
    code = bytearray(asm.CODE)
    struct.pack_into("<I", code, asm.OFFSETS["lamp_table"], start + len(code))
    struct.pack_into("<I", code, asm.OFFSETS["lamp_gpio"], F + h.gpio + 1)
    code.extend(struct.pack("<18I", *cfg, *(R + p if p else 0 for p in addresses)))
    ops = {}

    def add(offset, prev, label, link=True):
        addr = F + offset
        dest = start + asm.OFFSETS["lamp_" + label]
        old = t_bl(addr, F + prev) if link else struct.pack("<I", F + prev + 1)
        if payload[offset - 0x3000:offset - 0x3000 + 4] != old or addr in ops:
            raise ValueError(f"Unexpected modeling site {addr:#x}")
        ops[addr] = t_bl(addr, dest) if link else struct.pack("<I", dest + 1)

    add(h.start, 0x30C0, "boot", False)
    add(*h.key, "key")
    add(*h.task, "task")
    for offset in h.line:
        add(offset, h.gpio, "line")
    for offset in h.shots:
        add(offset, h.gpio, "shot")
    for command, calls in (("enable", h.enable), ("disable", h.disable)):
        for offset in calls[1:]:
            add(offset, calls[0], command)
    return code, ops


def section(device, original=None, *, size=0, end=0):
    """Keep old menu masks and the native panel's absolute load address."""
    h = PACK if device["id"] == "p2400" else HEADS[device["id"]]
    info = "用本机造型灯键关灯后立即再开，进入闪光模式。再次按到关闭退出。"
    if h is PACK:
        info = "A、B 两路分别设置。" + info
    if h.inter:
        info = "先关闭 INTER。" + info
    opt = lighting.pulse("本机造型灯键")
    opt["desc"] = info + "重启后恢复常规模式。"
    device["options"] = [*device.get("options", ()), opt]
    device["usage"]["tip"] = device["usage"].get("tip", "") + " " + info

    def pack(opts):
        flags = original.pack(opts) if original else int(opts["anti_replay"])
        return flags | (0 if opts["led_flash_mode"] else DISABLED)

    def detect(mask):
        flags = original.detect(mask & ~DISABLED) if original else {"anti_replay": bool(mask & 1)}
        return dict(flags, led_flash_mode=not bool(mask & DISABLED))

    def build(payload, start, mask):
        code, ops = original.build(payload, start, mask & ~DISABLED) if original else (b"", {})
        if device["id"] in INTER:
            cached, reads = INTER[device["id"]]
            for slot in reads:
                if F + slot in ops or struct.unpack_from("<I", payload, slot - 0x3000)[0] != R + cached:
                    raise ValueError(f"Unexpected INTER selector at {slot:#x}")
                ops[F + slot] = struct.pack("<I", R + h.inter)
        if not mask & DISABLED:
            code = code.ljust((len(code) + 3) & ~3, b"\xff")
            data, extra = parts(h, payload, start + len(code))
            if ops.keys() & extra.keys():
                raise ValueError("Studio panel and lamp overlap")
            return code + data, {**ops, **extra}
        if not original:
            # Retain a reversible, distinct build without installing any
            # lamp code at runtime. Record the unchanged switch call.
            pc, dest = h.key
            old = payload[pc - 0x3000:pc - 0x3000 + 4]
            if old != t_bl(F + pc, F + dest):
                raise ValueError("Unexpected modeling key")
            return b"OFF\0", {**ops, F + pc: old}
        return code, ops

    def radio(payload, start, code, ops, mask, key):
        return mode_strobe.build(device["id"], h, payload, start, code, ops, mask, key)

    extra = EXTRA + mode_strobe.EXTRA
    if original:
        return replace(original, size=original.size + extra, build=build, pack=pack, detect=detect, radio=radio)
    return Section(b"LMP1", size, extra, F + 0x3000, F + end, False, build, pack, detect, radio)
