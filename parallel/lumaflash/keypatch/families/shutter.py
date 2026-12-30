"""Version-bound entry points for the interrupt/packet rendezvous.

All sites belong to a pinned image.  The first and third replace calls,
the second is the camera parser's final index reset and function return.
No camera parser, radio or exposure table is replaced.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib


# First Thumb entry of each full Gr overlay, checked by both link recipes.
# No such call is emitted for a native panel or a stand-alone lamp strip.
GR_PREPARE = {"it30": 0x080A1800, "v100": 0x080E0000}


@dataclass(frozen=True)
class Layout:
    start: int
    limit: int
    state: int
    accepted: int
    original: int
    done: int
    exit_bytes: str
    edge: int
    contact: int
    digital: int
    clock: int


def _it(accepted, original, done, exit_bytes, edge, contact, digital, clock):
    # Above all Gr constants, below the normal extension. The last 24 bytes
    # in the TX16 arena are cleared on every reset, also with Gr disabled.
    return Layout(0x0809F600, 0x080A0000, 0x2001FF28, accepted, original, done, exit_bytes,
                  edge, contact, digital, clock)


def _v(accepted, original, done, exit_bytes, edge, contact, digital, clock):
    return Layout(0x080E7600, 0x080E8000, 0x1000FE08, accepted, original, done, exit_bytes,
                  edge, contact, digital, clock)


def _compact(accepted, original, done, exit_bytes, edge, contact, digital):
    # The panel owns 0x2005fc00..0x2005fcef, the dispatcher the final 16 bytes.
    return Layout(0x080AE000, 0x080AF000, 0x2005FCF0, accepted, original, done, exit_bytes,
                  edge, contact, digital, 0)


COMPACT = {
    "v480c": _compact(0x08019838, 0x0801E698, 0x0801972C, "88f8197073e7",
                      0x0800D690, 0x0800E418, 0x0800ABD4),
    "v480s": _compact(0x080198D2, 0x0801E6F4, 0x080197B6, "88f819606be7",
                      0x0800E000, 0x0800ECC0, 0x0800B534),
    "v1mids": _compact(0x0801961A, 0x0801E394, 0x080194FE, "88f819606be7",
                      0x0800E01C, 0x0800ECE4, 0x0800B52C),
    "v480n": _compact(0x08018C06, 0x0801DB40, 0x08018AF0, "7576c3e7",
                      0x0800D57C, 0x0800E1F8, 0x0800AC00),
    "v480f": _compact(0x080197C6, 0x0801E424, 0x080196A2, "7476bbe7",
                      0x0800DBA0, 0x0800ED98, 0x0800B188),
    "v1midf": _compact(0x0801951A, 0x0801E120, 0x080193F6, "7476bbe7",
                      0x0800DBBC, 0x0800EDB4, 0x0800B180),
    "v480o": _compact(0x08018C7C, 0x0801D8B4, 0x08018B78, "7476b1e7",
                      0x0800D624, 0x0800E2A0, 0x0800ACB4),
    "v1midn": _compact(0x08018966, 0x0801D7F8, 0x08018850, "7576c3e7",
                       0x0800D59C, 0x0800E218, 0x0800AC00),
}


SITES = {
    "v100s": _v(0x080196CE, 0x08092D00, 0x080195B2, "89f819606fe7",
                0x0800DC90, 0x0800ECEC, 0x0800B588, 0x20000AE4),
    "v100c": _v(0x0801936C, 0x08092D00, 0x08019260, "88f8187086e7",
                0x0800D286, 0x0800E338, 0x0800AB84, 0x20000AE0),
    "v100n": _v(0x0801897E, 0x0809EE20, 0x08018868, "7576bee7",
                0x0800D22E, 0x0800E1D4, 0x0800AC6C, 0x20000AA4),
    "v100f": _v(0x080195A4, 0x08092D00, 0x08019482, "7476bfe7",
                0x0800D84C, 0x0800EDD4, 0x0800B1EC, 0x20000A94),
    "v100o": _v(0x08018A74, 0x08092D00, 0x08018970, "7476b5e7",
                0x0800D300, 0x0800E30C, 0x0800AD24, 0x20000AE0),
    "it30pros": _it(0x0801D20C, 0x080216F0, 0x0801D0D2, "88f819606fe7",
                    0x0800FAF2, 0x08010620, 0x0800DA80, 0x20000B10),
    "it30proc": _it(0x0801D1A4, 0x080216C4, 0x0801D080, "88f8197086e7",
                    0x0800FC0A, 0x08010800, 0x0800DB1C, 0x20000B0C),
    "it30pron": _it(0x0801C87E, 0x08020BD0, 0x0801C750, "7576bee7",
                    0x0800F726, 0x08010210, 0x0800D66C, 0x20000ACC),
    "it30prof": _it(0x0801D186, 0x0802145C, 0x0801D062, "7476bfe7",
                    0x0800FA92, 0x08010B80, 0x0800D9F8, 0x20000AC0),
    "it30proo": _it(0x0801CE30, 0x0802126C, 0x0801CD0C, "7476bee7",
                    0x0800FA72, 0x0801055C, 0x0800DA20, 0x20000B08),
    "it30prol": _it(0x0801CD5E, 0x08020FEC, 0x0801CC30, "8bf8194084e7",
                    0x0800F95E, 0x08010448, 0x0800D8E0, 0x20000B10),
}


# Native expiration of an unsent preloaded strobe. The routine flushes
# the FIFO and restores normal packet length; zeroing its flag alone
# would leave a live D5 armed in the peripheral.
EXPIRE = {
    "v480n": 0x08017818, "v480f": 0x080183AC, "v1midf": 0x08018140, "v480o": 0x0801789C, "v1midn": 0x080175AC,
    "it30pron": 0x0801B90C, "it30prof": 0x0801C1E0, "it30proo": 0x0801BEB8, "it30prol": 0x0801BD2C,
    "v100n": 0x0801761C, "v100f": 0x08018228, "v100o": 0x0801772C,
}


RECHECK = {
    "v480c": (0x0800AC1A, "34480069"),
    "it30proc": (0x0800DB62, "34480069"),
    "v100c": (0x0800ABD4, "35480068"),
}


# lv_tick_get literal (the millisecond word follows its one-byte guard).
PANEL_CLOCKS = {
    "v480c": 0x20000B58, "v480s": 0x20000B5C, "v480n": 0x20000B1C,
    "v480f": 0x20000B0C, "v480o": 0x20000B54, "v1midn": 0x20000B1C,
    "v1mids": 0x20000B5C, "v1midf": 0x20000B0C,
}


# Continuation after the native TCM setting check, head register,
# local compensation (separate from group A), and TCM enable byte.
LOCAL_METER = {
    "v100s": (0x0801EF84, 0x200005A3, 0x2000053C, 0x20001342),
    "v100c": (0x0801ED2C, 0x200005A1, 0x2000053A, 0x2000133F),
    "v100n": (0x0801E43C, 0x20000563, 0x200004FB, 0x20001302),
    "v100f": (0x0801EDE4, 0x20000553, 0x200004EB, 0x200012F2),
    "v100o": (0x0801E358, 0x2000059E, 0x20000535, 0x2000133D),
    "it30pros": (0x080222B0, 0x20000610, 0x200005A8, 0x20000F1A),
    "it30proc": (0x080222AC, 0x2000060E, 0x200005A6, 0x20000F17),
    "it30pron": (0x0802178C, 0x200005CA, 0x20000561, 0x20000ED6),
    "it30prof": (0x0802201C, 0x200005C2, 0x20000559, 0x20000ECA),
    "it30proo": (0x08021E28, 0x20000609, 0x2000059F, 0x20000F12),
    "it30prol": (0x08021BAC, 0x20000612, 0x200005AB, 0x20000F1A),
    "v480c": (0x0801F4A8, 0x200005FD, 0x20000596, 0x200013B7),
    "v480s": (0x0801F4D0, 0x200005FB, 0x20000594, 0x200013BA),
    "v1mids": (0x0801F1A8, 0x200005FB, 0x20000594, 0x200013B9),
    "v480n": (0x0801E914, 0x200005BB, 0x20000553, 0x2000137A),
    "v480f": (0x0801F1F8, 0x200005AB, 0x20000543, 0x2000136A),
    "v1midf": (0x0801EF30, 0x200005AB, 0x20000543, 0x20001369),
    "v480o": (0x0801E688, 0x200005F5, 0x2000058D, 0x200013B2),
    "v1midn": (0x0801E608, 0x200005BB, 0x20000553, 0x20001379),
}


def contact_route(did):
    """Return the CBZ digital/analogue fork and the first busy compare.

    Use the sampled flag only within the current interrupt. Never write a
    synthetic identification or change the level remembered by the parser.
    """
    s = COMPACT.get(did) or SITES[did]
    alternate = did[-1] in "fol"
    if did.startswith("v100") or did.startswith("v1mid"):
        offset = 0x2E if did == "v100c" else 0x2A
        span = 0x3C
    else:
        offset = 0x30 if did.endswith("o") else 0x2E
        span = 0x32 if did.endswith("c") else 0x2C
    site = s.contact + offset
    signature = bytes([span * 4 + 1 + int(alternate), 0xB1, 0, 0x28 + int(alternate)])
    return site, signature, site + 4 + span, int(alternate)


def emit_factory_reset(a, state_addr: int, *, docked_mount: bool = False) -> None:
    """Retire the ordinary shutter round and local TCM using zero in r1.

    Fixed shoes preserve byte 11 (the native decoder owns it on V100 C/N).
    The dock owns byte 11 as part of its round. Byte 15 is outside the reset
    on both layouts. The caller supplies its native address and return path.
    """
    a.ldr_lit(0, state_addr)
    for offset in (0, 4):
        a.str_i(1, 0, offset)
    if docked_mount:
        a.str_i(1, 0, 8)
    else:
        a.strh_i(1, 0, 8)
        a.strb_i(1, 0, 10)
    a.strh_i(1, 0, 12)
    a.strb_i(1, 0, 14)


def patches(did, base, gr):
    from .cm4_proii import t32_bl, t32_bw
    from .shutter_code import MODULES

    s = COMPACT[did] if did in COMPACT else SITES[did]
    entries, digest, raw = MODULES[did, bool(gr)]
    expected = {"shot_packet", "shot_done", "shot_contact", "shot_tcm"}
    if not (did.startswith("it30") and gr):
        expected.update(("shot_route", "shot_input"))
    if did in RECHECK:
        expected.add("shot_pin")
    if (len(raw) > s.limit - s.start or not raw or hashlib.sha256(raw).hexdigest() != digest
            or set(entries) != expected
            or any(addr & 1 or not s.start <= addr < s.start + len(raw) for addr in entries.values())):
        raise ValueError(f"Invalid camera dispatcher for {did}")
    yield s.start - base, b"\xff" * len(raw), raw, "Shutter dispatch"
    convert = LOCAL_METER[did][0] - 6
    yield (convert - base, bytes.fromhex("002808bf"), t32_bw(convert, entries["shot_tcm"]),
           "Use only the last local main for TCM")
    if "shot_route" in entries:
        site, signature, *_ = contact_route(did)
        yield site - base, signature, t32_bw(site, entries["shot_route"]), "Manual contact route"
    if did in RECHECK:
        site, signature = RECHECK[did]
        yield site - base, bytes.fromhex(signature), t32_bl(site, entries["shot_pin"]), "Latched contact sample"
    for address, original, name in (
        (s.accepted, s.original, "shot_packet"), (s.done, None, "shot_done"), (s.edge, s.contact, "shot_contact"),
    ):
        before = bytes.fromhex(s.exit_bytes) if original is None else t32_bl(address, original)
        branch = t32_bw if original is None else t32_bl
        yield (address - base, before, branch(address, entries[name]) + b"\x00\xbf" * ((len(before) - 4) // 2),
               f"Shutter {name}")


@dataclass(frozen=True)
class Trigger:
    parser: int
    parser_head: str
    fire: int
    fire_head: str
    start: int
    limit: int
    state: int


def _x3(parser, fire, c=False):
    # Split the interrupt and menu code between the tail of the TTL
    # page and the space after the last selector veneer.
    return Trigger(parser, "2de9f84f" if c else "2de9f05f", fire, "2de9f041",
                   0x080F2D30, 0x080F3000, 0x2005FC60)


def _pro(parser, fire, head="70b5544a"):
    return Trigger(parser, "00222de9f047", fire, head, 0x081E5000, 0x081E6000, 0x201831A0)


TRIGGERS = {
    "x3s": _x3(0x08012D28, 0x0800926C),
    "x3c": _x3(0x08012D8C, 0x0800923C, True),
    "x3n": _x3(0x08012D28, 0x0800926C),
    "x3f": _x3(0x08012D28, 0x0800926C),
    "x3o": _x3(0x08012CE8, 0x0800923C),
    "x3l": _x3(0x08012D7C, 0x080092B4),
    "x3pro": _pro(0x08025F84, 0x0802539C, "70b54e4a"),
    "x3pros": _pro(0x08025F30, 0x08025340),
    "x3pron": _pro(0x08025F44, 0x08025350, "70b5554a"),
    "x3prof": _pro(0x08025F28, 0x08025338),
    "x3proo": _pro(0x08025F48, 0x08025358),
}


# Existing Legacy Hot Shoe and SHOOT settings. X3 Pro uses a shared field
# dispatcher. The other boards have two separate LVGL events.
CHOICES = {
    "x3s": (0x08025D8C, 0x0801A0B0), "x3n": (0x08025D8C, 0x0801A0B0),
    "x3f": (0x08025D8C, 0x0801A0B0), "x3c": (0x08025EA4, 0x0801A1C8),
    "x3o": (0x08025D48, 0x0801A06C), "x3l": (0x08025DEC, 0x0801A104),
    "x3pro": (0x08080AD8, 0), "x3pros": (0x0807E4B0, 0), "x3pron": (0x0807E670, 0),
    "x3prof": (0x0807E390, 0), "x3proo": (0x0807E3F4, 0),
}
SMALL_CONTACT = 0x080EDC00


def trigger_regions(did):
    from .cm4_proii import t32_bw, t32_bl
    from .shutter_code import TRIGGER_MODULES

    s = TRIGGERS[did]
    entries, digest, raw, menu = TRIGGER_MODULES[did]
    setter, shoot = CHOICES[did]
    manual = s.start if not shoot else SMALL_CONTACT
    names = {"shot_receive", "shot_edge", "shot_select"}
    if shoot:
        names.add("shot_shoot")
    def valid(addr):
        return (s.start <= addr < s.start + len(raw) or manual <= addr < manual + len(menu)) and not addr & 1
    if (not 0 < len(raw) <= s.limit - s.start or hashlib.sha256(raw+menu).hexdigest() != digest
            or set(entries) != names or bool(shoot) != bool(menu) or len(menu) > 1024
            or not all(map(valid, entries.values()))):
        raise ValueError(f"Invalid trigger dispatcher for {did}")
    yield s.start, b"\xff" * len(raw), raw, "Camera trigger"
    if shoot:
        yield manual, b"\xff" * len(menu), menu, "Manual input and menu"
        yield shoot, bytes.fromhex("70b5017a"), t32_bw(shoot, entries["shot_shoot"]), "Legacy SHOOT lock"
        at = setter + 0x38
        yield at, bytes.fromhex("08700022"), t32_bl(at, entries["shot_select"]), "Legacy application mode"
    else:
        head = "102913d8" if did == "x3pro" else "13290dd8"
        yield setter, bytes.fromhex(head), t32_bw(setter, entries["shot_select"]), "Legacy selector"
    for site, before, fn in ((s.parser, s.parser_head, "shot_receive"), (s.fire, s.fire_head, "shot_edge")):
        code = t32_bw(site, entries[fn]) + b"\x00\xbf" * (len(before) // 4 - 2)
        yield site, bytes.fromhex(before), code, fn
