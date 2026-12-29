"""Bind a studio Pro II main release to one addressed preparation.

The two RF decoders share settings, the B4 command byte and pulse
selector. D5 09 and Multi keep their native paths.
"""

from __future__ import annotations

from typing import NamedTuple

from . import proii_direct as direct


class Radio(NamedTuple):
    # Normal D5 19 load / store / jump, common cleanup, fast BL, saved bytes.
    main: int
    cleanup: int
    fast: int
    original: str


class Board(NamedTuple):
    command: int
    tick: int
    increment: int
    fire: int
    deferred: int
    restore: int
    read1: int
    countdown: int
    timers: tuple[int, ...]
    radios: tuple[Radio, Radio]


_FIRST = "287840f00a002870ebe7"
_SECOND = "307840f00a003070f1e7"
BOARDS = {
    "ad300proii": Board(0x200000DF, 0x2000026C, 0x0803567C, 0x08020FFC, 0x20000126, 0x08018CF8,
                        0x080180B2, 0x20000110, (0x080211EE,), (
        Radio(0x08017A9A, 0x08017A80, 0x0801797E, _FIRST),
        Radio(0x0801841C, 0x0801840E, 0x08018344, _SECOND),
    )),
    "ad400proii": Board(0x20000071, 0x200002BC, 0x08035F98, 0x080217F0, 0x200001AE, 0x0801A1B0,
                        0x0801930A, 0x2000009F, (0x0800FD60, 0x080219F2), (
        Radio(0x08018F20, 0x08018F06, 0x08018E06, _FIRST),
        Radio(0x080198CA, 0x080198BA, 0x080197E2, "387840f00a003870f0e7"),
    )),
    "ad600proii": Board(0x200000E7, 0x2000027C, 0x0803571C, 0x08020FD8, 0x20000130, 0x08019C20,
                        0x08018DB2, 0x20000118, (0x0800FBFA, 0x080211CE), (
        Radio(0x080189C8, 0x080189AE, 0x080188AE, _FIRST),
        Radio(0x08019340, 0x08019332, 0x08019268, _SECOND),
    )),
}

# Last eight boot-cleared bytes of the studio receiver extension.
# Keep a truncated A9 across B3 until a new C0 supplies the camera scale.
PHASE, SAMPLE, PREFIX, LOST, ADDRESS = 8, 9, 10, 11, 12
OPEN, ARMED, CANCELLED = 0xB3, 2, 0xBC


def _address(a, spec, ptr, reg):
    # Group index, CH, ID are consecutive. Ignore the unrelated fourth
    # byte of the aligned word, including the mask setting.
    if spec.ext.ch_off != 17 or spec.id_off != 18:
        raise ValueError("Unexpected Pro II radio settings")
    a.ldr_lit(ptr, spec.settings_addr)
    a.ldr_i(reg, ptr, 16)
    a.lsls_i(reg, reg, 8)


def sample(a):
    """Record only a directed B9 or an accepted E5, never an E5 mask."""
    a.strb_i(1, 4, SAMPLE)
    a.ldrb_i(3, 4, PHASE)
    a.cmp_i(3, ARMED)
    a.raw(bytes.fromhex("04bf"))  # ITT EQ
    a.movs(3, OPEN)
    a.strb_i(3, 4, PHASE)


