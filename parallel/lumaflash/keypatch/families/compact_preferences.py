"""Independent protocol and output choices for the six compact LVGL speedlights.

On these builds the settings reader masks bytes 1 and 2 to 5 bits. Write an even
parity code above those bits. Zero matches a stock record. A single torn
bit or an erased field cannot enable linear transmission. The tail byte
uses the two redundant step bits for the manual contact. The alternative
V480 S color-temperature writer uses the same codec. V100 has its own
All-Shoot page and room for a checked code in byte 1.
"""

from typing import NamedTuple

from . import mode_radio
from . import ttl_labels as text

# Extension base, byte-1 store, byte-1 load, boot mask.
LAYOUT = {
    "v480s": (0x2005D210, 0x0800BCEA, 0x0802FD80, 0x08015348),
    "v1mids": (0x2005D1F8, 0x0800BCE6, 0x0802FA58, 0x08015158),
    "v480c": (0x2005D210, 0x0800B32A, 0x0802FDCC, 0x08014A98),
    "v480n": (0x2005D190, 0x0800B1A6, 0x0802F308, 0x08014AE4),
    "v480f": (0x2005D198, 0x0800B752, 0x0802FB8C, 0x08015622),
    "v1midf": (0x2005D180, 0x0800B74E, 0x0802F8C4, 0x08015426),
    "v480o": (0x2005D1E0, 0x0800B2B6, 0x0802EFC0, 0x08014B74),
    "v1midn": (0x2005D178, 0x0800B1AA, 0x0802EFFC, 0x080148E4),
}

# Below the S CT guard and above its three LVGL pointers, respectively.
TX, RX, LOW, OD = 0x118, 0x119, 0x11A, 0x11B
# All pointers are cleared by the menu deletion callback. The flag is
# outside the row and CT slots, so closing a page never changes the input.
CENTER_ROW, CENTER = 0x148, 0x154
CENTER_POINTERS = (*range(CENTER_ROW, CENTER, 4), *range(mode_radio.ROW, mode_radio.ROW + 12, 4))
# Byte 1 store, load and boot mask in RC9.
RC9 = {
    "v100s": (0x0800BD52, 0x0802F048, 0x08015388),
    "v100c": (0x0800B2EE, 0x0802EE7C, 0x08014840),
    "v100n": (0x0800B226, 0x0802E6AC, 0x08014A68),
    "v100f": (0x0800B7CA, 0x0802EFE8, 0x08015608),
    "v100o": (0x0800B336, 0x0802E4EC, 0x08014B6C),
}
PANEL_STATE = 0x2005FC00
POINTERS = range(0x130, 0x148, 4)


class Row(NamedTuple):
    slot: int
    flag: int
    icon: str
    caption: tuple[str, str]
    off: tuple[str, str]
    on: tuple[str, str]


CONTACT = Row(
    CENTER_ROW, CENTER, "C", ("Center pin", "单触点"), ("OFF", "关"), ("M", "手动")
)


LINK = Row(
    mode_radio.ROW, mode_radio.STATE, "L", ("Mode Link", "Mode Link"), ("OFF", "关"), ("ON", "开")
)


def pack_contact(a):
    # r1 contains the masked Step + Shoot. 110/111 are unreachable with
    # stock step=0/1. A single damaged bit must never turn this on.
    a.ldrb_w_i(3, 2, CENTER)
    a.cmp_i(3, 1)
    a.bcond("ne", "center_stored")
    a.and_i(1, 1, 1)
    a.orr_i(1, 1, 6)
    a.label("center_stored")


def unpack_contact(a):
    a.and_i(1, 0, 14)
    a.cmp_i(1, 6)
    a.bcond("ne", "not_center")
    a.movs_i(1, 1)
    a.b("center_read")
    a.label("not_center")
    a.movs_i(1, 0)
    a.label("center_read")
    a.strb_w_i(1, 2, CENTER)
    a.and_i(0, 0, 1)


def rows(opts):
    if opts.get("native_ttl"):
        yield Row(
            0x130,
            TX,
            "T",
            (text.TX_EN, text.TX_CN),
            ("Std", text.STANDARD_CN),
            (text.LINEAR_EN, text.LINEAR_CN),
        )
    yield Row(
        0x13C,
        RX,
        "R",
        (text.RX_EN, text.RX_CN),
        (text.AUTO_EN, text.AUTO_CN),
        ("Std", text.STANDARD_ONLY_CN),
    )


