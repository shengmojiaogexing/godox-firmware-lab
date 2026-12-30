"""Direct EV on Pro II lights with separate normal and HSS TTL tables.

Both RF dispatchers check the group before these tails. Only a directed
E5 selects the linear scale. Each layout supplies the native energy load
and its bounded 101-entry table lookup, leaving head selection in ROM.
"""

from __future__ import annotations

import native_ttl_rx as nttl_rx

# Reserved, boot-cleared bytes following the four telemetry bytes.
# +4 is reserved for the Shoot setting on other M4 boards.
WINDOW = 4
DIRECT_ACTIVE = 6
DIRECT_BRAND = 7


def check_manual_meter(a, mode, conflict):
    """A directed reading while set to M can mean the TTL B1 was lost.

    Run before filtering extensions on a standard-only receiver. Retain
    the conflict across an N prefix's B3. A fresh B1 or BC resolves the
    ambiguity. B4 consumes any remaining conflict without changing M.
    """
    a.cmp_i(1, 0xB1)
    a.bcc16("eq", "meter_reset")
    a.cmp_i(1, 0xBC)
    a.bcc16("eq", "meter_reset")
    a.cmp_i(0, 80)  # a broadcast B9 can set preflash power
    a.bcc16("eq", "meter_checked")
    a.cmp_i(1, 0xB9)
    a.bcc16("eq", "meter_key")
    a.cmp_i(1, 0xE5)
    a.bcc16("ne", "meter_checked")
    # After B4, an accepted E5 will reopen the bank with its own
    # sample, while a standard-only receiver must ignore the extension.
    a.ldrb_i(3, 4, 8)  # both receiver layouts put PHASE at +8
    a.cmp_i(3, 2)
    a.bcc16("eq", "meter_checked")
    a.label("meter_key")
    a.ldr_lit(3, mode)
    a.ldrb_i(3, 3)
    a.subs_i(3, 1)
    a.lsls_i(3, 3, 30)
    a.bcc16("ne", "meter_checked")
    a.movs(3, 1)
    a.b16("meter_store")
    a.label("meter_reset")
    a.movs(3, 0)
    a.label("meter_store")
    a.ldr_lit(5, conflict)
    a.strb_i(3, 5)
    a.label("meter_checked")

# (energy load, start of lookup) for normal and high-speed sync.
SITES = {
    "ad200proii_mask": ((0x0800CFCC, 0x0800D00C), (0x0800D0A8, 0x0800D0EE)),
    "ad300proii": ((0x0800D546, 0x0800D586), (0x0800D64A, 0x0800D690)),
    "ad400proii": ((0x0800F30C, 0x0800F34C), (0x0800F3FC, 0x0800F442)),
    "ad600proii": ((0x0800F19E, 0x0800F1DE), (0x0800F29C, 0x0800F2E6)),
}


# Each normal B4=2 case stores 10 through r4 after checking sync. Include
# both RF dispatchers. The native background selector writes the width
# used by the shutter ISR. Its ADC input and output are both halfwords.
# (mode, ADC, width, selector, ((entry, expected bytes), ...))
PREPARE = {
    "ad200proii_mask": (0x04, 0x46, 0x4E, 0x0800FD80,
                        ((0x08016B7C, "84f800e0"), (0x08017C06, "84f800e0"))),
    "ad300proii": (0x9E, 0xE2, 0xEC, 0x0800FC3C,
                   ((0x080175FC, "84f80080"), (0x08018E92, "84f80080"))),
    "ad400proii": (0x2C, 0x74, 0x7E, 0x08011AFC,
                   ((0x08018A9C, "84f80090"), (0x0801A368, "0a202070"))),
    "ad600proii": (0xA3, 0xEA, 0xF4, 0x08011930,
                   ((0x0801853A, "84f80090"), (0x08019DD8, "0a202070"))),
}

# The directed BC handler stores the currently selected manual level
# here. On AD400 Pro II the byte precedes the mode rather than following it.
MANUAL_LEVEL = {"ad200proii_mask": 0x10, "ad300proii": 0x9F, "ad400proii": 0x02, "ad600proii": 0xA4}


