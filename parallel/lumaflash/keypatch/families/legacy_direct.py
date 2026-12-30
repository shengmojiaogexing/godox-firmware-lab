"""Direct EV adapters for receivers with a stock A9 group dispatcher."""

from __future__ import annotations

from dataclasses import dataclass

from native_ttl_rx import t16_bl
from trigger_native_ttl import _T1Asm


@dataclass(frozen=True)
class Receiver:
    call: int
    handler: int
    # First shared code after the stock match, displaced instructions.
    accepted: int
    old: str
    duplicate: int
    keep: int
    # RAM offsets of the group, current TTL slot, profile and a byte
    # of zero-initialized padding (outside the persistent settings).
    group: int
    energy: int
    profile: int
    saved: int


RECEIVERS = {
    "x1rc": Receiver(0x08006576, 0x08006CF8, 0x08006D1C, "934d0223",
                     0x0800850C, 0x080084EC, 0x116, 0x123, 0x134, 0x135),
    "x1rn": Receiver(0x08006904, 0x08006D94, 0x08006DB2, "1846c04b",
                     0x080087A8, 0x08008788, 0x119, 0x128, 0x133, 0x121),
    "x1rs": Receiver(0x08006766, 0x08006BD4, 0x08006BF2, "01260220",
                     0x08008124, 0x08008104, 0x11B, 0x132, 0x136, 0x11D),
    "xr": Receiver(0x080098F2, 0x0800A1FC, 0x0800A224, "f84cfa48",
                   0x0800FC52, 0x0800FBBE, 0xC5, 0x99, 0xAA, 0xAB),
    "xrs": Receiver(0x08008E8C, 0x08009328, 0x08009348, "c14dbd4c",
                    0x0800D8BE, 0x0800D82A, 0xBA, 0x8F, 0xA0, 0xA1),
    "v860iin_g3": Receiver(0x0800E6AC, 0x0800F35C, 0x0800F36E, "bd4fb039",
                           0x0800691E, 0x08006864, 0x434, 0x456, 0x4A0, 0x10BF),
}

DELAY32 = bytes.fromhex("401e80b2" + "00bf" * 11 + "0028f0d17047")


def _shared_tail(device, start):
    # Match each BL target as well as the instructions between calls.
    if device.startswith("x1r"):
        return DELAY32 * 2
    code = bytearray()
    if device == "v860iin_g3":
        for i in range(7):
            if i:
                code.extend((63, 0x22, 0x97 - 28 * (i - 1), 0x21, 3, 0x20))
            else:
                code.extend(bytes.fromhex("06210220"))
            code.extend(t16_bl(start + len(code), 0x0800640C))
        code.extend(bytes.fromhex("0020211a4919ff31e1310a78401c3243c0b20a708d28f4d370bd"))
    else:
        base = 0x0800DA16 if device == "xr" else 0x0800B8E6
        for data, off in (("012209212046", 58), ("012207212046", 180),
                          ("00212046", 220), ("01212046", 48), ("2046", 0),
                          ("2046", 10), ("0028fad12046", 24), ("2046", 34)):
            code.extend(bytes.fromhex(data))
            code.extend(t16_bl(start + len(code), base + off))
        code.extend(bytes.fromhex("0028fad13ebd"))
    return bytes(code)


def _tail(src, dst):
    # B.W T4 differs from BL in bit 14 of the second halfword.
    encoded = bytearray(t16_bl(src, dst))
    encoded[3] &= 0xBF
    return bytes(encoded)


