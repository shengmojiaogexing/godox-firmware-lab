
"""X2T panel profile and checked Thumb call sites, one per pinned payload."""

from __future__ import annotations

import hashlib
import struct

from trigger_native_ttl import _T1Asm
from .x2t_panel_code import CODE, ENTRIES, SHA256, START

PROFILE = 0x08018800
HELPERS = 0x0801B400
LIMIT = 0x0801B800
# Factory pack, C.Fn dispatch, native three-row draw, TTL-capable addresses.
# The last element counts the legal external groups beginning at A.
LAYOUTS = {
    "x2tc":     (0x08007E7C, 0x080150A0, 0x080099BC, 5),
    "x2tc_v1":  (0x08005C64, 0x08011788, 0x08007780, 5),
    "x2tf":     (0x08005A44, 0x0800EE0C, 0x08007468, 5),
    "x2tn":     (0x080059F8, 0x0800FD80, 0x080074BC, 3),
    "x2to":     (0x08005940, 0x0800DE60, 0x080073C8, 5),
    "x2tp":     (0x08005986, 0x0800E3D8, 0x0800744C, 3),
    "x2ts_v1":  (0x08005DD8, 0x0800EA28, 0x08007860, 3),
    "x2tc_z01": (0x08005E2A, 0x0801069C, 0x08007A30, 5),
    "x2tn_z01": (0x08005BEE, 0x0800ED88, 0x080076EC, 3),
    "x2ts":     (0x0800606E, 0x0800D6A0, 0x08007B2C, 3),
}


# MODE key dispatch and handler. Patch the UI call only. Radio and
# camera commands continue through the original control loop.
MODE_KEYS = {
    "x2tc": (0xe506, 0xf188), "x2tc_v1": (0xb68a, 0xc1f0),
    "x2tf": (0xb536, 0xbd14), "x2tn": (0xb456, 0xbcc8),
    "x2to": (0xafaa, 0xb798), "x2tp": (0xb23e, 0xba00),
    "x2ts_v1": (0xb6ea, 0xbed8), "x2tc_z01": (0x9d0e, 0xa92c),
    "x2tn_z01": (0x99ba, 0xa448), "x2ts": (0x9b32, 0xa4c4),
}


# The periodic sender compares only the D3 byte.  A scene recall or a
# module command can change D6/D1 while D3 stays on.  Re-enter the native
# sender at the first changed property, preserving its timing and shadow
# writes. ROM offsets: comparison, next row, D6, D1. RAM: D3 shadow.
# The last column is the native row register.
_LAMP_ROWS = {
    "x2tc":     (0xFAC4, 0xFAE0, 0xFB14, 0xFB26, 0xB74, 4),
    "x2tc_v1":  (0xCAF8, 0xCB14, 0xCB48, 0xCB5A, 0xD94, 4),
    "x2tc_z01": (0xB6D8, 0xB6F4, 0xB72A, 0xB73A, 0x588, 4),
    "x2tf":     (0xC4D8, 0xC4F4, 0xC528, 0xC53A, 0xEF0, 4),
    "x2tn":     (0xC440, 0xC45A, 0xC490, 0xC4A2, 0xFC0, 4),
    "x2tn_z01": (0xAFDA, 0xAFF2, 0xB02A, 0xB03A, 0x7B6, 4),
    "x2to":     (0xBE74, 0xBE90, 0xBEC6, 0xBED8, 0xDF0, 5),
    "x2tp":     (0xC124, 0xC140, 0xC174, 0xC186, 0xDE4, 4),
    "x2ts":     (0xAFC8, 0xAFE4, 0xB01A, 0xB02A, 0x5B4, 4),
    "x2ts_v1":  (0xC5EC, 0xC608, 0xC63E, 0xC650, 0xDE0, 7),
}


# D5 master call and external module link byte (relative to MCU SRAM).
_LAMP_MASTER = {
    "x2tc": (0xFA7C, 0xC4), "x2tc_v1": (0xCAB0, 0x1C8),
    "x2tc_z01": (0xB678, 0xA4), "x2tf": (0xC490, 0x1C6),
    "x2tn": (0xC3F0, 0x1C8), "x2tn_z01": (0xAF78, 0xAC),
    "x2to": (0xBE2A, 0x1C1), "x2tp": (0xC0DC, 0x1C1),
    "x2ts": (0xAF68, 0xA4), "x2ts_v1": (0xC5A6, 0x1C0),
}


