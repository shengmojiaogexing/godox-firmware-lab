"""Bind receiver-only mode changes to the studio heads' A9 and settings services."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import struct

import antireplay
import mode_link

from .mode_thumb import STUBS, bind
from . import mode_eeprom_code, mode_snapshot_code, mode_strobe_code

F, R, BASE = 0x08000000, 0x20000000, 0x08003000
EXTRA = 960


@dataclass(frozen=True)
class Receiver:
    dispatch: int
    property: int
    role: int
    busy: int
    mode: int
    channel: int
    ident: int
    sync: int
    state: int


# All roles use 1 for 2.4 GHz reception. Use the same role and busy bytes
# as the original RF IRQ. P2400 has two heads sharing one radio and record.
BOARDS = {
    "ad100":      Receiver(0xAB56, 0xAFC4, 0x17C, 0x1D4, 0x486, 0x183, 0x485, 0xB758, 0xD40),
    "ad200":      Receiver(0xAA58, 0xB170, 0x165, 0x1C2, 0x420, 0x16C, 0x41E, 0xB9AC, 0x940),
    "ad200a":     Receiver(0xA8D0, 0xB044, 0x049, 0x0A6, 0x34B, 0x050, 0x34A, 0xB9A4, 0x780),
    "ad200_v1":   Receiver(0x9F44, 0xA7FC, 0x048, 0x09E, 0x333, 0x04F, 0x332, 0xB16C, 0x780),
    "ad300":      Receiver(0xA97A, 0xADE8, 0x1A8, 0x206, 0x494, 0x1AF, 0x492, 0xB548, 0x980),
    "ad400":      Receiver(0xBD1A, 0xC134, 0x122, 0x17A, 0x13F5, 0x142, 0x13F1, 0xCAFC, 0x1880),
    "ad600pro":   Receiver(0xBA10, 0xC104, 0x12E, 0x18A, 0x1835, 0x14F, 0x129D, 0xCAC8, 0x18E0),
    "ad600bm_g3": Receiver(0xB482, 0xBCD8, 0x11E, 0x132, 0x783, 0x13A, 0x781, 0xC324, 0xD00),
    "ad1200":     Receiver(0xBDE4, 0xC178, 0x15A, 0x1E0, 0x13D5, 0x17A, 0x13D1, 0xCBC4, 0x1880),
    "p2400":      Receiver(0xF964, 0x10170, 0x1D2, 0x22E, 0x1A58, 0x1D3, 0x1830, 0x1121C, 0x2080),
}
# Dirty flag, current record, shadow, flash base, bytes, stride, slots.
SLOTS = {
    "ad100":      (0x122, 0x120, 0x434, 0x1F000, 32, 100, 20),
    "ad200":      (0x216, 0x214, 0x464, 0x1F000, 32, 100, 20),
    "ad300":      (0x12E, 0x12C, 0x440, 0x1F000, 32, 100, 20),
    "ad600bm_g3": (0x1FB, 0x1F8, 0x820, 0x1E000, 44, 100, 20),
    "p2400":      (0x226, 0x288, 0x18A0, 0x1D000, 44, 44, 230),
}
EEPROM = {"ad200a": 0x53C8, "ad200_v1": 0x500C}
# Native flash unlock, word programming and lock on power-off-save panels.
SNAPSHOT = {
    "ad400":    (0x88D0, 0x8854, 0x8840),
    "ad600pro": (0x867C, 0x8600, 0x85EC),
    "ad1200":   (0x8C28, 0x8BAC, 0x8B98),
}


def build(name, head, image, start, code, ops, mask, key):
    from .cm0_speedlite import _dec_bl, _t_bl
    from speedlite_cm0_native_ttl import _dec_ldr_pc

    b = BOARDS[name]
    if name in SLOTS:
        module = mode_strobe_code
        dirty, slot, shadow, page, size, step, limit = SLOTS[name]
        tail = struct.pack("<4I4B", R+dirty, R+slot, R+shadow, F+page, size, step, limit, 0)
    elif name in EEPROM:
        module = mode_eeprom_code
        read = F + EEPROM[name] + 1
        tail = struct.pack("<II", read, read+12)
    else:
        module = mode_snapshot_code
        tail = struct.pack("<4I", *(F+n+1 for n in SNAPSHOT[name]), 0x4C4B0000 | b.sync)

    boot, task, entry = F + head.start, F + head.task[0], F + b.dispatch
    state = R + b.state
    if (sha256(module.CODE).hexdigest() != module.SHA256 or head.state + 12 > b.state
            or any(state <= v < state+64 for (v,) in struct.iter_unpack("<I", image))
            or _dec_bl(image, entry) != F+b.property or entry in ops
            or _dec_bl(image, task) != F+head.task[1]
            or struct.unpack_from("<I", image, boot-BASE)[0] != F+0x30C1):
        raise ValueError(f"Unexpected {name} radio layout")
    previous = struct.unpack("<I", ops.get(boot, struct.pack("<I", F+0x30C1)))[0]
    poll = task-BASE + _dec_bl(ops[task], BASE) if task in ops else F+head.task[1]
    vector = struct.unpack_from("<I", image, 60)[0] & ~1
    clock = _dec_ldr_pc(image, _dec_bl(image, vector+2))[1]
    if not R <= clock < state or clock & 3:
        raise ValueError("Invalid studio tick source")
    code = code.ljust((len(code)+3) & ~3, b"\xff")
    site = start+len(code)
    engine = site + STUBS
    cipher = engine + len(module.CODE)
    block = antireplay.emit_speck64_128_thumb1()
    table = (cipher + len(block) + 3) & ~3
    params = struct.pack(
        "<14I", cipher | 1, *antireplay.derive_master_key_128(key, salt=mode_link.DOMAIN),
        state, R+b.channel, R+b.ident, R+b.role, R+b.mode, R+b.busy, clock,
        F+b.sync+1, 2 if mask & 1 else 1,
    )
    stubs, labels = bind(site, module, state, table, previous, F+b.property, poll)
    ops[boot] = struct.pack("<I", labels["boot"] | 1)
    ops[entry] = _t_bl(entry, labels["dispatch"])
    ops[task] = _t_bl(task, labels["idle"])
    section = stubs + module.CODE + block
    return code + section.ljust(table-site, b"\xff") + params + tail, ops
