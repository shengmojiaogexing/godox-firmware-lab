"""Board adapters for C.Fn headed and standalone light requests."""
from __future__ import annotations

import struct

from trigger_usb_hid import USB_HID_SPECS

# One foreground service per native timer flag. The replaced call samples
# power and still runs before the sequencer. No IRQ or delay function hooks.
SERVICES = {
    "x2tc": (0x165A0, 0x5914),
    "x2tc_v1": (0x12CCE, 0x383C),
    "x2tc_z01": (0x11FE8, 0x38C4),
    "x2tf": (0x10EBA, 0x3AC0),
    "x2tn": (0x11C62, 0x3A24),
    "x2tn_z01": (0x11358, 0x3AA4),
    "x2to": (0x0F344, 0x3B38),
    "x2tp": (0x0F9A4, 0x39E4),
    "x2ts": (0x0F488, 0x3BA0),
    "x2ts_v1": (0x10496, 0x3B2C),
    "xpro2c": (0x15C42, 0x37B0),
    "xpro2f": (0x149EE, 0x3A68),
    "xpro2l": (0x14144, 0x3A48),
    "xpro2n": (0x1460C, 0x39A0),
    "xpro2o": (0x131AE, 0x3B08),
    "xpro2s": (0x14318, 0x3AE4),
}


# BE v2 source ID and native USART1 connection byte. The Z01 Cortex-M4
# variants use SR/DR instead of ISR/TDR. Offsets are from 0x20000000.
CONTINUOUS = {
    "xpro2c": (0x11, 0x1E9), "xpro2s": (0x12, 0x1E9),
    "xpro2n": (0x13, 0x1E8), "xpro2f": (0x14, 0x1EA),
    "xpro2o": (0x15, 0x1EA), "xpro2l": (0x16, 0x1F0),
    "x2tc": (0x21, 0xC4), "x2ts": (0x22, 0x200A4),
    "x2tn": (0x23, 0x1C8), "x2tf": (0x24, 0x1C6),
    "x2to": (0x25, 0x1C1), "x2tp": (0x26, 0x1C1),
    "x2tc_v1": (0x27, 0x1C8), "x2tc_z01": (0x28, 0x200A4),
    "x2ts_v1": (0x29, 0x1C0), "x2tn_z01": (0x2A, 0x200AC),
}
SYNC_ROWS = 9


def install(spec, patches, helpers, period, first, program):
    from .trigger_cm0_m4 import _t_bl

    site, task = (0x08000000 + p for p in SERVICES[spec.device_id])
    send = USB_HID_SPECS[spec.device_id].a9_fn
    model, link = CONTINUOUS[spec.device_id]
    table = struct.pack("<IIBBBBI", task, send, first, int(program), model,
                        int(link >= 0x20000), 0x20000000 + link)
    patches.append((helpers - 16, b"\xff" * len(table), table, "C.Fn light menu profile"))
    patches.append((site, _t_bl(site, task), _t_bl(site, period), "C.Fn radio service"))
    return first + (12 if program else 4) + SYNC_ROWS


def enabled(spec, payload):
    from . import x2t_panel, xpro2_panel

    helpers = x2t_panel.HELPERS if spec.x2t_enabled else xpro2_panel.HELPERS
    # The previous X2T layout kept its 10-byte profile below 0x0801A400.
    if spec.x2t_enabled:
        pos = helpers - 16 - spec.base
        if payload[pos:pos+4] != struct.pack("<I", 0x08000000 + SERVICES[spec.device_id][1]):
            helpers = 0x0801A400
    pos = helpers - 16 + 9 - spec.base
    return pos < len(payload) and payload[pos] == 1
