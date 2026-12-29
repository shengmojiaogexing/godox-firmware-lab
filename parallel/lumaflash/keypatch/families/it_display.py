"""LVGL faces for iT30 Pro and the iT32 WZ receiver badge.

Keep the native bold letters intact. The new faces only supply missing
characters. They do not alter the shared menu, numeric or stock fonts.
"""

import struct

from .lvgl_menu_font import build_menu_font

# Six iT30 Pro builds share these gaps between native TTL (A8000),
# the receiver preference handler (AA000) and the extension above AC000.
TX = 0x080A8800
RX = 0x080A9400
CARD = 0x080AA800
ACTIONS = 0x080AAC00
# The WZ build uses 16-byte glyph records. Its X5 components start at
# AC000 and its TTL module at A4000. Regular iT32 has its own full face.
WZ_RX = 0x080A3000


# Settings MENU24 is the same 24px/5px, 4-bit face on these boards.
# Keep after the independent iT30 receiver state stub and before its Gr
# title/data; on iT32 the trailing erased app page is after X5 and UI data.
def settings_font(spec):
    from .touch_glyphs import IT_MENU

    ext = spec.ext
    if spec.device_id.startswith("it30pro"):
        address, end = 0x080AA080, CARD
    elif spec.device_id in ("it32", "it32_wz"):
        address, end = 0x080EC680, 0x080ED000
    else:
        raise ValueError("Unsupported iT settings display")
    font = build_menu_font(address, ext.lv_get_glyph_dsc_fmt_va,
                           ext.lv_get_bitmap_fmt_va, 24, 5, 4, IT_MENU,
                           large_glyphs=ext.large_glyphs)
    if address + len(font) > end:
        raise ValueError("iT MENU24 settings glyphs exceed reserved space")
    return address, font


def patches(spec, payload, base, *, tx, gr):
    from . import touch_glyphs as glyphs

    ext = spec.ext
    wz = spec.device_id == "it32_wz"
    if (not wz and not spec.device_id.startswith("it30pro")
            or ext is None or ext.large_glyphs != wz or (wz and (tx or gr))):
        raise ValueError("Unsupported iT display layout")
    desc, bitmap = ext.lv_get_glyph_dsc_fmt_va | 1, ext.lv_get_bitmap_fmt_va | 1
    result = []

    def face(address, end, height, baseline, letters, label, fallback=0):
        font = bytearray(build_menu_font(
            address, desc, bitmap, height, baseline, 4, letters, large_glyphs=wz,
        ))
        if fallback:
            header = struct.pack("<IIHH", desc, bitmap, height, baseline)
            offset = fallback - base
            if payload is None or offset < 0 or payload[offset:offset + len(header)] != header:
                raise ValueError(f"Unexpected native {label} font")
            struct.pack_into("<I", font, 20, fallback)
        if address + len(font) > end:
            raise ValueError(f"{label} glyphs exceed reserved space")
        result.append((address - base, b"\xff" * len(font), bytes(font), label))

    rx = WZ_RX if wz else RX
    face(rx, 0x080A4000 if wz else 0x080AA000, 20, 0, glyphs.IT_RX, "RX 0-9", ext.grp_font_orig_va)
    result.append((
        ext.grp_font_lit_va - base,
        struct.pack("<I", ext.grp_font_orig_va), struct.pack("<I", rx),
        "RX A-F / 0-9, 20 px",
    ))
    if tx or gr:
        # The native TX face follows the RX face at the same offset on
        # all six iT30 versions. Both the paged and scrolling lists use it.
        face(TX, RX, 25, 0, glyphs.IT_TX, "TX F / 0-9", ext.grp_font_orig_va + 0x6E8)
    if gr:
        face(CARD, ACTIONS, 34, 7, glyphs.PRESET_TITLE, "Gr preset title")
        face(ACTIONS, 0x080AC000, 26, 6, glyphs.IT_ACTIONS, "Gr preset actions")
    return result
