"""Remote group detail page for the six compact touch boards."""

from __future__ import annotations

import hashlib
import struct
from typing import NamedTuple

from . import compact_preferences as preferences
from . import shoot_touch

TABLE = 0x080A6000
POWER = preferences.LOW

# RAM shadow, poll/serializer, boot/unpack, writer/lock and the two
# existing word-program helpers. Scene and settings use the same sector.
SCENES = {
    "v1midn": (0x0FFC, 0x1137C, 0xB1A0, 0x148CE, 0x2EFEC, 0x190C2, 0x2B028, 0x2B120, 0x2B01C, 1),
    "v480c":  (0x1038, 0x11608, 0xB320, 0x14A82, 0x2FDBC, 0x1A136, 0x2BDF8, 0x2BEF0, 0x2BDEC, 2),
    "v480f":  (0x0FEC, 0x121C4, 0xB748, 0x1560A, 0x2FB7C, 0x19F9E, 0x2BBAC, 0x2BCA4, 0x2BBA0, 3),
    "v1midf":  (0x0FEC, 0x12148, 0xB744, 0x1540E, 0x2F8B4, 0x19D42, 0x2B8E4, 0x2B9DC, 0x2B8D8, 8),
    "v480n":  (0x0FFC, 0x113F8, 0xB19C, 0x14ACE, 0x2F2F8, 0x19362, 0x2B334, 0x2B42C, 0x2B328, 4),
    "v480o":  (0x1034, 0x112AC, 0xB2AC, 0x14B5E, 0x2EFB0, 0x1942E, 0x2AFE0, 0x2B0D8, 0x2AFD4, 5),
    "v480s":  (0x103C, 0x11ED8, 0xBCE0, 0x15332, 0x2FD70, 0x1A17E, 0x2BDAC, 0x2BEA4, 0x2BDA0, 6),
    "v1mids":  (0x103C, 0x11E68, 0xBCDC, 0x15142, 0x2FA48, 0x19EC6, 0x2BA84, 0x2BB7C, 0x2BA78, 7),
}


class Profile(NamedTuple):
    attach: int
    idle: int
    reader: int
    rows: int
    fec: int
    step: int
    lock: int


# Button listener registration, TX poller, encoder read callback,
# native row pointer table, compensation bytes and native FEC increment.
BOARDS = {
    "v480s": Profile(
        0x0804D67C,
        0x08018542,
        0x0802A99D,
        0x2000167C,
        0x20000598,
        0x0801DE00,
        0x200005F3,
    ),
    "v1mids": Profile(
        0x0804D1BC,
        0x080182B6,
        0x0802A675,
        0x2000167C,
        0x20000598,
        0x0801DAA0,
        0x200005F3,
    ),
    "v480c": Profile(
        0x0804D6A0,
        0x0801899E,
        0x0802A9E9,
        0x20001678,
        0x2000059A,
        0x0801DD70,
        0x200005F5,
    ),
    "v480n": Profile(
        0x0804CAEC,
        0x08017E06,
        0x08029F25,
        0x2000163C,
        0x20000557,
        0x0801D24C,
        0x200005B1,
    ),
    "v480f": Profile(
        0x0804D584,
        0x080189BA,
        0x0802A79D,
        0x2000162C,
        0x20000547,
        0x0801DB30,
        0x200005A3,
    ),
    "v1midf": Profile(
        0x0804D118,
        0x08018716,
        0x0802A4D5,
        0x2000162C,
        0x20000547,
        0x0801D82C,
        0x200005A3,
    ),
    "v480o": Profile(
        0x0804C938,
        0x08017EAA,
        0x08029BD1,
        0x20001674,
        0x20000591,
        0x0801CFC0,
        0x200005ED,
    ),
    "v1midn": Profile(
        0x0804C664,
        0x08017B6A,
        0x08029C19,
        0x2000163C,
        0x20000557,
        0x0801CF04,
        0x200005B1,
    ),
}