def observe(a, spec, state, clock, symbols):
    board = BOARDS[spec.device_id]
    conflict = clock - 2  # +0x1A, unused on studio receivers
    a.label("rx_observe")
    a.push([4, 5, 6, 7])
    a.ldr_lit(4, state)
    a.ldr_lit(6, board.command)
    a.mov_r(7, 3)
    _address(a, spec, 5, 5)
    a.ldr_i(3, 4, ADDRESS)
    a.cmp_r(3, 5)
    a.bcc16("eq", "same_address")
    a.str_i(5, 4, ADDRESS)
    a.movs(3, 0)
    a.strb_i(3, 6)
    a.strb_i(3, 4, PREFIX)
    a.ldr_lit(5, conflict)
    a.strb_i(3, 5)
    a.ldrb_i(5, 4, PHASE)
    a.cmp_i(5, 0)
    a.raw(bytes.fromhex("18bf"))  # IT NE
    a.movs(3, CANCELLED)
    a.strh_i(3, 4, PHASE)
    a.label("same_address")
    a.cmp_i(0, 80)
    a.bcc16("eq", "addressed")
    a.cmp_r(0, 7)
    a.bcc("ne", "ignore")
    a.label("addressed")
    direct.check_manual_meter(a, spec.ext.mode_ram, conflict)
    a.ldrb_i(7, 4, PREFIX)
    a.cmp_i(1, 0xE0)
    a.bcc("hs", "resume")  # an E5 may follow a legacy N reading
    a.movs(3, 0)
    a.strb_i(3, 4, PREFIX)
    a.ldr_lit(5, clock)
    a.ldr_lit(3, board.tick)
    a.ldr_i(3, 3)
    a.cmp_i(1, 0xC0)
    a.bcc16("ne", "mode")
    a.movs(7, 0)
    a.strb_i(7, 4, LOST)
    a.cmp_i(2, 2)
    a.bcc16("ne", "profile")
    a.str_i(3, 5)
    a.strb_i(1, 4, PREFIX)
    a.label("profile")
    # Only the X3 C0=1 tail in an open E5 window may keep the sample.
    a.cmp_i(2, 1)
    a.bcc("ne", "retire")
    a.ldrb_i(3, 4, direct.WINDOW)
    a.subs_i(3, 1)
    a.cmp_i(3, 16)
    a.bcc("lo", "resume")
    a.b16("retire")

    a.label("mode")
    a.cmp_i(1, 0xB1)
    a.bcc16("ne", "level")
    # Legacy manual senders may start a bank without B3. Only a
    # fresh B1 can reopen a consumed bank, never another D5.
    a.cmp_i(2, 1)
    a.bcc16("ne", "check_prefix")
    a.ldrb_i(7, 4, PHASE)
    a.cmp_i(7, CANCELLED)
    a.bcc("ne", "retire")
    a.ldr_lit(7, spec.ext.mode_ram)
    a.ldrb_i(7, 7)
    a.lsls_i(7, 7, 27)
    a.bcc16("pl", "fresh")  # a lost HSS B3 cannot open a legacy M bank
    a.b16("resume")
    a.label("check_prefix")
    a.cmp_i(7, 0xC0)
    a.bcc16("ne", "retire")
    a.cmp_i(0, 80)
    a.bcc16("eq", "retire")
    a.cmp_i(2, 0)
    a.raw(bytes.fromhex("08bf"))
    a.strb_i(1, 4, PREFIX)
    a.b16("retire")
    a.label("level")
    a.cmp_i(1, 0xB9)
    a.bcc16("ne", "start")
    a.cmp_i(0, 80)
    a.bcc16("ne", "directed")
    # A preflash overwrites the energy slot, never a main reading.
    a.movs(3, 0)
    a.strb_i(3, 4, SAMPLE)
    a.b16("retire")
    a.label("directed")
    a.ldrb_i(3, 4, LOST)
    a.cmp_i(3, 0)
    a.bcc16("ne", "ignore")
    a.cmp_i(7, 0xB1)
    a.raw(bytes.fromhex("08bf"))
    a.strb_i(1, 4, PREFIX)
    sample(a)
    a.b16("resume")

    a.label("start")
    a.cmp_i(1, 0xB3)
    a.bcc16("ne", "end")
    a.cmp_i(2, 1)
    a.bcc16("hi", "cancel")
    # X1T N puts C0 02, B1 TTL, B9 and optional E5 *before* B3.
    # Preserve only this directed prefix, with its original timestamp.
    a.cmp_i(7, 0xB9)
    a.bcc16("ne", "fresh")
    a.ldr_i(7, 5)
    a.subs_r(7, 3, 7)
    a.cmp_i(7, 250)
    a.bcc16("hi", "fresh")
    a.movs(7, 0)
    a.strb_i(7, 6)
    a.strb_i(1, 4, PHASE)
    a.ldrb_i(7, 4, direct.DIRECT_ACTIVE)
    a.movs(3, OPEN)
    a.cmp_i(7, 0)
    a.bcc16("eq", "mark")
    a.ldrb_i(3, 4, ADDRESS + 1)
    a.adds_i(3, 11)  # stored group 0..15 to wire group + 1
    a.cmp_i(3, 16)
    a.raw(bytes.fromhex("88bf"))
    a.subs_i(3, 16)
    a.label("mark")
    a.strb_i(3, 4, direct.WINDOW)
    a.pop([4, 5, 6, 7])
    a.movs(3, 0)
    a.bx_lr()
    a.label("fresh")
    a.movs(7, 0)
    a.strb_i(7, 6)
    a.str_i(3, 5)
    a.movs(7, OPEN)
    a.strh_i(7, 4, PHASE)
    a.b16("resume")

    a.label("end")
    a.cmp_i(1, 0xB4)
    a.bcc16("ne", "power")
    a.cmp_i(2, 2)
    a.bcc16("ne", "cancel")
    a.ldr_lit(7, conflict)
    a.ldrb_i(5, 7)
    a.cmp_i(5, 0)
    a.bcc16("eq", "mode_check")
    a.movs(5, 0)
    a.strb_i(5, 7)
    a.b16("reject")
    a.label("mode_check")
    a.ldr_lit(5, clock)
    a.ldr_lit(7, spec.ext.mode_ram)
    a.ldrb_i(7, 7)
    a.lsls_i(7, 7, 30)
    a.bcc16("mi", "resume")  # Multi can use a bank without B3.
    a.ldrb_i(7, 4, PHASE)
    a.cmp_i(7, CANCELLED)
    a.bcc16("eq", "reject")
    a.cmp_i(7, 0)
    a.bcc16("ne", "deadline")
    a.str_i(3, 5)
    a.b16("legacy")
    a.label("deadline")
    a.ldr_i(7, 5)
    a.subs_r(3, 3, 7)
    a.cmp_i(3, 250)
    a.bcc16("hi", "reject")
    a.label("legacy")
    a.ldr_lit(7, spec.ext.mode_ram)
    a.ldrb_i(7, 7)
    a.lsls_i(7, 7, 30)
    a.bcc16("eq", "meter")
    a.ldrb_i(3, 4, SAMPLE)
    a.cmp_i(3, 0)
    a.bcc16("ne", "reject")
    a.ldr_lit(7, 0x20000000 + direct.MANUAL_LEVEL[spec.device_id])
    a.ldrb_i(3, 7)
    a.cmp_i(3, 255)
    a.bcc16("eq", "reject")
    a.b16("arm")
    a.label("meter")
    a.ldrb_i(3, 4, SAMPLE)
    a.cmp_i(3, 0)
    a.bcc16("eq", "reject")
    a.label("arm")
    a.strb_i(2, 4, PHASE)
    a.b16("resume")

    a.label("power")
    a.cmp_i(1, 0xBC)
    a.bcc16("ne", "resume")
    # RF2 can restore a pre-HSS M value on the next N B3=0. The
    # native OFF branch skips the reset and could unmute this group.
    # Let the native handler cache only this packet's power, if needed.
    a.ldr_lit(7, board.deferred)
    a.movs(3, 255)
    a.strb_i(3, 7)
    a.ldrb_i(3, 4, PHASE)
    a.cmp_i(3, ARMED)
    a.bcc16("eq", "cancel")
    a.cmp_i(2, 255)
    a.bcc16("ne", "resume")
    a.label("retire")
    a.ldrb_i(3, 4, PHASE)
    a.cmp_i(3, ARMED)
    a.bcc16("eq", "cancel")
    a.ldrb_i(3, 4, SAMPLE)
    a.cmp_i(3, 0)
    a.bcc16("eq", "resume")
    a.label("cancel")
    a.movs(3, CANCELLED)
    a.strh_i(3, 4, PHASE)
    a.movs(3, 0)
    a.strb_i(3, 6)
    a.label("resume")
    a.pop([4, 5, 6, 7])
    a.b(symbols.get("rx_property", 0x08018000))
    a.label("reject")
    a.movs(3, CANCELLED)
    a.strh_i(3, 4, PHASE)
    a.movs(3, 0)
    a.strb_i(3, 6)
    # The rejected B4 skips emit_prepare, including its OFF cleanup.
    a.ldr_lit(5, 0x20000000 + direct.PREPARE[spec.device_id][2])
    a.strh_i(3, 5)
    a.label("ignore")
    a.pop([4, 5, 6, 7])
    a.movs(3, 1)
    a.bx_lr()


