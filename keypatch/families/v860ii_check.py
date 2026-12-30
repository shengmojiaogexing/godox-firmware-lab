"""Execute the generated V860II radio and pulse paths in offline verification.

The test fixtures substitute RF input, ADC feedback, delays and external I/O.
They check programmed values and control flow. They cannot measure light.
Keep Unicorn optional for AVR-only and mobile builds.
"""
from __future__ import annotations

import struct


class _Memory(bytearray):
    """Record writes to the XMEGA timer's period and compare buffers."""

    def __init__(self, initial):
        super().__init__(initial)
        self.pwm = []

    def __setitem__(self, addr, value):
        super().__setitem__(addr, value)
        if addr == 0x83F:
            self.pwm.append((self[0x836] | self[0x837] << 8, self[0x83E] | value << 8))


class AVR:
    def __init__(self, spec, payload):
        from . import avr_direct, g1_fri, v860ii_ttl
        model = spec["id"]
        self.model = model
        n = model == "v860iin"
        self.spec = spec
        self.power = ps = self.spec["power_spec"]
        self.fe = fe = self.spec["flash_ext"]
        self.path = p = v860ii_ttl.G1[model]
        self.profile, self.energy = avr_direct.RX[model]
        self.slot = int(fe["gr_1based"])
        self.entry = fe["rf_entry"] - 4
        self.ready = 0x305D if n else 0x3313
        self.hss = 0x8096 if n else 0x9440
        self.index = 0x38D6 if n else 0x3B39
        self.period = 0x306A if n else 0x331D
        self.compare = 0x38C1 if n else 0x3B2B
        self.normal = p.normal
        self.views = (0x2B60, 0x2CCE) if n else (0x2E80, 0x2FFE)
        self.test = 0xE7B8 if n else 0x1050A
        self.end = 0xE858 if n else 0x105AA
        self.delay = 0xD254 if n else 0xEEEC
        self.cleanup = 0x6CEA if n else 0x7DD6
        self.cpu = e = g1_fri.AvrEmu(payload)
        e.load_data_section(ps["df"])
        self.mem = e.sram = _Memory(e.sram)
        self.pwm = self.mem.pwm
        self.mem[fe["gr_ram"]] = self.slot
        self.mem[fe["ext_gr_ram"]] = 0
        self.mem[p.mode] = 0
        self.mem[p.rx_mode] = 4
        self.mem[self.ready] = 1
        # ADC conversion complete and a synthetic, nonzero feedback sample.
        self.mem[0x246] = 1
        struct.pack_into("<H", self.mem, 0x250, 3475)
        self.mem[ps["tbl2_ram"]] = 1
        self.mem[self.profile] = 4
        self.mem[ps["pwr_arr"] + self.slot] = 24
        struct.pack_into("<H", self.mem, ps["vcap_addr"], 330)
        struct.pack_into("<H", self.mem, ps["pulse_out_lo"], 3000)

    def run(self, entry, expected=None, budget=3000):
        e = self.cpu
        saved = e.sp
        if not e.run(entry, max_insns=budget) or e.sp != saved or (expected is not None and e.pc != expected):
            raise AssertionError((self.model, hex(entry), hex(e.pc), e.insns, e.stop_reason, e.sp - saved))

    def prop(self, group, key, value):
        e = self.cpu
        e.regs[24], e.regs[22], e.regs[20] = group, key, value
        self.mem[self.path.buffer:self.path.buffer + 4] = bytes([0xA9, group, key, value])
        self.run(self.entry)

    def show(self):
        outputs = []
        for addr in self.views:
            self.cpu.stubs = {addr + 4: lambda _: "stop"}
            self.run(addr, addr + 4)
            outputs.append(self.cpu.regs[24])
        self.cpu.stubs.clear()
        if outputs[0] != outputs[1]:
            raise AssertionError((self.model, "inconsistent profile indicators", outputs))
        return outputs[0]

    def trigger(self, cmd=9, mode=0, sync=None, ready=1):
        p = self.path
        self.pwm.clear()
        if sync is None:
            sync = self.mem[p.flag]
        self.mem[p.mode] = mode
        self.mem[p.flag] = sync
        self.mem[self.ready] = ready
        if cmd is None:
            # A pre-armed native shutter fires on the RF edge, before the
            # second byte is read. Exercise its own branch and radio reset.
            self.mem[p.buffer] = 0xD5
        else:
            self.mem[p.buffer:p.buffer + 4] = bytes([0xD5, cmd, 0, 0])
        self.cpu.i = 0
        delays = []
        self.cpu.stubs = {
            self.end: lambda _: "stop",
            self.delay: lambda e: delays.append(e._get16(24)), self.cleanup: lambda _: None,
        }
        if cmd is None:
            reset = (0xDD6E, 0x109D6) if self.model == "v860iin" else (0xFA0A, 0x14BDE)
            self.cpu.stubs.update({pc: lambda _: None for pc in reset})
            self.cpu.stubs[self.test] = lambda _: "stop"
            self.run(self.test - 62, self.test, budget=300000)
            if self.mem[p.buffer]:
                raise AssertionError("pre-armed shutter did not consume the RF edge")
        else:
            self.run(self.test, self.end, budget=300000 if sync == 26 else 3000)
        self.cpu.stubs.clear()
        if self.mem[p.flag] or self.cpu.i != 1:
            raise AssertionError("D5 command did not restore interrupt/arm state")
        return delays

    def timer(self, high=True):
        self.mem[self.path.flag] = 26 if high else 10
        normal = self.path.select if self.mem[self.profile] in (4, 5, 6) else self.normal
        self.run(self.hss if high else normal)
        if high:
            return self.mem[self.index], self.mem[self.compare], self.mem[self.period]
        return self.mem[self.index], struct.unpack_from("<H", self.mem, self.power["pulse_out_lo"])[0]


