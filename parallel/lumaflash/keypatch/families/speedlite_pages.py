"""Attach the dial pages below the two native settings sectors."""
from __future__ import annotations

import hashlib
import struct

from . import m0_dial_code as dial, mode_dot, speedlite_menu
from .speedlite_menu import BASE, word

SETTINGS = 0x0801F000
WORK = 0x20001700
PROGRAM = 128
PULSE = 16
# Lamp task, charge-ready byte and PB13 setup calls preceding actual
# gate trains. Do not redirect preflash, preparation, or TX-only calls.
LAMP = {
    "v1c": (0xEB88, 0x50A, (0x556E, 0x563E, 0x5720, 0x57CE, 0xE3C4, 0x14C14, 0x14C84)),
    "v1f": (0xDD74, 0x49E, (0x4CD4, 0x4D46, 0x4ECE, 0x4FDC, 0xD5B8, 0x12180, 0x12248)),
    "v1n": (0xD608, 0x5C4, (0x4A80, 0x4ADE, 0x4C08, 0x4C66, 0xCE3A, 0x1210C, 0x121D4)),
    "v1o": (0xD4C4, 0x1B8, (0x4C3C, 0x4CAE, 0x4DFA, 0x4EEC, 0xCD20, 0x11AC8, 0x11B90)),
    "v1p": (0xD8AC, 0x406, (0x4D9C, 0x4EBC, 0xD0B0, 0x1225C, 0x12324)),
    "v1proc": (0xF334, 0x51E, (0x5568, 0x56B0, 0x57C2, 0x58F0, 0xEB14, 0x15364, 0x15430)),
    "v1prof": (0xE654, 0x4AC, (0x4D10, 0x4D6E, 0x4F2E, 0x5022, 0xDE3E, 0x12BB4, 0x12C80)),
    "v1pron": (0xDE64, 0x5D0, (0x4ABC, 0x4B0C, 0x4C6C, 0x4CBC, 0xD63C, 0x12A94, 0x12B60)),
    "v1proo": (0xDDB0, 0x1C6, (0x4C78, 0x4CD6, 0x4E76, 0x4F4E, 0xD5B2, 0x1250C, 0x125D8)),
    "v1pros": (0xE20C, 0x4F6, (0x4E4E, 0x4EBC, 0x5074, 0x50E0, 0xD9EC, 0x12C2C, 0x12CF8)),
    "v1s": (0xD9CC, 0x4E8, (0x4E0A, 0x4E98, 0x5018, 0x50A0, 0xD206, 0x122BC, 0x12384)),
    "v860iiic": (0xECDC, 0x50C, (0x550E, 0x565C, 0x5754, 0x5872, 0xE51A, 0x14CD4, 0x14D9C)),
    "v860iiif": (0xE040, 0x5AE, (0x4CD4, 0x4D46, 0x4ED6, 0x4FCC, 0xD882, 0x12564, 0x1262C)),
    "v860iiin": (0xD814, 0x5C2, (0x4A80, 0x4ADE, 0x4C08, 0x4C66, 0xD048, 0x12410, 0x124D8)),
    "v860iiio": (0xD72C, 0x534, (0x4C3C, 0x4CAE, 0x4E02, 0x4ED8, 0xCF86, 0x11E1C, 0x11EE4)),
    "v860iiis": (0xDBA8, 0x4EE, (0x4E0A, 0x4E98, 0x5018, 0x50A0, 0xD3E4, 0x1256C, 0x12634)),
}
# Foreground settings service. Its first call advances the delayed-save counter.
TICK = {
    "v1c": 0xE9A0, "v1f": 0xDB94, "v1n": 0xD428, "v1o": 0xD2E4, "v1p": 0xD6CC, "v1s": 0xD7EC,
    "v1proc": 0xF140, "v1prof": 0xE468, "v1pron": 0xDC78, "v1proo": 0xDBC4, "v1pros": 0xE020,
    "v860iiic": 0xEAF4, "v860iiif": 0xDE60, "v860iiin": 0xD634, "v860iiio": 0xD54C, "v860iiis": 0xD9C8,
}


def rows(led, pulse=True):
    return (15 if led else 7) + int(pulse)