def release(a, spec, state):
    board = BOARDS[spec.device_id]
    a.label("rx_claim")
    a.ldr_lit(1, board.command)
    a.ldr_lit(0, spec.ext.mode_ram)
    a.ldrb_i(0, 0)
    a.lsls_i(0, 0, 30)
    a.bcc16("mi", "native_main")
    a.ldr_lit(2, state)
    a.ldrb_i(3, 2, PHASE)
    a.cmp_i(3, 0)
    a.bcc16("ne", "tracked")
    a.cmp_i(0, 0)
    a.bcc16("ne", "native_main")  # unframed manual
    a.label("tracked")
    a.cmp_i(3, ARMED)
    a.bcc16("ne", "discard_main")
    a.movs(3, CANCELLED)
    a.strh_i(3, 2, PHASE)
    a.ldr_i(2, 2, ADDRESS)
    _address(a, spec, 3, 3)
    a.cmp_r(2, 3)
    a.bcc16("ne", "discard_main")
    a.ldrb_i(0, 1)
    a.cmp_i(0, 10)
    a.bcc16("eq", "fire_main")
    a.cmp_i(0, 26)
    a.bcc16("eq", "fire_main")
    a.label("discard_main")
    a.movs(0, 0)
    a.strb_i(0, 1)
    a.bx_lr()
    a.label("native_main")
    a.ldrb_i(0, 1)
    a.orr_i(0, 0, 10)
    a.strb_i(0, 1)
    a.label("fire_main")
    a.b(board.fire)


