"""AD Pro II: an addressed receiver and lossless LVGL symbol storage.

Keep the bitmap selector in the board's own LVGL. Its result points to a
stream in the original, named bitmap range. Expand one glyph in reserved
display scratch space. Neither the font metrics nor the cmap move.
"""
from __future__ import annotations

from hashlib import sha256
import struct

import antireplay
import mode_link

from . import mode_bitmap_code as glyph, mode_receiver_code as receiver, proii_round
from .proii_fonts import Face, INDEX, BASE, read

# Face, original get_glyph_bitmap, flashing byte read by the native lamp task.
AD200 = "ad200proii_mask"
FACES = {
    AD200: (Face(0x0804C490, 0x080509F4, 16, 0x08050AB0), 0x0802C21D, 0x2000003F),
    "ad300proii": (Face(0x080577FC, 0x08059A48, 16, 0x08059AE4), 0x0802DFF1, 0x200000CE),
    "ad400proii": (Face(0x0804C57C, 0x0804E7C8, 16, 0x0804E864), 0x0802E819, 0x2000005E),
    "ad600proii": (Face(0x080613A8, 0x080635F4, 16, 0x08063690), 0x0802DF9D, 0x200000D6),
    "ad600bmii": (Face(0x0805A4EC, 0x0805C738, 16, 0x0805C7D4), 0x0802B9ED, 0x20000142),
}
ROOM = 0x600
STATE = 0x2001FF00
AD200_STATE = 0x2001D5F8

# Match the same millisecond time source as the shutter. The manual BM
# variant has the identical LVGL tick function but no TTL round table.
TICKS = {
    **{d: (b.increment, b.tick) for d, b in proii_round.BOARDS.items()},
    "ad600bmii": (0x0803312C, 0x200002C4),
    AD200: (0x080357A8, 0x2000066C),
}


def _stream(pixels):
    """A zero terminator, 1..127 literal bytes or 3..127 repetitions."""
    pos = 0
    raw = bytearray()
    literals = bytearray()

    def flush():
        if literals:
            raw.append(len(literals))
            raw.extend(literals)
            literals.clear()

    while pos < len(pixels):
        end = pos + 1
        while end < min(len(pixels), pos + 127) and pixels[end] == pixels[pos]:
            end += 1
        if end - pos >= 3:
            flush()
            raw.extend((128 + end - pos, pixels[pos]))
            pos = end
        else:
            literals.append(pixels[pos])
            if len(literals) == 127:
                flush()
            pos += 1
    flush()
    raw.append(0)
    return bytes(raw)


def pack(d, original):
    face, bitmap, _ = FACES[d]
    if struct.unpack_from("<I", original, face.fmt - BASE + 28)[0] != bitmap:
        raise ValueError("Unexpected LVGL callback")
    data = bytearray()
    records = bytearray()
    for advance, w, h, x, y, pixels in read(original, face):
        if len(pixels) > 2048:
            raise ValueError("Glyph exceeds the display scratch area")
        word = (advance << 20) | len(data)
        records.extend(struct.pack("<IBBbb", word, w, h, x, y))
        data.extend(_stream(pixels))
    if face.bitmap + len(data) > face.records - ROOM:
        raise ValueError("Insufficient room for the receiver")
    return [(face.bitmap, bytes(data), "LVGL 无损字形"),
            (face.records + 8, bytes(records), "LVGL 位图偏移")]


def unpack(d, image):
    face, _, _ = FACES[d]
    result = []
    end = face.records - ROOM - BASE
    for i in range(1, face.count + 1):
        word, w, h, x, y = struct.unpack_from("<IBBbb", image, face.records - BASE + i * 8)
        at = face.bitmap - BASE + (word & INDEX)
        pixels = bytearray()
        while at < end and image[at] and len(pixels) <= 2048:
            token = image[at]
            at += 1
            if token > 128:
                pixels.extend(image[at:at+1] * (token - 128))
                at += 1
            elif token < 128:
                pixels.extend(image[at:at+token])
                at += token
            else:
                raise ValueError("Invalid glyph run")
        if at >= end or len(pixels) != (w * h + 1) // 2 or len(pixels) > 2048:
            raise ValueError("Truncated or invalid glyph")
        result.append((word >> 20, w, h, x, y, bytes(pixels)))
    return result


def signature(glyphs):
    return sha256(b"".join(struct.pack("<HBBbb", *g[:-1]) + g[-1] for g in glyphs)).hexdigest()