class G3:
    def __init__(self, image):
        from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_MCLASS, UC_MODE_THUMB, Uc
        from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0
        self.u = u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        u.mem_map(0x08000000, 0x20000)
        u.mem_map(0x20000000, 0x4000)
        u.mem_write(0x08003000, image)
        # Synthetic timer registers, including ARR/CCR. Let the original
        # firing routine program the timer and run its full feedback loop.
        self.tim = 0x40012C00
        u.mem_map(self.tim & ~0xFFF, 4096)
        u.mem_write(0x200006E8, struct.pack("<I", self.tim))
        # A synthetic ADC reading in the board's steady regulation range.
        u.mem_write(0x200003B6, struct.pack("<H", 510))
        self.sp, self.stop = 0x20003000, 0x20003F00
        for addr, val in {0x434: 1, 0x43F: 1, 0x4A0: 4, 0x402: 0, 0x457: 0xFF,
                          0x438: 0, 0x44C: 1, 0x40E: 24}.items():
            self.put(addr, val)
        u.mem_write(0x2000044A, struct.pack("<H", 330))
        u.mem_write(0x20000462, struct.pack("<H", 3000))
        self.pulses = []
        self.pwm = []

        def compare(u, access, addr, size, value, data):
            period = int.from_bytes(u.mem_read(self.tim + 0x2C, 4), 'little')
            self.pwm.append((period + 1, value + 1))

        u.hook_add(UC_HOOK_MEM_WRITE, compare, begin=self.tim + 0x34, end=self.tim + 0x34)

        def io(u, addr, size, data):
            if addr == 0x08013E30:
                self.pulses.append(u.reg_read(UC_ARM_REG_R0))
            if addr in (0x0800B530, 0x0800B694, 0x0800BC40):
                u.reg_write(UC_ARM_REG_R0, 0)  # HAL OK
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)

        # Radio read, pins, delay/flash output, housekeeping and radio reset.
        for pc in (0x08014398, 0x0800A096, 0x08013DA0, 0x08013E30,
                   0x0800B6EC, 0x08011434, 0x080144F8, 0x0801442A,
                   0x0800B530, 0x0800B694, 0x0800BC40, 0x08008D74, 0x08008D1C):
            u.hook_add(UC_HOOK_CODE, io, begin=pc, end=pc)

    def put(self, addr, value):
        self.u.mem_write(0x20000000 + addr, bytes([value]))

    def get(self, addr):
        return self.u.mem_read(0x20000000 + addr, 1)[0]

    def call(self, pc, *args, end=None, count=10000):
        from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                                       UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_SP)
        u = self.u
        end = end or self.stop
        u.reg_write(UC_ARM_REG_LR, self.stop | 1)
        u.reg_write(UC_ARM_REG_SP, self.sp)
        for reg, value in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2), args):
            u.reg_write(reg, value)
        u.emu_start(pc | 1, end, count=count)
        if u.reg_read(UC_ARM_REG_PC) != end or u.reg_read(UC_ARM_REG_SP) != self.sp:
            raise AssertionError(("G3", hex(pc), hex(u.reg_read(UC_ARM_REG_PC)), u.reg_read(UC_ARM_REG_SP)))
        return u.reg_read(UC_ARM_REG_R0)

    def prop(self, group, key, value):
        self.u.mem_write(0x20000501, bytes([0xA9, group, key, value]))
        self.call(0x0800F35C, group, key, value)

    def show(self):
        return self.call(0x08006E06, end=0x08006E0C)

    def trigger(self, cmd=9, mode=0, sync=None, ready=1):
        from unicorn.arm_const import UC_ARM_REG_PRIMASK
        if sync is None:
            sync = self.get(0x438)
        self.pulses.clear()
        self.pwm.clear()
        self.put(0x402, mode)
        self.put(0x438, sync)
        self.put(0x44C, ready)
        self.u.mem_write(0x20000501, b"\xd5" if cmd is None else bytes([0xD5, cmd, 0, 0]))
        self.call(0x0800E5D0, count=500000 if sync == 26 else 10000)
        if cmd is None and self.get(0x501):
            raise AssertionError("pre-armed shutter did not consume the RF edge")
        if self.u.reg_read(UC_ARM_REG_PRIMASK) or self.get(0x438):
            raise AssertionError("D5 command did not restore interrupt/arm state")
        return list(self.pulses)

    def timer(self, high=True):
        self.put(0x438, 26 if high else 10)
        self.call(0x08009340 if high else 0x080122C8)
        if high:
            return self.get(0x4AA), self.get(0x482), self.get(0x466)
        return self.get(0x4AA), int.from_bytes(self.u.mem_read(0x20000462, 2), "little")