def _g3_adapter(rx):
    # The panel already handles the shot window before this adapter.
    from native_ttl_rx import t16_b
    a = _T1Asm(rx.duplicate)
    a.raw(t16_b(a.pc(), rx.keep))
    a.ldr_lit(4, 0x20000000 + rx.profile)
    a.ldr_lit(6, 0x20000000 + rx.saved)
    a.cmp_imm(1, 0xC0)
    a.bcc("beq", "clear")
    a.cmp_imm(1, 0xB9)
    a.bcc("bne", "check")
    a.ldrb_imm(5, 6)
    a.cmp_imm(5, 0)
    a.bcc("beq", "done")
    a.adds_imm8(5, 1)
    a.strb_imm(5, 4)
    a.label("clear")
    a.movs(5, 0)
    a.strb_imm(5, 6)
    a.label("check")
    a.cmp_imm(1, 0xE5)
    a.bcc("bne", "done")
    a.cmp_imm(0, 80)
    a.bcc("beq", "done")
    a.ldrb_imm(5, 4)
    a.subs_imm8(5, 1)
    a.bcc("beq", "keep")
    a.strb_imm(5, 6)
    a.label("keep")
    a.movs(7, 1)
    a.strb_imm(7, 4)
    a.movs(1, 0xB9)
    a.label("done")
    a.ldr_lit(7, 0x20000402)
    a.subs_imm8(1, 0xB0)
    a.bx_lr()
    return a.finish()[0]


# The three adjacent delay routines have no literal loads or escaping
# branches. Use a fourth identical entry and preserve every direct BL at
# its original width. No delay loop or synchronization interval is tuned.
_WAIT = {"x1rc": 0x08007A2C, "x1rn": 0x08008888, "x1rs": 0x0800817A}


# XR boards have two more duplicate functions, a GPIO bit writer and
# a delay. Both are entered with B.W and remain available at their old
# entry points. The short bodies use the same registers and logic as X1R.
_GPIO = bytes.fromhex("10b5074c00f01f0301229a4004eb10400129016802d09143016010bd1143fbe700100240")
_SPLIT = {
    "xr": (0x0800DE84, 0x0800E038, 0x0800E058),
    "xrs": (0x0800BCF8, 0x0800BEAC, 0x08009B84),
}