def emit_storage(a, spec):
    if spec.device_id in RC9:
        _rc9_storage(a, spec)
        return
    ram, pack, unpack, _ = LAYOUT[spec.device_id]
    if ram != spec.ext_sl.ext_sram:
        raise ValueError("Mismatched settings memory")
    _pair(a, ram, "proto", pack, unpack, 1, TX)
    _pair(a, ram, "range", pack + 6, unpack + 6, 2, LOW)


def _rc9_storage(a, spec):
    from .shoot_v100 import _rc9

    ram = spec.ext_sl.ext_sram
    pack, unpack, _ = RC9[spec.device_id]
    a.label("proto_pack")
    a.ldrb_i(1, 1, 0)
    a.and_i(1, 1, 31)
    a.push([2, 3])
    a.ldr_lit(2, ram)
    a.ldrb_i(3, 2, 0x13)
    a.cmp_i(3, 0x5A)
    a.bcond("ne", "rc_write")
    a.ldrb_w_i(3, 2, CENTER)
    a.cmp_i(3, 1)
    a.bcond("ne", "rc_link")
    a.orr_i(1, 1, 0xA0)
    # Even parity for all four states. The previous codes 0 and 5 are
    # unchanged. LINK maps them to 3 and 6, respectively.
    a.label("rc_link")
    a.ldrb_w_i(3, 2, mode_radio.STATE)
    a.cmp_i(3, 1)
    a.bcond("ne", "rc_write")
    a.eor_i(1, 1, 0x60)
    a.label("rc_write")
    a.strb_i(1, 0, 1)
    a.pop([2, 3])
    a.bw_abs(pack + 4)

    a.label("proto_unpack")
    a.ldrb_i(1, 0, 1)
    a.push([3, 4])
    a.ldr_lit(3, ram)
    a.lsrs_i(4, 1, 5)
    a.movs_i(1, 0)
    a.cmp_i(4, 3)
    a.bcond("eq", "rc_link_on")
    a.cmp_i(4, 6)
    a.bcond("ne", "rc_decoded")
    a.label("rc_link_on")
    a.movs_i(1, 1)
    a.eor_i(4, 4, 3)
    a.label("rc_decoded")
    a.strb_w_i(1, 3, mode_radio.STATE)
    a.ldrb_i(1, 0, 1)
    a.cmp_i(4, 5)
    a.bcond("ne", "rc_normal")
    a.movs_i(4, 1)
    a.b("rc_ready")
    a.label("rc_normal")
    a.movs_i(4, 0)
    a.label("rc_ready")
    a.strb_w_i(4, 3, CENTER)
    a.pop([3, 4])
    a.and_i(1, 1, 31)
    if spec.device_id == "v100s":
        a.strb_i(1, 2, 0)
    else:
        a.ldr_lit(7, spec.rf_cfg_base + 1)
    a.bw_abs(unpack + 4)

    # Keep the RC9 writer, including its error/revert path, unchanged.
    # Its tile is locked while the single contact owns the shoe.
    a.label("rc_shoot")
    a.ldr_lit(0, ram + CENTER)
    a.ldrb_i(0, 0, 0)
    a.cbz(0, "rc_digital")
    a.movs_i(0, 0)
    a.bx_lr()
    a.label("rc_digital")
    a.bw_abs(_rc9(spec.device_id) + 8)
    a.flush_pool()


