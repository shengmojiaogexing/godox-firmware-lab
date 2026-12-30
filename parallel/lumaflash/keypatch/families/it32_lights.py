"""Bounded, per-glyph storage for the two iT32 lighting pages.

Keep the glyph metrics, code-point mapping, host length and X5 slots in place.
Only the bitmap callback needs to translate the original byte offsets.
"""
from __future__ import annotations

import hashlib
from functools import lru_cache
import struct

from . import it32_lights_code, it32r_lights_code
from .cm4_proii import BASE, t32_bl, t32_bw
from .lvgl_menu_font import build_menu_font
from .touch_glyphs import IT32_TTL

# Bitmap, font, original bitmap callback, draw entry, local program.
BOARDS = {
    "it32": (0x0806B248, 0x0806FFD0, 0x08047999, 0x0809658E, it32_lights_code),
    "it32r": (0x0806AFD0, 0x0806FD58, 0x08047921, 0x080980F0, it32r_lights_code),
}
RAW = 17585
LIMIT = 0x2DF0
PIXELS = "3a95558fb5bd0dbda0e3501ce92670922d4efe13cf0002b0f4f8d103551e81aa"
METRICS = "84f020e637ed3e6ee20bd16e708a89d214a15c34ed0fe19ea92a78ebdc4a2a59"
# Antialiasing tends to leave one half-byte transparent or opaque.
ALPHABET = bytes(sorted(range(256), key=lambda i: (
    (i >> 4) not in (0, 15) and (i & 15) not in (0, 15), i
))[:112])
DIRECT = {v: i for i, v in enumerate(ALPHABET)}
HEADER = 125 * 4

# The atlas index describes its exact compressed end. Reserve this part of
# the existing host font bank for the second TTL face, before the panel code.
TTL_AUX = LIMIT - 0x208
_NEAR_TTL_CJK = "原增强接收议"


# Native ramp after thermal protection, delay(8) just before each accepted
# PA0/PA7 shot (local, TEST, RX, remote test), HSS setup for local and RX.
RELEASE = {
    "it32": (0x20AF4, 0x36C28, (0x1F440, 0x20F26, 0x3142C, 0x31684),
             (0x1F26E, 0x18C80), (0x31256, 0x18DB4)),
    "it32r": (0x20B6E, 0x36BE0, (0x1F472, 0x20FB6, 0x31426, 0x3167C),
              (0x1F29C, 0x18C20), (0x3122A, 0x18D54)),
    "it32_wz": (0x20B7C, 0x36DEC, (0x1F474, 0x20FAE, 0x315F0, 0x31848),
                (0x1F2A2, 0x18C6C), (0x3141A, 0x18DA0)),
}


# Digital X5 shutter, first local gate only. Paired slots (C/Cm, F/L)
# share sites. The R variant uses PA7 and a different register allocation.
GATES = (
    ("g08", "c8f81800", (0xEE5A, 0xEF1C, 0xEFDC, 0xF388, 0xF5BC, 0xF940, 0xFFC0)),
    ("g28", "c8f81820", (0x1008A,)),
    ("g96", "c6f81890", (0x10926, 0x109E6, 0x10AA6, 0x10DDC, 0x10FAA, 0x11A62, 0x12010, 0x120D6)),
    ("g98", "c8f81890", (0xF9E8, 0x1065C)),
)
GATES_R = (
    ("g95", "c5f81890", (0xEE42, 0xEF04, 0xF350, 0xF538, 0xF8E6, 0xF988, 0xFF60, 0x10026, 0x105F0)),
    ("g96r", "c6f818a0", (0x108AE, 0x10974, 0x10D64, 0x119F2, 0x11F9C, 0x12062)),
    ("g97r", "c7f818a0", (0x10A36,)),
    ("g9br", "cbf818a0", (0x10F3A,)),
    ("g9b", "cbf81890", (0xEFC2,)),
)


def pulse_parts(d, hooks):
    task, delay, sites, local, rx = RELEASE[d]
    label = "wz_lamp_" if d == "it32_wz" else "lamp_"
    start = 0x08000000
    old = "dff82c91" if d == "it32r" else "dff8f890"
    parts = [(start + task, bytes.fromhex(old), t32_bl(start + task, hooks[label + "task"]), "lamp task")]
    for key, (pc, dst) in [*(("fire", (p, delay)) for p in sites), ("high_tx", local), ("high_rx", rx)]:
        addr = start + pc
        parts.append((addr, t32_bl(addr, start + dst), t32_bl(addr, hooks[label + key]), "lamp release"))
    for key, old, offsets in GATES_R if d == "it32r" else GATES:
        for offset in offsets:
            addr = start + offset
            parts.append((addr, bytes.fromhex(old), t32_bl(addr, hooks[label + key]), "lamp X5 gate"))
    return parts