def _receiver(device, rx):
    # A single volatile byte. The top bit marks an open B3 window, the
    # low bits hold the original profile plus one only after directed E5.
    # Repeated direct values never overwrite the original profile.
    key = 3 if device == "x1rn" else 1
    group = 3 if device == "x1rc" else 4 if device == "xr" else 0
    adj = 0xB0 if device == "x1rs" else 0
    ptr, tmp, aux = {"x1rc": (5, 4, 3), "xr": (5, 7, 0), "xrs": (4, 7, 6)}.get(device, (4, 6, 0))
    base = {"x1rc": 0x132, "xr": 0xA8, "xrs": 0x8A}.get(device, min(rx.profile, rx.saved))
    split = device in _SPLIT
    a = _T1Asm(rx.duplicate if split else rx.keep)
    if split:
        gpio, delay, keep = _SPLIT[device]
        a.raw(_tail(a.pc(), rx.keep))
        helpers = {}
    a.label("entry")
    a.ldr_lit(ptr, 0x20000000 + base)
    a.ldrb_imm(tmp, ptr, rx.saved - base)
    for op, label in ((0xC0, "reset"), (0xB4, "close"), (0xB3, "restore")):
        a.cmp_imm(key, op - adj)
        a.bcc("beq", "restore" if split else label)
    a.cmp_imm(key, 0xB9 - adj)
    a.bcc("bne", "direct")
    a.cmp_imm(tmp, 128)
    a.bcc("beq", "done")
    a.bcc("blo", "restore")
    a.movs(key, 0xE5 - adj)  # unused case in the native switch
    a.b("done")

    a.label("restore")
    if split:
        a.raw(_tail(a.pc(), gpio + 4))
        main, a = a, _T1Asm(gpio)
        a.raw(_tail(gpio, gpio - len(_GPIO)))
    a.lsls(tmp, tmp, 25)
    a.lsrs(tmp, tmp, 25)
    if split:
        a.cmp_imm(key, 0xB4)
        a.bcc("beq", "return")
        a.cmp_imm(tmp, 0)
    a.bcc("beq", "reset")
    a.subs_imm8(tmp, 1)
    a.strb_imm(tmp, ptr, rx.profile - base)
    if split:
        a.label("reset")
        a.movs(tmp, 0)
        a.cmp_imm(key, 0xB3)
        a.bcc("bne", "return")
        a.movs(tmp, 128)
        a.label("return")
        helpers["store"] = a, _GPIO
        a = main
    else:
        a.label("reset")
        a.movs(tmp, 0)
        a.cmp_imm(key, 0xB3 - adj)
        a.bcc("bne", "store")
        a.movs(tmp, 128)
        a.b("store")
        a.label("close")
        a.lsls(tmp, tmp, 25)
        a.lsrs(tmp, tmp, 25)
    a.label("store")
    a.strb_imm(tmp, ptr, rx.saved - base)
    a.b("done")

    a.label("direct")
    a.cmp_imm(key, 0xE5 - adj)
    a.bcc("bne", "done")
    a.cmp_imm(group, 80)
    a.bcc("beq", "done")
    if split:
        a.raw(_tail(a.pc(), delay + 4))
        a = _T1Asm(delay)
        a.raw(_tail(delay, keep))
    a.lsls(aux, tmp, 25)
    a.bcc("bne", "borrowed")
    a.ldrb_imm(aux, ptr, rx.profile - base)
    a.adds_imm8(aux, 1)
    a.adds_reg(tmp, tmp, aux)
    a.strb_imm(tmp, ptr, rx.saved - base)
    a.label("borrowed")
    a.movs(aux, 1)
    a.strb_imm(aux, ptr, rx.profile - base)
    a.movs(key, 0xB9 - adj)
    if split:
        helpers["done"] = a, DELAY32
        a = main
    a.label("done")
    if device == "x1rc":
        a.movs(3, 2)
    elif device == "x1rn":
        a.mov(0, 3)
        a.mov(3, 4)
        a.adds_imm8(3, 8)
    elif device == "xr":
        a.mov(4, ptr)
        a.ldr_lit(0, 0x200001E8)
    elif device == "xrs":
        a.mov(5, ptr)
        a.ldr_lit(4, 0x200000E2)
    else:
        a.raw(bytes.fromhex(rx.old))
    if device == "xr":
        a.raw(_tail(a.pc(), rx.accepted + 4))
    else:
        a.bx_lr()
    blob, labels = a.finish()
    if split:
        for target, (helper, old) in helpers.items():
            helper.raw(_tail(helper.pc(), labels[target]))
            code = helper.finish()[0]
            if len(code) > len(old):
                raise ValueError(f"{device} {target} {len(code)} > {len(old)}")
            yield helper.base, old, code.ljust(len(old), bytes(1)), "Frame-local TTL helper"
        old = _shared_tail(device, rx.duplicate)
    else:
        old = DELAY32 * 3
    if len(blob) > len(old):
        raise ValueError(f"{device} receiver {len(blob)} > {len(old)}")
    yield a.base, old, blob.ljust(len(old), bytes(1)), "Frame-local TTL selection"
    branch = _tail if device == "xr" else t16_bl
    yield rx.accepted, bytes.fromhex(rx.old), branch(rx.accepted, labels["entry"]), "Addressed TTL"