def _pair(a, ram, tag, pack, unpack, offset, first):
    a.label(tag + "_pack")
    a.ldrb_i(1, 1, 0)
    a.and_i(1, 1, 31)
    a.push([2, 3, 4])
    a.ldr_lit(2, ram)
    a.ldrb_i(3, 2, 0x13)
    a.cmp_i(3, 0x5A)
    a.bcond("ne", tag + "_write")
    # bits 7:5 = parity, second option, first option
    a.ldrb_w_i(3, 2, first)
    a.ldrb_w_i(4, 2, first + 1)
    a.and_i(3, 3, 1)
    a.and_i(4, 4, 1)
    a.mov(2, 3)
    a.eors(2, 4)
    for reg, shift in ((2, 7), (3, 5), (4, 6)):
        a.lsls_i(reg, reg, shift)
        a.orrs(1, reg)
    # Compact pages already use both parity fields. Flip them together
    # for LINK, leaving four choices and both native low fields intact.
    a.ldr_lit(2, ram + mode_radio.STATE)
    a.ldrb_i(2, 2)
    a.cmp_i(2, 1)
    a.bcond("ne", tag + "_write")
    a.eor_i(1, 1, 128)
    a.label(tag + "_write")
    a.strb_i(1, 0, offset)
    a.pop([2, 3, 4])
    a.bw_abs(pack + 4)

    a.label(tag + "_unpack")
    a.ldrb_i(1, 0, offset)
    a.push([2, 3, 4])
    a.lsrs_i(3, 1, 5)
    a.lsrs_i(4, 3, 1)
    a.eors(4, 3)
    a.lsrs_i(2, 3, 2)
    a.eors(4, 2)
    a.and_i(4, 4, 1)
    if offset == 1:
        a.ldr_lit(2, ram + mode_radio.STATE)
        a.strb_i(4, 2)
    a.cbz(4, tag + "_valid")
    # Never interpret one damaged high field as an enabled switch.
    a.ldrb_i(2, 0)
    a.cmp_i(2, 255)
    a.bcond("eq", tag + "_bad")
    a.ldrb_i(2, 0, 3 - offset)
    a.lsrs_i(4, 2, 5)
    a.lsrs_i(2, 4, 1)
    a.eors(2, 4)
    a.lsrs_i(4, 4, 2)
    a.eors(4, 2)
    a.and_i(4, 4, 1)
    a.cmp_i(4, 1)
    a.bcond("eq", tag + "_valid")
    a.label(tag + "_bad")
    a.movs_i(3, 0)
    a.ldr_lit(2, ram + mode_radio.STATE)
    a.strb_i(3, 2)
    a.label(tag + "_valid")
    a.ldr_lit(2, ram)
    a.and_i(4, 3, 1)
    a.strb_w_i(4, 2, first)
    a.lsrs_i(3, 3, 1)
    a.and_i(3, 3, 1)
    a.strb_w_i(3, 2, first + 1)
    a.pop([2, 3, 4])
    a.and_i(1, 1, 31)
    a.strb_i(1, 2, 0)
    a.bw_abs(unpack + 4)
    a.flush_pool()


def patches(device, labels, bw):
    if device in RC9:
        from .cm4_v100 import _t_bl
        from .shoot_v100 import _rc9

        pack, unpack, _ = RC9[device]
        start = _rc9(device)
        site = start + 0x1FE
        yield (
            site,
            _t_bl(site, start + 8),
            _t_bl(site, labels["rc_shoot"]),
            "RC9 manual input lock",
        )
    else:
        _, pack, unpack, _ = LAYOUT[device]
    yield (
        pack,
        bytes.fromhex("09784170"),
        bw(pack, labels["proto_pack"]),
        "TTL preferences store",
    )
    yield (
        unpack,
        bytes.fromhex(
            "4178"
            + {"v100c": "b04f", "v100n": "b04f", "v100f": "8e4f", "v100o": "8e4f"}.get(
                device, "1170"
            )
        ),
        bw(unpack, labels["proto_unpack"]),
        "TTL preferences load",
    )

    if device in RC9:
        return
    yield (
        pack + 6,
        bytes.fromhex("09788170"),
        bw(pack + 6, labels["range_pack"]),
        "Output preferences store",
    )
    yield (
        unpack + 6,
        bytes.fromhex("81781170"),
        bw(unpack + 6, labels["range_unpack"]),
        "Output preferences load",
    )


def refresh(a, ext, controls, menu_text):
    for row in controls:
        prefix = f"protocol_{row.flag}_"
        for offset, name, next_name in ((4, "title", "value"), (8, "value", "end")):
            a.label(prefix + name)
            a.ldr_w_i(5, 4, row.slot + offset)
            a.cbz(5, prefix + next_name)
            a.mov(0, 5)
            a.bl_abs(ext.lv_is_valid)
            a.cbz(0, prefix + next_name)
            a.mov(0, 5)
            if offset == 4:
                menu_text(*row.caption, prefix + "caption")
            else:
                a.ldrb_w_i(1, 4, row.flag)
                a.cbz(1, prefix + "default")
                menu_text(*row.on, prefix + "alt")
                a.b(prefix + "end")
                a.label(prefix + "default")
                menu_text(*row.off, prefix + "base")
        a.label(prefix + "end")