# The radio selects a preloaded byte or a command packet independently of
# the exposure table. Both radios make the decision at B4 and at receive
# time. Preserve profile-1 conversion and any explicit C0.
RADIO = {
    "ad200proii_mask": ((0x08016EC4, "00780024", 4), (0x0801747C, "00240078", 4)),
    "ad300proii": ((0x0801792A, "00780024", 4), (0x0801830C, "00240078", 4)),
    "ad400proii": ((0x08018DB2, "00780024", 4), (0x08019788, "00780026", 6)),
    "ad600proii": ((0x0801885A, "00780024", 4), (0x08019230, "00240078", 4)),
}


# Last immediate setup before B4 compares r0 with each supported profile.
# Relocate the MOV (including LR on the small board) without disturbing
# the bank of live high registers at the native branch table.
ARM = {
    "ad200proii_mask": ((0x08016A44, "4ff00a0e"), (0x08017AA0, "4ff00a0e")),
    "ad300proii": ((0x080174D2, "4ff00a08"), (0x08018D56, "4ff00a08")),
    "ad400proii": ((0x08018970, "4ff00a09"), (0x0801A216, "4ff03208")),
    "ad600proii": ((0x0801840C, "4ff00a09"), (0x08019C86, "4ff03208")),
}


def emit_radio(a, device, state):
    """Select the real RF profile even during a directed E5 exposure."""
    def select():
        a.ldr_lit(1, state)
        a.ldrb_i(2, 1, DIRECT_ACTIVE)
        a.cmp_i(2, 0)
        a.raw(bytes.fromhex("18bf"))  # IT NE
        a.ldrb_i(0, 1, DIRECT_BRAND)

    for reg in dict.fromkeys(reg for _, _, reg in RADIO[device]):
        a.label(f"radio_{reg}")
        a.movs(reg, 0)
        if reg != RADIO[device][-1][2]:
            a.b16("radio_read")
    a.label("radio_read")
    a.ldrb_i(0, 0)
    a.push([1, 2, 3], lr=True)
    if device == "ad200proii_mask":
        # Both sites replace MOV.W LR, #10. Save the BL return on the
        # stack before restoring that value for the rest of the handler.
        a.b16("radio_profile")
        a.label("arm")
        a.push([1, 2, 3], lr=True)
        a.raw(bytes.fromhex(ARM[device][0][1]))
    a.label("radio_profile")
    select()
    a.pop([1, 2, 3], pc=True)
    if device != "ad200proii_mask":
        # These dispatchers can have live data in LR. Tail-branch both ways.
        for address, op in ARM[device]:
            a.label(f"arm_{address:x}")
            a.raw(bytes.fromhex(op))
            a.push([1, 2])
            select()
            a.pop([1, 2])
            a.b(address + 4)


def emit_prepare(a, device, manual_limit):
    """Run the normal selector before D5 can reuse the previous group's width."""
    mode, adc, width, poll, _ = PREPARE[device]
    manual = MANUAL_LEVEL[device]
    a.label("ttl_prepare")
    a.movs(0, 10)
    a.strb_i(0, 4)
    a.ldr_lit(0, 0x20000000 + mode)
    a.ldrb_i(1, 0)
    a.lsls_i(1, 1, 30)
    a.bcc16("mi", "prepared")  # Multi has its own pulse train
    # TTL leaves zero in r1. For M, never pass OFF to a power table.
    if manual >= mode:
        a.raw(bytes.fromhex("18bf"))  # IT NE
        a.ldrb_i(1, 0, manual - mode)
        a.adds_i(0, adc - mode)
    else:
        a.bcc16("eq", "read_adc")
        a.ldr_lit(0, 0x20000000 + manual)
        a.ldrb_i(1, 0)
        a.label("read_adc")
        a.ldr_lit(0, 0x20000000 + adc)
    a.cmp_i(1, manual_limit)
    a.bcc16("hi", "disarm")
    if device == "ad400proii":
        # The boot routine populates the revision's table pointers.
        a.ldr_lit(1, 0x20000158 + 0x28)
        a.ldr_i(1, 1)
        a.cmp_i(1, 0)
        a.bcc16("eq", "disarm")
    a.ldrh_i(1, 0)
    a.cmp_i(1, 0)
    a.bcc("ne", poll)
    a.label("disarm")
    a.movs(1, 0)
    a.strh_i(1, 0, width - adc)
    a.strb_i(1, 4)
    a.label("prepared")
    a.bx_lr()


