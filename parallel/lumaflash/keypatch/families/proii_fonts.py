"""Repack uncompressed LVGL glyphs without changing a pixel or a metric.

The objects, the cmap, the bitmap base and the descriptor table stay in
place. LVGL resolves each 4 bpp bitmap independently. Equal byte strings
can overlap. In particular, a run of FF in U+E697 is visible ink, not
erased space. Move all 18 icons away from the existing AD200 extension.
"""

from __future__ import annotations

import struct
from typing import NamedTuple

BASE = 0x0800C000
INDEX = 0xFFFFF


class Face(NamedTuple):
    bitmap: int
    records: int
    count: int
    fmt: int


FACES = {
    "ad200proii_mask": Face(0x08067E98, 0x08069F78, 18, 0x0806A024),
    "ad300proii": Face(0x0804A874, 0x08052280, 209, 0x08053280),
    "ad400proii": Face(0x08069AFC, 0x08071508, 209, 0x08072508),
    "ad600proii": Face(0x0804AA1C, 0x08052428, 209, 0x08053428),
}

STUDIO_ASCII = {
    "ad300proii": Face(0x0803F5A8, 0x080409A0, 95, 0x08040CB4),
    "ad400proii": Face(0x0805D9BC, 0x0805EDB4, 95, 0x0805F0C8),
    "ad600proii": Face(0x0803F750, 0x08040B48, 95, 0x08040E5C),
}
ASCII_ORDER = (
    2, 5, 3, 6, 7, 9, 8, 12, 15, 17, 13, 14, 1, 73, 76, 21, 25, 39,
    65, 81, 68, 23, 4, 20, 19, 22, 31, 47, 69, 24, 35, 49, 11, 10, 30, 28,
    33, 26, 27, 32, 42, 67, 29, 34, 36, 51, 37, 38, 62, 40, 53, 70, 41, 43,
    45, 46, 48, 44, 50, 52, 84, 54, 71, 55, 74, 56, 57, 79, 16, 18, 59, 58,
    60, 61, 63, 64, 72, 75, 77, 78, 80, 66, 91, 82, 83, 85, 86, 87, 88, 89,
    90, 92, 93, 94, 0,
)

STUDIO_SMALL = {
    "ad300proii": Face(0x0803B53C, 0x0803D7BC, 157, 0x0803EA4C),
    "ad400proii": Face(0x0803CF20, 0x0803F1A0, 157, 0x08040430),
    "ad600proii": Face(0x0803B6E8, 0x0803D968, 157, 0x0803EBF8),
}
SMALL_ORDER = (
    1, 2, 28, 150, 97, 101, 5, 7, 4, 13, 8, 9, 3, 6, 100, 144, 156, 153,
    132, 138, 152, 12, 10, 11, 14, 17, 18, 19, 21, 23, 55, 70, 84, 24, 25, 35,
    26, 27, 39, 29, 30, 107, 112, 31, 47, 67, 79, 81, 68, 34, 36, 62, 37, 38,
    44, 41, 40, 69, 42, 43, 45, 71, 74, 46, 48, 102, 108, 121, 127, 104, 50, 51,
    52, 53, 54, 15, 20, 16, 22, 56, 57, 32, 49, 118, 58, 59, 60, 61, 63, 64,
    65, 73, 76, 72, 75, 77, 78, 80, 66, 82, 91, 83, 85, 86, 106, 87, 129, 88,
    89, 33, 90, 92, 93, 94, 105, 95, 96, 98, 99, 111, 113, 110, 117, 126, 114, 120,
    123, 139, 115, 116, 122, 142, 128, 140, 154, 130, 133, 135, 136, 155, 137, 141, 143, 145,
    103, 109, 119, 146, 124, 147, 125, 148, 131, 149, 134, 151, 0,
)

