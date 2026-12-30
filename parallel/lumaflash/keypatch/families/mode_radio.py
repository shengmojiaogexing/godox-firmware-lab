"""Wire the shared mode operation into the real touch radio drivers."""
from __future__ import annotations

import hashlib
import struct

import antireplay
import mode_link

from . import mode_radio_code as native

# Past both Gr resource variants, before the fixed shutter extension.
IT_CODE = 0x0809ED00
IT_LIMIT = 0x0809F600
IT_STATE = 0x2001FCC0
IT_TILE = IT_STATE + 80

# First two instructions of each original A9 group dispatcher and the
# native exposure-in-progress byte, checked by the corresponding Gr panels.
IT = {
    "it30proc": (0x0801B918, 0x200005CE),
    "it30prof": (0x0801BC54, 0x20000580),
    "it30prol": (0x0801B7BC, 0x200005D2),
    "it30pron": (0x0801B380, 0x20000588),
    "it30proo": (0x0801B92C, 0x200005C6),
    "it30pros": (0x0801B70C, 0x200005D0),
}


def driver(key, symbols, *, start, limit, state, role, channel, ident, mode, dirty, alarm,
           shot, inhibit, tick, counter, fifo, register, tune, sync, send, refresh, board,
           slot, ar, first=1, tx=3, rx=4, blocked=0x80, replay=0, invalidate=0,
           persist=0, camera=0, reload=b"", block_name="ar_speck_fn", indexed=0, selector=0,
           prologue=(4,), standalone=False):
    """Build a fixed entry table and a position-independent foreground driver."""
    from .cm4_proii import _ThumbAsm

    if hashlib.sha256(native.CODE).hexdigest() != native.SHA256:
        raise ValueError("Mode control module mismatch")
    # Keep entry addresses fixed across compiler output and AR options.
    engine = start + 0x80
    functions = {name: engine + offset for name, offset in native.OFFSETS.items()}
    block = antireplay.emit_speck64_128_thumb1() if not ar or standalone else b""
    raw = native.CODE + block
    cfg = (engine + len(raw) + 3) & ~3
    a = _ThumbAsm(start, engine)
    a.label("link_edit")
    a.ldr_lit(0, cfg)
    a.b(functions["local"])
    a.label("link_poll")
    a.push([1, 2, 3], lr=True)
    if reload:
        a.bl(symbols["ext_ensure_init"])
    a.ldr_lit(0, cfg)
    a.bl(functions["service"])
    a.pop([1, 2, 3], lr=True)
    a.label("link_poll_tail")
    if reload:
        a.raw(reload)
        a.bx_lr()
    else:
        a.b(symbols.get("cave_it_poll", symbols["poll"]))
    a.label("link_receive")
    a.cmp_i(0, 0x50)
    a.bcc16("ne", "native_property")
    a.mov_r(3, 1)
    a.subs_i(3, mode_link.FIRST)
    a.cmp_i(3, mode_link.LENGTH)
    a.bcc16("hs", "native_property")
    a.ldr_lit(3, cfg)
    a.b(functions["receive"])
    a.label("native_property")
    a.push(list(prologue), lr=True)
    a.ldr_lit(4, role)
    a.b(board + 4)
    stubs, entry = a.build()
    cipher = engine + len(native.CODE) if block else symbols[block_name]
    master = antireplay.derive_master_key_128(key, salt=mode_link.DOMAIN)
    table = struct.pack(
        "<28IH6B", cipher | 1, *master, state, role, channel, ident, mode, dirty,
        alarm, shot, inhibit, tick, counter, fifo, register | 1, tune | 1, sync | 1,
        send | 1, refresh | 1 if refresh else 0, replay, invalidate, persist, camera, indexed, selector,
        board & 0xffff, slot & 3 if ar else 0, 2 if ar else 1,
        tx, rx, first, blocked)
    data = (stubs.ljust(engine - start, b"\xff") + raw).ljust(cfg - start, b"\xff") + table
    if start + len(data) > limit:
        raise ValueError("Mode radio exceeds the checked image slot")
    symbols.update(entry, link_table=cfg, link_state=state, link_size=len(data))
    return data


def it(spec, key, symbols, opts, original):
    from .cm4_proii import (BASE, EXT_RAM_AR_TX_CTR, EXT_RAM_ATK_ALARM, EXT_RAM_KEY_MODE,
                            t32_bw)
    from .shutter import SITES

    d, ext = spec.device_id, spec.ext
    entry, shot = IT[d]
    role = spec.rf_state_addr
    tx4 = ext.tx4_ldbuf_va - 26
    prior = original[entry - BASE:entry - BASE + 4]
    pointer = ((entry + 6) & ~3) + prior[2] * 4 if len(prior) == 4 else 0
    if (prior[:2] != b"\x10\xb5" or prior[3:] != b"\x4c"
            or struct.unpack_from("<I", original, pointer - BASE)[0] != role
            or original[tx4 - BASE:tx4 - BASE + 4] != bytes.fromhex("2de9f041")
            or struct.unpack_from("<I", original, 0)[0] > IT_STATE):
        raise ValueError(f"{d}: wireless dispatch, packet sender or stack layout changed")
    data = driver(
        key, symbols, start=IT_CODE, limit=IT_LIMIT, state=IT_STATE,
        role=role, channel=role + 1, ident=role + 3, mode=EXT_RAM_KEY_MODE,
        dirty=ext.eep_ctrl_ram + ext.eep_dirty_off, alarm=EXT_RAM_ATK_ALARM,
        shot=shot, inhibit=0x20000079, tick=SITES[d].clock, counter=EXT_RAM_AR_TX_CTR,
        fifo=ext.tx_buf_ram, register=spec.write_reg, tune=ext.set_ch_va,
        sync=spec.s2.fn, send=tx4, refresh=symbols.get("refresh_key_lbl"),
        board=entry, slot=int(opts.get("tx_id", 0)), ar=bool(opts.get("anti_replay")))
    return [
        (entry - BASE, prior, t32_bw(entry, symbols["link_receive"]), "RX 模式联动（组筛选前）"),
        (IT_CODE - BASE, bytes([255]) * len(data), data, "无线模式联动与前台重载"),
    ]


