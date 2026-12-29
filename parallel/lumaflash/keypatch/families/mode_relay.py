"""Hooks into the RF property decoder and original settings tasks of X1R and XR."""
from hashlib import sha256
import struct

import antireplay
import mode_link

from . import legacy_direct, mode_relay_code as radio, relay_ttl_code as screen
from .mode_thumb import STUBS, bind

F, R = 0x08000000, 0x20000000
EXTRA = 1536
STANDARD = 0xA5

# Foreground BL, original save task, shutter gate, HAL tick (X1R) or
# flash request, shadow and open menu (XR). No attached light is addressed.
BOARDS = {
    "x1rc": (0x8BEC, 0x6FF4, 0x14D, 0x19C, 0, 0, 0),
    "x1rn": (0x8FA8, 0x719C, 0x14B, 0x1B8, 0, 0, 0),
    "x1rs": (0x8892, 0x6FD8, 0x14D, 0x1A0, 0, 0, 0),
    "xr":   (0xF384, 0xA820, 0x0D2, 0, 0x0F4, 0x1A8, 0xB7),
    "xrs":  (0xD092, 0x9724, 0x0C6, 0, 0x0E8, 0x184, 0xAD),
}


def layout(s):
    ee = s.profile == "cm0_x1r"
    return ((F + 0x30EC, F + 0x30C1, R + 0x740, F + 0x10000) if ee else
            (F + 0x5280, F + 0x5171, R + 0x900, F + 0x1F800))


def _redirect(patches, at, code, label):
    for i, (address, original, _, _) in enumerate(patches):
        if address == at:
            patches[i] = (at, original, code, label)
            return
    raise ValueError(f"Missing receiver hook {at:#x}")


def _keys(a, s):
    # GR+TEST (6) must be stable across both boot samples. Preserve
    # the original GR-only version display and all earlier branches.
    a.label("keys")
    a.cmp_imm(5, 6)
    a.bne("version")
    a.cmp_imm(4, 6)
    a.bne("skip")
    a.push(0x110)
    a.ldr_lit(0, s.flag_addr+1)
    a.ldrb_imm(1, 0)
    a.cmp_imm(1, STANDARD)
    a.beq("automatic")
    a.movs(1, STANDARD)
    a.ldr_lit(0, s.lcd_flag)
    a.movs(2, 1)
    a.strb_imm(2, 0)
    a.ldr_lit(0, s.lcd_test)
    a.movs(2, 60)
    a.strb_imm(2, 0)
    a.b("save")
    a.label("automatic")
    a.movs(1, 0)
    a.label("save")
    a.movs(0, 7)
    a.bl(s.ewrite)
    a.cmp_imm(5, 4)
    a.pop(0x110)
    a.label("version")
    a.cmp_imm(5, 4)
    a.bne("skip")
    a.cmp_imm(4, 4)
    a.label("skip")
    a.bx_lr()
    a.label("reset")
    a.push(0x110)
    a.bl(s.rst_cave)
    a.movs(0, 7)
    a.movs(1, 0)
    a.bl(s.ewrite)
    a.pop(0x110)


def _carousel(a, s, paint, dirty, menu):
    # One SET event toggles the selection, remaining in the carousel.
    a.label("enter")
    a.cmp_imm(0, 7)
    a.beq("toggle")
    a.b_w(s.xr_cave2_addr + 0x10)
    a.label("toggle")
    a.ldr_lit(0, s.flag_addr+1)
    a.ldrb_imm(2, 0)
    a.movs(3, 1)
    a.emit16(0x405A)  # eors r2,r3
    a.strb_imm(2, 0)
    a.ldr_lit(0, R+dirty)
    a.strb_imm(3, 0)
    a.ldr_lit(0, R+menu+1)
    a.movs(2, 0)
    a.strb_imm(2, 0)
    a.movs(0, 0x20)
    a.b_w(s.xr_set_wr_dirty)
    a.label("card")
    a.cmp_imm(7, 7)
    a.beq("paint")
    a.b_w(s.xr_cave3_addr)
    a.label("paint")
    a.ldr_lit(0, s.xr_fill_rect | 1)
    a.ldr_lit(1, s.flag_addr+1)
    a.ldrb_imm(1, 1)
    a.bl(paint)
    a.b_w(s.xr_car_ret)


