"""First-generation XPro TCM binding. Keep the camera-specific standard
conversion, but publish it only from a completed digital main flash.
"""

import hashlib
import struct

from . import xpro_panel_code as payload
from .trigger_sync import EXTRA, PREPARE

F = 0x08000000
# Original converter, long-press BL, calibration table, native draft,
# RF channel, tick, persistent HSS selector (0 when only the shot byte
# identifies HSS), first normal main and optional fast preloaded main.
METER = {
    "xproc": (0xDFE0, 0xA512, 0xFD34, 0x4C, 0x2D, 4, 0, 0xAC64, (0x48BA, 0x48FE), None),
    "xpron": (
        0xC3D8,
        0xA02E,
        0xE66F,
        0x3C,
        0x1D,
        0x1D4,
        0xC5,
        0xA7D4,
        (0x4362,),
        (0x435A, 0xC580),
    ),
    "xpros": (0xC008, 0x9F96, 0xE834, 0x3E, 0x1F, 0xB8, 0x86, 0xA70C, (0x46AE,), None),
    "xprof": (
        0xBFD8,
        0x9E1A,
        0xED6C,
        0x44,
        0x23,
        4,
        0x83,
        0xA588,
        (0x44A0,),
        (0x4494, 0xC16C),
    ),
    "xproo": (0xBDC4, 0xA23E, 0xE8B7, 0x3A, 0x1B, 0xF4, 0, 0xA9A0, (0x48EE,), None),
    "xprop": (
        0xC300,
        0xA23E,
        0xECF7,
        0x140,
        0x11F,
        0x100,
        0x175,
        0xAA0C,
        (0x43AA,),
        None,
    ),
}
CONVERTERS = {
    "xproc": "f1d310ce03ad98bad97373dfee1d8cdcc04f632e92058986ce2d6a0ab2e50e93",
    "xpron": "a8ba4b92408362ad829cc6d88bb5b5d669256ae79f4a0059dc13de00b688e4b1",
    "xpros": "e6f304b94207b0fbb0a55de5ebfbc114e1357aa9690d8ba4fabbf38f1124a3c5",
    "xprof": "e6f304b94207b0fbb0a55de5ebfbc114e1357aa9690d8ba4fabbf38f1124a3c5",
    "xproo": "e6f304b94207b0fbb0a55de5ebfbc114e1357aa9690d8ba4fabbf38f1124a3c5",
    "xprop": "e6f304b94207b0fbb0a55de5ebfbc114e1357aa9690d8ba4fabbf38f1124a3c5",
}
R = 0x20000000
SMALL = "5f1991d76c83636ed8dff40b817c042281bda42f3df62ee2fe14a05c7453a8b0"
LARGE = "5c92b9d4153024927d6120ed8250035f8fb3e188044250b82a5bc08b8cb4ed3f"
BODIES = (
    ("observe", 80, "a1188609faf52f4ceaff3e34d34ca370fe96a71718bd88579ffc00299cb30a10"),
    ("context", 68, "36f60afe29ffbe5a598ac8e44918db304e8c4b2c4761c39b55e6ad6c01475c5b"),
    ("sample", 56, SMALL),
    ("fired", 56, SMALL),
    ("publish", 80, LARGE),
    ("take", 56, "c356ed1dfaa6e44b3543a17b55b4ef3748b18699c10e4e61f285e5a27fe8e900"),
    ("item", 80, LARGE),
)