# The application reserves 0x300 bytes below the stack. Earlier extensions
# use +0x00..0x154. Keep the LVGL pointers independent of the radio state.
LUX_TICK = 0x2000073C  # LVGL increments this word from 0x080337A0.
ROW = 0x1F0
STATE = 0x200


def v_code(d):
    return 0x080B3000 if d == "luxmaster" else 0x080D0000 if d.startswith("v100") else 0x08098000


def poll_sites(spec, original):
    """Find the comparison immediately before the TX/RX sync setter.

    Its four load bytes are reconstructed from the unmodified STRB and
    CMP, so the verifier can also run on a completed image.
    """
    from .cm4_v100 import BASE, _t_bl, NATIVE_TTL_RX_SPECS
    from .cm4_proii import t16_ldrb_imm

    if spec.ext_lm:
        return (0x0800E260,), bytes.fromhex("617ae078")
    start = NATIVE_TTL_RX_SPECS[spec.device_id]["fn"]
    found = []
    for site in range(start, start + 0x1c00, 2):
        pos = site - BASE
        if original[pos + 4:pos + 8] != bytes.fromhex("814207bf"):
            continue
        if original[pos + 14:pos + 18] != _t_bl(site + 14, spec.s2.fn):
            continue
        reg = original[pos + 12] >> 3 & 7
        before = t16_ldrb_imm(1, reg, spec.prev_id_addr - spec.rf_cfg_base) + t16_ldrb_imm(0, reg, 3)
        if original[pos + 10:pos + 12] == bytes((len(found) + 3, 0x29)):
            found.append((site, before))
    if len(found) != 2 or found[0][1] != found[1][1]:
        raise ValueError(f"{spec.device_id}: missing paired TX/RX mode poll")
    return tuple(site for site, _ in found), found[0][1]


def speedlight(spec, key, symbols, opts, original):
    from . import cm4_v100 as v, shutter

    d = spec.device_id
    e = spec.ext_sl or spec.ext_lm
    ram, role = e.ext_sram, spec.rf_cfg_base
    nttl = v.NATIVE_TTL_RX_SPECS[d]
    entry = nttl["fn"]
    start = v_code(d)
    lux = bool(spec.ext_lm)
    clock = LUX_TICK if lux else shutter.PANEL_CLOCKS[d] if d in shutter.PANEL_CLOCKS else shutter.SITES[d].clock
    tx4 = 0 if lux else e.ar.tx_hook_va - 24
    polls, reload = poll_sites(spec, original)
    if not lux and original[tx4 - v.BASE:tx4 - v.BASE + 4] != bytes.fromhex("2de9f047"):
        raise ValueError(f"{d}: unexpected TX FIFO")
    # Recover the exact two-instruction prologue without reading the
    # overlaid branch in a verification pass.
    loc = (entry + 6) & ~3
    refs = [k for k in range(256) if struct.unpack_from("<I", original, loc - v.BASE + 4*k)[0] == role]
    if len(refs) != 1:
        raise ValueError(f"{d}: ambiguous A9 radio binding")
    prior = bytes((0x10, 0xb5, refs[0], 0x4c))
    data = driver(
        key, symbols, start=start, limit=start + 0x800, state=ram + STATE,
        role=role, channel=e.ar.ch_ram_addr, ident=spec.id_addr, mode=spec.flag_addr,
        dirty=e.save_flag_addr, alarm=ram + v.AR_OFF_ATK, shot=nttl["ttl_arr"] - 1,
        inhibit=0x20000039 if d in shutter.COMPACT else 0x20000035,
        blocked=0 if lux else 0x80, tick=clock, counter=ram + v.AR_OFF_TX_CTR,
        fifo=e.ar.tx_buf_ram, register=spec.write_reg, tune=e.ar.ch_fn,
        sync=spec.s2.fn, send=tx4, refresh=None, board=entry, slot=int(opts.get("tx_id", 0)),
        ar="ar_speck64" in symbols, block_name="ar_speck64", rx=1 if lux else 4, tx=255 if lux else 3,
        replay=ram + v.AR_OFF_FLAG, invalidate=spec.prev_id_addr, persist=ram + 0x13,
        reload=reload)
    return [
        (entry, prior, v._t_bw(entry, symbols["link_receive"]), "无线模式联动接收"),
        (start, bytes([255]) * len(data), data, "模式联动与本机射频状态"),
        *((site, reload, v._t_bl(site, symbols["link_poll"]), "无线空闲时应用有效请求")
          for site in polls),
    ]
