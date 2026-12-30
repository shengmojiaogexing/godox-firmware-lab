"""Start the existing continuous-light hold on accepted main preparation.

B4 and D5 may arrive without an intervening lamp task. Stop the output
using each board's own PWM functions and let the regular task own recovery.
No foreground UI, radio, power calculation or wait is run in this hook.
"""
from __future__ import annotations

from . import cm0_flash as m

F = 0x08000000
R = 0x20000000

# Main store, next block, INTER, current ramp, timer, stop, fast radio call.
DOT = {
    "v1c": (0x104AE, 0x10680, 0x04B5, 0x0495, 0x06F4, 0xB018, 0x10500),
    "v1f": (0xF4E2, 0xF6A8, 0x044F, 0x042F, 0x06F0, 0xA3D4, 0xF548),
    "v1n": (0xF210, 0xF3F0, 0x0573, 0x0553, 0x07B4, 0x9AA0, 0xF274),
    "v1o": (0xF08E, 0xF24C, 0x0169, 0x0149, 0x06AC, 0x9BB8, 0xF0F4),
    "v1p": (0xF396, 0xF554, 0x03B7, 0x0397, 0x05E4, 0x9D04, 0xF3FC),
    "v1proc": (0x10B9A, 0x10D6C, 0x04C5, 0x04A5, 0x0728, 0xB664, 0x10BF4),
    "v1prof": (0xFE02, 0xFFC8, 0x0457, 0x0437, 0x0710, 0xAB34, 0xFE68),
    "v1pron": (0xFAB0, 0xFC90, 0x057B, 0x055B, 0x0898, 0xA1F4, 0xFB14),
    "v1proo": (0xF9BA, 0xFB78, 0x0171, 0x0151, 0x06C4, 0xA32C, 0xFA20),
    "v1pros": (0xFA2E, 0xFBF0, 0x049F, 0x047F, 0x079C, 0xA6E4, 0xFA90),
    "v1s": (0xF1B2, 0xF374, 0x0497, 0x0477, 0x0610, 0x9FA8, 0xF214),
    "v860iiic": (0x10598, 0x10772, 0x04B7, 0x0497, 0x061C, 0xB0E8, 0x105F2),
    "v860iiif": (0xF838, 0xF9F8, 0x055D, 0x053D, 0x0868, 0xA61C, 0xF89A),
    "v860iiin": (0xF4AE, 0xF68E, 0x0571, 0x0551, 0x0714, 0x9CA4, 0xF512),
    "v860iiio": (0xF380, 0xF53E, 0x04E3, 0x04C3, 0x0610, 0x9DA0, 0xF3E6),
    "v860iiis": (0xF41E, 0xF5E0, 0x049D, 0x047D, 0x05C4, 0xA17C, 0xF480),
}

# Normal and HSS preparation, INTER, hold, current ramp, timer, zero
# compare and stop. R has a dedicated direct compare writer.
DOCK = {
    "it32":    (0x26CEA, 0x26AEC, 0x1548, 0xAF2, 0xBB0, 0x1840, 0x19810, 0x19898),
    "it32_wz": (0x26D7E, 0x26B80, 0x1554, 0xAF2, 0xBB0, 0x184C, 0x197FC, 0x19884),
    "it32r":   (0x26CEE, 0x26AF0, 0x158C, 0xAF4, 0xBB2, 0,      0x20AE4, 0),
}
SPACE = 80


def _hold(a, *, wide):
    a.ldr_pc(0, "inter")
    a.emit(m.t_ldrb_imm(0, 0) + m.t_cmp_imm(0, 1))
    a.branch("bne", "continue_rx")
    a.ldr_pc(0, "countdown")
    a.emit(m.t_movs_imm(1, 50) + m.t_strb_imm(1, 0))
    a.ldr_pc(0, "ramp")
    a.emit((m.t_ldrh_imm if wide else m.t_ldrb_imm)(1, 0))
    # A ramp of one can be the first live PWM step as well as the
    # recovery sentinel. Only zero guarantees no light is being driven.
    a.emit(m.t_cmp_imm(1, 0))
    a.branch("beq", "continue_rx")
    a.emit(m.t_movs_imm(1, 1))
    a.emit((m.t_strh_imm if wide else m.t_strb_imm)(1, 0))