def click(a, ext, controls, device, *, gr):
    for row in controls:
        after = f"protocol_skip_{row.flag}"
        a.ldr_w_i(1, 0, row.slot)
        a.cbz(1, after)
        a.cmp_r(4, 1)
        a.bcond("ne", after)
        if row.flag == CENTER and ext.is_v100:
            from .shoot_v100 import _rc9

            # The RC9 record is written separately. Enter manual input only
            # from ONE. Always allow the user to return to digital.
            a.ldrb_w_i(1, 0, CENTER)
            a.cmp_i(1, 0)
            a.bcond("ne", "center_switch")
            a.bl_abs(_rc9(device) + 0x24)
            a.cbz(0, "center_allowed")
            a.pop_w(0x81F0)
            a.label("center_allowed")
            a.ldr_lit(0, ext.ext_sram)
            a.label("center_switch")
        if row.flag == CENTER and not ext.is_v100:
            from .shoot_touch import FLAG

            a.movs_i(1, 0)
            a.strb_w_i(1, 0, FLAG)
        if row == LINK:
            a.ldr_lit(1, ext.ar.ch_ram_addr - 1)
            a.ldrb_i(1, 1)
            a.cmp_i(1, 3)
            a.bcond("ne", after)
        a.ldrb_w_i(1, 0, row.flag)
        a.eor_i(1, 1, 1)
        if row.flag == CENTER:
            from .shutter_code import MODULES

            a.mov(0, 1)
            a.bl_abs(MODULES[device, gr][0]["shot_input"])
        else:
            a.strb_w_i(1, 0, row.flag)
            if row == LINK:
                a.bl_abs(mode_radio.v_code(device))
        a.ldr_lit(2, ext.save_flag_addr)
        a.movs_i(1, 1)
        a.strb_i(1, 2, 0)
        a.bl("upd_menu_rows")
        a.pop_w(0x81F0)
        a.label(after)


def verify_storage(spec, payload, check):
    """Execute both sites and validate the original boot-time mask."""
    from .cm4_v100 import BASE

    base, pack, unpack, mask = LAYOUT[spec.device_id]
    check(
        payload[mask - BASE : mask - BASE + 4] == bytes.fromhex("01f01f01"),
        "参数页第二字节原有低五位掩码",
    )
    check(
        payload[mask - BASE + 28 : mask - BASE + 32] == bytes.fromhex("10f01f00"),
        "第三字节低五位掩码",
    )
    _verify_pair(spec, payload, check, base, pack, unpack, TX, 1, "TTL 收发")
    _verify_pair(spec, payload, check, base, pack + 6, unpack + 6, LOW, 2, "弱光与 OD")


def _verify_pair(spec, payload, check, base, pack, unpack, first, offset, name):
    from unicorn.arm_const import UC_ARM_REG_LR as LR
    from unicorn.arm_const import UC_ARM_REG_PC as PC
    from unicorn.arm_const import UC_ARM_REG_R0 as R0
    from unicorn.arm_const import UC_ARM_REG_R1 as R1
    from unicorn.arm_const import UC_ARM_REG_R2 as R2
    from unicorn.arm_const import UC_ARM_REG_SP as SP

    from .cm4_v100 import PERSIST_MAGIC, UC_SENTINEL, UC_STACK, _uc_create

    page, mode = 0x20038000, 0x20038100
    u = _uc_create(spec, payload)
    u.mem_write(base + 0x13, bytes([PERSIST_MAGIC]))

    def run(where):
        u.reg_write(R0, page)
        u.reg_write(R1 if where == pack else R2, mode)
        u.emu_start(where | 1, where + 4, count=100)
        return (
            u.reg_read(PC) == where + 4
            and u.reg_read(SP) == UC_STACK
            and u.reg_read(LR) == UC_SENTINEL | 1
        )

    passed = True
    for flags, code in (
        (b"\x00\x00", 0),
        (b"\x01\x00", 5),
        (b"\x00\x01", 6),
        (b"\x01\x01", 3),
    ):
        for low in (0, 7, 31):
            u.mem_write(base + first, flags)
            u.mem_write(mode, bytes([low]))
            before = bytearray(range(80))
            u.mem_write(page, bytes(before))
            passed &= run(pack)
            before[offset] = (code << 5) | low
            passed &= u.mem_read(page, 80) == before
            for flip in (0, 32, 64, 128):
                u.mem_write(base + first, b"\xff\xff")
                u.mem_write(mode, b"\x00")
                u.mem_write(page + offset, bytes([before[offset] ^ flip]))
                passed &= run(unpack)
                passed &= (
                    u.mem_read(base + first, 2) == (bytes(2) if flip else flags)
                    and u.mem_read(mode, 1)[0] == low
                )
    check(passed, name + "四组合保存、原设置隔离与单比特损坏回退")