def direct(dev, value, high=True, source=0x50):
    dev.prop(80, 0xE0, source | int(high))
    dev.prop(80, 0xB3, int(high))
    dev.prop(10, 0xE5, value)
    if high:
        dev.prop(80, 0xC0, 1)


def standard(dev, value, high=True, profile=1):
    dev.prop(80, 0xC0, profile)
    dev.prop(80, 0xB3, int(high))
    dev.prop(10, 0xB9, value)


def verify(dev):
    """Run after generation as well as in the independent transmitter tests."""
    arm = isinstance(dev, G3)
    test = [50] if arm else [8, 50, 1000]
    standard(dev, 255, False, profile=4)
    ok = dev.trigger() == test and not dev.pwm
    ok &= not dev.trigger(ready=0) and not dev.pwm
    direct(dev, 166, False)
    dev.prop(80, 0xB4, 2)
    # No background poll or timer helper between metering and the shutter.
    ok &= dev.trigger(25) == ([434] if arm else [8, 190, 1000]) and not dev.pwm
    direct(dev, 128)
    dev.prop(80, 0xB4, 2)
    ok &= dev.show() == 4
    dev.trigger(25)
    ok &= len(dev.pwm) == (81 if arm else 151)
    ok &= bool(dev.pwm) and dev.pwm[0] == ((320, 33) if arm else (400, 35))
    ok &= dev.trigger() == test and not dev.pwm
    for high in (False, True):
        direct(dev, 116 if high else 136, high, source=0x30)
        dev.prop(80, 0xB4, 2)
        ok &= dev.show() == 2
        ok &= (dev.get(0x4A0) if arm else dev.mem[dev.profile]) == 1
        pulse = dev.trigger(25)
        if high:
            ok &= bool(dev.pwm) and dev.pwm[0] == ((320, 33) if arm else (400, 32))
        else:
            ok &= pulse == ([56] if arm else [8, 55, 1000]) and not dev.pwm
        ok &= dev.trigger() == test and not dev.pwm
        dev.prop(10, 0xB9, 128)
        ok &= dev.show() == 1
    standard(dev, 128)
    ok &= dev.show() == 1
    return ok, "V860II TTL 试闪、未就绪、连续测光主闪、HSS 定时器、O/N 来源及协议恢复"