def output_size(spec):
    size = spec["image_size"] + len(dial.CODE) + mode_dot.EXTRA
    if spec["id"] not in TICK or size % 4 or BASE + size > SETTINGS:
        raise ValueError("Dial pages do not fit before settings")
    return size


def detected(image, spec):
    return bool(image[spec["image_size"] + dial.OFFSETS["profile"] + 126] & PROGRAM)


def pulse_enabled(image, spec):
    return bool(image[spec["image_size"] + dial.OFFSETS["profile"] + 126] & PULSE)


def attach(spec, rom, dm, ext, patches, led, low, pulse, key, secure, station):
    from speedlite_cm0_native_ttl import _dec_ldr_pc
    from .cm0_speedlite import _dec_bl, _t_bl

    def raw(va, count):
        return rom[va - BASE:va - BASE + count]

    def literal(va):
        pair = _dec_ldr_pc(rom, va)
        if not pair:
            raise ValueError(f"Expected load at {va:#x}")
        return pair[1]

    def target(va):
        func = _dec_bl(rom, va)
        if not func or not BASE <= func < end:
            raise ValueError(f"Expected application call at {va:#x}")
        return func

    def redirect(site, key):
        old = target(site)
        patches.append((site, _t_bl(site, old), _t_bl(site, end + offsets[key]), "C.Fn " + key))
        return old | 1

    end = BASE + len(rom)
    code, offsets = bytearray(dial.CODE), dial.OFFSETS
    if (hashlib.sha256(code).hexdigest() != dial.SHA256 or len(rom) + len(code) + mode_dot.EXTRA != output_size(spec)
            or word(rom, BASE) > WORK or WORK + 256 > 0x20001800
            or any(WORK <= v < WORK + 256 or end < v < end + len(code)
                   for (v,) in struct.iter_unpack("<I", rom))):
        raise ValueError("Unexpected menu workspace or image boundary")
    did = spec["id"]
    if pulse:
        from .lamp_blanking import DOT, F, R

        task, ready, gates = LAMP[did]
        _, _, inter, ramp, timer, stop, _ = DOT[did]
        # V860 III uses a physical switch and omits the V1 timeout BL.
        base = F + task - (4 if did.startswith("v860iii") else 0)
        at = base + 0x1E
        gpio, table = target(at-4), literal(base+0x6E)
        if (raw(F+task, 2) != b"\xf8\xb5" or literal(at) != R+inter
                or raw(at+2, 2) != b"\x01\x27" or raw(base+10, 4) != b"\x00\x78\x01\x28"
                or literal(base+0x26) != R+ramp-3 or literal(base+0x9E) != R+timer
                or target(base+0xA0) != F+stop-112 or target(base+0xA8) != F+stop-84
                or target(base+0xBA) != F+stop
                or raw(table, 10) != bytes((59, 62, 66, 70, 75, 80, 85, 90, 95, 100))):
            raise ValueError(f"Unexpected {did} lamp task")
        patches.append((at, raw(at, 4), _t_bl(at, end + offsets["lamp_poll"]), "C.Fn PULS task"))
        for gate in gates:
            if target(F + gate) != gpio:
                raise ValueError(f"Unexpected {did} lamp release at {gate:#x}")
            redirect(F + gate, "lamp_release")
        struct.pack_into("<I", code, offsets["lamp_gpio"], gpio | 1)
        struct.pack_into(
            "<12I", code, offsets["lamp_profile"], R+inter, R+ramp, literal(base+8),
            literal(base+0x6C), literal(base+6), R+ready, table, R+timer,
            target(base+0xA0) | 1, target(base+0xA8) | 1, F+stop+1,
            16 if did.startswith("v1pro") else 0,
        )
    tick = 0x08000000 + TICK[did]
    boot = ext["fl_caller"] - 0x3C
    write = target(target(tick + 62) + 40)
    if (raw(tick, 2) != b"\x70\xb5" or raw(tick + 8, 4) != bytes.fromhex("01780129")
            or raw(tick + 50, 4) != bytes.fromhex("142803d3")
            or raw(write + 40, 8) != bytes.fromhex("641ce4b2122cefd3")
            or literal(write + 10) != ext["fl_src"] or literal(boot + 26) != SETTINGS
            or literal(tick + 40) != literal(write + 8)):
        raise ValueError("Unexpected settings writer layout")
    reset = target(boot + 126)
    reset_calls = [BASE + i for i in range(0, len(rom) - 3, 2)
                   if rom[i + 1] & 0xf8 == 0xf0 and _dec_bl(rom, BASE + i) == reset]
    if len(reset_calls) != 2 or reset_calls[-1] != boot + 126:
        raise ValueError("Unexpected reset layout")
    # A blank-settings boot already initialized the new RAM while scanning
    # slots. Only the front-panel CLEAR needs to schedule an empty write.
    redirect(reset_calls[0], "factory")
    irq = word(rom, BASE + 21 * 4) & ~1
    contact = literal(irq + (0x14 if did[-1] in "fp" else 0x12))
    first_group = int(not ext["is_canon"])
    send = ext["rf_tx_a9"]
    if raw(send + 12, 2) != bytes((10 - first_group, 0x30)):
        raise ValueError("Unexpected group conversion")
    cache = literal(ext["tx_diff_st_site"] - 2) + ext["tx_cache_off"]
    # The old handlers keep all existing options, including CENTER.
    # Route the three calls through the new first-row check.
    sites = {ext["inc_wrap"] - 34: "inc", ext["dec_wrap"] - 32: "dec", ext["hdr_end"]: "menu"}
    limits = {ext["inc_wrap"], ext["dec_wrap"]}
    previous = set()
    previous_rx = None
    font = (word(rom, spec["draw_glyph16"] + 96) + 3) & ~3
    for i, (addr, before, after, desc) in enumerate(patches):
        if addr == ext["rx_a9"] + 2:
            target_rx = _dec_bl(after, BASE)
            if not target_rx or raw(addr-2, 2) != b"\xf8\xb5":
                raise ValueError("Unexpected A9 group dispatcher")
            previous_rx = target_rx + addr - BASE
            after = _t_bl(addr, end + len(code) + mode_dot.RECEIVE) + after[4:]
        elif addr in sites:
            name = sites.pop(addr)
            old = font + speedlite_menu.blob.OFFSETS[name]
            if after != _t_bl(addr, old):
                raise ValueError("Unexpected dial handler")
            struct.pack_into("<I", code, offsets["old_" + name], old | 1)
            after = _t_bl(addr, end + offsets[name])
        elif addr in limits:
            limits.remove(addr)
            previous.add(after[0])
            # The limit now follows TX/RX role at run time.
            patches[i] = None
            continue
        else:
            continue
        patches[i] = (addr, before, after, desc)
    if sites or limits or len(previous) != 1 or not previous_rx:
        raise ValueError("Incomplete menu linkage")
    patches[:] = [patch for patch in patches if patch is not None]
    for addr, old, new in mode_dot.guards(rom, end, dial, ext["dec_wrap"], ext["inc_wrap"]):
        patches.append((addr, old, new, "TX-only mode link row"))
    first = previous.pop() + 1
    flags = spec["settings_base"] + speedlite_menu.FLAG
    fields = ext["shoot_storage"][-1]
    args = (
        WORK, spec["cfn_open_ram"], spec["val_edit_ram"], spec["cfn_idx_ram"], spec["cfn_idx_ram"] + 1,
        spec["settings_base"], flags, literal(tick + 6), fields[3] - 1, fields[0], fields[5],
        0x200000FC, spec["busy_ram"], contact, contact - 14, ext["nttl_ttl_ram"] - 1,
        literal(tick + 14), cache, dm["fb_addr"], ext["fl_src"], literal(write + 8) + 4,
        spec["draw_glyph16"] | 1, send | 1, redirect(tick + 2, "foreground"),
        redirect(tick + 32, "changed"), redirect(boot + 30, "read_slot"), reset | 1,
        target(write + 26) | 1, redirect(write + 48, "finish_slot"),
        0x4c460000 | TICK[did], first,
        4 if low else 0, first_group, 4 - first_group | 64 | (PROGRAM if led else 0) | (PULSE if pulse else 0), 100,
    )
    struct.pack_into("<31I4B", code, offsets["profile"], *args)
    mode_dot.attach(code, rom, end, dial, key=key, secure=secure, station=station,
                    digest=spec["sha256"], mode=ext["key_flag_addr"], fifo=word(rom, send+28),
                    sync=spec["sync_fn"], inc=ext["inc_wrap"], previous=previous_rx)
    return bytes(code)
