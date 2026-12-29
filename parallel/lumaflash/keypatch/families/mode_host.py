"""iT32 mode controls. Keep the seven module images independent of the body."""
from __future__ import annotations

from hashlib import sha256
import struct

from . import mode_compact_code, mode_radio

RAM = 0x2001FEE0  # The separate TX16 bank is only used by iT30 Pro.
ENTRIES = {"it32": 0x08069A0C, "it32r": 0x08069794, "it32_wz": 0x080A0800}
CLOCKS = {"it32": 0x20001104, "it32r": 0x20001100, "it32_wz": 0x20001110}


def _glyphs(d, data):
    from . import it32_lights
    from .cm4_proii import BASE
    first = ENTRIES[d] - 8192
    records = first + 10996
    font = first + 12860
    if struct.unpack_from("<II", data, font-BASE-24) != (first, records):
        raise ValueError("Unexpected iT32 header face")
    out = bytearray(it32_lights.ALPHABET)
    rows = bytearray()
    position = 0
    for i in range(1, 104):
        at = records - BASE + i * 16
        start, _, width, height = struct.unpack_from("<IIHH", data, at)
        length = (width * height + 1) // 2
        if start != position or length > 242:
            raise ValueError("Invalid iT32 glyph bounds")
        pixels = data[first-BASE+position:first-BASE+position+length]
        block = it32_lights._encode(pixels)
        if len(block) > 255 or it32_lights._decode(block, length) != pixels:
            raise ValueError("iT32 glyph round trip")
        rows.extend(struct.pack("<I", len(out)))
        rows.extend(data[at+4:at+16])
        out.append(len(block))
        out.extend(block)
        position += length
    if position != 10995 or len(out) > 8192:
        raise ValueError("iT32 font overflow")
    return (first, bytes(out)), (records + 16, bytes(rows)), font


def plan(spec, key, symbols, options, original):
    from . import cm4_proii as cm, it32_lights, it32r_radio

    d = spec.device_id
    r = d == "it32r"
    start = ENTRIES[d]
    ext = spec.ext or it32r_radio.RADIO
    ar = bool(options["anti_replay"])
    entry = 0x08026900 if r else cm.IT_NTTL_SPECS[d]["fn"]
    patched = []

    def add(va, data, msg):
        pos = va - cm.BASE
        patched.append((pos, original[pos:pos+len(data)], data, msg))

    if (original[entry - cm.BASE:entry - cm.BASE + 4] != bytes.fromhex("70b5fe4c")
            or struct.unpack_from("<I", original, ((entry+6) & ~3) + 0x3f8 - cm.BASE)[0] != spec.rf_state_addr):
        raise ValueError("Unexpected iT32 A9 dispatcher")
    main = mode_radio.driver(
        key, symbols, start=start, limit=start + 0x700, state=RAM, role=spec.rf_state_addr,
        channel=spec.rf_state_addr + 1, ident=spec.rf_state_addr + 3, mode=cm.EXT_RAM_KEY_MODE,
        dirty=0x20000820, alarm=cm.EXT_RAM_ATK_ALARM, shot=0x20000B4A + 2*r,
        inhibit=0x200000A5, camera=0x20000B70 + 2*r, tick=CLOCKS[d],
        counter=cm.EXT_RAM_AR_TX_CTR, fifo=0x20000863, register=spec.write_reg,
        tune=ext.set_ch_va, sync=spec.s2.fn, send=ext.tx4_ldbuf_va - 6,
        refresh=symbols.get("refresh_key_lbl"), board=entry, slot=int(options["tx_id"]),
        ar=ar, prologue=(4, 5, 6), standalone=r, replay=cm.EXT_RAM_OPT_HIDE if r else 0,
        indexed=spec.settings_addr if r else 0, selector=spec.dist_idx_addr if r else 0)
    add(entry, cm.t32_bw(entry, symbols["link_receive"]), "iT32 无线模式接收")
    if d == "it32_wz":
        if original[start-cm.BASE:start-cm.BASE+len(main)] != bytes([255]) * len(main):
            raise ValueError("Unexpected WZ mode region")
        add(start, main, "WZ 模式联动")
        return patched

    packed, records, font = _glyphs(d, original)
    first, pixels = packed
    add(first, pixels, "iT32 标题无损字形")
    add(*records, "iT32 标题位图索引")
    if sha256(mode_compact_code.CODE).hexdigest() != mode_compact_code.SHA256:
        raise ValueError("Invalid glyph module")
    hook = (start + len(main) + 3) & ~3
    a = cm._ThumbAsm(hook, hook + 112)
    a.label("bitmap")
    a.ldr_lit(2, it32_lights.BOARDS[d][2])
    a.ldr_lit(3, first)
    a.b(hook + 112 + mode_compact_code.OFFSETS["compact"])
    if r:
        # The selector writes the old distance field, then updates LVGL.
        a.label("key")
        a.raw(bytes.fromhex("8854"))
        a.push([4], lr=True)
        a.bl(start)
        a.movs(1, 1)
        a.pop([4], pc=True)
        if not ar:
            cm._emit_boot_zero_init(a)
    code, extra = a.build()
    if r:
        if symbols["link_poll_tail"] != start + 18:
            raise ValueError("iT32R mode service ABI changed")
        for va in (0x0802B4CE, 0x0802B4EC):
            if original[va-cm.BASE:va-cm.BASE+4] != bytes.fromhex("88540121"):
                raise ValueError("iT32R KEY chooser moved")
            add(va, cm.t32_bl(va, extra["key"]), "iT32R KEY 选择")
        if not ar:
            add(cm.BASE + 0x2ac, struct.pack("<I", extra["boot_init"] | 1), "iT32R 联动启动清零")
    body = main.ljust(hook - start, b"\xff") + code.ljust(112, b"\xff") + mode_compact_code.CODE
    if len(body) > 0x840:
        raise ValueError("iT32 radio overlaps dock")
    add(start, body.ljust(0xAF4, b"\xff"), "iT32 模式联动与控制区")
    add(font + 4, struct.pack("<I", extra["bitmap"] | 1), "iT32 标题位图读取")
    return patched