def driver(d, key, *, addresses, ar, mode, role, channel, ident, alarm, polls, save=0):
    from .cm4_proii import _ThumbAsm, t32_bw

    face, bitmap, busy = FACES[d]
    start = face.records - ROOM
    state = AD200_STATE if d == AD200 else STATE
    scratch = AD200_STATE + 64 if d == AD200 else 0x2001F000
    if any(sha256(m.CODE).hexdigest() != m.SHA256 for m in (glyph, receiver)):
        raise ValueError("Invalid mode support module")
    code = start + 0x100
    cipher = code + len(receiver.CODE)
    block = antireplay.emit_speck64_128_thumb1()
    descriptor = (cipher + len(block) + 3) & ~3
    table = struct.pack(
        "<14I3Bx", cipher | 1, *antireplay.derive_master_key_128(key, salt=mode_link.DOMAIN),
        state, channel, ident, role, mode, busy, alarm, TICKS[d][1], save | 1 if save else 0,
        1, 2 if ar else 1, 1)
    font = descriptor + len(table)
    a = _ThumbAsm(start, code)
    a.label("glyph")
    a.ldr_lit(2, bitmap)
    a.ldr_lit(3, scratch)
    a.b(font + glyph.OFFSETS["bitmap"])
    for i, (entry, prefix) in enumerate(addresses):
        a.label(f"entry{i}")
        a.cmp_i(0, 0x50)
        a.bcc16("ne", f"original{i}")
        a.mov_r(3, 1)
        a.subs_i(3, mode_link.FIRST)
        a.cmp_i(3, mode_link.LENGTH)
        a.bcc16("hs", f"original{i}")
        a.ldr_lit(3, descriptor)
        a.b(code + receiver.OFFSETS["receive"])
        a.label(f"original{i}")
        a.raw(prefix)
        a.b(entry + 4)
    for i, target in enumerate(polls):
        a.label(f"poll{i}")
        a.push([0, 1, 2, 3, 4], lr=True)
        a.ldr_lit(0, descriptor)
        a.bl(code + receiver.OFFSETS["apply"])
        a.pop([0, 1, 2, 3, 4], lr=True)
        a.b(target)
    stubs, labels = a.build()
    data = stubs.ljust(0x100, b"\xff") + receiver.CODE + block
    data = data.ljust(descriptor - start, b"\xff") + table + glyph.CODE
    if len(data) > ROOM:
        raise ValueError("AD Pro II radio section overflow")
    patches = [
        (face.fmt + 28, struct.pack("<I", labels["glyph"] | 1), "LVGL 字形读取"),
        (start, data, "射频接收与空闲保存"),
    ]
    for i, (entry, _) in enumerate(addresses):
        patches.append((entry, t32_bw(entry, labels[f"entry{i}"]), "无线模式联动接收"))
    return patches, labels


def integrate(spec, key, opts, original, plan, symbols):
    from .cm4_proii import PROII_NTTL_SPECS, EXT_RAM_ATK_ALARM, t32_bl

    d = spec.device_id
    row = PROII_NTTL_SPECS[d]
    hooks = [(spec.poll_hook_va, symbols["rf2_poll_hook"]), (spec.ext.rf1_poll_va, symbols["rf1_poll_hook"])]
    addresses = []
    for fn in ("p1_fn", "p2_fn"):
        at = row[fn]
        old = original[at - BASE:at - BASE + 4]
        if old not in (bytes.fromhex("2de9f84f"), bytes.fromhex("2de9fc5f")):
            raise ValueError("A9 entry does not start at a full prologue")
        addresses.append((at, old))
    patches, stubs = driver(
        d, key, addresses=addresses, ar=opts["anti_replay"], mode=spec.settings_addr + spec.mask_off,
        role=spec.settings_addr + spec.ext.ch_off - 2, channel=spec.settings_addr + spec.ext.ch_off,
        ident=spec.settings_addr + spec.id_off, alarm=EXT_RAM_ATK_ALARM, polls=[p[1] for p in hooks])
    for i, (site, target) in enumerate(hooks):
        pos, = [j for j, r in enumerate(plan) if r[0] == site - BASE]
        offset, old, value, note = plan[pos]
        if value != t32_bl(site, target):
            raise ValueError("Unexpected radio poll")
        plan[pos] = (offset, old, t32_bl(site, stubs[f"poll{i}"]), note)
    for site, data, text in patches + pack(d, original):
        off = site - BASE
        plan.append((off, original[off:off+len(data)], data, text))
