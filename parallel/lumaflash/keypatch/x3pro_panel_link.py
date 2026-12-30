"""X3 Pro independent light uplink. Only the continuous UI queues snapshots.

The main loop owns the wire buffer. Slot order matches BE v2 bytes 7..14.
"""

import hashlib

CMD = 0xBE
SLOTS = 0x400                 # L1..L4 × 8 bytes
PENDING = 0x440               # u16 ready bitmap
CURSOR = PENDING + 2          # next slot, round-robin
SEQ = CURSOR + 1              # wraps independently of B8/B9/BA
EPOCH = SEQ + 1               # u32 link generation
TAIL_NEXT = EPOCH + 4         # unfinished UART frame, 0 or next byte 1..15
TAIL_CRC = TAIL_NEXT + 1      # CRC of the prefix already written
UI = TAIL_NEXT + 4
END = UI + 64
USART2 = 0x40004400
UART_STATE = 0x88
READY, BUSY_TX = 0x20, 0x21
ISR, TDR = 0x1C, 0x28
FRAME_LEN = 16
TX_MS = 3


def tick_address(spec):
    # All five transmitters call the same millisecond clock at HAL + 0x2c.
    return spec.hal_uart_transmit - 0x5D3C


def uart_init(spec):
    return tick_address(spec) - 0x290


def validate_uart(data, spec, base):
    """Pin the byte path, handle offsets, flag tests and clock before use."""
    start = spec.hal_uart_transmit - base
    tick = tick_address(spec) - base
    init = uart_init(spec) - base
    # Pin the native 115200, 8-bit setup as well as its handle and peripheral.
    setup = hashlib.sha256(data[init:init + 0x2C]).hexdigest()
    pair = spec.huart2.to_bytes(4, "little") + USART2.to_bytes(4, "little")
    digest = hashlib.sha256(data[start:start + 0x94]).hexdigest()
    if (digest != "2fc04858beae43ff62f5a56250fdcc29dd871c5f783eb986695fc2ce1c5fa831"
            or setup != "d2435ced5ce13754ff6b2dae40a82f1ec2fea360358a57b353dd03d3e8fb1172"
            or data[init + 0x98:init + 0xA0] != pair
            or data[tick:tick + 6] != bytes.fromhex("014b18687047")
            or data[tick + 8:tick + 12] != (spec.huart2 + 0x94).to_bytes(4, "little")):
        raise ValueError(f"{spec.ver_id}: unrecognized UART byte path or clock")


def flush(a, base, zero, tmp):
    """Invalidate unsent and in-progress edits across a module reset or mute."""
    # Do not clear TAIL_NEXT. A module reset cannot recall bytes in flight.
    a.strh_w(zero, base, PENDING)
    a.ldr_w(tmp, base, EPOCH)
    a.adds_imm8(tmp, 1)
    a.str_w(tmp, base, EPOCH)


def _slot_bit(a, dest, slot):
    a.movs(dest, 1)
    a.emit((0x4080 | (slot << 3) | dest).to_bytes(2, "little"))  # LSLS dest, slot