def _lamp_changes(a, patches, spec, light):
    from trigger_usb_hid import USB_HID_SPECS
    from .trigger_cm0_m4 import _t_bl

    did = spec.device_id
    site, skip, mode, level, shadow, row = _LAMP_ROWS[did]
    # D5 ON schedules a delayed turn-on even at receivers whose group
    # is OFF. Reconcile *all* rows in the active module bank immediately,
    # including unchanged OFF rows. Retain the standalone MENU broadcast.
    master, link = _LAMP_MASTER[did]
    master += 0x08000000
    short = USB_HID_SPECS[did].d5_fn
    patches.append((master, _t_bl(master, short), _t_bl(master, a.pc()),
                    "X2T module lamp bank on master enable"))
    a.cmp_imm(0, 0x89)
    a.bcc("bne", "master_send")
    a.ldr_lit(1, spec.x2t_ram_base + link)
    a.ldrb_imm(1, 1)
    a.cmp_imm(1, 2)
    a.bcc("bne", "master_send")
    a.mov(1, 4)  # First row. The original loop supplies an exclusive end.
    a.ldr_lit(3, spec.x2t_ram_base + shadow)
    a.movs(2, 0xFF)
    a.label("dirty_lamp")
    a.cmp_reg(1, 5 if did == "x2ts_v1" else 6)
    a.bcc("bhs", "master_send")
    a.cmp_imm(1, 16)
    a.bcc("bhs", "master_send")
    a.emit16(0x545A)  # strb r2, [r3, r1] (shadow only, never a live row)
    a.adds_imm8(1, 1)
    a.b("dirty_lamp")
    a.label("master_send")
    a.ldr_lit(3, short | 1)
    a.emit16(0x4718)

    live = 0 if did == "x2tn" else 1
    old_cmp = 0x4280 | (live << 3) | (live + 1)
    old = struct.pack("<HH", old_cmp, 0xD000 | ((skip - site - 6) // 2))
    addr = 0x08000000 + site
    patches.append((addr, old, _t_bl(addr, a.pc()), "X2T active lamp changes"))
    a.cmp_reg(live + 1, live)
    a.bcc("beq", "same_switch")
    a.bx_lr()  # Normal switch transition, including the initial D3.
    a.label("same_switch")
    a.cmp_imm(live, 1)
    a.bcc("bne", "next_lamp")
    for bank, target in ((16, "send_mode"), (32, "send_level")):
        a.ldr_lit(0, light + bank)
        a.ldr_lit(1, spec.x2t_ram_base + shadow + bank)
        a.ldrb_reg(0, 0, row)
        a.ldrb_reg(1, 1, row)
        a.cmp_reg(0, 1)
        a.bcc("bne", target)
        if bank == 16:
            a.cmp_imm(0, 1)
            a.bcc("bne", "next_lamp")  # PROP keeps the saved manual level.
    for label, dest in (("next_lamp", skip), ("send_mode", mode), ("send_level", level)):
        a.label(label)
        a.ldr_lit(3, 0x08000001 + dest)
        a.emit16(0x4718)  # bx r3


def size(spec):
    if not spec.x2t_enabled:
        return spec.image_size
    from .mode_button import END
    return END - spec.base + (spec.image_size - spec.payload_size if spec.container_builtin else 0)


def state(spec):
    # Above the initial MSP on all ten MCUs and below the HID window.
    return spec.x2t_ram_base + 0x3000


def buttons(native_ttl, floor, boost):
    return 8 | int(native_ttl) | (2 if floor > 80 else 0) | (4 if boost else 0)


def install(spec, preset, patches, build, floor, lights=False):
    from . import button_lights
    from .mode_button import END
    from .button_power import LEVEL
    from .trigger_contact import X2T, dispatch
    from .trigger_cm0_m4 import _t_bl, _t_b_w
    from .x3_scan import button_region

    did = spec.device_id
    patches.append(button_region(spec))
    factory, menu, main, groups = LAYOUTS[did]
    _, _, _, saved, pack, chip, unlock, erase, program, lock, pages, _, segments = preset
    cm4 = chip == "m4"
    offset = {pos: spec.x2t_ram_base + addr for pos, addr, length in segments}
    settings = spec.id_addr - 6
    if (offset[4], offset[36], offset[68], offset[172]) != (
        settings - 64, settings - 48, settings - 32, settings
    ):
        raise ValueError("Unexpected group array layout")
    mode_site, mode_key = (0x08000000 + off for off in MODE_KEYS[did])
    if offset[100] + 64 != offset[4]:
        raise ValueError("Unexpected D3/D6/D1 arrays")
    site, digital, end, bounce, shot = X2T[did]
    fields = [
        state(spec), settings, spec.x2t_state_base, spec.x2t_page2_addr, spec.x2t_cursor_addr,
        spec.x2t_fb_addr, spec.x2t_draw_glyph, main, spec.x2t_cfn_draw_fn,
        saved, pack, spec.pack_fn, unlock, erase, program, lock, pages,
        offset[20], offset[100], spec.x2t_a9_fn, build | 16, floor, spec.x2t_cfn_orig_count,
        {"g0": 0, "f0": 1, "m4": 2}[chip], groups, 3 if spec.x2t_is_9step else 2,
        13 if did == "x2tp" else 15, mode_key,
        spec.x2t_ram_base + bounce, spec.x2t_ram_base + shot,
        {"m4": 0x40010c08,"g0": 0x50000410,"f0": 0x48000410}[chip],
        (33 if did == "x2tn" else spec.x2t_page2_addr + 1 - spec.x2t_state_base)
        | (int(did in ("x2tf", "x2to")) << 8)
        | (LEVEL[did] << 16),
    ]
    table = struct.pack("<32I", *fields)
    old_end = spec.base + (spec.payload_size if spec.container_builtin else spec.image_size)
    if not (old_end <= PROFILE and PROFILE + len(table) <= START and START + len(CODE) <= HELPERS - 16
            and LIMIT <= END and END + 0x800 <= pages and PROFILE + 128 == START):
        raise ValueError("X2T panel crosses a reserved region")
    if (hashlib.sha256(CODE).hexdigest() != SHA256 or
            any(v & 1 or not START <= v < START + len(CODE) for v in ENTRIES.values())):
        raise ValueError("Invalid X2T panel code or entry")
    a = _T1Asm(HELPERS)

    def call(site, target, original, label, tail=False):
        func = _t_b_w if tail else _t_bl
        patches.append((site, func(site, original), func(site, ENTRIES[target]), label))

    call(mode_site, "panel_mode", mode_key, "X2T manual-only mode")
    call(factory, "panel_factory", spec.pack_fn, "X2T reset preferences")
    call(menu, "panel_menu", spec.x2t_cfn_draw_fn, "X2T TX settings", cm4)
    call(menu - (16 if cm4 else 10), "panel_main", main, "X2T three-row browse/edit")

    # CW normally increments settings[index] BEFORE testing its upper
    # bound. Handle all non-native rows before the indexed store, so not
    # even one transient write can touch a neighbouring setting or epoch.
    inc = spec.x2t_inc_cmp_addr - 8
    original = bytes.fromhex("8c5c641ce4b28c54" if cm4 else
                             "9c5c641ce4b29c54" if did == "x2tc" else "5c5c641ce4b25c54")
    patches.append((inc, original, _t_bl(inc, a.pc()) + b"\x00\xbf" * 2, "X2T virtual menu guard"))
    a.cmp_imm(spec.x2t_inc_item_r, spec.x2t_cfn_orig_count + 1)
    a.bcc("bhs", "virtual")
    a.raw(original)
    a.bx_lr()
    a.label("virtual")
    a.movs(4, 0)
    a.bx_lr()

    # Route only the property value through the local power gate. Keep
    # the original sender, guard, delay, and channel handling.
    start = spec.x2t_a9_fn
    mode = spec.x2t_page2_addr - 1
    if did == "x2tn":
        mode = spec.x2t_state_base + 31
    if cm4:
        before = bytes.fromhex("094b30b4" if did == "x2tc_z01" else "084b30b4")
        patches.append((start, before, _t_b_w(start, a.pc()), "X2T M4 group requests"))
    else:
        before = bytes.fromhex("074b1b78" if did == "x2tp" else "094b1b78")
        patches.append((start + 2, before, _t_bl(start + 2, a.pc()), "X2T M0 group requests"))
    a.push(0x10B)
    a.bl(ENTRIES["panel_value"])
    a.mov(2, 0)
    if cm4:
        a.raw(bytes.fromhex("bde80b40"))  # pop.w {r0,r1,r3,lr}
        a.ldr_lit(3, mode)
        a.push(0x30)
        a.raw(_t_b_w(a.pc(), start + 4))
    else:
        a.pop(0x0B)
        a.ldr_lit(3, mode)
        a.ldrb_imm(3, 3)
        a.pop(0x100)

    from .trigger_sync import bracket, preserve_pending_pb2

    dispatch(a,patches,did,ENTRIES["panel_shoe"],site,digital,end)
    if did == "x2ts":
        preserve_pending_pb2(a, patches)
    pa5 = {"x2tc": (0xA32C,0xA360,0xA33E), "x2tc_v1": (0x804C,0x807C,0x805E),
           "x2tc_z01": (0x8446,0x845C,0x8420)}
    if did in pa5:
        from .shoot_trigger import canon_ttl

        dispatch(a, patches, did + " PA5", ENTRIES["panel_aux"], *pa5[did])
        canon_ttl(a, patches, did, spec.id_addr - 6 + 9, spec.x2t_a9_fn)
    bracket(a, patches, spec.device_id,state(spec)+1)
    _lamp_changes(a, patches, spec, offset[100])
    if did == "x2tn_z01":
        # This revision subtracts an additional ADC offset. UXTH turned
        # a reading below that offset into a full-battery indication.
        site = 0x08003B14
        patches.append((site, bytes.fromhex("743880b2"), _t_bl(site, a.pc()),
                        "X2T-N bound battery offset at zero"))
        a.subs_imm8(0, 0x74)
        a.bcc("bhs", "battery_ok")
        a.movs(0, 0)
        a.label("battery_ok")
        a.bx_lr()
    helpers = a.finish()[0]
    if HELPERS + len(helpers) > LIMIT:
        raise ValueError("X2T stubs overflow")
    for address, data, label in (
        (PROFILE, table, "profile"), (START, CODE, "controls"), (HELPERS, helpers, "stubs")
    ):
        patches.append((address, b"\xff" * len(data), data, "X2T " + label))
    first = spec.x2t_cfn_orig_count + 3 + build.bit_count()
    return button_lights.install(spec, patches, HELPERS, ENTRIES["panel_period"], first, lights)