_CALLS = {
    "x1rc": (
        (0x080031A8, 0x08003658, 0x08003786, 0x080037BA, 0x08007190, 0x08007B62,),
        (0x080064D6, 0x080064DC, 0x080064F6, 0x08006510, 0x0800652A, 0x08006544, 0x0800679C,
         0x080067B6, 0x080067F8, 0x08006812, 0x08006852, 0x0800686C, 0x08008272, 0x0800829E,
         0x080082B8,),
        (0x0800638C,),
    ),
    "x1rn": (
        (0x08003184, 0x08003674, 0x080037A2, 0x080037D6, 0x08006664, 0x08006684, 0x080067B6,
         0x08006EAE, 0x08006F00, 0x08007338, 0x080073B8, 0x080073C2, 0x080073CC, 0x08008468,
         0x08008472, 0x0800847C, 0x08008486, 0x0800859E,),
        (0x0800821A, 0x08008232, 0x0800825C, 0x08008546, 0x0800855A, 0x08008580,),
        (0x080065A6,),
    ),
    "x1rs": (
        (0x08003184, 0x08003634, 0x08003762, 0x08003796, 0x08006676, 0x08006CE6, 0x08006F98,
         0x08007174, 0x08007EE2, 0x08007EEC, 0x08007EFE, 0x08007F66,),
        (0x08006570,),
        (0x08007D86, 0x08007D92, 0x08007DD0, 0x08008902, 0x0800891A, 0x0800892A, 0x0800893A,
         0x0800894A, 0x08008960, 0x0800897A, 0x0800898A, 0x0800899A, 0x080089AC, 0x080089BA,
         0x080089D4, 0x080089E4, 0x080089F4,),
    ),
}


def _x1r_patches(device, rx):
    keep = _WAIT[device]
    for i, sites in enumerate(_CALLS[device]):
        for site in sites:
            yield site, t16_bl(site, rx.keep + 32 * i), t16_bl(site, keep), "Shared receiver wait"
    yield from _receiver(device, rx)


def receiver_patches(device):
    rx = RECEIVERS[device]
    if device in _WAIT:
        yield from _x1r_patches(device, rx)
        return
    if device == "v860iin_g3":
        space = _shared_tail(device, rx.duplicate)
        blob = _g3_adapter(rx)
        if len(blob) > len(space):
            raise ValueError(f"{device} Direct EV adapter too large: {len(blob)}/{len(space)}")
        yield rx.duplicate, space, blob.ljust(len(space), bytes(1)), "Restore native profile on the next B9"
        yield rx.accepted, bytes.fromhex(rx.old), t16_bl(rx.accepted, rx.duplicate + 2), "Addressed TTL"
        return
    yield from _receiver(device, rx)
    if device == "xr":
        # Keep the actual group over the BL at A212.
        yield 0x0800A202, bytes.fromhex("8646"), bytes.fromhex("0446"), "XR 保存 A9 分组"
        yield 0x0800A218, bytes.fromhex("bef1500f"), bytes.fromhex("a646502c"), "XR 恢复 A9 分组"


def verify_receiver(device, base, data):
    """Run the ISR's real BL and the complete C0/B9 handlers, including groups."""
    from unicorn import UC_ARCH_ARM, UC_MODE_MCLASS, UC_MODE_THUMB, Uc
    from unicorn.arm_const import (
        UC_ARM_REG_PC,
        UC_ARM_REG_R0,
        UC_ARM_REG_R1,
        UC_ARM_REG_R2,
        UC_ARM_REG_SP,
    )

    rx = RECEIVERS[device]
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    u.mem_map(0x08000000, 0x40000)
    if device.startswith("x1r"):
        u.mem_map(0x08080000, 0x1000)
    u.mem_write(base, data)
    ram, sp = 0x20000000, 0x2000F000
    u.mem_map(ram, 0x10000)
    status = []

    def prop(g, k, v):
        for reg, val in (
            (UC_ARM_REG_R0, g),
            (UC_ARM_REG_R1, k),
            (UC_ARM_REG_R2, v),
            (UC_ARM_REG_SP, sp),
        ):
            u.reg_write(reg, val)
        u.emu_start(rx.call | 1, rx.call + 4, count=1000)
        status.append(u.reg_read(UC_ARM_REG_PC) == rx.call + 4 and u.reg_read(UC_ARM_REG_SP) == sp)

    bridge = device != "v860iin_g3"
    for index in range(16) if bridge else range(1, 6):
        g = (index + 10) % 16 if bridge else index + 9
        e = ram + rx.energy + (0 if bridge else index)
        u.mem_write(ram + rx.group, bytes([index]))
        prop(0x50, 0xC0, 3)
        prop(g, 0xB9, 0x99)
        for k in range(0xE0, 0xE6):
            prop(0x50, k, 0x1F)
        prop((g + 1) % 16, 0xE5, 0xC0)
        status.append(u.mem_read(e, 1)[0] == 0x99 and u.mem_read(ram + rx.profile, 1)[0] == 3)
        for value in (0, 0x58, 0x70, 0xA0, 0xC0, 0xFF):
            prop(g, 0xE5, value)
            status.append(u.mem_read(e, 1)[0] == value and u.mem_read(ram + rx.profile, 1)[0] == 1)
        prop((g + 1) % 16, 0xC0, 1)
        prop(0x50, 0xE5, 31)
        prop(g, 0xB9, 0x47)
        status.append(u.mem_read(e, 1)[0] == 0x47 and u.mem_read(ram + rx.profile, 1)[0] == 3)
    return (all(status), f"{device} Direct EV 分组、预闪掩码、全字节能量和标准 C0/B9")


