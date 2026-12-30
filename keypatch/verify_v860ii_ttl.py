"""X3 Pro-O and O/N source handling on V860II-N (G1/G3) and V860II-C (G1).

Run from repository root with python keypatch/verify_v860ii_ttl.py -v.
Only local images are used. Signal, capacitors and emitted light are not modeled.
"""
from __future__ import annotations

from functools import lru_cache
import itertools
import unittest

from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

import fri
import verify_hss as tx
from devices import load
from families import avr_direct, g1_fri
from families.v860ii_check import AVR, G3, direct, standard

MODELS = ("v860iin", "v860iic", "v860iin_g3")


@lru_cache(None)
def firmware(model, stock=False, ar=True, extended=True):
    raw = tx._original(model)
    if not stock:
        opts = {"anti_replay": ar}
        if model != "x3proo":
            opts["unlock_1024"] = extended
        raw = load(model).apply(raw, 0x5261, options=opts)[0]
    return fri.unpack_fri(raw)["payload"] if model in avr_direct.RX else raw


@lru_cache(None)
def send_test(proto, key, begin=0x08025422, end=0x08025434):
    """Run the native redundant test burst with the shoe disconnected."""
    model = "x3proo"
    radio = tx._Transmitter(model, firmware(model), proto, 1, mode=key)
    radio.call(tx.GROUP_SEND[model])
    setup = list(radio.fifo)
    radio.fifo.clear()
    sp = radio.u.reg_read(UC_ARM_REG_SP)
    radio.u.emu_start(begin | 1, end, count=250000)
    if radio.u.reg_read(UC_ARM_REG_PC) != end or radio.u.reg_read(UC_ARM_REG_SP) != sp:
        raise AssertionError("X3 Pro-O test burst did not finish")
    return setup, radio.fifo


@lru_cache(None)
def send_shot(proto, hss, key=0):
    """Run both MCUs, a group refresh, the actual shutter and test command."""
    m = "x3proo"
    image = firmware(m)
    radio = tx._Transmitter(m, image, proto, 1, mode=key)
    radio.call(tx.GROUP_SEND[m])
    setup = list(radio.fifo)
    radio.fifo.clear()
    radio.feed(tx._shoe(m, image, proto, hss, 1))
    frames = list(radio.fifo)
    radio.fifo.clear()
    radio.fire()
    shutter = list(radio.fifo)
    return setup, frames, shutter, send_test(proto, key)[1]


def board(model, **options):
    data = firmware(model, **options)
    return G3(data) if model == "v860iin_g3" else AVR(load(model).SPEC, data)


