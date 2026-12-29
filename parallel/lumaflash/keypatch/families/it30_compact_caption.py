"""Chinese captions for the iT30 Pro native carousel without Gr."""
import struct

from . import it_display, ttl_labels
from .lvgl_menu_font import build_menu_font
from .touch_glyphs import IT30_COMPACT_TTL, IT30_COMPACT_TTL_ICON

# These banks hold preset title/actions only in a Gr build. The native
# compact presenter reuses those erased banks; the build never emits both.
FONT = it_display.CARD
ICON_FONT = 0x080AB400
TEXT = 0x080AB800
END = 0x080AC000


def font(ext):
    face = build_menu_font(FONT, ext.lv_get_glyph_dsc_fmt_va,
                           ext.lv_get_bitmap_fmt_va, 24, 5, 4, IT30_COMPACT_TTL)
    if FONT + len(face) > ICON_FONT:
        raise ValueError("iT30 compact MENU24 glyphs exceed the preset bank")
    return face


def icon_font(ext):
    face = bytearray(build_menu_font(ICON_FONT, ext.lv_get_glyph_dsc_fmt_va,
                                     ext.lv_get_bitmap_fmt_va, 17, 3, 4, IT30_COMPACT_TTL_ICON))
    if ICON_FONT + len(face) > TEXT:
        raise ValueError("iT30 compact TTL icon glyphs exceed the preset bank")
    struct.pack_into("<I", face, 20, ext.font17_va)
    return bytes(face)


def captions(role):
    if role == "tx":
        title, default, alternate = ttl_labels.TX_CN, ttl_labels.STANDARD_CN, ttl_labels.LINEAR_CN
    elif role == "rx":
        title, default, alternate = ttl_labels.RX_CN, ttl_labels.AUTO_CN, ttl_labels.STANDARD_ONLY_CN
    else:
        raise ValueError("Unknown compact TTL caption")
    return f"{title} · {default}", f"{title} · {alternate}"


def build(a, ext, roles):
    # r0 is the label, r1 is the original English string, r2 is the
    # existing masked preference, and r3 is the current LCD language.
    # Only the presentation branch changes; keep the English tail call.
    for role in roles:
        a.label("text_" + role)
        a.cmp_i(3, 0)
        a.bcc16("ne", "render_" + role)
        a.cmp_i(2, 0)
        a.bcc16("ne", "alternate_" + role)
        a.adr(1, "default_string_" + role)
        a.b16("render_" + role)
        a.label("alternate_" + role)
        a.adr(1, "alternate_string_" + role)
        a.label("render_" + role)
        a.b(ext.lv_label_set_text_va)
    for role in roles:
        default, alternate = captions(role)
        a.cstr("default_string_" + role, default)
        a.cstr("alternate_string_" + role, alternate)
    a.align(4)
    for role in roles:
        a.label("tile_" + role)
        a.ldr_lit(2, ext.car_title_settings_ram + ext.lang_off)
        a.ldrb_i(2, 2, 0)
        a.cmp_i(2, 0)
        a.bcc16("eq", "tile_zh_" + role)
        a.b(ext.lv_label_set_text_va)
        a.label("tile_zh_" + role)
        a.push([4], lr=True)
        a.mov_r(4, 0)
        a.ldr_lit(1, ICON_FONT)
        a.movs(2, 0)
        a.bl(ext.lv_set_text_font_va)
        a.mov_r(0, 4)
        a.adr(1, "tile_text_" + role)
        a.bl(ext.lv_label_set_text_va)
        a.pop([4], pc=True)
    for role in roles:
        title = ttl_labels.TX_CN if role == "tx" else ttl_labels.RX_CN
        a.cstr("tile_text_" + role, title.replace(" ", "\n", 1))
    return a.build()
