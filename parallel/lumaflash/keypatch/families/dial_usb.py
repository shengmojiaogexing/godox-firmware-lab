"""Optional foreground USB HID on the ARM X1T and first generation XPro.

The application calls a previous scheduler task once before servicing USB.
Leave the update loader, the interrupt table and the camera handlers alone.
"""
from __future__ import annotations

import hashlib
from itertools import groupby
import struct

import trigger_usb_hid as hid

from .panel_image import BASE, LIMIT

F, R = 0x08000000, 0x20000000
STATE = R + 0x1A00
# BL site, previous task. X1T-O runs an additional task between Fn and USB.
FOREGROUND = {
    "x1tf": (0xD194, 0xB3F8), "x1to": (0xCCFC, 0xB15C),
    "xproc": (0xEA06, 0xC3F8), "xprof": (0xD9E2, 0xBC80),
    "xpron": (0xD3C2, 0xBC74), "xproo": (0xD54A, 0xBA3C),
    "xprop": (0xD97E, 0xBFB8), "xpros": (0xD4A0, 0xBCB0),
}
TAIL = frozenset(("x1tf", "x1to", "xpron", "xproo", "xpros"))
SLOT = 1120
# Keep the version, STEP lists and shared reset/SHOOT/KEY helpers in place.
MENU = {
    "xproc": (((0x5DE8, 0x5EC4), (0x5F78, 0x60E4), (0x61F4, 0x627C),
               (0x65B0, 0x662C), (0x7630, 0x76C0), (0x7730, 0x77BE),
               (0x9E56, 0x9EF8), (0xEB29, 0xEDE7), (0xF8C8, 0xFB76)),
              "0cee9d3532ebd9822fd9a76d6587a5140d3c8651f837a6475c79108e1cb5a2d7"),
    "xprof": (((0x3850, 0x3A22), (0x3AEC, 0x3D40), (0x3DDC, 0x41DE)),
              "d135e068405cc530354405a3b920fa05ddcffaa6b4fe801ebdf7538c1cdf90bb"),
    "xprop": (((0x3728, 0x3C18), (0x3CB4, 0x3FC8), (0x3FCC, 0x4006)),
              "9db405f1c70068e65b1218286e72923d4cf319df48add100201f69e7ad211d36"),
}


def option():
    return {
        "id": "usb_trigger",
        "type": "bool",
        "default": False,
        "label": "USB 引闪（实验）",
        "description": (
            "开机后由主循环处理 HID，支持试闪、分组属性、频道与 ID。"
            "需要支持数据传输的连接线和 USB 主机。仅做了离线枚举和指令回放，"
            "模拟范围仅限固件侧。"
        ),
        "filename_tag": {True: "usb"},
    }


def profile(did, spec, head=None):
    at, previous = (F + v for v in FOREGROUND[did])
    if did in ("x1tf", "x1to"):
        prop = head.send_a9_va
        short = prop + 0x118
        channel, tuner = spec.ar_spec.cc_init_ch_va, spec.ar_spec.set_ch_va
        group = spec.settings_base + head.grp_cfn_idx
        idle = 0
    else:
        from cm0_dfuse_native_ttl import _MODEL_SPECS
        from . import xpro_pages, xpro_panel
        prop = _MODEL_SPECS[did]["send_prop"]
        short = F + xpro_panel.LAMP[did][1]
        channel = R + xpro_pages.BOARDS[did][4]
        tuner = spec.xpro_rf_ch_fn if did == "xprop" else spec.ar_spec.set_ch_va
        idle = spec.strobe if did == "xprop" else spec.write_cmd
        group = 0
    ident = spec.id_addr if did == "xprop" else spec.settings_base + spec.id_idx
    return channel, hid.UsbHidSpec(
        did, "f0" if did == "xprop" else "l0", at, "bl_wrap", previous,
        hid.encode_bl(at, previous).hex(), short, prop, tuner, spec.sync_fn,
        STATE, did, id_ram=ident, idle_fn=idle, group_ram=group,
    )


def detected(did, payload):
    at, previous = (F + v for v in FOREGROUND[did])
    return payload[at-BASE:at-BASE+4] != hid.encode_bl(at, previous)


