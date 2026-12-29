"""Optional polling HID on the five U5 dial and touch controllers."""
from __future__ import annotations

import hashlib
import struct

from .shoot_x3 import _clock
from .x3pro_family import _Asm
from .x3pro_usb_code import CODE, ENTRIES, SHA256, START

OPTION = {
    "id": "usb_trigger", "type": "bool", "default": False,
    "label": "USB 引闪（实验）",
    "description": (
        "开机后在前台通过 HID 试闪、分组调光及设置频道和 ID。"
        "使用数据线连接 USB 主机。保留模块串口及热靴功能，扫描、配对及拍摄忙碌时不执行。"
        "仅离线核对。"
    ),
    "filename_tag": {True: "usb"},
}
F = 0x08000000
PROFILE = 0x081DA000
END = 0x081DC000
STATE = 0x20183400
# Call to the foreground UI service twelve bytes before the key scan.
# Both N revisions share this main application and differ at the shoe.
POLL = {
    "x3pro": (0x2B276, 0x388B8),
    "x3prof": (0x2B30A, 0x38898),
    "x3pron": (0x2B262, 0x38868),
    "x3proo": (0x2B2B2, 0x38870),
    "x3pros": (0x2B32A, 0x38910),
}
INIT = {"x3pro": 0x2B674, "x3prof": 0x2B6EC, "x3pron": 0x2B644,
        "x3proo": 0x2B694, "x3pros": 0x2B710}


def _call(src, dst):
    asm = _Asm(src)
    asm.bl(dst)
    return asm.build()


def _parts(spec):
    from trigger_usb_hid import build_usb_data_block

    desc, meta = build_usb_data_block()
    if meta["desc_tbl_off"] != 88 or meta["btable_off"] != 104:
        raise ValueError("Unexpected USB descriptor table")
    poll, boot = ENTRIES["usb_poll"], ENTRIES["usb_boot"]
    if (START != PROFILE+256 or START+len(CODE) > END
            or any(not START <= p < START+len(CODE) or p & 1 for p in (poll, boot))
            or hashlib.sha256(CODE).hexdigest() != SHA256):
        raise ValueError("Invalid X3 Pro USB controller")
    d = spec.device_id
    site, previous = (F+i for i in POLL[d])
    profile = struct.pack(
        "<10I", previous | 1, _clock(d), spec.settings, spec.tx_buf, spec.busy_flag,
        spec.extras.set_ch_fn | 1, spec.sync_fn | 1, spec.tx2 | 1, spec.tx4 | 1,
        F+INIT[d]+1,
    )
    data = profile.ljust(64, b"\xff") + desc[:104]
    body = data.ljust(256, b"\xff") + CODE
    yield PROFILE, b"\xff" * len(body), body, "controller"
    yield site-24, _call(site-24, F+INIT[d]), _call(site-24, boot), "boot"
    yield site, _call(site, previous), _call(site, poll), "foreground"


def install(spec, image, log):
    result = bytearray(image)
    site = F + POLL[spec.device_id][0]
    at = site - spec.base
    if (len(image) != spec.image_size or image[at+4:at+12] != bytes.fromhex("2378042bf8d92770")
            or image[at+12:at+16] != _call(site+12, spec.keyscan_fn)):
        raise ValueError("Unexpected X3 Pro foreground scheduler")
    for address, old, new, name in _parts(spec):
        start = address-spec.base
        if result[start:start+len(old)] != old or len(new) != len(old):
            raise ValueError(f"X3 Pro USB {name} overlap at {address:#x}")
        result[start:start+len(old)] = new
        log.append({"addr": address, "offset": start, "before": old[:8].hex(), "after": new[:8].hex(),
                    "desc": "X3 Pro USB " + name})
    return bytes(result)


def restore(spec, image, enabled):
    if len(image) != spec.image_size:
        return image, [(False, "Wrong X3 Pro USB application size")]
    result = bytearray(image)
    offset = PROFILE-spec.base
    present = image[offset:offset+4] != b"\xff" * 4
    if enabled is not None and enabled != present:
        return image, [(False, "X3 Pro USB option mismatch")]
    for address, old, new, name in _parts(spec):
        start = address-spec.base
        if result[start:start+len(old)] != (new if present else old):
            return image, [(False, f"X3 Pro USB {name} mismatch at {address:#x}")]
        result[start:start+len(old)] = old
    return bytes(result), [(True, "X3 Pro USB HID" if present else "Native foreground scheduler")]