@dataclass(frozen=True)
class Master:
    sender: int
    proto: int
    sites: tuple[tuple[int, ...], tuple[int, ...]]
    offsets: tuple[int, int]


MASTERS = {
    "x1tf": Master(
        0x08009CA4,
        0x40,
        (
            (0x0800B096, 0x0800B0B2, 0x0800B0CE, 0x0800B0F8, 0x0800B14C),
            (0x0800B1B0, 0x0800B1D2, 0x0800B200, 0x0800B230, 0x0800B282),
        ),
        (10, 0),
    ),
    "x1to": Master(
        0x0800A0BC,
        0x50,
        (
            (0x0800AE18, 0x0800AE34, 0x0800AE50, 0x0800AE7A, 0x0800AEC6),
            (0x0800AF38, 0x0800AF5A, 0x0800AF88, 0x0800AFB8, 0x0800B02E),
        ),
        (7, 3),
    ),
    "v860iin_g3": Master(0x0800E5B0, 0x30, ((0x08010970, 0x080109A2, 0x080109D4), ()), (58, 68)),
}


def _master_code(base, master, divide):
    """Emit E0, original B9, then linear E5. Preserve shared manual and ALL calls."""
    a = _T1Asm(base)
    a.label("hss")
    a.movs(3, master.proto | 1)
    a.b("start")
    a.label("normal")
    a.movs(3, master.proto)
    a.label("start")
    a.push(0x170)
    a.cmp_imm(1, 0xB9)
    a.bcc("bne", "pass")
    a.cmp_imm(0, 0x50)
    a.bcc("beq", "pass")
    if master.proto != 0x30:
        a.cmp_imm(2, 0xFF)  # X1T disabled-group sentinel
        a.bcc("beq", "pass")
    a.mov(4, 0)
    a.mov(5, 2)
    a.mov(6, 3)
    a.movs(0, 0x50)
    a.movs(1, 0xE0)
    a.mov(2, 6)
    a.bl(master.sender)
    a.mov(0, 4)
    a.movs(1, 0xB9)
    a.mov(2, 5)
    a.bl(master.sender)

    # E5 = 112 + round((B9 - offset) * 8 / units_per_stop).
    # Fold the base into the numerator to keep division unsigned.
    a.cmp_imm(6, master.proto)
    a.bcc("beq", "normal_value")
    if master.proto == 0x30:
        a.adds_imm8(5, 128)
        a.uxtb(5, 5)
        a.subs_imm8(5, 10)
    else:
        a.adds_imm8(5, master.offsets[0] - master.offsets[1])
    a.label("normal_value")
    if master.proto == 0x30:
        a.adds_imm8(5, 110)
        a.lsls(0, 5, 1)
        a.movs(1, 3)
        a.adds_imm8(0, 1)
    else:
        a.adds_imm8(5, 140 - master.offsets[0])
        a.lsls(0, 5, 2)
        a.movs(1, 5)
        a.adds_imm8(0, 2)
    a.bl(divide)
    if master.proto != 0x30:
        a.cmp_imm(0, 255)
        a.bcc("bls", "ready")
        a.movs(0, 255)
    a.label("ready")
    a.mov(2, 0)
    a.mov(0, 4)
    a.movs(1, 0xE5)
    a.label("pass")
    a.bl(master.sender)
    a.pop(0x170)
    return a.finish()