def appended(did, spec, start, head=None):
    if did not in TAIL or start % 4 or start < BASE or start + SLOT > LIMIT:
        raise ValueError(f"Invalid USB application range for {did}")
    channel, board = profile(did, spec, head)
    fragments, hook, _ = hid.build_multi_cave(did, [(start, SLOT)], channel, profile=board)
    body = bytearray(b"\xff" * SLOT)
    for address, data in fragments:
        off = address - start
        if off < 0 or off + len(data) > SLOT:
            raise ValueError("USB fragment outside application")
        body[off:off + len(data)] = data
    return bytes(body), hook


def compact_fonts(data):
    """Pack only the active columns from the input. No replacement font."""
    offsets, small = bytearray(), bytearray()
    for i in range(78):
        cell = data(F+0xEB29+9*i, 9)
        offsets.append(len(small)-2*i)
        if not 0 < cell[0] <= 8:
            raise ValueError("Unexpected small glyph width")
        small.extend(cell[1:cell[0]+1])
    offsets.append(len(small)-156)

    # Three separate dictionaries fit the high, middle and low rows.
    # Repeated columns use the top two bits of each 16-bit index word.
    palettes = [bytearray() for _ in range(3)]
    index, runs = bytearray(), bytearray()
    for i in range(14):
        cell = data(F+0xF8C8+49*i, 49)
        if not 0 < cell[0] <= 16:
            raise ValueError("Unexpected large glyph width")
        index.append(len(runs))
        columns = (cell[j:j+3] for j in range(1, 3*cell[0]+1, 3))
        for column, group in groupby(columns):
            word = 0
            for palette, value in zip(palettes, column):
                if value not in palette:
                    palette.append(value)
                word = (word << 5) | palette.index(value)
            count = len(list(group))
            while count:
                n = min(4, count)
                runs.extend(struct.pack("<H", word | (n-1) << 14))
                count -= n
    index.extend((len(runs), 0))
    if [len(p) for p in palettes] != [10, 32, 22] or len(small) != 363 or len(runs) != 252:
        raise ValueError("Unexpected XPro-C font dimensions")
    return ((0xEB29, bytes(offsets+small)), (0xF8C8, b"".join([*palettes, index, runs])))


def in_menu(did, spec, data, expect, checking):
    from . import xpro_pages_code as display

    ranges, digest = MENU[did]
    if did == "xproc":
        # The banner shares an already replaced display row (see split_display).
        menu = tuple((p, code) for p, code in display.USB_C if p != 0x6D0C) + compact_fonts(data)
    else:
        menu = display.MENU_F if did == "xprof" else display.MENU_P
    rows = [(F+a, data(F+a, b-a)) for a, b in ranges]
    if not checking and hashlib.sha256(b"".join(old for _, old in rows)).hexdigest() != digest:
        raise ValueError("XPro C.Fn layout changed")
    spaces = []
    for address, old in rows:
        end = address + len(old)
        start = address
        for p, code in sorted(menu):
            if address <= F+p < end:
                if F+p > start:
                    spaces.append((start, F+p-start))
                start = F+p + len(code)
        spaces.append((start, end-start))
    channel, board = profile(did, spec)
    fragments, hook, _ = hid.build_multi_cave(did, spaces, channel, profile=board)
    parts = dict(fragments + [(F+p, code) for p, code in menu])
    if len(parts) != len(fragments)+len(menu):
        raise ValueError("Duplicate XPro USB address")
    for address, old in rows:
        block = bytearray(b"\xff" * len(old))
        cursor = 0
        for start in sorted(parts):
            offset = start-address
            if 0 <= offset < len(old):
                code = parts.pop(start)
                if offset < cursor or offset + len(code) > len(block):
                    raise ValueError("XPro USB overlaps C.Fn")
                cursor = offset + len(code)
                block[offset:cursor] = code
        expect(address, old, bytes(block), "XPro USB and C.Fn fields")
    if parts:
        raise ValueError("Unplaced XPro USB fragment")
    expect(*hook)