def _encode(glyph):
    out = bytearray()
    start = pos = 0

    def flush():
        nonlocal start
        while start < pos:
            n = min(16, pos - start)
            out.append(111 + n)
            out.extend(glyph[start:start + n])
            start += n

    while pos < len(glyph):
        value = glyph[pos]
        count = 1
        if value in (0, 255):
            while count < 33 and pos + count < len(glyph) and glyph[pos + count] == value:
                count += 1
        src = glyph.rfind(glyph[pos:pos + 3], 0, pos + 2) if pos + 2 < len(glyph) else -1
        length = 3
        if src >= 0:
            while length < 66 and pos + length < len(glyph) and glyph[src + length] == glyph[pos + length]:
                length += 1
        if count >= 2 and (src < 0 or length <= count + 1):
            flush()
            out.append((160 if value else 128) + count - 2)
            pos += count
        elif src >= 0:
            flush()
            out.extend((189 + length, pos - src))
            pos += length
        elif value in DIRECT:
            flush()
            out.append(DIRECT[value])
            pos += 1
        else:
            pos += 1
            continue
        start = pos
    flush()
    return bytes(out)


@lru_cache(maxsize=128)
def _encode_ttl_atlas(glyph):
    # The native reader is unchanged. Choose the smallest legal encoding of
    # each suffix instead of committing to a locally longer run or backref.
    n = len(glyph)
    costs = [0] * (n + 1)
    actions = [None] * n
    for pos in range(n - 1, -1, -1):
        best = 2 * (n - pos) + 1
        choice = None

        def use(token, width):
            nonlocal best, choice
            cost = len(token) + costs[pos + width]
            if cost < best:
                best, choice = cost, (token, width)

        op = glyph[pos]
        if op in DIRECT:
            use(bytes((DIRECT[op],)), 1)
        for count in range(1, min(16, n - pos) + 1):
            use(bytes((111 + count,)) + glyph[pos:pos + count], count)
        if op in (0, 255):
            for count in range(2, min(33, n - pos) + 1):
                if glyph[pos + count - 1] != op:
                    break
                use(bytes(((160 if op else 128) + count - 2,)), count)
        longest = 2
        limit = min(66, n - pos)
        for src in range(pos - 1, max(-1, pos - 256), -1) if limit >= 3 else ():
            if glyph[src:src + 3] != glyph[pos:pos + 3]:
                continue
            length = 3
            while length < limit and glyph[src + length] == glyph[pos + length]:
                length += 1
            for count in range(longest + 1, length + 1):
                use(bytes((189 + count, pos - src)), count)
            longest = max(longest, length)
            if longest == limit:
                break
        costs[pos], actions[pos] = best, choice

    out = bytearray()
    pos = 0
    while pos < n:
        token, width = actions[pos]
        out.extend(token)
        pos += width
    return bytes(out)


def _decode(data, count):
    out = bytearray()
    pos = 0
    while pos < len(data):
        token = data[pos]
        pos += 1
        if token < 112:
            out.append(ALPHABET[token])
        elif token < 128:
            end = pos + token - 111
            if end > len(data):
                raise ValueError("short glyph literal")
            out.extend(data[pos:end])
            pos = end
        elif token < 192:
            out.extend(bytes([0 if token < 160 else 255]) * (2 + (token & 31)))
        else:
            if pos >= len(data) or not 0 < data[pos] <= len(out):
                raise ValueError("invalid glyph distance")
            for _ in range(token - 189):
                out.append(out[-data[pos]])
            pos += 1
        if len(out) > count:
            raise ValueError("glyph overflow")
    if len(out) != count:
        raise ValueError("incomplete glyph")
    return out


def _rows(payload, base, font):
    if struct.unpack_from("<I", payload, font + 16 - BASE)[0] != font - 24:
        raise ValueError("iT32 font descriptor")
    origin, metrics = struct.unpack_from("<II", payload, font - 24 - BASE)
    if origin != base or metrics != base + RAW + 3:
        raise ValueError("iT32 glyph data")
    data = payload[metrics - BASE:metrics - BASE + 126 * 16]
    if hashlib.sha256(data).hexdigest() != METRICS:
        raise ValueError("iT32 glyph metrics")
    offsets = []
    length = 0
    for off, _, width, height, _, _ in struct.iter_unpack("<IIHHhh", data):
        size = (width * height + 1) // 2
        if length != off or size > 242:
            raise ValueError("iT32 glyph bounds")
        if size:
            offsets.append(off)
            length += size
    if length != RAW or len(offsets) != 124:
        raise ValueError("iT32 glyph count")
    return offsets + [length]


def _pack(rows, pixels):
    if hashlib.sha256(pixels).hexdigest() != PIXELS:
        raise ValueError("iT32 glyph pixels")
    out = bytearray(HEADER)
    struct.pack_into("<HH", out, 0, 0, len(out))
    for i, (start, end) in enumerate(zip(rows, rows[1:])):
        out.extend(_encode_ttl_atlas(pixels[start:end]))
        struct.pack_into("<HH", out, 4 * i + 4, end, len(out))
    if len(out) > LIMIT or _unpack(rows, out) != pixels:
        raise ValueError("iT32 glyph round trip")
    return out