def bind(did, ram, settings, key, linear, sites, loc, expect, data, code, bl, checking):
    original, button, table, draft, channel, tick, sync, release, mains, fast = METER[
        did
    ]
    offsets = payload.OFFSETS
    # C routes B3 through a PUSH {r3-r7,lr} group-refresh shim.
    # Inspect the camera caller, never treat arbitrary menu traffic as B3.
    struct.pack_into(
        "<H", code, offsets["op_origin"], 0x990F if did == "xproc" else 0x9909
    )
    # Old settings may retain the linear preference in a standard-only
    # build. Select B9 consistently at capture, commit and conversion.
    for name, reg in (("sample", 3), ("publish", 0), ("item", 1)):
        op = 0x07C0 | reg * 9 if linear else 0x2000 | reg << 8
        struct.pack_into("<H", code, offsets["op_" + name + "_linear"], op)
    profile = dict(
        meter=ram,
        ready=ram,
        current=ram,
        wire=loc["send"] | 1,
        active=settings - 54,
        # Include the C dedicated metered serializer and the native Gr
        # caller in the same verified 1 KiB range.
        prep=F + (EXTRA[did][0][0] if did == "xproc" else PREPARE[did][1][0][0]),
        armed_tick=R + tick,
        now=R + tick,
        preferences=settings,
        channel=R + channel,
        meter_key=key,
        group_fec=settings - 6,
        native=R + draft,
        meter_sync=R + sync if sync else ram + 26,
        native_lut=F + table,
    )
    for label, value in profile.items():
        struct.pack_into("<I", code, offsets["cfg_" + label], value)
    struct.pack_into(
        "<H", code, offsets["op_count_ttl"], 0x2803 if did == "xpron" else 0x2805
    )
    struct.pack_into(
        "<H", code, offsets["op_offset"], 0x3880 if did == "xproc" else 0x3800
    )
    div = {"xproc": 8, "xpron": 12}.get(did, 10)
    struct.pack_into("<H", code, offsets["op_divisor"], 0x2200 | div)
    sections = {name: addr for (name, *_), addr in zip(BODIES, sites, strict=True)}

    def place(name, label):
        return sections[name] + offsets[label] - offsets[name]

    def call(name, op, dest):
        at = offsets["op_" + op]
        code[at : at + 4] = bl(place(name, "op_" + op), dest)

    for op in ("begin_context", "main_context", "take_context"):
        call(
            {
                "begin_context": "observe",
                "main_context": "fired",
                "take_context": "take",
            }[op],
            op,
            sections["context"],
        )
    call("observe", "arm_end", loc["seal"])
    call("observe", "capture", sections["sample"])
    call("take", "level_max", loc["maximum"])
    call("take", "accept", sections["item"])
    call("item", "native_level", F + original)
    call("fired", "trigger", F + release)
    call("fired", "commit", sections["publish"])
    for main in mains:
        expect(
            F + main,
            bl(F + main, F + release),
            bl(F + main, sections["fired"]),
            "XPro commit on camera D5",
        )
    if fast:
        site, fn = fast
        expect(
            F + site,
            bl(F + site, F + fn),
            bl(F + site, place("publish", "fast")),
            "XPro commit on fast strobe",
        )
        call("publish", "strobe", F + fn)
        delta = place("fired", "commit_entry") - place("publish", "op_fast_tail") - 4
        if not -2048 <= delta < 2048 or delta & 1:
            raise ValueError("Unexpected fast path")
        struct.pack_into(
            "<H", code, offsets["op_fast_tail"], 0xE000 | ((delta // 2) & 0x7FF)
        )
    expect(
        F + button,
        bl(F + button, F + original),
        bl(F + button, sections["take"]),
        "XPro long-press TCM",
    )
    scaled = code[offsets["calibrated"] : offsets["calibrated_end"]]
    if len(scaled) > 48 or (
        not checking
        and hashlib.sha256(data(F + original, 48)).hexdigest() != CONVERTERS[did]
    ):
        raise ValueError("Unexpected TCM body")
    expect(
        F + original, data(F + original, len(scaled)), scaled, "XPro standard TCM table"
    )
    labels = list(sections) + ["meter_end"]
    for (name, size, digest), end in zip(BODIES, labels[1:], strict=True):
        address = sections[name]
        piece = code[offsets[name] : offsets[end]]
        old = data(address, size)
        if len(piece) > size or (
            not checking and hashlib.sha256(old).hexdigest() != digest
        ):
            raise ValueError(f"{did}: unexpected space for {name}")
        expect(address, old[: len(piece)], piece, "XPro metering " + name)
    return sections["observe"]