def _ram(a, inter, hold, ramp, timer):
    a.align4()
    for name, addr in (("inter", inter), ("countdown", hold), ("ramp", ramp), ("timer", timer)):
        if addr:
            a.label(name)
            a.word(R + addr)


def dot(a, spec):
    did = spec["id"]
    site, tail, inter, ramp, timer, stop, fast = DOT[did]
    a.align4()
    start = a.here()
    # The receiver already saved LR and validated address, mode and
    # operation. Replay the original command store before stopping PWM.
    store = m.t_strb_imm(0, 4)
    a.emit(store)
    # The same store can also receive the metering command 09.
    a.emit(m.t_cmp_imm(0, 10))
    a.branch("beq", "main")
    a.emit(m.t_cmp_imm(0, 26))
    a.branch("bne", "return_rx")
    a.label("main")
    a.bl("hold")
    a.label("return_rx")
    a.ldr_pc(0, "tail")
    a.emit(b"\x00\x47")  # bx r0, both scratch registers reload at tail
    # Some HSS profiles select the short packet here. Keep the radio
    # change ahead of the timer operation and the receive delay intact.
    high = a.here()
    a.emit(m.t_push(1 << 4, lr=True))
    a.bl(spec["write_reg"])
    a.bl("hold")
    a.emit(m.t_pop(1 << 4, pc=True))
    a.label("hold")
    a.emit(m.t_push(1 << 4, lr=True))
    _hold(a, wide=False)
    a.emit(m.t_movs_imm(1, 16 if did.startswith("v1pro") else 0))
    a.ldr_pc(0, "timer")
    a.bl(F + stop)
    a.label("continue_rx")
    a.emit(m.t_pop(1 << 4, pc=True))
    _ram(a, inter, inter + 1, ramp, timer)
    a.label("tail")
    a.word(F + tail + 1)
    old = store + m.t_b(F + site + 2, F + tail)
    return [
        (F + site, old, m.t_bl(F + site, start), "Blank continuous light before main release"),
        (F + fast, m.t_bl(F + fast, spec["write_reg"]), m.t_bl(F + fast, high), "Blank on short HSS"),
    ]


def dock(did, start):
    normal, high, inter, hold, ramp, timer, compare, stop = DOCK[did]
    a = m.Asm(start)
    # Return the correct command value in the original register, keeping
    # its destination pointer and the group's other live values intact.
    a.emit(m.t_movs_imm(1, 10))
    a.branch("b", "save")
    a.label("regular")
    a.emit(m.t_movs_imm(0, 10))
    a.branch("b", "save")
    a.label("hss")
    a.emit(m.t_movs_imm(0, 26))
    a.label("save")
    a.emit(m.t_push(0x1F, lr=True))
    _hold(a, wide=True)
    if timer:
        a.emit(m.t_movs_imm(3, 0) + m.t_movs_imm(2, 8) + m.t_movs_imm(1, 16))
        a.ldr_pc(0, "timer")
        a.bl(F + compare)
        a.emit(m.t_movs_imm(1, 16))
        a.ldr_pc(0, "timer")
        a.bl(F + stop)
    else:
        a.emit(m.t_movs_imm(0, 0))
        a.bl(F + compare)
    a.label("continue_rx")
    a.emit(m.t_pop(0x1F, pc=True))
    _ram(a, inter, hold, ramp, timer)
    code = a.finish()
    if start % 4 or len(code) > SPACE:
        raise ValueError("Lamp preparation exceeds the reserved space")
    return code, [
        (F + normal, bytes.fromhex("4ff00a01"), m.t_bl(F + normal, start), "Lamp preparation"),
        (F + normal - 0x38, bytes.fromhex("4ff00a00"), m.t_bl(F + normal - 0x38, a.labels["regular"]),
         "Lamp preparation with shared command store"),
        (F + high, bytes.fromhex("4ff01a00"), m.t_bl(F + high, a.labels["hss"]), "Lamp HSS preparation"),
        (F + high + 0x86, bytes.fromhex("4ff01a00"), m.t_bl(F + high + 0x86, a.labels["hss"]),
         "Lamp short HSS preparation"),
    ]
