"""Share matching two-page icon blitters on the 168 x 96 panels."""

import hashlib
import struct

from speedlite_cm0_native_ttl import _check_cave_no_internal_refs

BASE = 0x08003000
BODY = "1e9d7271e27d3115b491cf7945476063d1805421f337153d39dac0c15317c145"
SPACE = 48


def icons(rom, fb, widths=(16,)):
    # 52 bytes of instructions/padding, framebuffer literal, bitmap literal.
    # Other blitters have different widths or raster operations.
    signature = bytes.fromhex("f0b50c4ca82500220b4b")
    offset = rom.find(signature)
    while offset != -1:
        width = rom[offset + 44]
        # The CMP immediate is the only allowed difference.
        normalized = (
            rom[offset : offset + 44] + b"\x10" + rom[offset + 45 : offset + 52]
        )
        if (
            not offset & 3
            and width in widths
            and hashlib.sha256(normalized).hexdigest() == BODY
        ):
            target, pixels = struct.unpack_from("<II", rom, offset + 52)
            if target != fb or not BASE <= pixels <= BASE + len(rom) - width * 2:
                raise ValueError("Unexpected 16-column icon literals")
            yield BASE + offset
        offset = rom.find(signature, offset + 2)


def share(rom, fb):
    """Keep all public entry points, bitmap pointers and calling conventions."""
    sites = list(icons(rom, fb))
    if len(sites) not in (4, 6):
        raise ValueError("Missing identical icon loops")
    anchor, *reused = sites[:4]
    origin = anchor - BASE
    # LDR r3,pixels; PUSH; LDR r4,framebuffer; MOVS r5,#168; MOVS r2,#0
    body = bytes.fromhex("0d4bf0b50b4ca8250022")
    changes = [(anchor, rom[origin : origin + 10], body, "Share 16-column icon loop")]
    scan = reference_scan(rom, fb, anchor, reused[-1])
    slots = []
    for entry in reused:
        delta = anchor + 2 - (entry + 2 + 4)
        if not -2048 <= delta < 2048 or delta & 1:
            raise ValueError("Icon loop out of range")
        _check_cave_no_internal_refs(scan, entry, 52)
        # LDR r3,pixels; B to the common PUSH. Each literal is still local.
        offset = entry - BASE
        jump = struct.pack("<HH", 0x4B0D, 0xE000 | (delta // 2 & 0x7FF))
        changes.append(
            (entry, rom[offset : offset + 4], jump, "Share 16-column icon loop")
        )
        slots.append(entry + 4)
    return changes, slots


def reference_scan(rom, fb, first, last):
    # A bitmap literal's low halfword may itself resemble LDR [PC].
    # Exclude only the data word after a proven POP + framebuffer literal
    # and before the next PUSH, only for the reference scan.
    scan = bytearray(rom)
    for offset in range(first - BASE - 1024, last - BASE, 4):
        if rom[offset - 5] != 0xBD and rom[offset - 7 : offset - 4] != b"\xbd\0\0":
            continue
        frame, image = struct.unpack_from("<II", rom, offset - 4)
        if frame == fb and BASE <= image < BASE + len(rom) and rom[offset + 5] == 0xB5:
            scan[offset : offset + 4] = bytes(4)
    return scan


VARIABLE = (13, 19, 20, 29, 46)


def share_variable(rom, fb):
    """Keep the original width in PUSH's low register slot for the loop.
    POP restores r2 = width, the same value as the native loop returns.
    No high register is borrowed, even temporarily.
    """
    by_width = {rom[a - BASE + 44]: a for a in icons(rom, fb, VARIABLE)}
    if set(by_width) != set(VARIABLE):
        raise ValueError("Missing variable-width icon blitter")
    anchor, *rest = [by_width[w] for w in VARIABLE]
    scan = reference_scan(rom, fb, min(rest), max(rest))
    changes = []
    slots = []
    for address in (anchor, *rest):
        _check_cave_no_internal_refs(scan, address, 52)
        index = address - BASE
        old = rom[index : index + 52]
        # Load the unchanged bitmap. Set r2 = column count at the entry.
        head = bytes((13, 0x4B, old[44], 0x22))
        if address == anchor:
            # PUSH {r2,r4-r7,lr}; LDR r4,framebuffer. Reuse the original
            # multiply, column loads and both ORs. Reload width in r7 in
            # place of UXTB (no column counter can reach 256).
            entry = (
                head
                + bytes.fromhex("f4b50b4c")
                + old[4:8]
                + old[10:40]
                + bytes.fromhex("009f")
                + old[42:44]
                + bytes.fromhex("ba42eed3f4bd")
            )
        else:
            delta = anchor + 4 - (address + 4 + 4)
            if not -2048 <= delta < 2048 or delta & 1:
                raise ValueError("Variable icon loop out of range")
            entry = head + struct.pack("<H", 0xE000 | (delta // 2 & 0x7FF))
            slots.append(address + 8)
        changes.append(
            (address, old[: len(entry)], entry, "Share variable-width icon loop")
        )
    return changes, slots
