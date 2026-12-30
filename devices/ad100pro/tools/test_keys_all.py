#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exercise the AD100pro V1.2 matrix scanner and PB0 interrupt in emulation."""
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'emu'))
import boottest as bt  # noqa: E402
import core  # noqa: E402

SETTLE = 8_000_000
STEP = 1_500_000

# Each position is (public key ID, expected bit in the firmware's key mask).
# The debug utility numbers all 15 coordinates, the emulator only 10 switches.
KEYS = (
    ('k0', 1), ('k1', 2), ('k2', 4), (None, 0), (None, 0),
    ('k3', 8), ('k4', 16), (None, 0), (None, 0), (None, 0),
    ('k5', 64), ('k6', 128), ('k7', 256), ('k9', 512), ('k8', 32),
)


def scan(uc):
    # Force the fifth tick, then stop after the final column has been read
    # and before the software debounce stage consumes R4.
    uc.mem_write(0x2000016E, b'\x04')
    uc.reg_write(bt.UC_ARM_REG_SP, 0x20000CD0)
    uc.emu_start(0x08008D01, 0x08008E80, count=10000)
    if uc.reg_read(bt.UC_ARM_REG_PC) != 0x08008E80:
        raise AssertionError('matrix scanner did not reach the debounce stage')
    return uc.reg_read(bt.UC_ARM_REG_R4)


def verify_scanner():
    debug = bt.Emu(None)
    debug.key_window = ''
    board = core.Emulator(firmware_path=bt.FW, trace=False)
    board.reset_to_app()
    # Match the column pull-ups from the V1.2 GPIO initialization routine.
    board.devices['GPIOC'].write(0x0C, sum(1 << (i * 2) for i in (10, 11, 12, 7)))
    board.devices['GPIOD'].write(0x0C, 1 << 4)
    for pos, (key, mask) in enumerate(KEYS):
        row, col = divmod(pos, 5)
        coord = f'r{row}c{col}'
        debug.vkeys = {pos}
        pressed, mapped = board.key_down(coord)
        if pressed != (key is not None) or (pressed and key != mapped):
            raise AssertionError((coord, 'expected', key, 'got', pressed, mapped))
        observed = scan(debug.uc), scan(board._uc)
        if observed != (mask, mask):
            raise AssertionError((coord, key, 'expected', mask, 'got', observed))
        if pressed:
            if not board.key_up(key)[0] or scan(board._uc):
                raise AssertionError((coord, 'stuck key'))
    if board.key_down('key86')[0] or board.key_down('k10')[0]:
        raise AssertionError('nonexistent switch was accepted')
    print('PASS matrix scanner: 10 switches, 5 empty positions, key release')


def verify_power(e):
    pr = 0x40010414
    if struct.unpack_from('<I', e.image, 21 * 4)[0] != (e.power_handler | 1):
        raise AssertionError('unexpected IRQ5 handler')
    e.vkeys.clear()
    e.power_at = e.insn
    e.power_off_at = e.insn + 600000
    start = len(e.log)
    e.run(1300000)
    events = [op for op, addr, _, value, *_ in e.log[start:] if addr == pr and value & 1]
    if not e.power_injected or e.power_pressed or e.saved_ctx is not None or e.isr_pending:
        raise AssertionError('PB0 press, release or IRQ5 return failed')
    if 'R' not in events or 'W' not in events or events.index('R') > events.index('W') or e.mmio[pr] & 1:
        raise AssertionError(('EXTI0 pending not acknowledged', events, e.mmio[pr]))
    print('PASS PB0: IRQ5 read pending bit, cleared it and returned')


def snap(e):
    ram = bytes(e.uc.mem_read(0x20000000, 0x2000))
    lcd = bytes(e.lcd.ram[p][x] for p in range(8) for x in range(128))
    return ram, lcd


def main():
    verify_scanner()
    e = bt.Emu(None)
    e.run(SETTLE)
    prev_ram, prev_lcd = snap(e)
    print(f'settled at insn={e.insn} pc=0x{e.last_pc:08X}')
    print(f'{"key":>4}  {"RAMdiff":>7}  {"LCDdiff":>7}  changed_offsets')
    for k in range(15):
        e.vkeys = {k}
        base = e.insn
        e.key_window = f'{base}:{base + 600000}'
        e.run(STEP)
        ram, lcd = snap(e)
        diffs = [i for i in range(0x2000) if ram[i] != prev_ram[i]]
        lcd_d = sum(1 for a, b in zip(lcd, prev_lcd) if a != b)
        extra = ''
        if diffs:
            extra = ', '.join(f'0x{0x20000000 + i:08X}' for i in diffs[:8])
        print(f'{k:>4}  {len(diffs):>7}  {lcd_d:>7}  {extra}')
        prev_ram, prev_lcd = ram, lcd
    verify_power(e)


if __name__ == '__main__':
    main()