def _redirect_tx(master, labels):
    for mode, sites in zip(("normal", "hss"), master.sites):
        for site in sites:
            yield (
                site,
                t16_bl(site, master.sender),
                t16_bl(site, labels[mode]),
                f"TTL {mode} B9 + E5",
            )


def extend_x1t(device, base, display, divide):
    """The compact edit-screen switch ends in an unconditional branch."""
    master = MASTERS[device]
    code, labels = _master_code(base + len(display), master, divide)
    display += code
    return list(_redirect_tx(master, labels))


_G3_START, _G3_END = 0x08010BF8, 0x08010C96


def _g3_loop(tx):
    """Fold the three identical A/B/C blocks, leaving room for both TX paths."""
    from native_ttl_rx import t16_b

    a = _T1Asm(_G3_START)
    a.movs(4, 0)
    a.ldr_lit(5, 0x20000403)  # mode, manual at +11
    a.ldr_lit(6, 0x2000042A)  # group compensation
    a.ldr_lit(7, 0x20000446)  # enabled, raw B0 at +17
    a.label("group")
    a.ldrb_imm(0, 7, 0)
    a.cmp_imm(0, 0)
    a.bcc("beq", "next")
    a.ldrb_imm(0, 5, 0)
    a.cmp_imm(0, 0)
    a.bcc("beq", "ttl")
    a.cmp_imm(0, 1)
    a.bcc("bne", "next")
    a.ldrb_imm(0, 5, 11)
    a.bl(0x0800F2AC)
    a.mov(2, 0)
    a.movs(1, 0xBC)
    a.b("send")
    a.label("ttl")
    a.ldrb_imm(1, 6, 0)
    a.ldrb_imm(0, 7, 17)
    a.bl(0x0800370C)
    a.uxtb(2, 0)
    a.movs(1, 0xB9)
    a.label("send")
    a.mov(0, 4)
    a.bl(tx)
    a.label("next")
    for r in (4, 5, 6, 7):
        a.adds_imm8(r, 1)
    a.cmp_imm(4, 3)
    a.bcc("blo", "group")
    a.raw(t16_b(a.pc(), _G3_END))
    return a.finish()[0]