# The fill segments of the indicator repeat. This order shares the full
# repeated rows; 14 is a byte-for-byte duplicate of 2.
ICON_ORDER = (0, 17, 7, 1, 2, 10, 9, 11, 8, 12, 4, 13, 3, 15, 5, 16, 6, 14)
ICON_END = 0x08068538
# The three larger Pro II boards share this 209-glyph face. Join
# matching suffixes and prefixes longest first, breaking ties by
# glyph index. Append contained glyphs last so they reuse their
# existing offsets. This leaves 684 bytes before the descriptors.
STUDIO_ORDER = (
    1, 2, 7, 9, 4, 3, 5, 8, 207, 173, 23, 11, 6, 26, 27, 24, 21, 18,
    29, 30, 98, 201, 34, 25, 22, 19, 16, 10, 36, 35, 31, 33, 37, 38, 44, 40,
    41, 43, 45, 46, 48, 103, 133, 94, 119, 114, 126, 138, 166, 164, 148, 50, 52, 39,
    51, 67, 53, 69, 74, 83, 91, 54, 47, 49, 55, 71, 81, 68, 56, 57, 62, 58,
    59, 60, 61, 13, 64, 70, 79, 84, 66, 100, 153, 135, 156, 159, 177, 174, 72, 73,
    75, 76, 77, 78, 80, 104, 82, 102, 123, 139, 137, 128, 122, 85, 87, 115, 167, 88,
    89, 15, 28, 90, 92, 93, 95, 96, 116, 117, 125, 118, 129, 97, 108, 124, 86, 107,
    182, 206, 170, 134, 145, 63, 120, 151, 160, 188, 109, 172, 136, 150, 158, 193, 163, 192,
    176, 203, 155, 32, 99, 110, 106, 131, 169, 183, 205, 162, 171, 161, 180, 200, 149, 165,
    157, 168, 175, 194, 204, 147, 111, 202, 152, 179, 181, 42, 65, 184, 185, 186, 101, 121,
    196, 187, 189, 127, 190, 197, 143, 20, 17, 198, 199, 144, 146, 154, 112, 113, 105, 141,
    191, 130, 132, 208, 178, 195, 142, 140, 0, 12, 14,
)
AD200_MENU = Face(0x08043160, 0x080492DC, 155, 0x080499D8)
# Pair the longest repeated suffix/prefix first (ascending indices on ties).
# Store the fixed order for this one face, without a search in every build.
MENU_ORDER = (
    0, 1, 5, 7, 2, 3, 12, 9, 8, 10, 11, 13, 14, 34, 51, 15, 17, 42,
    19, 44, 60, 103, 96, 20, 21, 61, 23, 24, 26, 27, 28, 29, 31, 72, 97, 127,
    136, 132, 138, 33, 35, 22, 46, 82, 143, 107, 99, 124, 94, 95, 118, 36, 56, 93,
    119, 123, 152, 37, 16, 38, 30, 18, 4, 6, 39, 40, 25, 47, 84, 81, 75, 41,
    43, 58, 45, 49, 50, 52, 53, 54, 55, 57, 68, 69, 77, 88, 59, 32, 48, 86,
    110, 146, 116, 104, 92, 78, 111, 105, 79, 73, 108, 117, 109, 121, 125, 122, 137, 141,
    134, 62, 63, 71, 98, 144, 114, 89, 112, 64, 106, 102, 153, 133, 131, 65, 66, 76,
    100, 145, 115, 91, 74, 83, 67, 85, 87, 120, 113, 80, 70, 90, 130, 139, 147, 126,
    148, 149, 128, 151, 154, 135, 101, 150, 129, 140, 142,
)
MENU_FREE = (0x08049150, AD200_MENU.records)
AD200_SMALL = Face(0x08063B30, 0x08064E1C, 56, 0x08065094)
AD200_SMALL_ORDER = (
    1, 5, 7, 8, 2, 3, 4, 6, 31, 48, 52, 28, 11, 9, 10, 12, 19, 29,
    41, 47, 14, 15, 16, 17, 18, 20, 13, 21, 40, 23, 22, 24, 42, 44, 27, 30,
    54, 46, 34, 25, 45, 26, 32, 39, 43, 50, 33, 37, 35, 36, 49, 51, 38, 53,
    55, 0,
)
SMALL_FREE = (0x08064D9C, AD200_SMALL.records)
AD200_STATUS = Face(0x08042308, 0x08042F74, 37, 0x0804312C)
AD200_STATUS_ORDER = (
    1, 2, 3, 12, 9, 5, 4, 6, 15, 31, 16, 17, 13, 10, 33, 32, 28, 29,
    18, 14, 11, 8, 21, 7, 22, 24, 23, 25, 26, 27, 20, 19, 30, 35, 34, 36, 0,
)
STATUS_FREE = (0x08042F2C, AD200_STATUS.records)


def read(image, face):
    bitmap, records = struct.unpack_from("<II", image, face.fmt - BASE)
    flags, = struct.unpack_from("<H", image, face.fmt - BASE + 18)
    if (bitmap, records, (flags & ~0x2000) >> 9) != (face.bitmap, face.records, 4):
        raise ValueError("Unexpected LVGL layout or compression")
    result = []
    for i in range(1, face.count + 1):
        word, w, h, x, y = struct.unpack_from("<IBBbb", image, records - BASE + i * 8)
        start = bitmap + (word & INDEX)
        end = start + (w * h + 1) // 2
        if end > records:
            raise ValueError("Glyph crosses descriptor array")
        result.append((word >> 20, w, h, x, y, image[start - BASE:end - BASE]))
    return result


