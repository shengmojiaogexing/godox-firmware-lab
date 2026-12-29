"""Thumb-1 reset, A9 and foreground adapters for receiver-only boards."""
import mode_link

STUBS = 96


def bind(site, module, state, table, previous, previous_rx, poll):
    from .trigger_cm0_m4 import _Thumb1Asm

    engine = site + STUBS
    a = _Thumb1Asm(site)
    a.label("boot")
    a.ldr_lit(0, state)
    for reg in range(1, 4):
        a.movs(reg, 0)
    for _ in range(5):
        a.emit16(0xC00E)  # stmia r0!,{r1,r2,r3}
    a.str_imm(1, 0)
    a.ldr_lit(0, previous)
    a.emit16(0x4700)
    a.label("dispatch")
    a.cmp_imm(0, 0x50)
    a.bne("old")
    a.cmp_imm(1, mode_link.FIRST)
    a.blo("old")
    a.cmp_imm(1, mode_link.FIRST+mode_link.LENGTH)
    a.bhs("old")
    a.ldr_lit(3, table)
    a.b(engine + module.OFFSETS["receive"])
    a.label("old")
    a.ldr_lit(3, previous_rx | 1)
    a.emit16(0x4718)
    a.label("idle")
    a.push(0x110)
    a.bl(poll)
    a.mov(4, 0)
    a.ldr_lit(0, table)
    a.bl(engine + module.OFFSETS["service"])
    a.mov(0, 4)
    a.pop(0x110)
    stubs, labels = a.finish()
    if len(stubs) > STUBS:
        raise ValueError("Receiver entry overflow")
    return stubs.ljust(STUBS, b"\xff"), labels
