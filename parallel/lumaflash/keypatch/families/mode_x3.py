"""KEY panel commits and the foreground packet writer of X3 / X3 Pro."""
from __future__ import annotations

import hashlib
import struct

import antireplay
import mode_link

from . import mode_sender_code as tx
from .shoot_x3 import _clock

X3 = 0x080F5720
ENGINE = 0x080F0D08
PRO = 0x081CF800
STATE = 0x2005FF00
PRO_STATE = 0x20183500
# Two harmless MOVs in the legacy no-overlay build. The wrapper checks
# and replaces only these four-byte instructions on a committed action.
EVENT = bytes.fromhex("c046c946")


def driver(key, *, table, engine, state, board, slot, saved, paired, replay, channel,
           ident, disabled, busy, exposure, clock, start, fifo, plain, private, secure,
           prop, restore, mask, on, alternate, first, external_block=None, tail=b""):
    from .cm4_proii import _ThumbAsm

    if hashlib.sha256(tx.CODE).hexdigest() != tx.SHA256:
        raise ValueError("Invalid controller module")
    params = table + 64
    a = _ThumbAsm(table, params)
    for i, fn in enumerate(("arm", "service")):
        a.label(fn)
        a.ldr_lit(0, params)
        a.b(engine + tx.OFFSETS[fn])
        a.raw(bytes.fromhex("00bf"))
    a.raw(tail)
    stubs, labels = a.build()
    if labels["service"] != table+8:
        raise ValueError("Controller ABI")
    block = b"" if external_block else antireplay.emit_speck64_128_thumb1()
    master = antireplay.derive_master_key_128(key, salt=mode_link.DOMAIN)
    body = struct.pack(
        "<22IH6B", (external_block or params+96) | 1, *master, state, saved, paired,
        replay, channel, ident, disabled, busy, exposure, clock, start, fifo,
        plain | 1, private | 1, secure | 1 if secure else 0, prop | 1 if prop else 0,
        restore | 1 if restore else 0, board & 65535, slot if secure else 0, first, mask, on, alternate, 255)
    return stubs.ljust(64, b"\xff") + body + block


def ordinary(s, image, key, installed):
    from . import x3_family as x
    from .cm4_proii import t32_bl

    ui = x._decode_bw(s, image, s.boot_clamp_pop) == s.ui_inj_base
    offset = s.ar_inj_base-s.base
    enabled = image[offset:offset+3] == x.AR_MAGIC_HDR
    slot = image[offset+3] if enabled else 0
    ar = x.build_ar_injection(s, key, slot)[1] if enabled else {}
    secure = ar.get("ar_send_frame", 0)
    ram = s.persisted_key_ram if ui else s.legacy_key_on_flag_ram
    # The trampoline location depends on the selected whitelists. Use
    # the checked branch target, including when undoing the panel layer.
    entry = (struct.unpack_from("<I", image, 0x080F2800+116-s.base)[0] if installed
             else x._decode_bw(s, image, s.send_prop))
    for led in (False, True):
        _, core = x.build_core_injection(s, key, ram, led, enabled, secure)
        if core["inj_prop"] == entry:
            break
    else:
        raise ValueError("Unrecognized X3 packet adapter")
    data = driver(
        key, table=X3, engine=ENGINE, state=STATE, board=s.send_prop, slot=slot,
        saved=s.save_shadow_ram+0x55, paired=ram, replay=s.persisted_ar_ram,
        channel=s.channel_ram, ident=s.id_ram, disabled=s.id_off_flag_ram, busy=s.tx_gate_ram,
        exposure=0x2005FDC4, clock=_clock(s.device_id), start=0x2005FDC0, fifo=s.tx_buf_ram,
        plain=core["hlp_sync_ord"], private=core["hlp_sync_priv"], secure=secure,
        prop=core["tramp_prop"], restore=core["hlp_sync_ord"], mask=254, on=0xb4,
        alternate=0xb4, first=0, external_block=ar.get("speck64_128_enc"), tail=bytes([int(ui)]))
    if len(data) > 0x080F5A00-X3 or ENGINE+len(tx.CODE)>0x080F1000:
        raise ValueError("X3 mode operation exceeds the checked slots")
    for address, code in ((X3, data), (ENGINE, tx.CODE)):
        yield address, bytes([255])*len(code), code, "X3 mode link"
    for address, size, expected in ((s.btn_inj_base, 512, 1),
                                    (s.ui_inj_base, 0xa00, 2+int(enabled) if ui else 0)):
        count = 0
        for va in range(address, address+size-3, 2):
            off = va-s.base
            patched = t32_bl(va, X3)
            if image[off:off+4] == (patched if installed else EVENT):
                yield va, EVENT, patched, "X3 committed mode"
                count += 1
        if count != expected:
            raise ValueError(f"X3 {address:#x}: {count} committed events, expected {expected}")


def pro(s, key, layout):
    from . import x3pro_family as p
    from .cm4_proii import _ThumbAsm

    # Use the lower-level trampolines. The normal TX4 entry intentionally
    # repeats properties and is also observed by TCM and scene handling.
    engine = PRO + 0x100
    a = _ThumbAsm(PRO+16, PRO+56)
    if layout.get("ar_ensure_stock_phy"):
        a.push([4], lr=True)
        a.bl(layout["ar_ensure_stock_phy"])
        a.pop([4], lr=True)
    a.ldr_lit(0, layout["flag_ram"])
    a.ldrb_i(0, 0, 0)
    a.cmp_i(0, 1)
    a.bcc16("ne", "plain")
    a.b(layout["set_key"])
    a.label("plain")
    a.b(layout["set_ord"])
    tail, _ = a.build()
    table = driver(
        key, table=PRO, engine=engine, state=PRO_STATE, board=s.tx4, slot=layout["tx_id"],
        saved=0x20000E13, paired=layout["flag_ram"], replay=p.AR_ON_FLAG_RAM,
        channel=s.settings, ident=s.settings+s.id_off, disabled=0, busy=s.busy_flag,
        exposure=0x2018310F, clock=_clock(s.device_id), start=0x20183104, fifo=s.tx_buf,
        plain=layout["tramp4_ord"], private=layout["tramp4_key"], secure=layout.get("ar_send_frame"),
        prop=0, restore=PRO+16, mask=255, on=0x77, alternate=0x88, first=1,
        external_block=layout.get("speck64_128_enc"), tail=tail)
    if len(table)>256 or engine+len(tx.CODE)>0x081CFE00 or s.inj_base+layout["size"]>PRO:
        raise ValueError("X3 Pro mode link overlaps the accessory area")
    table = table[:60] + b"LINK" + table[64:]
    body = table.ljust(256, b"\xff") + tx.CODE
    return (PRO, b"\xff"*len(body), body, "X3 Pro 模式联动")
