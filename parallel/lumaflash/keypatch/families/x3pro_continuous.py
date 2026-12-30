"""Install the L1..L4 view above scenes, power and optional single-group controls."""

import hashlib
import struct

import x3pro_led_prog as led
from . import x3pro_family, x3pro_scene_code, x3pros_group_code
from .x3pro_continuous_code import CODE, ENTRIES, SHA256, START
from .x3pro_layout import LAYOUTS

PROFILE = 0x081D4000
END = 0x081D8000
# Exact native encoder prologues. Only the relocated PC-relative literal
# loads change. The guard returns early only while the LED view owns input.
DIAL = {
    "x3pro": ((0x080290B4, "a74b1b78"), (0x08027168, "b24a1378"), (0x080286E0, "38b5a54b")),
    "x3pros": ((0x0802913C, "a44b1b78"), (0x080271E0, "b24a1378"), (0x08028784, "9f4b1b78")),
    "x3pron": ((0x08028740, "a84aa94b"), (0x08026DCC, "2de9f04f"), (0x08027DC8, "10b5ab4a")),
    "x3prof": ((0x08029108, "a74b1b78"), (0x08027194, "b24a1378"), (0x08028738, "38b5ac4b")),
    "x3proo": ((0x080290F4, "a44b1b78"), (0x08027198, "b24a1378"), (0x0802873C, "9f4b1b78")),
}


def _parts(spec, image, groups, restoring):
    d = spec.device_id
    ui = LAYOUTS[d]
    if (START != PROFILE + 512 or not CODE or START + len(CODE) > END
            or hashlib.sha256(CODE).hexdigest() != SHA256
            or any(addr & 1 or not START <= addr < START + len(CODE) for addr in ENTRIES.values())
            or led.panel.UI != 0x44C or led.panel.SLOTS != 0x400 or led.panel.PENDING != 0x440):
        raise ValueError("Invalid X3 Pro continuous controls")
    group = x3pros_group_code.ENTRIES if d == "x3pros" else x3pros_group_code.VARIANTS[d][0]
    # STEP and preset builds install different timer chains. On removal,
    # recover the previous pointer and let the underlying verifier pin it.
    tick_site = PROFILE + 9 * 4 if restoring else ui.vtable + 0x24
    tick, = struct.unpack_from("<I", image, tick_site - spec.base)
    if not tick & 1 or not spec.base < tick < spec.base + len(image) or PROFILE <= tick < END:
        raise ValueError("Invalid X3 Pro continuous timer")
    draw = x3pro_scene_code.ENTRIES["scene_screen"]
    click, drag, setup = (group["ui_click"], group["ui_drag"], group["ui_setup"]) if groups else (
        ui.click, ui.drag, ui.setup)
    profile = struct.pack("<11I", draw, ui.hal, ui.draw_text, ui.invalidate, ui.modal, ui.drawer,
                          click, drag, setup, tick, ui.ram_shift)
    parts = [(PROFILE, b"\xff" * len(profile), profile, "profile"),
             (START, b"\xff" * len(CODE), CODE, "controls")]
    for slot, name, old in ((8, "draw", draw), (12, "setup", setup), (24, "click", click),
                            (28, "drag", drag), (36, "tick", tick)):
        parts.append((ui.vtable + slot, struct.pack("<I", old | 1),
                      struct.pack("<I", ENTRIES["light_" + name] | 1), name))

    a = led.Thumb2Asm(PROFILE + 64)
    for button, (site, signature) in enumerate(DIAL[d]):
        original = bytes.fromhex(signature)
        parts.append((site, original, a.enc_bw(site, a.here()), "encoder"))
        a.push_w(0x500F)  # save r0..3, ip, lr, including the native arguments
        a.movs(0, button)
        a.bl(ENTRIES["light_wheel"])
        a.cmp_imm(0, 0)
        a.pop_w(0x500F)
        a.bne_w("handled")
        if original == bytes.fromhex("2de9f04f"):
            a.emit(original)
        else:
            for offset in (0, 2):
                imm, op = original[offset:offset+2]
                if op in (0x4A, 0x4B):
                    literal = site + 4 + 4 * imm
                    value, = struct.unpack_from("<I", image, literal - spec.base)
                    if value not in (0x2000113A + ui.ram_shift, 0x20001744, 0x20000087):
                        raise ValueError("Invalid X3 Pro dial literal")
                    a.mov32(op - 0x48, value)
                else:
                    a.emit(original[offset:offset+2])
        a.b_w(site + 4)
    a.label("handled")
    a.bx_lr()
    guard = a.build()
    if a.base + len(guard) > START:
        raise ValueError("X3 Pro dial handler exceeds its allocation")
    parts.append((a.base, b"\xff" * len(guard), guard, "dial guard"))
    return parts


def install(spec, image, log, groups):
    if not x3pro_family.detect_led_prog(image, spec.base):
        return image
    buf = bytearray(image)
    for addr, before, after, key in _parts(spec, image, groups, False):
        off = addr - spec.base
        if len(before) != len(after) or buf[off:off+len(before)] != before:
            raise ValueError(f"X3 Pro LED conflict 0x{addr:08x} {key}")
        buf[off:off+len(after)] = after
        log.append({"addr": addr, "offset": off, "before": before[:4].hex(),
                    "after": after[:4].hex(), "desc": f"X3 Pro LED {key}"})
    return bytes(buf)


def restore(spec, image, groups):
    if not x3pro_family.detect_led_prog(image, spec.base):
        return image, []
    try:
        parts = _parts(spec, image, groups, True)
    except (ValueError, struct.error) as exc:
        return image, [(False, f"X3 Pro LED {exc}")]
    buf = bytearray(image)
    checks = []
    for addr, before, after, key in parts:
        off = addr - spec.base
        valid = buf[off:off+len(after)] == after
        checks.append((valid, f"X3 Pro LED {key} 0x{addr:08X}"))
        if valid:
            buf[off:off+len(before)] = before
    return bytes(buf), checks