class V860Regression(unittest.TestCase):
    def test_no_shoe_repeated_test_bursts(self):
        for proto, key in itertools.product((0, 1), (0, 1, 2)):
            for start, end in ((0x08025422, 0x08025434), (0x080307DC, 0x080307F0),
                               (0x0803039E, 0x080303C0)):
                setup, burst = send_test(proto, key, start, end)
                if key == 2:
                    # The normal protected transport tests exercise validation.
                    self.assertEqual([len(frame) for frame in burst], [12, 12])
                    continue
                self.assertEqual(burst, [b"\xd5\x09"] * (2 * (key + 1)))
                for model in MODELS:
                    with self.subTest(model=model, proto=proto, key=key, start=start):
                        dev = board(model)
                        for frame in setup[::key + 1]:
                            dev.prop(*frame[1:])
                        for cmd in burst[::key + 1]:
                            self.assertEqual(dev.trigger(cmd[1]), [50] if isinstance(dev, G3) else [8, 50, 1000])
                            self.assertFalse(dev.pwm)
                        self.assertEqual(dev.trigger(ready=0), [])

    def test_g1_ttl_refresh_disables_manual_power_without_spinning(self):
        devices = ("v860iin", "v860iic", "v860iis", "v860iif", "v860iio",
                   "tt685n", "tt685s", "tt685f", "tt685o", "ad360iin")
        for model in devices:
            with self.subTest(model=model):
                spec = load(model).SPEC
                fe, ps = spec["flash_ext"], spec["power_spec"]
                slot = int(fe["gr_1based"])
                cpu = g1_fri.AvrEmu(firmware(model))
                cpu.load_data_section(ps["df"])
                cpu.sram[fe["gr_ram"]] = slot
                cpu.sram[fe["ext_gr_ram"]] = 0
                sp = cpu.sp
                for wire in (10, 80):
                    for power in (0, 70, 0xFF, 0xFF, 70):
                        cpu.regs[24], cpu.regs[22], cpu.regs[20] = wire, 0xBC, power
                        self.assertTrue(cpu.run(fe["rf_entry"] - 4, max_insns=1200), (model, power))
                        self.assertEqual(cpu.sp, sp)
                        value = cpu.sram[ps["pwr_arr"] + slot]
                        if power == 0xFF:
                            self.assertEqual(value, 0xFF)
                            self.assertEqual(cpu.sram[ps["disp_arr"] + slot], 0)
                        else:
                            self.assertNotEqual(value, 0xFF)

    def test_off_camera_test_does_not_reuse_meter_or_high_speed(self):
        for model in MODELS:
            with self.subTest(model=model):
                dev = board(model)
                normal = [50] if model.endswith("_g3") else [8, 50, 1000]
                for value in range(256):
                    standard(dev, value, False, profile=4)
                    self.assertEqual(dev.trigger(), normal, value)
                    direct(dev, value)
                    self.assertEqual(dev.trigger(sync=26), normal, value)
                self.assertEqual(dev.trigger(ready=0), [])
                for profile in (0, 1, 2, 3, 4, 5, 6, 7, 255):
                    standard(dev, 255, False, profile=profile)
                    self.assertEqual(dev.trigger(), normal)

    def test_test_button_and_shutter_remain_distinct(self):
        for model in MODELS:
            with self.subTest(model=model):
                for mode in (0, 1):
                    for profile in (1, 2, 3, 4, 5, 6, 255):
                        old, new = board(model, stock=True), board(model)
                        for dev in (old, new):
                            standard(dev, 77, False, profile)
                        cmd = 9 if mode else 25
                        # Compare equal initial pulse slots, including native
                        # cases where the firmware expects prior preparation.
                        actual = new.trigger(cmd, mode, 10)
                        self.assertEqual(actual, old.trigger(cmd, mode, 10), (model, profile, mode))
                        if not mode and profile == 4:
                            self.assertNotIn(50, actual)

    def test_complete_olympus_sequence_including_key_and_group_changes(self):
        for model, ar, extended in itertools.product(MODELS, (False, True), (False, True)):
            with self.subTest(model=model, ar=ar, extended=extended):
                dev = board(model, ar=ar, extended=extended)
                for proto, hs, key in itertools.product((0, 1), (0, 1), (0, 1)):
                    setup, frames, shutter, test = send_shot(proto, hs, key)
                    self.assertIn(bytes.fromhex("a90ab100"), setup)
                    self.assertIn(bytes.fromhex("a90abcff"), setup)
                    self.assertTrue(test and all(f == b"\xd5\x09" for f in test))
                    self.assertTrue(shutter and all(f == b"\xd5\x19" for f in shutter))
                    if hs:
                        self.assertEqual(len(shutter), key + 1)
                    if proto:
                        self.assertIn(bytes((0xA9, 80, 0xE0, 0x50 | hs)), frames)
                        self.assertEqual(bytes.fromhex("a950c001") in frames, bool(hs))
                    else:
                        self.assertIn(bytes.fromhex("a950c004"), frames)
                    # Each KEY pair represents two channels. A tuned
                    # receiver sees only one copy per transmitted property.
                    for frame in setup[::key + 1]:
                        self.assertEqual(frame[0], 0xA9)
                        dev.prop(*frame[1:])
                    expected = [50] if isinstance(dev, G3) else [8, 50, 1000]
                    # A test press with no hot-shoe event, before any metering.
                    self.assertEqual(dev.trigger(test[0][1]), expected)
                    self.assertFalse(dev.pwm)
                    for frame in frames[::key + 1]:
                        self.assertEqual(frame[0], 0xA9)
                        dev.prop(*frame[1:])
                    arm = dev.get(0x438) if isinstance(dev, G3) else dev.mem[dev.path.flag]
                    self.assertEqual(arm, 26 if hs else 10, (proto, hs, key))
                    self.assertEqual(dev.show(), 4)
                    # Use the board's actual B4 arm and reach PWM/normal output
                    # without polling the power table between E5 and D5.
                    pulse = dev.trigger(shutter[0][1])
                    if hs:
                        self.assertEqual(len(dev.pwm), 81 if isinstance(dev, G3) else 151)
                        self.assertTrue(all(0 < compare < period for period, compare in dev.pwm))
                        if proto:
                            self.assertEqual(dev.pwm[0], (320, 57 if isinstance(dev, G3) else 55))
                    else:
                        self.assertFalse(dev.pwm)
                        if proto:
                            self.assertEqual(pulse, [434] if isinstance(dev, G3) else [8, 190, 1000])
                    self.assertEqual(dev.trigger(test[0][1]), expected)
                    self.assertFalse(dev.pwm)
                    timer = dev.timer(hs)
                    if proto and hs:
                        self.assertEqual(timer[0], 59)
                    if proto:
                        dev.prop(11, 0xE5, 255)
                        dev.prop(80, 0xE5, 31)
                        self.assertEqual(dev.show(), 4)
                        self.assertEqual(dev.timer(hs), timer)
                    standard(dev, 77, profile=1)
                    self.assertEqual(dev.show(), 1)
                    dev.prop(80, 0xC0, 4)
                    self.assertEqual(dev.show(), 4)
                    # Finish the isolated lookup before the next physical cycle.
                    if isinstance(dev, G3):
                        dev.put(0x438, 0)
                    else:
                        dev.mem[dev.path.flag] = 0

    def test_receiver_group_change_does_not_accept_another_groups_meter(self):
        for model in MODELS:
            dev = board(model)
            arm = isinstance(dev, G3)
            # Exercise G3 A/B/C and the complete G1 A..F,0..9 receiver mapping.
            for group in range(3 if arm else 16):
                with self.subTest(model=model, group=group):
                    if arm:
                        dev.put(0x434, 1 + group)
                        dev.put(0x43F, 1 + group)
                    else:
                        # Extended groups share the first native power slot.
                        first = int(dev.fe["gr_1based"])
                        index = group if group < (3 if first else 5) else 0
                        dev.mem[dev.fe["gr_ram"]] = first + index
                        dev.mem[dev.fe["ext_gr_ram"]] = group
                    wire = (10 + group) & 15
                    dev.prop(80, 0xC0, 4)
                    dev.prop(wire, 0xB1, 0)
                    dev.prop(wire, 0xBC, 255)
                    self.assertEqual(dev.trigger(), [50] if arm else [8, 50, 1000])
                    dev.prop(80, 0xE0, 0x51)
                    dev.prop(80, 0xB3, 1)
                    dev.prop(wire, 0xE5, 128)
                    dev.prop(80, 0xC0, 1)
                    self.assertEqual(dev.show(), 4)
                    self.assertEqual(dev.timer()[0], 20)
                    dev.prop((wire + 1) & 15, 0xE5, 190)
                    self.assertEqual(dev.timer()[0], 20)
                    dev.prop(80, 0xE0, 0x50)
                    dev.prop(80, 0xB3, 0)
                    dev.prop(wire, 0xE5, 166)
                    dev.prop(80, 0xB4, 2)
                    self.assertEqual(dev.trigger(25), [434] if arm else [8, 190, 1000])

    def test_g3_lost_hss_shutter_expires_before_a_later_test(self):
        # The native O receiver can fire on the radio edge before reading D5
        # while armed. Exercise the real expiry routine, not a host-side reset.
        for proto, key in itertools.product((0, 1), repeat=2):
            with self.subTest(proto=proto, key=key):
                dev = board("v860iin_g3")
                setup, frames, _, test = send_shot(proto, 1, key)
                for frame in setup[::key + 1] + frames[::key + 1]:
                    dev.prop(*frame[1:])
                self.assertEqual(dev.get(0x438), 26)
                self.assertEqual(dev.get(0x3AF), 0)
                for _ in range(200):
                    dev.call(0x08008CA8)
                self.assertEqual(dev.get(0x438), 26)
                dev.call(0x08008CA8)
                self.assertEqual(dev.get(0x438), 0)
                self.assertEqual(dev.get(0x455), 0)
                self.assertFalse(dev.pulses or dev.pwm)
                self.assertEqual(dev.trigger(test[0][1]), [50])
                self.assertFalse(dev.pwm)

    def test_immediate_g1_shutter_uses_current_sample(self):
        for model, ar, extended in itertools.product(MODELS[:2], (False, True), (False, True)):
            with self.subTest(model=model, ar=ar, extended=extended):
                dev = board(model, ar=ar, extended=extended)
                reference = board(model, ar=ar, extended=extended)
                for value in (192, 112, 166, 128, 104, 192):
                    direct(reference, value, False)
                    expected = reference.timer(False)[1]
                    direct(dev, value, False)
                    dev.prop(80, 0xB4, 2)
                    self.assertEqual(dev.trigger(25), [8, expected, 1000])
                    self.assertEqual(dev.trigger(), [8, 50, 1000])
                vcap = dev.power["vcap_addr"]
                dev.mem[vcap:vcap + 2] = bytes(2)
                direct(dev, 192, False)
                self.assertEqual(dev.trigger(25, sync=10), [])
                self.assertFalse(dev.pwm)

    def test_display_requires_directed_meter_and_only_overrides_known_sources(self):
        for model, ar, extended in itertools.product(MODELS, (False, True), (False, True)):
            dev = board(model, ar=ar, extended=extended)
            for sender, high in itertools.product(range(0, 256, 16), (False, True)):
                with self.subTest(model=model, ar=ar, extended=extended, sender=sender, hs=high):
                    standard(dev, 128, high, profile=1)
                    dev.prop(80, 0xE0, sender | 8 | int(high))
                    dev.prop(80, 0xE5, 31)
                    dev.prop(11, 0xE5, 255)
                    self.assertEqual(dev.show(), 1)
                    dev.prop(10, 0xE5, 128)
                    dev.prop(80, 0xC0, 1)
                    self.assertEqual(dev.show(), {0x30: 2, 0x50: 4}.get(sender, 1))
                    dev.prop(10, 0xB9, 77)
                    self.assertEqual(dev.show(), 1)
                    dev.prop(80, 0xC0, 4)
                    self.assertEqual(dev.show(), 4)

    def test_preflash_mask_cannot_create_direct_metering(self):
        for model in MODELS:
            with self.subTest(model=model):
                dev = board(model)
                standard(dev, 128)
                expected = dev.timer()
                dev.prop(80, 0xE0, 0x51)
                dev.prop(80, 0xE5, 31)
                dev.prop(11, 0xE5, 255)
                self.assertEqual(dev.show(), 1)
                self.assertEqual(dev.timer(), expected)
                direct(dev, 128)
                self.assertEqual(dev.show(), 4)
                self.assertEqual(dev.timer()[0], 20)
                dev.prop(10, 0xB9, 128)
                self.assertEqual(dev.show(), 1)
                self.assertEqual(dev.timer(), expected)

    def test_hss_meter_to_timer_and_standard_handoff(self):
        for model in MODELS:
            with self.subTest(model=model):
                old, new = board(model, stock=True), board(model)
                for setting in ((0, 8, 31, 192, 255) if isinstance(new, G3) else (1, 2)):
                    for dev in (old, new):
                        if isinstance(dev, G3):
                            dev.put(0x428, setting)
                        else:
                            dev.mem[dev.power["tbl2_ram"]] = setting
                    for value in range(256):
                        direct(new, value)
                        slot, compare, period = new.timer()
                        self.assertEqual(slot, max(0, min(100, (5 * (value - 112) + 1) // 4)), value)
                        self.assertGreater(compare, 0)
                        self.assertGreater(period, 0)
                        for high in (True, False):
                            standard(new, value, high)
                            standard(old, value, high)
                            self.assertEqual(new.timer(high), old.timer(high), (value, high, setting))
                            if not high:
                                direct(new, value, False)
                                lower = 112 if isinstance(new, G3) else 104
                                bias = 0 if model == "v860iin" else 1
                                expected = (5 * (min(192, max(lower, value)) - lower) + bias) // 4
                                self.assertEqual(new.timer(False)[0], expected, value)


if __name__ == "__main__":
    unittest.main()