def emit(a, spec, *, enabled, ticks, tx):
    a.align(4)
    # Main tick owns the UART buffer. Neither the panel nor an interrupt
    # touches it. The search uses a fixed bitmap and cannot spin on reset.
    a.label("Panel_Drain")
    a.ldrb_w(3, 4, TAIL_NEXT)
    a.cmp_imm(3, 0)
    a.bne_w("panel_idle")  # keep the fresh edit pending until the wire is clean
    a.ldrh_w(3, 4, PENDING)
    a.and_imm8(3, 3, 15)
    a.cmp_imm(3, 0)
    a.beq_w("panel_idle")
    a.ldr(0, 4, ticks)
    a.tst_imm8(0, 3)
    a.bne_w("panel_idle")
    a.push_w(0x41F0)
    a.ldrb_w(5, 4, CURSOR)
    a.and_imm8(5, 5, 3)
    a.label("panel_search")
    _slot_bit(a, 2, 5)
    a.tst(3, 2)
    a.bne_w("panel_claim")
    a.adds_imm8(5, 1)
    a.and_imm8(5, 5, 3)
    a.b_w("panel_search")
    a.label("panel_claim")
    a.mask_irqs(6)
    a.ldrh_w(3, 4, PENDING)
    a.tst(3, 2)
    a.beq_w("panel_abort")
    a.bics(3, 2)
    a.strh_w(3, 4, PENDING)
    a.ldrb_w(0, 4, enabled)
    a.tst_imm8(0, 4)
    a.beq_w("panel_abort")
    a.ldr_w(8, 4, EPOCH)
    a.adds_imm3(0, 5, 1)
    a.and_imm8(0, 0, 3)
    a.strb_w(0, 4, CURSOR)
    a.lsls_imm(7, 5, 3)
    a.add_reg(7, 4)
    a.addw(7, 7, SLOTS)
    a.addw(1, 4, tx + 3)
    a.movs(0, 2)
    a.strb(0, 1, 0)
    a.movs(0, spec.ver_code)
    a.strb(0, 1, 1)
    a.ldrb_w(0, 4, SEQ)
    a.adds_imm8(0, 1)
    a.strb_w(0, 4, SEQ)
    a.strb(0, 1, 2)
    a.adds_imm8(5, 1)
    a.strb(5, 1, 3)
    for index in range(8):
        a.ldrb(0, 7, index)
        a.strb(0, 1, index + 4)
    a.restore_irqs(6)
    a.ldr_w(0, 4, EPOCH)
    a.cmp_reg(0, 8)
    a.bne_w("panel_done")
    a.label("panel_claimed")
    a.movs(0, CMD)
    a.movs(1, FRAME_LEN - 4)
    a.bl("Send_Uart_Frame")
    a.b_w("panel_done")
    a.label("panel_abort")
    a.restore_irqs(6)
    a.label("panel_done")
    a.pop_w(0x81F0)
    a.label("panel_idle")
    a.bx_lr()
    _emit_transmit(a, spec, tx)