def emit_policy(a, state, profile):
    # These two tails run only after RF group filtering. Borrow profile 1
    # for the dispatch, remembering the real profile across repeated E5s.
    a.label("direct")
    a.push([4, 5])
    a.ldr_lit(4, state)
    nttl_rx.mark_group(a, 4, WINDOW, 3, a.bcc16, a.movs)
    a.ldr_lit(5, profile)
    a.ldrb_i(3, 4, DIRECT_ACTIVE)
    a.cmp_i(3, 0)
    a.bcc16("ne", "borrowed")
    a.ldrb_i(3, 5)
    a.strb_i(3, 4, DIRECT_BRAND)
    a.label("borrowed")
    a.movs(3, 1)
    a.strb_i(3, 4, DIRECT_ACTIVE)
    a.strb_i(3, 5)
    a.movs(1, nttl_rx.KEY_STOCK_TTL)
    a.b16("continue")

    a.label("standard")
    # A high-speed X3 burst ends with E5, C0=1, B4. This C0 selects
    # the sync path, and must not cancel the just-received energy.
    # Remember it for a subsequent B9, including an explicit profile 1.
    a.push([4, 5])
    a.ldr_lit(4, state)
    nttl_rx.window(a, 4, WINDOW, 3, a.bcc16, a.movs, "release", "skip", "continue",
                   local_fallback=True)
    a.cmp_i(1, nttl_rx.KEY_STOCK_BRAND)
    a.bcc16("ne", "continue")
    a.strb_i(2, 4, DIRECT_BRAND)
    a.cmp_i(2, 1)
    a.bcc16("eq", "continue")
    a.movs(3, 0)
    a.strb_i(3, 4, WINDOW)
    a.b16("clear")
    a.label("skip")
    a.pop([4, 5])
    a.movs(3, 1)
    a.bx_lr()
    a.label("release")
    a.ldrb_i(3, 4, DIRECT_ACTIVE)
    a.cmp_i(3, 0)
    a.bcc16("eq", "continue")
    a.ldr_lit(5, profile)
    a.ldrb_i(3, 4, DIRECT_BRAND)
    a.strb_i(3, 5)
    a.label("clear")
    a.movs(3, 0)
    a.strb_i(3, 4, DIRECT_ACTIVE)
    a.label("continue")
    a.pop([4, 5])
    a.movs(3, 0)
    a.bx_lr()


def emit(a, state, energy, sites, *, drive=None):
    # The two native selectors add different camera offsets (up to +29)
    # to their raw input. E5 already includes compensation. Convert it
    # once, with the same rounding as TCM, then rejoin before head lookup.
    for name, (site, lookup) in zip(("normal", "hss"), sites, strict=True):
        a.label(name)
        # r1 holds the operating mode on some boards. Only r0 was
        # overwritten by the displaced load. LDR preserves the CMP flags.
        a.ldr_lit(0, state)
        a.ldrb_i(0, 0, DIRECT_ACTIVE)
        a.cmp_i(0, 0)
        a.ldr_lit(0, energy)
        a.ldrb_i(0, 0)
        a.bcc("eq", site + 4)
        if drive:
            # Both AD200 Pro II continuations reload r1. The local
            # arithmetic leaf never touches ip, so preserve LR there.
            a.mov_r(12, 14)
            a.bl("convert")
            a.mov_r(14, 12)
        else:
            a.push([1], lr=True)
            a.bl("convert")
            a.pop([1], lr=True)
        a.b(drive[name] if drive else lookup)

    emit_conversion(a, power_code=bool(drive))


def emit_conversion(a, *, power_code=False):
    """Decode E5 into a bounded table index or tenths below full power."""
    a.label("convert")
    if power_code:
        # The small AD200 Pro II slot clamps the distance below full
        # power directly, including the extended 0x58..0x70 range.
        a.movs(1, 0xC0)
        a.subs_r(0, 1, 0)
        a.raw(b"\x38\xbf")  # IT LO
        a.movs(0, 0)
        a.cmp_i(0, 0x68)
        a.raw(b"\x88\xbf")  # IT HI
        a.movs(0, 0x68)
    else:
        a.cmp_i(0, 0xC0)
        a.raw(b"\x88\xbf")  # IT HI
        a.movs(0, 0xC0)
        a.cmp_i(0, 0x70)
        a.raw(b"\x38\xbf")  # IT LO
        a.movs(0, 0x70)
        a.rsb_i(0, 0, 0xC0)
    a.movs(1, 10)
    a.muls(0, 1)
    a.adds_i(0, 4)
    a.lsrs_i(0, 0, 3)
    if not power_code:
        a.rsb_i(0, 0, 100)
    a.bx_lr()