def pack(glyphs, order):
    data = bytearray()
    offsets = [None] * len(glyphs)
    for i in order:
        pixels = glyphs[i][-1]
        offset = data.find(pixels)
        if offset < 0:
            shared = min(len(pixels), len(data))
            while shared and not data.endswith(pixels[:shared]):
                shared -= 1
            offset = len(data) - shared
            data.extend(pixels[shared:])
        offsets[i] = offset
    if any(x is None for x in offsets):
        raise ValueError("Incomplete glyph order")
    return bytes(data), offsets


def arrange(device, image):
    return _arrange(image, FACES[device], device == "ad200proii_mask")


def studio_faces(device):
    return (FACES[device], STUDIO_ASCII[device], STUDIO_SMALL[device])


def studio(device, image):
    for face in studio_faces(device):
        yield _arrange(image, face, False)


def ad200(image):
    _, icons = arrange("ad200proii_mask", image)
    gap, labels = _arrange(image, AD200_MENU, False)
    if gap != MENU_FREE:
        raise ValueError("Unexpected AD200 menu bank size")
    gap, small = _arrange(image, AD200_SMALL, False)
    if gap != SMALL_FREE:
        raise ValueError("Unexpected AD200 small font bank size")
    gap, status = _arrange(image, AD200_STATUS, False)
    if gap != STATUS_FREE:
        raise ValueError("Unexpected AD200 status font bank size")
    return icons + labels + small + status


def _arrange(image, face, icons):
    glyphs = read(image, face)
    if icons:
        order = ICON_ORDER
    elif face == AD200_MENU:
        order = MENU_ORDER
    elif face == AD200_SMALL:
        order = AD200_SMALL_ORDER
    elif face == AD200_STATUS:
        order = AD200_STATUS_ORDER
    elif face in STUDIO_ASCII.values():
        order = ASCII_ORDER
    elif face in STUDIO_SMALL.values():
        order = SMALL_ORDER
    else:
        order = STUDIO_ORDER
    pixels, offsets = pack(glyphs, order)
    address = face.records - len(pixels) if icons else face.bitmap
    if icons:
        free = (0x080682C8, ICON_END)
        if address < free[1]:
            raise ValueError("AD200 icons overlap code")
    else:
        free = ((address + len(pixels) + 3) & ~3, face.records)
        if free[0] >= free[1]:
            raise ValueError("No space left after labels")
    records = bytearray()
    for (advance, w, h, x, y, _), offset in zip(glyphs, offsets, strict=True):
        word = (advance << 20) | (address - face.bitmap + offset)
        records.extend(struct.pack("<IBBbb", word, w, h, x, y))
    entries = [(address, pixels, "LVGL shared 4 bpp bitmap ranges"),
               (face.records + 8, bytes(records), "LVGL per-glyph bitmap offsets")]
    return free, entries


# The packed status-symbol face leaves a gap immediately before its
# separately reserved firmware region. Reserve only the end of that gap;
# normal patch-overlap validation also checks the packed pixels.
AD200_LABEL_BYTES = 0x800
STUDIO_LABEL_BYTES = 1484


def label_region(device):
    from . import mode_studio

    end = mode_studio.FACES[device][0].records - mode_studio.ROOM
    return end - (AD200_LABEL_BYTES if device == mode_studio.AD200 else STUDIO_LABEL_BYTES), end


def menu_font(address, get_dsc, get_map, chars, *, wide):
    """Use the existing 22px Noto Sans SC assets for missing menu glyphs."""
    from . import v100_menu, v100_menu_glyphs
    from .lvgl_menu_font import build_menu_font

    bank = {
        chr(row[0]): row for resource in (v100_menu_glyphs.SMALL, v100_menu_glyphs.COMPACT)
        for row in v100_menu._glyphs(resource)
    }
    glyphs = tuple(_trim_glyph(bank[ch]) for ch in sorted(set(chars)))
    return build_menu_font(
        address, get_dsc, get_map, 25 if wide else 23, 6 if wide else 4, 4, glyphs,
        wide_lines=wide,
    )


def _trim_glyph(glyph):
    """Keep every ink pixel and the native advance, dropping transparent borders."""
    cp, advance, w, h, x, y, raw = glyph
    pixels = [n for b in raw for n in (b >> 4, b & 15)][:w*h]
    ink = [(i % w, i // w) for i, value in enumerate(pixels) if value]
    left, top = (min(axis) for axis in zip(*ink))
    right, bottom = (max(axis) + 1 for axis in zip(*ink))
    crop = [pixels[row*w + col] for row in range(top, bottom) for col in range(left, right)]
    crop.append(0)
    data = bytes(a << 4 | b for a, b in zip(crop[::2], crop[1::2]))
    return cp, advance, right-left, bottom-top, x+left, y+h-bottom, data
