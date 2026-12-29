"""C.Fn radio mode sender shared by X2T and XPro II."""
from __future__ import annotations

import hashlib
import struct

import antireplay
import mode_link
from trigger_usb_hid import USB_HID_SPECS

from . import mode_button_code as tx

START = 0x0801B800
KEY_EDIT = START + 12
SERVICE = START + 32
TABLE = START + 48
ENGINE = TABLE + 68
END = 0x0801C000

# Original A9 mute test, four-byte FIFO scratch, HAL millisecond counter.
# M4 boards expose the 5 ms foreground event instead of the HAL tick.
PORTS = {
    "x2tc":     (0x060, 0x15C, 0x170),
    "x2tc_v1":  (0x164, 0x25A, 0x104),
    "x2tc_z01": (0x03D, 0x136, 0),
    "x2tf":     (0x160, 0x246, 0x380),
    "x2tn":     (0x167, 0x27E, 0x104),
    "x2tn_z01": (0x049, 0x15E, 0),
    "x2to":     (0x15F, 0x23E, 0x2B4),
    "x2tp":     (0x15F, 0x238, 0x26C),
    "x2ts":     (0x044, 0x130, 0),
    "x2ts_v1":  (0x15F, 0x244, 0x270),
    "xpro2c":   (0,     0x286, 0x29C),
    "xpro2f":   (0x17B, 0x278, 0x3B4),
    "xpro2l":   (0x185, 0x2AC, 0x2BC),
    "xpro2n":   (0x17C, 0x282, 0x3E8),
    "xpro2o":   (0x17B, 0x26E, 0x2C8),
    "xpro2s":   (0x17B, 0x278, 0x2A4),
}


def install(spec, patches, key, secure, station):
    from .trigger_cm0_m4 import _Thumb1Asm
    from .trigger_contact import X2T
    from .xpro2_panel import METER

    name = spec.device_id
    mute, fifo, clock = PORTS[name]
    if spec.x2t_enabled:
        ram = spec.x2t_ram_base
        contact, shot = X2T[name][-2:]
    else:
        ram = 0x20000000
        contact = 0x3006  # camera-driven metering, not the TCM preference
        shot = {"xpro2f": 0x228, "xpro2n": 0x21B}.get(name, METER[name][-2])
    if hashlib.sha256(tx.CODE).hexdigest() != tx.SHA256:
        raise ValueError("Invalid C.Fn radio module")
    a = _Thumb1Asm(START)
    for i, name in enumerate(("arm", "edited", "service")):
        a.label(name)
        a.push(0x110)
        if i == 1:
            a.bl(spec.sync_fn)
        a.ldr_lit(0, TABLE)
        a.bl(ENGINE + tx.OFFSETS["arm" if i < 2 else "service"])
        a.pop(0x110)
        if i < 2:
            a.raw(b"\x00\xbf" * (1 if i == 0 else 3))
    code, labels = a.finish()
    if labels["edited"] != KEY_EDIT or labels["service"] != SERVICE or len(code) > TABLE - START:
        raise ValueError("C.Fn radio entry points changed")
    master = antireplay.derive_master_key_128(key, salt=mode_link.DOMAIN)
    block = antireplay.emit_speck64_128_thumb1()
    body = tx.CODE.ljust((len(tx.CODE) + 3) & -4, b"\xff")
    table = struct.pack(
        "<16IHBB", (ENGINE + len(body)) | 1, *master, ram + 0x3400,
        ram + 0x3001, spec.flag_addr, spec.id_addr - 1, ram + mute if mute else 0,
        ram + shot, ram + contact, ram + fifo, ram + clock if clock else 0,
        spec.sync_fn | 1, USB_HID_SPECS[spec.device_id].a9_fn | 1,
        int(spec.sha256[:4], 16), station if secure else 0, 3 if secure else 2,
    )
    data = code.ljust(TABLE - START, b"\xff") + table + body + block
    if START + len(data) > END:
        raise ValueError("Radio controls exceed application space")
    patches.append((START, b"\xff" * len(data), data, "C.Fn radio mode link"))
