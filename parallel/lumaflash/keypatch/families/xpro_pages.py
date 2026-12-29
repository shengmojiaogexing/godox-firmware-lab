"""Extra C.Fn pages on the first-generation dot-matrix radio controllers."""
import hashlib
import struct

from . import dial_usb, lighting, xpro_pages_code as image
from .panel_image import BASE, LIMIT

F, R = 0x08000000, 0x20000000
WORK = R + 0x1C00
# Foreground BL and target, native EEPROM/flash writer, dirty countdown
# and current channel. The P journal has two erase and two append sites.
BOARDS = {
    "xproc": (0xEA02, 0xB910, 0x77D0, 0x84, 0x2D),
    "xprof": (0xD9DE, 0xB450, 0x7070, 0x70, 0x23),
    "xpron": (0xD3BE, 0xB284, 0x717C, 0x66, 0x1D),
    "xproo": (0xD546, 0xB204, 0x74A4, 0x66, 0x1B),
    "xprop": (0xD97A, 0xA87C, 0x7D74, 0x1C8, 0x11F),
    "xpros": (0xD49C, 0xB3D8, 0x725C, 0x72, 0x1F),
}
HIGHLIGHT = "2ba4b8a93c9de3e87c4bc91e1a127f91a7c7f4502762671e0e23b7ddd7ac52d9"
# The manual channel task also runs after the menu returns. Its tuner, unlike
# the button controllers' newer one, relies on the caller to issue SIDLE.
MANUAL_CH = {
    "xproc": 0xAC78, "xprof": 0xA59C, "xpron": 0xA7E8,
    "xproo": 0xA9B4, "xprop": 0xAA20, "xpros": 0xA720,
}
LABELS = ("HEAD", "MODE", "VAL", "SEND", "LED", "MODE", "VAL", "SEND",
          "STEP", "GAP", "SAVE", "RUN", "BANK", "KEEP", "LOAD", "SCAN",
          "BEST", "LAMP", "DIM", "CCT", "ON", "OFF", "PLAY", "STOP", "DONE",
          "ERR", "SET", "OK")


def size(did):
    if did not in BOARDS or did == "xproc":
        return 0
    return len(image.P if did == "xprop" else image.EEPROM) + (dial_usb.SLOT if did in dial_usb.TAIL else 0)


def add(device, original):
    did = device["id"]
    if did in BOARDS:
        device["out_size"] = original + size(did)
        device["options"] = list(device["options"]) + [lighting.option("control", "program")]
        if did in dial_usb.TAIL or did in dial_usb.MENU:
            device["options"].append(dial_usb.option())
        device["notes"] += (
            " 在 C.Fn 的 PIN 后调灯、选用四个预设或扫描频道。预设分别记录五组或十六组，"
            "请在相同组数下读取。扫描只显示推荐频道，保留手选值。BEST 后的 LINK 开启模式联动。"
        )


def enabled(draw, payload):
    return payload[draw - 0x71C - BASE + image.PANEL_OFFSETS["profile"] + 73] == 134


def split_display(expect, data, patches, bl, usb=False):
    # The STEP and SHOOT patches contain data/foreground helpers between
    # unrolled drawing sequences. Keep only these exact intervals. Each
    # display row still records its original bytes for reverse verification.
    keep = {0x3D76: (0x3DB4, 0x3DFC, 0x3E40), 0x4094: (0x40D6, 0x4130, 0x4130)}
    for index, (addr, before, after, text) in enumerate(patches):
        offset = addr-F
        if offset in keep:
            start, end, limit = keep.pop(offset)
            if len(before) != len(after) or offset + len(after) != limit:
                raise ValueError("XPro-C display helper moved")
            part = slice(start-offset, end-offset)
            patches[index] = F+start, before[part], after[part], text
    if keep:
        raise ValueError("Missing XPro-C display helper")
    rows = [(F+s, data(F+s, e-s), code.ljust(e-s, b"\xff")) for s, e, code in image.C_ROWS]
    digest = hashlib.sha256(b"".join(old for _, old, _ in rows)).hexdigest()
    if digest != "799c0195b9c3f86ac68d36691d019d033bf9e3c28a29ab72cee180692b1018a6":
        raise ValueError("XPro-C display range changed")
    for address, original, code in rows:
        if usb and address == F+0x68A0:
            start = 0x6D0C - 0x68A0
            banner = dict(image.USB_C)[0x6D0C]
            if len(code)-start < len(banner) or any(b != 0xff for b in code[start:]):
                raise ValueError("XPro-C USB banner exceeds available LCD space")
            code = code[:start] + banner + code[start+len(banner):]
        expect(address, original, code, "XPro-C C.Fn and LCD")
    for at, previous, name in (
        (0x5188, 0x6368, "radio_icon"), (0x539C, 0x63A8, "battery_icon"),
        (0x53B6, 0x63E8, "speaker"), (0x5278, 0x6424, "status_icon"),
        (0x46AC, 0x6460, "footer_icon"), (0x7620, 0x64FC, "hot_icon"),
        (0x7616, 0x6538, "fast_icon"), (0x5268, 0x7058, "single_group"),
    ):
        expect(F+at, bl(F+at, F+previous), bl(F+at, image.C_SYMBOLS[name]), "XPro-C " + name)
    return image.C_SYMBOLS["pages"]


