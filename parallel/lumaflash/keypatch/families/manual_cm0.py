"""Shared third-stop wire decoder for boards using eight ticks per stop."""

from trigger_native_ttl import _T1Asm


def thirds(limit):
    if limit not in (80, 100):
        raise ValueError("unknown third-stop range")
    return tuple(((i * 10 + 1) // 3, i * 8 // 3) for i in range(limit * 3 // 10, -1, -1))


def eight_ticks(base, limit):
    # A live mask in r1 is ORed into a settings byte immediately after
    # the X1R call. Never leak the lookup pointer into its caller.
    a = _T1Asm(base)
    a.push(0x106)
    a.adr(1, "steps")
    a.label("search")
    a.ldrb_imm(2, 1)
    a.cmp_reg(0, 2)
    a.bcc("bhs", "found")
    a.adds_imm8(1, 2)
    a.b("search")
    a.label("found")
    a.ldrb_imm(0, 1, 1)
    a.pop(0x106)
    rows = ((255, 255), (254, 0), (131, 255), *thirds(limit))
    a.data_bytes("steps", b"".join(bytes(row) for row in rows))
    return a.finish()[0]