def g3_master_patches(original):
    import hashlib

    master = MASTERS["v860iin_g3"]
    address = _G3_START + len(_g3_loop(master.sender))
    code, labels = _master_code(address, master, 0x080030F0)
    blob = _g3_loop(labels["hss"]) + code
    room = _G3_END - _G3_START
    if len(blob) > room:
        raise ValueError(f"V860II TX size {len(blob)} > {room}")
    # The static verifier can also run without a local vendor image.
    old = original[_G3_START - 0x08003000 : _G3_END - 0x08003000] if original else bytes(room)
    if (
        original
        and hashlib.sha256(old).hexdigest()
        != "35770407db9784ad90be95987ac895763d48f7926fdc317149443c1d1bd449c3"
    ):
        raise ValueError("V860II HSS group handler mismatch")
    yield _G3_START, old, blob + b"\x00\xbf" * ((room - len(blob)) // 2), "HSS A/B/C + Direct EV"
    yield from _redirect_tx(master, labels)
    # Same ISO and signed-underflow corrections as the other N masters.
    for site, before, after in (
        (0x080036D6, "10d8", "00bf"),
        (0x0800372E, "0ad8", "00bf"),
        (0x080036DC, "4906090e", "490000bf"),
        (0x08003734, "5206120e", "520000bf"),
        (0x0800373C, "03d3", "03db"),
    ):
        yield site, bytes.fromhex(before), bytes.fromhex(after), "N TTL 高感与有符号下限"


def verify_master(device, payload):
    """Run every combined B9/BC site, not just a stand-alone formula."""
    from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_MCLASS, UC_MODE_THUMB, Uc
    from unicorn.arm_const import (
        UC_ARM_REG_LR,
        UC_ARM_REG_PC,
        UC_ARM_REG_R0,
        UC_ARM_REG_R1,
        UC_ARM_REG_R2,
        UC_ARM_REG_SP,
    )

    master = MASTERS[device]
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    u.mem_map(0x08000000, 0x20000)
    u.mem_write(0x08003000, payload)
    u.mem_map(0x20000000, 0x10000)
    sp = 0x2000F000
    events = []

    def capture(cpu, pc, size, ctx):
        events.append(tuple(cpu.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)))
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR) | 1)

    def run(start, stop, *args):
        u.reg_write(UC_ARM_REG_SP, sp)
        for r, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2), args):
            u.reg_write(r, v)
        events.clear()
        u.emu_start(start | 1, stop, count=10000)
        return u.reg_read(UC_ARM_REG_PC) == stop and u.reg_read(UC_ARM_REG_SP) == sp

    def expected(g, b9, hss):
        if master.proto == 0x30:
            delta = ((b9 ^ 128) - 68) if hss else b9 - 58
            eff = 112 + (delta * 2 + 1) // 3
        else:
            eff = min(255, 112 + ((b9 - master.offsets[hss]) * 4 + 2) // 5)
        return [(80, 0xE0, master.proto | hss), (g, 0xB9, b9), (g, 0xE5, eff)]

    u.hook_add(UC_HOOK_CODE, capture, begin=master.sender, end=master.sender)
    ok = True
    for hss, sites in enumerate(master.sites):
        for grp, va in enumerate(sites):
            for g, k, v in ((80, 0xB9, 0x80), (grp, 0xBC, 0x64), (grp, 0xB1, 0xFF)):
                ok &= run(va, va + 4, g, k, v) and events == [(g, k, v)]
            for v in (0, 7, 10, 58, 80, 0x88, 0xB0, 0xC0, 0xFE, 0xFF):
                direct = master.proto == 0x30 or v != 255
                want = expected(grp, v, hss) if direct else [(grp, 0xB9, v)]
                ok &= run(va, va + 4, grp, 0xB9, v) and events == want
    if device == "v860iin_g3":
        # Exercise the real HSS conversion with active, manual and muted groups.
        u.mem_write(0x20000403, bytes([0, 1, 0]))
        u.mem_write(0x2000040E, bytes([0, 10, 0]))
        u.mem_write(0x2000042A, bytes([19] * 3))
        u.mem_write(0x20000446, bytes([1, 1, 1]))
        u.mem_write(0x2000045F, bytes([30]))
        u.mem_write(0x20000457, bytes([80, 90, 100]))
        for iso in (90, 96, 100):
            u.mem_write(0x2000045C, bytes([iso]))
            adjustment = 2 * (96 - iso)
            want = expected(0, (80 + adjustment + 254 - 56) & 255, 1)
            ok &= run(_G3_START, _G3_END) and events[:3] == want
            ok &= len(events) == 7 and events[3][:2] == (1, 0xBC)
            ok &= events[4:] == expected(2, (100 + adjustment + 254 - 56) & 255, 1)
        u.mem_write(0x20000446, bytes(3))
        ok &= run(_G3_START, _G3_END) and not events
    return (ok, f"{device} 主控 Direct EV，标准 B9、8 units/EV、手动组、广播和静音")