def _unpack(rows, data):
    out = bytearray()
    for i, (start, end) in enumerate(zip(rows, rows[1:])):
        x, a, y, b = struct.unpack_from("<4H", data, 4 * i)
        if (x, y) != (start, end) or not HEADER <= a < b <= min(LIMIT, len(data)) or (not i and a != HEADER):
            raise ValueError("iT32 glyph index")
        out.extend(_decode(data[a:b], end - start))
    return bytes(out)


def parts(d, payload, reading, enabled, host, pulses):
    base, font, callback, draw, program = BOARDS[d]
    if (program.START != base + LIMIT + 32 or program.START + len(program.CODE) > base + RAW
            or hashlib.sha256(program.CODE).hexdigest() != program.SHA256
            or any(p & 1 or not program.START <= p < program.START + len(program.CODE)
                   for p in program.ENTRIES.values())):
        raise ValueError("iT32 lighting program")
    initial_sp, = struct.unpack_from("<I", payload)
    if initial_sp != (0x2001FBC0 if d == "it32r" else 0x2001FB80):
        raise ValueError("iT32 lighting scratch overlaps stack")
    rows = _rows(payload, base, font)
    data = payload[base - BASE:base - BASE + RAW]
    pixels = _unpack(rows, data) if reading else data
    packed = _pack(rows, pixels)
    if len(packed) > TTL_AUX:
        raise ValueError("iT32 compressed atlas overlaps the TTL font")
    packed = packed.ljust(RAW, b"\xff")
    if reading and enabled is None:
        enabled = data[LIMIT + 12]
    if reading and pulses is None:
        pulses = data[LIMIT + 24]
    if enabled not in (0, 1) or pulses not in (0, 1):
        raise ValueError("iT32 lighting option")
    struct.pack_into("<8I", packed, LIMIT, host["it_target"] | 1, host["it_choose"] | 1,
                     host["it_x5_refresh"] | 1, enabled, host["it_boot"] | 1, host["it_reset"] | 1,
                     pulses, host["it_link_caption"] | 1)
    begin = program.START - base
    packed[begin:begin + len(program.CODE)] = program.CODE
    # Keep the 20px/2px native face and use matching 17px advance for
    # these menu labels. Preserve the old 1-bit font as the final fallback
    # for unrelated strings, including L and T.
    ttl, parent, dsc = ((0x08096C2C, 0x0806AC48, 0x08047A95) if d == "it32" else
                        (0x080A197C, 0x0806A9D0, 0x08047A1D))
    alphabet = parent - BASE - 12860
    if payload[alphabet:alphabet+len(ALPHABET)] != ALPHABET:
        raise ValueError("iT32 shared glyph alphabet")
    start = (begin + len(program.CODE) + 3) & ~3
    alias = base + start
    first = tuple(g for g in IT32_TTL if chr(g[0]) in _NEAR_TTL_CJK)
    second = tuple(g for g in IT32_TTL if chr(g[0]) not in _NEAR_TTL_CJK)
    near = bytearray(build_menu_font(alias, dsc, callback, 20, 2, 2, first, large_glyphs=True))
    aux = base + TTL_AUX
    far = bytearray(build_menu_font(aux, dsc, callback, 20, 2, 2, second, large_glyphs=True))
    # In the near bank the live font header remains at ttl, so reuse the
    # duplicate header as an alias for the native descriptor and fallback.
    original = struct.pack("<II", ttl + 28, parent)
    if payload[ttl - BASE:ttl - BASE + 16] != near[:16]:
        raise ValueError("iT32 native TTL font metrics")
    near[:28] = near[:16] + original + bytes(4)
    struct.pack_into("<I", far, 20, alias)
    if start + len(near) > RAW or TTL_AUX + len(far) > LIMIT:
        raise ValueError("iT32 TTL font exceeds its reserved data")
    packed[TTL_AUX:TTL_AUX + len(far)] = far
    packed[start:start + len(near)] = near
    if reading and packed != data:
        raise ValueError("iT32 lighting, option or glyph data mismatch")
    hooks = program.ENTRIES
    return {**host, **{"it_" + key: hooks["lamp_" + key]
                       for key in ("target", "choose", "x5_refresh", "boot", "reset")}}, [
        (base, pixels, packed, "lighting and glyphs"),
        (ttl + 16, original, struct.pack("<II", alias + 28, aux), "TTL font descriptors"),
        (font + 4, struct.pack("<I", callback), struct.pack("<I", hooks["lamp_bitmap"] | 1), "bitmap reader"),
        (draw, bytes.fromhex("2de9f04f"), t32_bw(draw, hooks["lamp_draw"]), "lighting page"),
        *(pulse_parts(d, hooks) if pulses else []),
    ]