def install(s, patches, key, secure):
    from .trigger_cm0_m4 import _Thumb1Asm, _t_bl

    boot, reset, state, limit = layout(s)
    task, original, busy, tick, dirty, shadow, menu = BOARDS[s.device_id]
    rx = legacy_direct.RECEIVERS[s.device_id]
    site = s.base + (s.payload_size if s.container_builtin else s.image_size)
    if (site & 3 or site + EXTRA > limit or
            sha256(radio.CODE).hexdigest() != radio.SHA256):
        raise ValueError("Invalid receiver mode section")
    cipher = site + STUBS + len(radio.CODE)
    block = antireplay.emit_speck64_128_thumb1()
    table = (cipher + len(block) + 3) & -4
    sync = s.xr_gr_str_addr + 0x18 if menu and secure else s.sync_fn
    descriptor = struct.pack(
        "<19I", cipher | 1, *antireplay.derive_master_key_128(key, salt=mode_link.DOMAIN),
        state, s.rx_ar_ch_addr, s.id_addr, s.flag_addr, R+busy, R+tick if tick else 0,
        sync | 1, 2 if secure else 1, s.eread | 1 if tick else 0, s.ewrite | 1 if tick else 0,
        R+dirty if dirty else 0, R+shadow if shadow else 0, R+menu if menu else 0, s.xr_ui_dirty_addr,
    )
    body = (radio.CODE + block).ljust(table-site-STUBS, b"\xff") + descriptor
    paint = site + STUBS + len(body)
    if menu:
        if sha256(screen.CODE).hexdigest() != screen.SHA256:
            raise ValueError("Invalid TTL display")
        body += screen.CODE
    a = _Thumb1Asm(site + STUBS + len(body))
    # Keep broadcast properties and ordinary B9 intact. Only the
    # directed linear override is suppressed in standard mode.
    a.label("filter")
    a.cmp_imm(1, 0xE5)
    a.bne("handler")
    a.cmp_imm(0, 0x50)
    a.beq("handler")
    a.ldr_lit(3, s.flag_addr+1)
    a.ldrb_imm(3, 3)
    a.cmp_imm(3, 1 if menu else STANDARD)
    a.bne("handler")
    a.bx_lr()
    a.label("handler")
    a.ldr_lit(3, rx.handler | 1)
    a.emit16(0x4718)
    if menu:
        a.label("validate")
        a.cmp_imm(0, 7)
        a.bne("key")
        a.movs(4, 1)
        a.b("test")
        a.label("key")
        a.cmp_imm(0, 6)
        a.bne("stock")
        a.movs(4, 2 if secure else 1)
        a.b("test")
        a.label("stock")
        a.ldrb_reg(4, 2, 0)
        a.label("test")
        a.cmp_reg(3, 4)
        a.bx_lr()
        _carousel(a, s, paint + screen.OFFSETS["paint"], dirty, menu)
    else:
        _keys(a, s)
    extension, entries = a.finish()
    stubs, labels = bind(site, radio, state, table, reset, entries["filter"], F+original)
    blob = stubs + body + extension
    if menu:
        from .trigger_cm0_m4 import _t_b_w
        at = {"xr": 0x9F6C, "xrs": 0x9174}[s.device_id] + F
        patches.append((at, bytes.fromhex("145ca342"), _t_bl(at, entries["validate"]), "Validate KEY and TTL RX"))
        _redirect(patches, s.xr_menu_cur_max, bytes.fromhex("0728"), "Add KEY and TTL RX")
        _redirect(patches, s.xr_car_hook, _t_b_w(s.xr_car_hook, entries["card"]), "Draw KEY and TTL RX")
        _redirect(patches, s.xr_set_hook, _t_b_w(s.xr_set_hook, entries["enter"]), "Edit KEY and TTL RX")
    else:
        at = s.ch_pwr - 0x4C
        patches.append((at, bytes.fromhex("042d1fd1042c"), _t_bl(at, entries["keys"]) + b"\x00\xbf", "GR + TEST at boot"))
        _redirect(patches, s.rst_bl, _t_bl(s.rst_bl, entries["reset"]), "Reset ID, KEY and TTL RX")
    if len(blob) > EXTRA:
        raise ValueError("Receiver mode section too large")
    patches.extend((
        (site, b"\xff"*EXTRA, blob.ljust(EXTRA, b"\xff"), "Wireless mode receiver"),
        (boot, struct.pack("<I", reset), struct.pack("<I", labels["boot"] | 1), "Clear mode queue"),
        (rx.call, _t_bl(rx.call, rx.handler), _t_bl(rx.call, labels["dispatch"]), "A9 mode requests"),
        (F+task, _t_bl(F+task, F+original), _t_bl(F+task, labels["idle"]), "Apply while idle"),
    ))
