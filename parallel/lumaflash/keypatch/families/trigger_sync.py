"""Keep one pending shoe interrupt while the A9 preparation owns the radio.

Some serializers explicitly clear PRIMASK before the next group. Guard the
actual NVIC line across the native camera call, including HSS preload and
all its return paths. Do not clear pending events or synthesize a second
trigger. This preserves the board's own debounce and level qualifications.
"""

from trigger_native_ttl import _bl, _T1Asm

F = 0x08000000
ISER, ICER = 0xE000E100, 0xE000E180

# External IRQ, then normal and (if separate) HSS routine with its BL callers.
PREPARE = {
    "xpro2n": (7, ((0x10AB8, 0x1335E, 0x133CE),)),
    "xpro2s": (
        7,
        (
            (0x10DB8, 0x3E26, 0x130A2),
            (0x10F5C, 0x130A8),
        ),
    ),
    "xpro2f": (
        7,
        (
            (0x10FF4, 0x13278),
            (0x11114, 0x13290),
        ),
    ),
    "xpro2o": (
        7,
        (
            (0xFF2C, 0xAAC8, 0x122EC),
            (0x10074, 0x122F2),
        ),
    ),
    "xpro2l": (
        7,
        (
            (0x10A9C, 0x105F0, 0x12F2A, 0x130BE),
            (0x10C5C, 0x105E0, 0x12F20, 0x13276),
        ),
    ),
    "xpro2c": (7, ((0x110E8, 0x138D0),)),
    "xproc": (7, ((0xBDF8, 0xD936, 0xDB28),)),
    "xpron": (
        7,
        (
            (0xB4A8, 0xCAE0),
            (0xB5E4, 0xCAE6),
        ),
    ),
    "xpros": (
        7,
        (
            (0xB53C, 0x392E, 0xC8B6),
            (0xB6A4, 0xC8C6),
        ),
    ),
    "xprof": (
        7,
        (
            (0xB5B4, 0x7150, 0xC9CC),
            (0xB6D0, 0xC9D2),
        ),
    ),
    "xproo": (
        7,
        (
            (0xB374, 0x758A, 0xCDC0, 0xCE56, 0xCE9A),
            (0xB490, 0xCDCE, 0xCEA4),
        ),
    ),
    "xprop": (
        7,
        (
            (0xB8DC, 0xC6F6, 0xD17C),
            (0xB9FC, 0xD18E),
        ),
    ),
    "x2tc": (6, ((0x11080, 0x1378C),)),
    "x2tc_z01": (8, ((0xCB60, 0xF496),)),
    "x2tc_v1": (6, ((0xDEC0, 0x104F8),)),
    "x2ts": (
        8,
        (
            (0xC23C, 0x4042, 0xDDBA),
            (0xC3AC, 0xDDAE),
        ),
    ),
    "x2ts_v1": (
        6,
        (
            (0xD5E0, 0x3E9C, 0xF282),
            (0xD744, 0xF276),
        ),
    ),
    "x2tf": (
        6,
        (
            (0xD99C, 0xF6E2),
            (0xDA8C, 0xF734),
        ),
    ),
    "x2to": (
        6,
        (
            (0xC760, 0x7BE8, 0xE548),
            (0xC840, 0xE54E),
        ),
    ),
    "x2tp": (
        6,
        (
            (0xCEE0, 0xDFB0, 0xEC7E),
            (0xCFCC, 0xEC90),
        ),
    ),
    "x2tn": (6, ((0xD278, 0x109CA),)),
    "x2tn_z01": (8, ((0xBF30, 0xF9FE),)),
}


# Additional camera paths outside the regular and fast serializers.
# C has separate manual, metered and Multi functions. F can send a
# compact B3/B4 pair directly when the alternate camera mode is active.
EXTRA = {
    "xproc": ((0xBB98, 0xD958, 0xDB40), (0xBC18, 0xDA8E), (0xBCF8, 0xD97A, 0xDB10)),
    "x2tf": ((0xC26C, 0xF6D2),),
    "xpro2f": ((0xF63C, 0x1328A), (0xF63C, 0x13206)),
}

# After replaying the two sends together, return to the original POP.
PAIRED = {
    0xF6D2: (0xF6E0, "0222", "03e0"),
    0x1328A: (0x1320A, "b7e7", "bce7"),
}


