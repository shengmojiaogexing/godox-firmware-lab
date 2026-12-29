"""Exact X5 locations for the detached manual profiles and dock handoff.

An index here is a firmware slot selected by the pinned host. It is not
a camera ID. The C and Cm components share a user label on some screens.
"""

from __future__ import annotations

from typing import NamedTuple


class Board(NamedTuple):
    record: int
    journal: int
    docked: int
    pack: int
    poll: int
    restore: int
    stock: int
    extended: int
    complete: int
    release: int
    command: int
    sense_call: int
    sense: int
    irq: int
    busy_reg: int
    pulse: int
    room: int


# record, journal and docked are RAM offsets. The other addresses are
# local to each shoe, not relative to the host container or slot offset.
BOARDS = (
    Board(
        0x570,
        0x2CC,
        0x143,
        0x2CC4,
        0x580C,
        0x5EC8,
        0x8B60,
        0x927E,
        0x6F90,
        0x71AC,
        0x712C,
        0x8C2C,
        0x5A18,
        0x2F1E,
        4,
        0x2F74,
        0x9940,
    ),
    Board(
        0x53C,
        0x2C4,
        0x146,
        0x2E28,
        0x592C,
        0x5FA4,
        0x8FF0,
        0x97C2,
        0x7260,
        0x7474,
        0x73F4,
        0x90BC,
        0x5AEC,
        0x3024,
        4,
        0x30CE,
        0x9900,
    ),
    Board(
        0x48C,
        0x1FC,
        0x18B,
        0x2E20,
        0x5880,
        0x5EFC,
        0x86A4,
        0x8E7E,
        0x6860,
        0x6AA8,
        0x6A28,
        0x8778,
        0x5A40,
        0x2FE8,
        6,
        0x30F6,
        0x9400,
    ),
    Board(
        0x3EC,
        0x1B8,
        0x163,
        0x3350,
        0x5F4C,
        0x65B0,
        0xA3F4,
        0xAB66,
        0x7968,
        0x7B80,
        0x7B00,
        0xA4C6,
        0x610C,
        0x3518,
        5,
        0x3578,
        0xAD00,
    ),
    Board(
        0x6A0,
        0x350,
        0x12A,
        0x30D4,
        0x64E4,
        0x6AB8,
        0xB57C,
        0xBD7E,
        0x86AE,
        0x8A10,
        0x8990,
        0xB6F2,
        0x65F0,
        0x3308,
        6,
        0x337A,
        0xBE40,
    ),
    Board(
        0x4D8,
        0x2BC,
        0x14C,
        0x2F2C,
        0x5B2C,
        0x61F8,
        0x8BD8,
        0x9332,
        0x7338,
        0x754C,
        0x74CC,
        0x8CA4,
        0x5D50,
        0x3128,
        6,
        0x31DA,
        0x9600,
    ),
    Board(
        0x474,
        0x1B8,
        0x163,
        0x3350,
        0x6098,
        0x66D4,
        0xA8CC,
        0xB04A,
        0x7A64,
        0x7C7C,
        0x7BFC,
        0xA9A2,
        0x6258,
        0x3518,
        5,
        0x3578,
        0xB200,
    ),
)


def patches(d, i, slot, payload, key=None, tx_id=0):
    from native_ttl_rx import t16_bl

    from .x5_code import CENTER, SECURE
    from . import x5_radio

    flash = 0x08000000
    off = slot.file_off - slot.sub_base
    board = BOARDS[i]
    wz = d == "it32_wz"
    labels, parts = (SECURE if key is not None else CENTER)[i, wz]
    if key is not None:
        yield from x5_radio.materialize(i, slot, payload, labels, parts, key, tx_id)
    for name, address, code in parts:
        if name not in ("tick", "irq", "restore", "accept"):
            continue
        start = off + address
        before = b"\xff" * len(code)
        if i == 4 and name in ("irq", "restore"):
            # The full original functions, including their unused tails,
            # were checked by _transport before placing these two segments.
            before = payload[start : start + len(code)]
        yield start, before, code, f"X5 {i} CENTER {name}"
    # Keep the baseline's Direct EV byte (#5) and leave 6..15 to the
    # extension instead of filling them with FF on every comparison.
    yield (
        off + flash + board.pack + 36,
        b"\x81\x71",
        b"\x70\x47",
        f"X5 {i} preserve profile",
    )
    for pc, old, name in (
        (board.restore, board.stock if wz else board.extended, "restore"),
        (board.complete, board.release, "accept"),
        (board.sense_call, board.sense, "tick"),
        (board.irq, None, "irq"),
    ):
        va = flash + pc
        prev = (
            t16_bl(va, flash + old)
            if old
            else bytes([board.busy_reg << 3, 0x78, 0, 0x28])
        )
        yield off + va, prev, t16_bl(va, labels["x5_" + name]), f"X5 {i} {name} hook"
