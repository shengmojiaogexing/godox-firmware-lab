"""First-generation XPro C/N/S/F/O/P. Output preferences and a separate center contact.

The five DFU profiles and the raw P target have one glyph set, two settings
serializers and distinct camera readers. Keep all three boundaries intact.
"""

from __future__ import annotations

import hashlib
import struct
from typing import NamedTuple

from . import xpro_panel_code as payload
from . import xpro_pages as pages
from .dot_font import LABEL_EXTRAS, menu_label, pack_columns

F = 0x08000000
BASE = F + 0x3000
RAM = 0x20001ED0
TX, LOW, OD, PIN = 1, 2, 4, 8
BANK = 92 * 17 + 37 * 33
FONT_SHA = "06e17e7048de38c7dd07d8a3281db6d59d1b79c114e45059a5041023ff1ee4bc"
PACK_SIZE = 1472
PACK_SHA = "8ca8fb08c1ec724caa6df094861b0045b8e138bd944fd6413b482a359882d2e2"
# Offset from the native C.Fn character routine, first index, count and alignment.
# 0..7 shift upwards, 8 shifts down one, 16+n draws across three pages.
DRAW = (
    (-0xB34, 74, 18, 19),
    (-0xAD0, 74, 18, 8),
    (-0xA78, 113, 16, 0),
    (-0x270, 92, 21, 0),
    (-0x220, 92, 21, 20),
    (-0x50, 0, 92, 0),
    (0, 0, 92, None),
    (0x5C, 0, 92, 20),
)


class Sites(NamedTuple):
    menu: int
    adjust: tuple[int, ...]


MODELS = {
    "xproc": Sites(0x51B6, (0x4D18, 0x4DBC, 0x4EF6, 0x9C48, 0x9CF6, 0x9E10)),
    "xpron": Sites(0x4BAA, (0x4700, 0x47A6, 0x48E2, 0x9796, 0x983A, 0x9962)),
    "xpros": Sites(0xC296, (0x49B8, 0x4A5E, 0x4B9A, 0x96FA, 0x979E, 0x98C6)),
    "xprof": Sites(0xC2B6, (0x47D0, 0x4876, 0x49B2, 0x9592, 0x9636, 0x975E)),
    "xproo": Sites(0xC88E, (0x4C00, 0x4CA6, 0x4DE2, 0x99A6, 0x9A4A, 0x9B72)),
    "xprop": Sites(0xCBAA, (0x4828, 0x48CE, 0x4A0A, 0x99A6, 0x9A4A, 0x9B72)),
}


# D5 call, short packet entry, D3 enabled value, group shadow in SRAM.
LAMP = {
    "xproc": (0xB4C8, 0xAC64, 0xB56A, 0xD7A),
    "xprof": (0xAD94, 0xA588, 0xAE1A, 0xE44),
    "xpron": (0xAFA2, 0xA7D4, 0xB094, 0xE64),
    "xproo": (0xB0F6, 0xA9A0, 0xB17C, 0xD28),
    "xprop": (0xB1B8, 0xAA0C, 0xB23E, 0xE84),
    "xpros": (0xAF36, 0xA70C, 0xAFBC, 0xD6C),
}


# Digital fork, digital branch, IRQ cleanup, camera state, MULTI,
# and native contact countdown. PB14 uses a different GPIO bank on P.
SHOE = {
    "xproc": (0x7830, 0x7854, 0x7872, 0x79, 0x36, 0xCA),
    "xpron": (0x71DA, 0x71F2, 0x720C, 0x5E, 0x26, 0x19),
    "xpros": (0x72BA, 0x72D2, 0x72FC, 0x69, 0x28, 0x1B),
    "xprof": (0x70D0, 0x70E8, 0x7162, 0x67, 0x2D, 0x1F),
    "xproo": (0x750A, 0x7524, 0x759E, 0x5F, 0x24, 0x17),
    "xprop": (0x705C, 0x7074, 0x70DC, 0x15E, 0x129, 0x11B),
}


# A verified halfword after the DFU stepper's return. Use a compact
# descriptor so the verifier can infer non-default options without
# weakening the byte-for-byte reconstruction of any region.
STEPPERS = {
    "xproc": 0xC06C,
    "xpron": 0xB808,
    "xpros": 0xB8C4,
    "xprof": 0xB8F4,
    "xproo": 0xB6B0,
}


def describe(did, step, body, opts):
    if step != F + STEPPERS[did] or body[138:140] != b"\x00\xbf" or len(body) != 144:
        raise ValueError("Unexpected step alignment")
    marker = (
        0x40 | int(bool(opts["unlock_1024"])) | int(bool(opts["overdrive_11"])) << 1
    )
    marker |= (
        int(bool(opts["anti_replay"])) << 2
        | (int(opts["tx_id"]) if opts["anti_replay"] else 0) << 3
    )
    marker |= int(bool(opts.get("led_mgr"))) << 5
    marker |= int(bool(opts.get("usb_trigger"))) << 7
    return body[:138] + bytes([marker, marker ^ 255]) + body[140:]