def bracket(a: _T1Asm, patches, name, contact=None, *, layout=None, preload=None):
    irq, routines = layout if layout else PREPARE[name]
    routines = routines + EXTRA.get(name, ())
    for i, (body, *sites) in enumerate(routines):
        for site in sites:
            va = F + site
            patches.append(
                (va, _bl(va, F + body), _bl(va, a.pc()), name + " camera preparation")
            )
        a.push(0x101)  # spare word for our line's previous enable plus LR
        a.bl("mask_shoe")
        if name == "xproc" and body == 0xBCF8:
            # C Multi has B6 and B4 but lacks the B3 used to retire the
            # previous receiver round. Use the same RF spacing as BB98.
            a.movs(0, 80)
            a.movs(1, 0xB3)
            a.movs(2, 0)
            a.bl(F + 0xAC4C)
            a.movs(0, 255)
            a.adds_imm8(0, 45)
            a.bl(F + 0xE544)
        a.bl(F + body)
        if sites[0] in PAIRED:
            _, old, new = PAIRED[sites[0]]
            patches.append(
                (
                    F + sites[0] + 4,
                    bytes.fromhex(old),
                    bytes.fromhex(new),
                    name + " single preparation return",
                )
            )
            a.movs(0, 80)
            a.movs(1, 0xB4)
            a.movs(2, 2)
            a.bl(F + body)
        if preload and i:
            a.bl(F + preload)
        if i + 1 < len(routines):
            a.b("restore_shoe")
    a.label("restore_shoe")
    a.push(12)
    a.emit16(0x9A02)  # LDR r2,[sp,#8]
    a.ldr_lit(3, ISER)
    a.str_imm(2, 3)  # W1S: an originally disabled line stays disabled
    a.pop(12)
    a.emit16(0xB001)
    a.pop(0x100)
    a.label("mask_shoe")
    a.push(7)
    if contact:
        # A stale digital packet must not overwrite the manual
        # synchronization state or preload an HSS command.
        a.ldr_lit(0, contact)
        a.ldrb_imm(0, 0)
        if not name.startswith(("xpro2", "x1t")):
            a.emit16(0x0700)  # LSLS r0,#28 tests PIN
            a.bcc("bmi", "pin_mode")
        else:
            a.cmp_imm(0, 1)
            a.bcc("beq", "pin_mode")
    a.ldr_lit(0, ICER)
    if name.startswith("x2tc"):
        # C: PB2 for normal sync, PA5 for high speed. On Z01 the
        # second input is shared EXTI9_5, IRQ23.
        a.ldr_lit(1, 0x800100 if irq == 8 else 0xC0)
    elif irq == 8:
        a.movs(1, 128)
        a.emit16(0x0049)  # lsls r1, r1, #1
    else:
        a.movs(1, 1 << irq)
    a.ldr_imm(2, 0)
    a.str_imm(1, 0)
    a.raw(bytes.fromhex("bff34f8fbff36f8f"))  # DSB, ISB
    a.emit16(0x4011)  # ands r1, r2
    a.emit16(0x9103)
    a.pop(7)
    a.bx_lr()
    if contact:
        # Skip the camera call. The caller saved r0 and the original LR.
        a.label("pin_mode")
        a.pop(7)
        a.pop(0x101)


def preserve_pending_pb2(a: _T1Asm, patches):
    """S/Z01 configures PB2 again at the common DDxx camera return."""
    from .trigger_cm0_m4 import _t_b_w

    # The high-speed subroutine also did this inside the bracket. Only
    # DDae calls it. Use the common DDC6 reconfiguration exactly once.
    tail = F + 0xC41E
    patches.append(
        (
            tail,
            _t_b_w(tail, F + 0xCA0C),
            bytes.fromhex("704700bf"),
            "X2T S single PB2 rearm",
        )
    )
    # CA5C ordinarily acknowledges the pending bit while setting up PB2.
    # Preserve it for a live main. Leave the actual EXTI ISR's independent
    # acknowledgement and level check untouched. No synthesized event.
    ack = F + 0xCA5C
    patches.append(
        (ack, _bl(ack, F + 0x8560), _bl(ack, a.pc()), "X2T S retain camera edge")
    )
    a.ldr_lit(1, 0x200200E2)
    a.ldrb_imm(1, 1)
    a.cmp_imm(1, 10)
    a.bcc("beq", "keep_pb2")
    a.cmp_imm(1, 26)
    a.bcc("beq", "keep_pb2")
    a.ldr_lit(1, 0x40010414)
    a.str_imm(0, 1)
    a.label("keep_pb2")
    a.bx_lr()