def install(spec, did, mask, first, program, loc, cfg, key, expect, data, patches, bl, checking, pairing, opts, usb=False):
    p = did == "xprop"
    site, tick, write, timer, channel = BOARDS[did]
    draw = cfg["draw"] - 1
    start = draw - 0x71C
    tail = BASE + (spec.image_size if p else spec.payload_size)
    code, offsets = (image.P, image.P_OFFSETS) if p else (image.EEPROM, image.EEPROM_OFFSETS)
    if tail + size(did) > LIMIT or tail % 4:
        raise ValueError("XPro control overlay exceeds the program window")
    # Leave the native pointers at the end of the old highlight routine
    # untouched. Every variant reads the same 4x5 selection dimensions.
    column_data = struct.pack(
        "<6I", cfg["fb"], R+channel+1, R+channel+2, cfg["modes"],
        R+channel+(11 if did in ("xprof", "xprop") else 10), R+channel-9,
    )
    old = data(start, 624)
    if data(start+624, 24) != column_data or (not checking and hashlib.sha256(old).hexdigest() != HIGHLIGHT):
        raise ValueError("Unexpected XPro highlight routine")
    head, pos = bytearray(image.PANEL), image.PANEL_OFFSETS
    head[pos["columns"]:pos["columns"]+24] = column_data
    for label, previous, target in (
        ("old_up", "toggle_up", "edit_up"),
        ("old_down", "toggle_down", "edit_down"),
        ("old_menu", "menu", "render"),
        ("old_reset", "reset", "reset"),
        ("old_factory", "factory", "factory"),
        ("old_session", "flash_read" if p else "ee_read", "session"),
    ):
        struct.pack_into("<I", head, pos[label], loc[previous]+1)
        loc[previous] = start + pos[target]
    if did == "xproc":
        service = split_display(expect, data, patches, bl, usb)
    else:
        service = tail + offsets["pages"]
    from . import mode_pro
    service = mode_pro.install(
        did, pairing, spec, opts, cfg, key, R+channel, service,
        first + (17 if program else 9), data, expect, checking,
    )
    struct.pack_into("<II", head, pos["old_tick"], F+tick+1, service+1)
    tune = spec.xpro_rf_ch_fn if p else spec.ar_spec.set_ch_va
    cmd = spec.strobe if p else spec.write_cmd
    entry = F + MANUAL_CH[did]
    if data(entry+40, 4) != struct.pack("<I", R+channel):
        raise ValueError("XPro manual channel pointer changed")
    # Move the existing strobe ahead of the frequency writes. Reread CH
    # after that call and keep the calibrate, wait and FIFO tail intact.
    expect(
        entry+2,
        bytes.fromhex("09480078") + bl(entry+6, tune) + b"\x36\x20" + bl(entry+12, cmd),
        b"\x36\x20" + bl(entry+4, cmd) + bytes.fromhex("07480078") + bl(entry+12, tune),
        "XPro manual channel idle",
    )
    read = spec.write_reg - 0x82
    if data(read, 10) != bytes.fromhex("08b58021084301226946"):
        raise ValueError("XPro radio status reader changed")
    settings = cfg["settings"]
    labels = b"".join(bytes(ord(c)-55 for c in name).ljust(4, b"\xff") for name in LABELS)
    from cm0_dfuse_native_ttl import _MODEL_SPECS
    struct.pack_into(
        "<18I4B112s", head, pos["profile"], WORK, cfg["index"], settings, cfg["user"], cfg["cache"],
        R+channel, key, cfg["sync"], cfg["countdown"], cfg["multi"], R+timer, cfg["draw"],
        _MODEL_SPECS[did]["send_prop"]+1, F+write+1, tune+1, cmd+1,
        spec.delay_us+1, read+1, first, 134 if program else 6, mask, 8 if did == "xproc" else 6, labels,
    )
    expect(start, old, head.ljust(624, b"\xff"), "XPro highlight and dial routing")
    expect(F+site, bl(F+site,F+tick), bl(F+site,start+pos["poll"]), "XPro foreground pages")
    if p:
        for at, target, handler in (
            (0xA8B8, 0x7220, "preserve_page"), (0xAD28, 0x7220, "preserve_page"),
            (0xA8C0, 0xB8A4, "save_page"), (0xAD30, 0xB8A4, "save_page"),
        ):
            expect(F+at, bl(F+at,F+target), bl(F+at,tail+offsets[handler]), "XPro settings journal")
    if did != "xproc":
        patches.append((tail, b"\xff"*len(code), code, "XPro scenes, lamp and survey"))
    if did in dial_usb.TAIL:
        block, hook = dial_usb.appended(did, spec, tail + len(code))
        if usb:
            expect(*hook)
        else:
            block = b"\xff" * len(block)
        patches.append((tail + len(code), b"\xff" * len(block), block, "XPro USB HID"))
    elif did in dial_usb.MENU and usb:
        dial_usb.in_menu(did, spec, data, expect, checking)