def fast(a, spec, state, symbols):
    """Both native shortcuts enter with PKTLEN=1 and interrupts masked."""
    board = BOARDS[spec.device_id]
    rf2 = spec.ext.rf2_read_rx_va
    # RF1 has a bounded read. Supply a one-byte buffer on the stack.
    a.label("rx_fast1")
    a.push([0], lr=True)
    a.mov_r(0, 13)
    a.movs(1, 1)
    a.bl(board.read1)
    a.pop([0], lr=True)
    a.uxtb(0, 0)
    # RF1's next full frame would begin with CH rather than A9.
    # A lost channel prefix can hide the camera scale just as well.
    a.cmp_i(0, 0xD5)
    a.raw(bytes.fromhex("18bf"))  # IT NE
    a.movs(0, 0xA9)
    a.b16("received")

    # RF2's generic CS wait can block for milliseconds. Poll PD4 at
    # most eight times, then use the stock byte loops and CS release.
    a.label("rx_fast2")
    a.push([4], lr=True)
    a.ldr_lit(0, 0x40020C18)
    a.movs(1, 4)
    a.lsls_i(1, 1, 16)
    a.str_i(1, 0)
    a.subs_i(0, 8)
    a.movs(4, 8)
    a.label("poll")
    a.ldr_i(1, 0)
    a.lsls_i(1, 1, 27)
    a.bcc16("pl", "ready")
    a.subs_i(4, 1)
    a.bcc16("ne", "poll")
    a.b16("deselect")
    a.label("ready")
    a.movs(0, 255)
    a.bl(rf2 + 0x10C)
    a.bl(rf2 + 0xB8)
    a.mov_r(4, 0)
    a.label("deselect")
    a.bl(rf2 + 0x22C)
    a.mov_r(0, 4)
    a.pop([4], lr=True)
    a.label("received")
    a.cmp_i(0, 0xD5)
    a.bcc("eq", symbols.get("rx_claim", 0x08018000))
    a.b16("expired")

    # The native countdown restores the normal packet length. An old
    # timeout must leave a newer ordinary or rear-curtain main alone.
    a.label("rx_timeout")
    a.ldr_lit(1, board.command)
    a.ldrb_i(2, 1)
    a.cmp_i(2, 26)
    a.bcc16("ne", "return")
    a.label("expired")
    a.ldr_lit(1, state)
    a.cmp_i(0, 0xA9)
    a.raw(bytes.fromhex("08bf"))  # IT EQ
    a.strb_i(0, 1, LOST)
    a.movs(0, CANCELLED)
    a.strh_i(0, 1, PHASE)
    a.movs(0, 0)
    a.strb_i(0, 1, PREFIX)
    a.ldr_lit(1, board.command)
    a.strb_i(0, 1)
    a.label("return")
    a.bx_lr()


