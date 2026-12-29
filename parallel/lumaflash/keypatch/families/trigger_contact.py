"""Guard only the physical shoe branch. Leave the PC jack and TEST untouched."""

F = 0x08000000

# Digital/legacy fork, displaced instructions, native acknowledge/exit,
# MULTI byte. C tests the setting directly. L preloads the GPIO pointer.
XPRO2 = {
    "xpro2s": (0xAE6C, "00780128", 0xAF6A, 0x17D),
    "xpro2n": (0xAB86, "00780128", 0xAC70, 0x17E),
    "xpro2f": (0xAA62, "00780128", 0xABB6, 0x17D),
    "xpro2o": (0xAA12, "00780128", 0xABA8, 0x17D),
    "xpro2c": (0xAE9A, "E0790028", 0xAFB0, 0x17E),
    "xpro2l": (0xA8FC, "01788D48", 0xAB02, 0x187),
}


def shoe(a, patches, name, fn, site, signature, end):
    from .trigger_cm0_m4 import _t_bl

    old = bytes.fromhex(signature)
    patches.append((F + site, old, _t_bl(F + site, a.pc()), name + " shoe input"))
    a.push(0x11F)
    if name.startswith("xpro2"):
        a.raw(old[:2])
        if name == "xpro2l":
            a.mov(0, 1)
    a.bl(fn)
    a.cmp_imm(0, 2)
    a.bcc("bne", "permit")
    a.ldr_lit(0, F + end + 1)
    a.emit16(0x9005)  # return to the native acknowledge, including PRIMASK
    a.pop(0x11F)
    a.label("permit")
    a.cmp_imm(0, 1)
    a.pop(0x1F)  # flags survive POP
    a.bcc("beq", "manual")
    a.raw(old[:2])
    a.b("compare")
    a.label("manual")
    a.movs(int(name == "xpro2l"), int(name == "xpro2c"))
    a.label("compare")
    if name == "xpro2l":
        a.ldr_lit(0, 0x48001000)
    else:
        a.raw(old[2:])
    a.pop(0x100)


# CMP r0,#1 ; BEQ digital. Manual is the fall-through. The fourth
# field is the native ten-tick contact countdown. The last field is
# the shot byte in the same SRAM bank as the settings.
X2T = {
    "x2tc": (0xA226, 0xA262, 0xA258, 0xED, 0x10F),
    "x2tc_v1": (0x7F56, 0x7F92, 0x7F88, 0x1ED, 0x20F),
    "x2tc_z01": (0x825C, 0x8272, 0x8378, 0xCF, 0xF1),
    "x2ts": (0x831C, 0x8350, 0x83BA, 0xD9, 0xE2),
    "x2ts_v1": (0x7FFA, 0x8012, 0x80C0, 0x1E5, 0x1EE),
    "x2tn": (0x7C4A, 0x7C62, 0x7D1E, 0x1FB, 0x220),
    "x2tn_z01": (0x7ED8, 0x7EEE, 0x7F92, 0xE3, 0x108),
    "x2tf": (0x7C1E, 0x7C44, 0x7E0C, 0x1F5, 0x201),
    "x2to": (0x7B28, 0x7B4C, 0x7CD8, 0x1E3, 0x1EE),
    "x2tp": (0x7BFA, 0x7C1C, 0x7CDA, 0x1E5, 0x1EF),
}


def dispatch(a, patches, name, fn, site, digital, end):
    from .trigger_cm0_m4 import _t_bl

    # Thumb-1 branch is relative to the PC of the second halfword.
    orig = bytes((1, 0x28, (digital - site - 6) // 2, 0xD0))
    patches.append((F + site, orig, _t_bl(F + site, a.pc()), name + " camera shoe"))
    a.push(0x11F)
    a.bl(fn)
    a.cmp_imm(0, 2)
    a.bcc("beq", name + "_ignore")
    a.emit16(0x9000)
    a.cmp_imm(0, 1)
    a.bcc("bne", name + "_legacy")
    a.ldr_lit(0, F + digital + 1)
    a.b(name + "_resume")
    a.label(name + "_ignore")
    a.ldr_lit(0, F + end + 1)
    a.label(name + "_resume")
    a.emit16(0x9005)
    a.label(name + "_legacy")
    a.pop(0x11F)