def recorded(did, body):
    start = F + STEPPERS[did] - BASE + 138
    marker, check = body[start : start + 2]
    if check != marker ^ 255 or not marker & 0x40:
        return {}
    return {
        "unlock_1024": bool(marker & 1),
        "overdrive_11": bool(marker & 2),
        "anti_replay": bool(marker & 4),
        "tx_id": str((marker >> 3) & 3),
        **({"led_mgr": bool(marker & 32)} if did in pages.BOARDS else {}),
        **({"usb_trigger": bool(marker & 128)} if did in pages.dial_usb.TAIL or did in pages.dial_usb.MENU else {}),
    }


def _label(title, n):
    return menu_label(title, n, 129)


def rows(mask):
    for bit, title, off, on in (
        (TX, "TTL TX", "STD", "LIN"),
        (LOW, "LOW", "OFF", "ON"),
        (OD, "OD", "OFF", "ON"),
        (PIN, "PIN", "OFF", "ON"),
    ):
        if bit & mask:
            yield bytes([bit]) + _label(title, 7) + _label(off, 4) + _label(on, 4)


def install(spec, head, patches, options, rom, key, checking=False):
    from .button_power import LEVEL
    from cm0_dfuse_native_ttl import _MODEL_SPECS

    from .cm0_dfuse import t_bl

    raw_p = head is None
    opts = options or {}
    did = spec.device_id if raw_p else spec.device["id"]
    sites = MODELS[did]
    draw = spec.xpro_cfn_chr_fn if raw_p else head.draw_char_va
    settings = spec.xpro_settings_base if raw_p else spec.settings_base
    index = spec.xpro_cfn_cur_addr if raw_p else head.cur_item_addr
    fb = spec.xpro_fb_addr if raw_p else head.fb_addr
    step = spec.xpro_step_fn if raw_p else head.step_pwr_va
    original = (spec.xpro_ver_addr if raw_p else head.ver_va) - 4
    first = 13 if did == "xpros" else 12
    tx = _MODEL_SPECS[did]["send_prop"]
    mask = (
        PIN
        | TX * int(bool(opts.get("native_ttl", True)))
        | LOW * int(raw_p or bool(opts.get("unlock_1024", True)))
        | OD * int(raw_p or bool(opts.get("overdrive_11", True)))
    )

    def data(addr, n):
        if not BASE <= addr <= BASE + len(rom) - n:
            raise ValueError("XPro control site outside payload")
        return bytes(rom[addr - BASE : addr - BASE + n])

    def pointer(at):
        return struct.unpack("<I", data(at, 4))[0]

    def expect(at, old, body, why):
        if not checking and data(at, len(old)) != old:
            raise ValueError(f"{did} {why} at {at:#x} changed")
        patches.append((at, old, bytes(body), why))

    def wrap(addr):
        for n, (a, b, repl, tag) in enumerate(patches):
            if a == addr:
                patches[n] = (a, b, bytes([last]) + repl[1:], tag + " + TTL / LOW / OD")
                return
        raise ValueError(f"Missing C.Fn wrap at {addr:#x}")

    # P can be checked even without the input by comparing the digest of
    # its packed bank. Only verified device input is accepted for creation.
    font = pointer(draw + 84)
    start = (font + 3) & ~3
    table = start + payload.OFFSETS["observe"]
    if checking:
        packed = data(table, PACK_SIZE)
        dict_off = 262
    else:
        source = data(font, BANK)
        if hashlib.sha256(source).hexdigest() != FONT_SHA:
            raise ValueError("Unrecognized XPro glyph bank")
        packed, dict_off = pack_columns(
            source + LABEL_EXTRAS, [17] * 92 + [33] * 37 + [17, 17], overlap=True
        )
        allowed = {
            draw + v for v in (-0xAD8, -0xA80, -0xA30, -0x228, -0x1C4, -8, 84, 184)
        }
        refs = {
            BASE + n * 4
            for n, (ptr,) in enumerate(struct.iter_unpack("<I", rom[: len(rom) & ~3]))
            if font <= ptr < font + BANK
        }
        if refs != allowed:
            raise ValueError(f"{did} unexpected glyph references {refs ^ allowed}")
    if (
        hashlib.sha256(packed).hexdigest() != PACK_SHA
        or table + len(packed) > font + BANK
        or hashlib.sha256(payload.CODE).hexdigest() != payload.SHA256
    ):
        raise ValueError("XPro menu or character bank does not fit")

    loc = {name: start + offset for name, offset in payload.OFFSETS.items()}
    code = bytearray(payload.CODE)
    controls = tuple(rows(mask))
    last = first + len(controls) - 1
    down = 0x08004788 if raw_p else head.kd_wrap_va
    up = spec.xpro_cfn_cw_max_addr if raw_p else head.ku_wrap_va
    reset = 0x08009E0A if raw_p else head.cfn_rst_tail_va - 4
    if raw_p:
        load, save, factory = 0x0800D82C, 0x08004522, 0x08004AF4
        sigs = ((load, "83780b70", "flash_read"), (save, "13788b70", "flash_store"))
    else:
        load = 0x0800AA50 if did == "xpros" else head.ee_load_loop_va - 14
        save = 0x0800B49E if did == "xpros" else head.ee_save_loop_va + 16
        factory = 0x08004D00 if did == "xpros" else head.fr_loop_va - 16
        sigs = (
            (load, "a054a95c" if did == "xproc" else "9854a95c", "ee_read"),
            (save, "095d8842", "ee_compare"),
        )
    key_signatures = {
        "xproc": ("0122e273", "0120e073"),
        "xpron": ("0121e173", "0120e073"),
        "xpros": ("01212174", "01202074"),
        "xproo": ("01212174", "01202074"),
    }
    dec, inc = key_signatures.get(did, ("01216174", "01206074"))
    hooks = [
        (down - 38, dec, "toggle_down"),
        (up - 42, inc, "toggle_up"),
        (reset, "a072e072" if did == "xpros" else "6072a072", "reset"),
        (factory, "401c80b2" if raw_p else "20465530", "factory"),
    ]
    for (addr, sig, entry), prefix in zip(hooks, ["down", "up", "clear", "factory"]):
        pos = payload.OFFSETS["op_" + prefix + "1"]
        code[pos : pos + 4] = bytes.fromhex(sig)
    lower = (F + 0x49C8 if raw_p else head.kd_all_va) + (26 if did == "xproc" else 24)
    higher = (F + 0x9B4A if raw_p else head.ku_all_cmp0_va) - 2
    # Replace the old hardwired comparison inside the original loop.
    patches[:] = [p for p in patches if p[0] != higher + 2]
    for name, addr, reg, sig in (
        (
            "lower",
            lower,
            0 if did == "xproc" else 3,
            "605cb842" if did == "xproc" else "835cbb42",
        ),
        (
            "raise",
            higher,
            0 if did == "xproc" else 2,
            "705c0028" if did == "xproc" else "725c002a",
        ),
    ):
        pos = payload.OFFSETS["op_" + name + "_read"]
        code[pos : pos + 2] = bytes.fromhex(sig[:4])
        struct.pack_into(
            "<H", code, payload.OFFSETS["op_" + name + "_arg"], 0x4601 | (reg << 3)
        )
        expect(addr, bytes.fromhex(sig), t_bl(addr, loc[name]), "ALL group boundary")
    pos = payload.OFFSETS["op_read_store"]
    code[pos : pos + 2] = bytes.fromhex(sigs[0][1][:4]) if not raw_p else b"\x00\xbf"
    site, digital, end, sync, multi, bounce = SHOE[did]
    values = {
        "gpio": 0x48000410 if raw_p else 0x50000410,
        "sync": 0x20000000 + sync,
        "multi": 0x20000000 + multi,
        "countdown": 0x20000000 + bounce,
        "settings": settings,
        "battery": 0x20000000 + LEVEL[did],
        "fb": fb,
        "font": table,
        "dict": table + dict_off,
        "draw": draw | 1,
        "menu": original | 1,
        "index": index,
        "modes": settings - 64,
        "cache": settings + {"xproc": 0x62, "xpros": 0x94}.get(did, 0x6C),
        "user": RAM,
        "available": mask,
        "fifo": pointer(tx + 20),
        "adjust": step | 1,
    }
    for k, op, value in (
        ("menu_first", 0x22, first), ("dial_first", 0x22, first),
        ("menu_count", 0x25, len(controls)), ("dial_count", 0x22, len(controls)),
        ("last_baseline", 0x2D, 13 - 3*len(controls)),
    ):
        struct.pack_into("<BB", code, payload.OFFSETS["op_" + k], value, op)
    for name, n in values.items():
        struct.pack_into("<I", code, payload.OFFSETS["cfg_" + name], n)
    from . import xpro_meter

    key_flag = spec.flag_addr if raw_p else spec.key_flag_addr
    loc["observe"] = xpro_meter.bind(
        did,
        RAM,
        settings,
        key_flag,
        bool(mask & TX),
        [draw + offset + 12 for offset, *_ in DRAW if offset],
        loc,
        expect,
        data,
        code,
        t_bl,
        checking,
    )
    code = code[: payload.OFFSETS["observe"]]
    off = payload.OFFSETS["cfg_rows"]
    code[off : off + len(controls) * 16] = b"".join(controls)
    expect(
        start,
        data(start, len(code) + len(packed)),
        code + packed,
        "XPro protocol, output and native glyphs",
    )
    for offset, idx, count, shift in DRAW:
        addr = draw + offset
        body = bytearray(b"\x10\xb5")
        if shift is not None:
            body += bytes([shift, 0x23])
        if idx:
            body += bytes([idx, 0x32])
        body += t_bl(addr + len(body), loc["render"]) + b"\x10\xbd"
        expect(addr, data(addr, len(body)), body, "Draw XPro columns")
    # The old column loop is now unreachable. Keep both literal pointers
    # at +84/+88 for firmware identification and for all adjacent renderers.
    from .trigger_contact import dispatch
    from .trigger_sync import _T1Asm, bracket

    a = _T1Asm(draw + 12)
    dispatch(a, patches, did, loc["shoe"], site, digital, end)
    # A D5 start can turn a receiver back on even if its row stayed
    # disabled. Reconcile the active 5 or 16 rows on every rising edge.
    edge, short, enabled, mirror = LAMP[did]
    expect(F + edge, t_bl(F + edge, F + short), t_bl(F + edge, a.pc()), "XPro lamp refresh")
    a.cmp_imm(0, 0x89)
    a.bcc("bne", "send_master")
    a.ldr_lit(1, 0x20000000 + mirror)
    a.mov(2, 4)
    a.movs(3, 255)
    a.label("invalidate_lamps")
    a.cmp_reg(2, 6 if did in ("xproc", "xpron") else 5)
    a.bcc("bhi", "send_master")
    a.emit16(0x548B)  # STRB r3, [r1, r2]
    a.adds_imm8(2, 1)
    a.b("invalidate_lamps")
    a.label("send_master")
    a.ldr_lit(3, (F + short) | 1)
    a.emit16(0x4718)  # BX r3
    # AD200 Pro II accepts D3=1. Mode is a separate property (D6).
    expect(F + enabled, b"\x02\x22", b"\x01\x22", "XPro group lamp on")
    sync, _ = a.finish()
    if len(sync) > 72 or (not checking and data(draw + 82, 2) != b"\xff\xbd"):
        raise ValueError("XPro camera wrapper exceeds retired glyph loop")
    expect(draw + 12, data(draw + 12, len(sync)), sync, "XPro camera wrapper")
    tail = table + len(packed)
    a = _T1Asm(tail)
    bracket(a, patches, did, RAM)
    if raw_p:
        # P has three original empty radio slots. D and E now send
        # individual TTL levels, but must not introduce two more busy
        # waits in ONE and APP when they are manual or disabled.
        at = F + 0xBAE6
        expect(
            at, bytes.fromhex("e8790128"), t_bl(at, a.pc()), "P keep three empty slots"
        )
        a.ldrb_imm(0, 5, 7)
        a.cmp_imm(0, 1)
        a.bcc("beq", "mode_done")
        a.cmp_imm(4, 13)
        a.bcc("blo", "native_wait")
        a.ldr_lit(0, F + 0xBAF3)
        a.emit16(0x4700)  # BX r0
        a.label("native_wait")
        a.cmp_imm(0, 1)
        a.label("mode_done")
        a.bx_lr()
    guard, _ = a.finish()
    if tail + len(guard) > font + BANK:
        raise ValueError("XPro preparation exceeds bank")
    expect(
        tail, data(tail, len(guard)), guard, "XPro normal and high-speed preparation"
    )
    if did in pages.BOARDS:
        program = bool(opts.get("led_mgr"))
        pages.install(spec, did, mask, last+1, program, loc, values, key_flag, expect, data,
                      patches, t_bl, checking, key, opts, usb=bool(opts.get("usb_trigger")))
        if did == "xproc":
            from .shoot_trigger import canon_xpro

            canon_xpro(patches, settings, tx, bool(opts.get("usb_trigger")))
        last += 18 if program else 10
    for addr, sig, entry in hooks + list(sigs) + [(tx + 2, "044ba924", "observe")]:
        expect(addr, bytes.fromhex(sig), t_bl(addr, loc[entry]), "XPro " + entry)
    wrap(spec.xpro_cfn_ccw_max_addr if raw_p else down)
    wrap(up)
    expect(
        F + sites.menu,
        t_bl(F + sites.menu, original),
        t_bl(F + sites.menu, loc["menu"]),
        "XPro menu dispatch",
    )
    for offset in sites.adjust:
        addr = F + offset
        expect(addr, t_bl(addr, step), t_bl(addr, loc["step"]), "TX step permissions")