def patches(spec, read, symbols, bl, branch):
    board = BOARDS[spec.device_id]
    # Check the LDR literal and the byte offset used by the RF2 B3 restore.
    restore = read(board.restore, 6)
    literal = board.restore + 4 + 4 * restore[0]
    base = int.from_bytes(read(literal, 4), "little")
    if (restore[1] != 0x49 or restore[2:4] not in (b"\x88\x79", b"\x88\x7a")
            or restore[4:] != b"\xff\x28" or base + ((restore[3] & 7) * 4 + 2) != board.deferred):
        raise ValueError("Unexpected Pro II cached manual level")
    tick = bytes.fromhex("034900220a704a681044486070470000") + (board.tick - 4).to_bytes(4, "little")
    if read(board.increment, len(tick)) != tick:
        raise ValueError("Unexpected Pro II tick counter")
    rf1 = board.radios[0].fast - 0x20
    rf2 = spec.ext.rf2_read_rx_va
    if (read(rf1, 4) != bl(rf1, board.read1)
            or read(board.read1, 6) != bytes.fromhex("0a460146ff20")
            or read(rf2 + 0x228, 4) != bytes.fromhex("000c0240")
            or read(rf2 + 0xDA, 4) != bytes.fromhex("3868c006")):
        raise ValueError("Unexpected Pro II radio bus")
    for site, entry in ((0x194, 0x10C), (0x19E, 0xB8), (0x1AA, 0x22C)):
        if read(rf2 + site, 4) != bl(rf2 + site, rf2 + entry):
            raise ValueError("Unexpected Pro II RF2 read loop")
    for index, radio in enumerate(board.radios, 1):
        if read(radio.cleanup - 4, 4) != bl(radio.cleanup - 4, board.fire):
            raise ValueError("Unexpected Pro II main dispatch")
        old = bytes.fromhex(radio.original)
        call = bl(radio.main, symbols["rx_claim"])
        yield radio.main, old, call + branch(radio.main + 4, radio.cleanup) + b"\x00\xbf"
        yield radio.fast, bl(radio.fast, board.fire), bl(radio.fast, symbols[f"rx_fast{index}"])
    for site in board.timers:
        # SUBS already sets Z for the byte countdown. Move STRB and BNE
        # two halfwords earlier, retaining the exact nonzero destination.
        old = read(site, 10)
        if old[:8] != bytes.fromhex("401e10f0ff000870") or old[9] != 0xD1 or old[8] >= 125:
            raise ValueError("Unexpected Pro II one-byte countdown")
        yield site, old, old[:2] + old[6:8] + bytes([old[8] + 2, 0xD1]) + bl(site + 6, symbols["rx_timeout"])