def patches(spec, opts, bl, bw):
    did = spec.device_id
    if opts.get("led_mgr"):
        from . import compact_lamps_code as panel
    else:
        from . import compact_panel_code as panel

    b = BOARDS[did]
    e = spec.ext_sl
    shadow, poll, pack, boot, unpack, done, finish, program, status, family = SCENES[did]
    flash = 0x08000000
    delta = e.lv_text_font - 0x0803F5F0
    if e.ext_sram != preferences.LAYOUT[did][0] or e.grp_cur_base != int(
        did != "v480c"
    ):
        raise ValueError("Wrong compact board")
    config = (
        e.rf_tx_send_va | 1,
        b.reader,
        e.rf_tx_a9_tail_va - 34,
        spec.delay_us,
        b.step,
        0x08032474 + delta,
        0x0803B8D0 + delta,
        e.lv_lbl_create,
        e.lv_set_text,
        e.lv_set_pos,
        e.lv_set_size,
        e.lv_bg_color,
        e.lv_bg_opa,
        e.lv_text_color,
        e.lv_text_font,
        e.lv_text_align,
        e.lv_radius,
        e.lv_add_flag,
        e.lv_clear_flag,
        e.lv_add_event_cb,
        e.lv_get_child_va,
        e.lv_is_valid,
        0x0803F5BA + delta,
        e.ui_font,
        e.menu_font,
        spec.rf_cfg_base,
        e.mode_byte_ram,
        e.m_arr_ram,
        b.fec,
        b.lock,
        e.save_flag_addr,
        e.ext_sram + POWER,
        e.mod_on_ram + 6,
        e.menu_ui_struct + 0x70,
        b.rows,
        b.rows - 0xBD8,
        e.grp_cur_base,
        int(opts.get("unlock_1024", False)) | 2 * int(opts.get("overdrive_11", False)),
        0x20000000 + shadow,
        flash + pack, flash + unpack, flash + finish, flash + program, flash + status,
        0x53434E00 | family,
        shoot_touch._LAYOUTS[did].enabled,
    )
    raw = struct.pack("<46I", *config)
    symbols = dict(panel.ENTRIES)
    if did == "v1midf":
        # The F poller keeps the previous value in r6, the S/N pollers in r7.
        # Preserve r7 and LR across panel_tick_mid, returning its r0 and r1.
        entry = TABLE + len(raw)
        symbols["panel_tick_f"] = entry
        raw += (bytes.fromhex("80b53746")  # push {r7,lr}; mov r7,r6
                + bl(entry + 4, symbols["panel_tick_mid"]) + bytes.fromhex("80bd"))
    blob = raw.ljust(256, b"\xff") + panel.CODE
    if (
        panel.START != TABLE + 256
        or not 256 < len(blob) <= 0x3000
        or hashlib.sha256(panel.CODE).hexdigest() != panel.SHA256
        or not all(
            not (p & 1) and panel.START <= p < TABLE + len(blob)
            for p in panel.ENTRIES.values()
        )
    ):
        raise ValueError("Invalid compact controls")
    yield TABLE, b"\xff" * len(blob), blob, "Compact remote group controls"
    for where, old, label in ((poll, pack, "panel_collect"), (boot, unpack, "panel_restore"),
                              (done, finish, "panel_finish")):
        site = flash + where
        yield site, bl(site, flash + old), bl(site, symbols[label]), "Scene settings " + label
    hook, sig = {
        "v480c": ("panel_tick_c", "98f80200"),
        "v1midn": ("panel_tick_mid", "2078f97b"),
        "v1mids": ("panel_tick_mid", "2078f97b"),
        "v1midf": ("panel_tick_f", "2078f17b"),
    }.get(did, ("panel_tick", "98f80100"))
    yield (
        b.idle,
        bytes.fromhex(sig),
        bl(b.idle, symbols[hook]),
        "Deferred modelling controls",
    )
    yield (
        b.attach,
        bl(b.attach, e.lv_add_event_cb),
        bl(b.attach, symbols["panel_attach"]),
        "Group name tap",
    )
    yield (
        0x0803FAB8 + delta,
        struct.pack("<I", b.reader),
        struct.pack("<I", symbols["panel_wheel"] | 1),
        "Compact panel dial",
    )
    yield (
        e.rf_tx_a9_tail_va,
        e.rf_tx_a9_orig4,
        bw(e.rf_tx_a9_tail_va, symbols["panel_wire"]),
        "Per-group manual output and pause",
    )