def _emit_transmit(a, spec, tx):
    """Commit each BE byte with the generation check, never mask a UART wait.

    The ordinary blocking HAL has no cancellation point between checking the
    epoch and writing the checksum. Keep it unchanged for all other traffic.
    r4 = engine, r5 = frame, r8 = claimed epoch. The last byte holds the running CRC.
    """
    a.align(4)
    # A timeout can leave a prefix whose expected CRC is F0. Letting
    # any new header follow would finish that old command successfully.
    # Retain UART ownership and resume *only* invalid padding on the next
    # tick, before any ordinary telemetry. Never retain the old payload.
    a.label("Panel_FinishCancelled")
    a.ldrb_w(3, 4, TAIL_NEXT)
    a.cmp_imm(3, 0)
    a.beq_w("panel_idle")
    a.push_w(0x4FF8)
    a.addw(5, 4, tx)
    a.b_w("panel_tx_enter")
    a.label("Panel_Transmit")
    a.push_w(0x4FF8)  # r3..r11, lr
    a.label("panel_tx_enter")
    a.mov32(6, spec.huart2)
    a.mov32(11, USART2)
    a.ldrb_w(7, 4, TAIL_NEXT)
    a.mask_irqs(0)
    a.cmp_imm(0, 0)  # A masked caller cannot safely wait for the clock.
    a.bne_w("panel_tx_refuse")
    a.ldr(1, 6)
    a.cmp_reg(1, 11)
    a.bne_w("panel_tx_refuse")
    a.ldr(1, 6, 8)  # eight data bits
    a.cmp_imm(1, 0)
    a.bne_w("panel_tx_refuse")
    a.ldr_w(1, 6, UART_STATE)
    a.cmp_imm(1, READY)
    a.beq_w("panel_tx_take")
    a.cmp_imm(7, 0)
    a.beq_w("panel_tx_refuse")
    a.cmp_imm(1, BUSY_TX)
    a.bne_w("panel_tx_refuse")
    a.label("panel_tx_take")
    a.movs(1, BUSY_TX)
    a.str_w(1, 6, UART_STATE)
    a.restore_irqs(0)
    a.cmp_imm(7, 0)
    a.beq_w("panel_tx_new")
    # A stalled UART costs just one readiness check per subsequent tick.
    a.ldr_w(1, 11, ISR)
    a.tst_imm8(1, 0x80)
    a.beq_w("panel_tx_return")
    # Other producers can reuse the main-loop scratch buffer between ticks.
    a.movs(1, CMD)
    a.strb(1, 5, 1)
    a.movs(1, FRAME_LEN - 4)
    a.strb(1, 5, 2)
    a.ldrb_w(1, 4, TAIL_CRC)
    a.strb(1, 5, FRAME_LEN - 1)
    a.b_w("panel_tx_start")
    a.label("panel_tx_new")
    a.strb(7, 5, FRAME_LEN - 1)
    a.label("panel_tx_start")
    a.movw(10, 16384)  # also terminate if the millisecond clock stalls
    a.bl(tick_address(spec))
    a.mov(9, 0)
    a.label("panel_tx_poll")
    a.bl(tick_address(spec))
    a.mov(1, 9)
    a.subs_reg(0, 0, 1)
    a.cmp_imm(0, TX_MS)
    a.bcs_w("panel_tx_timeout")
    a.mov(0, 10)
    a.subs_imm8(0, 1)
    a.beq_w("panel_tx_timeout")
    a.mov(10, 0)
    a.ldr_w(1, 11, ISR)
    a.cmp_imm(7, FRAME_LEN)
    a.beq_w("panel_tx_wait_complete")
    a.tst_imm8(1, 0x80)  # TXE
    a.beq_w("panel_tx_poll")
    a.ldrb_reg(2, 5, 7)
    a.label("panel_tx_ready")
    a.mask_irqs(0)
    a.ldrb_w(1, 4, TAIL_NEXT)
    a.cmp_imm(1, 0)
    a.bne_w("panel_tx_invalid")
    a.ldr_w(1, 4, EPOCH)
    a.cmp_reg(1, 8)
    a.beq_w("panel_tx_commit")
    # A reset before the first byte emits nothing. If a prefix has already
    # left the MCU, finish the header, blank the remaining payload and send
    # a deliberately invalid CRC. A later F0 must not complete a stale frame.
    a.label("panel_tx_invalid")
    a.cmp_imm(7, 0)
    a.beq_w("panel_tx_cancel")
    a.cmp_imm(7, 3)
    a.bcc_w("panel_tx_commit")
    a.cmp_imm(7, FRAME_LEN - 1)
    a.beq_w("panel_tx_poison")
    a.movs(2, 0)
    a.b_w("panel_tx_commit")
    a.label("panel_tx_poison")
    a.movs(1, 1)
    a.eors(2, 1)
    a.label("panel_tx_commit")
    a.str_w(2, 11, TDR)
    a.restore_irqs(0)
    a.label("panel_tx_after_byte")
    a.adds_imm8(7, 1)
    a.cmp_imm(7, FRAME_LEN)
    a.beq_w("panel_tx_poll")
    a.label("panel_tx_crc")
    a.ldrb(3, 5, FRAME_LEN - 1)
    a.eors(3, 2)
    a.mov32(1, spec.crc8_table)
    a.ldrb_reg(3, 1, 3)
    a.strb(3, 5, FRAME_LEN - 1)
    a.b_w("panel_tx_poll")
    a.label("panel_tx_wait_complete")
    a.tst_imm8(1, 0x40)  # TC
    a.beq_w("panel_tx_poll")
    a.b_w("panel_tx_release")
    a.label("panel_tx_timeout")
    a.cmp_imm(7, 0)
    a.beq_w("panel_tx_release")
    a.cmp_imm(7, FRAME_LEN)
    a.beq_w("panel_tx_release")
    a.ldrb(1, 5, FRAME_LEN - 1)
    a.strb_w(1, 4, TAIL_CRC)
    a.strb_w(7, 4, TAIL_NEXT)
    a.b_w("panel_tx_return")  # keep BUSY_TX until the invalid suffix is written
    a.label("panel_tx_cancel")
    a.restore_irqs(0)
    a.label("panel_tx_release")
    a.movs(1, 0)
    a.strb_w(1, 4, TAIL_NEXT)
    a.movs(1, READY)
    a.str_w(1, 6, UART_STATE)
    a.label("panel_tx_return")
    a.pop_w(0x8FF8)
    a.label("panel_tx_refuse")
    a.restore_irqs(0)
    a.pop_w(0x8FF8)
