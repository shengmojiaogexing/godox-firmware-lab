"""V860II remote TTL test button (D5 09), distinct from a shutter (D5 19).

The vendor test path writes 50 to the pulse slot. Later brand preparation
can overwrite it with the last exposure. Preserve the board's test value
only on this command. Keep the normal dispatch, readiness gate, GPIO,
interrupt, charge and thermal handlers in place.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import struct


@dataclass(frozen=True)
class TestPath:
    test: int
    select: int
    flag: int
    mode: int
    rx_mode: int
    buffer: int
    profile: int
    normal: int
    fire: int
    exit: int
    lookup45: int
    lookup6: int
    original: str


G1 = {
    # The normal TTL/M path has checked readiness and sync=0x0A at
    # "fire". "exit" is its original no-output epilogue, with pushes balanced.
    "v860iin": TestPath(0xE7E8, 0x7546, 0x3084, 0x38E8, 0x38D2, 0x3942, 0x38F8,
                        0x76B4, 0x8C06, 0x8C64, 0x72D8, 0x7408,
                        "08958091f838853029f48091d238843079f4c0ce843029f48091d238843041f4b9ce"
                        "863029f48091d238843009f44acf0895"),
    "v860iic": TestPath(0x1053A, 0x87B4, 0x3323, 0x3B4F, 0x3B38, 0x3B9C, 0x3B5D,
                        0x894A, 0xA4BA, 0xA518, 0x84E8, 0x864E,
                        "089580915d3b853029f48091383b843079f491ce843029f48091383b843041f48ace"
                        "863029f48091383b843009f436cf0895"),
}


def g1_patches(spec):
    from . import g1_fri as v
    s = G1.get(spec["id"])
    if not s:
        return
    pulse = spec["power_spec"]["pulse_out_lo"]
    cli = b"\xf8\x94"
    original = (cli + v._avr_lds(24, s.flag) + v._avr_ori(24, 10) + v._avr_sts(s.flag, 24)
                + v._avr_lds(24, s.mode) + v._avr_andi(24, 3)
                + v._avr_brne(s.test + 18, s.test + 32)
                + v._avr_ldi(24, 50) + v._avr_ldi(25, 0)
                + v._avr_sts(pulse, 24) + v._avr_sts(pulse + 1, 25))
    # TTL test must set 0A, not OR 0A into a stale HSS (1A) arm.
    # For M and Multi retain the exact OR and the precomputed pulse.
    a = v._AvrAsm(s.test)
    a.emit(cli + v._avr_lds(24, s.flag) + v._avr_lds(25, s.mode) + v._avr_andi(25, 3))
    a.brne("arm")
    a.emit(v._avr_ldi(24, 50) + v._avr_sts(pulse, 24) + v._avr_sts(pulse + 1, 25))
    a.emit(v._avr_ldi(24, 0))
    a.label("arm")
    a.emit(v._avr_ori(24, 10) + v._avr_sts(s.flag, 24))
    code = a.link()
    if len(code) != len(original):
        raise ValueError("Unexpected V860II test entry size")
    yield s.test, original, code, "D5 09 TTL 试闪独立选择普通脉冲，保留手动模式与 D5 19"


def g3_patches(raw):
    from . import cm0_flash as m

    # Only the BL in the normal RF firing path is redirected to the guard.
    # Other callers still enter the profile selector at its original address.
    base, end, call = 0x080122C8, 0x08012310, 0x080125FC
    old = raw[base - 0x08003000:end - 0x08003000] if raw else bytes(end - base)
    if raw and hashlib.sha256(old).hexdigest() != "bd3275ca2e5735e561077c19faf9047df3c474f707edd47f667fbacadf61f168":
        raise ValueError("Unexpected V860II-N G3 pulse selector")
    a = m.Asm(base)
    a.label("stock")
    a.ldr_pc(0, "profile")
    a.emit(m.t_ldrb_imm(0, 0))
    a.emit(m.t_cmp_imm(0, 6))
    a.branch("bls", "valid")
    a.emit(m.t_movs_imm(0, 0))
    a.label("valid")
    a.emit(m.t_lsls_imm(0, 0, 1))
    a.adr_pc(1, "targets")
    a.emit(m.t_ldrh_reg(0, 1, 0))
    a.emit(m.t_movs_imm(1, 8) + m.t_lsls_imm(1, 1, 24))
    a.emit(m.t_adds_reg(0, 0, 1))
    a.emit(b"\x00\x47")  # bx r0, tail call with the original LR
    a.label("test")
    # r7 = &sync at 0x20000438. RX packet at +0xC9 is unaligned on M0.
    a.emit(m.t_movs_imm(2, 0xC9))
    a.emit(m.t_ldrb_reg(0, 7, 2) + m.t_cmp_imm(0, 0xD5))
    a.branch("bne", "stock")
    a.emit(m.t_adds_imm8(2, 1))
    a.emit(m.t_ldrb_reg(0, 7, 2) + m.t_cmp_imm(0, 9))
    a.branch("bne", "stock")
    a.emit(m.t_mov(0, 7) + m.t_subs_imm8(0, 0x36))
    a.emit(m.t_ldrb_imm(0, 0) + m.t_lsls_imm(0, 0, 30))
    a.branch("bne", "stock")
    a.emit(m.t_bx_lr())
    a.align4()
    a.label("profile")
    a.word(0x200004A0)
    a.label("targets")
    for entry in (0xDF88, 0x3E2C, 0xDF88, 0xFC00, 0xE234, 0x8798, 0xE400):
        a.emit(struct.pack("<H", entry | 1))
    code = a.finish()
    if len(code) > len(old):
        raise ValueError("V860II-N G3 pulse selector overflow")
    yield base, old, code.ljust(len(old), b"\x00"), "D5 09 TTL 试闪隔离与原厂六种功率表分派"
    yield call, m.t_bl(call, base), m.t_bl(call, a.labels["test"]), "仅无线普通发光入口核对试闪指令"


def g1_context(spec, pool, patches, ar_on, extended, overdrive, dispatch):
    """Keep E0 camera identity independent of C0=1's two-byte shutter mode."""
    from . import g1_fri as v, avr_direct, hss_avr

    model = spec["id"]
    s = G1[model]
    state = avr_direct.saved_profile(spec, ar_on) + 1
    # Low bit: an addressed E5 has arrived. High nibble: sender in E0.
    # A global E5 is a preflash mask. A B9 resumes native metering. The
    # C0=1 *after* E5 selects D5 19 reception and must not undo metering.
    def mark(pc):
        a = v._AvrAsm(pc)
        a.emit(v._avr_lds(19, state) + v._avr_ori(19, 1) + v._avr_sts(state, 19))
        a.emit(v._avr_ret())
        return a.link()

    def meter(pc):
        a = v._AvrAsm(pc)
        a.emit(v._avr_cpi(22, 0xE5))
        a.brne("send")
        a.emit(v._avr_cpi(24, 80))
        a.breq("send")
        a.emit(v._avr_call(mark_entry))
        a.label("send")
        a.emit(v._avr_jmp(dispatch))
        return a.link()

    def frame(pc):
        a = v._AvrAsm(pc)
        a.emit(v._avr_cpi(22, 0xE0))
        a.breq("header")
        a.emit(v._avr_cpi(22, 0xB9))
        a.breq("clear")
        a.emit(v._avr_cpi(22, 0xC0))
        a.brne("send")
        a.emit(v._avr_cpi(20, 1))
        a.breq("send")
        a.label("clear")
        a.emit(v._avr_sts(state, 1))
        a.label("send")
        a.emit(v._avr_jmp(meter_entry))
        a.label("header")
        a.emit(v._avr_mov(19, 20) + v._avr_andi(19, 0xF0) + v._avr_sts(state, 19) + v._avr_ret())
        return a.link()

    def display_id(pc):
        a = v._AvrAsm(pc)
        a.emit(v._avr_cpi(24, 0x51))
        a.breq("brand")
        a.emit(v._avr_cpi(24, 0x31))
        a.brne("stock")
        a.label("brand")
        # SWAP r24 then remove the E5 marker and convert sender to LCD ID.
        # 0x51 -> 0x15 -> 4 (O), 0x31 -> 0x13 -> 2 (N).
        a.emit(b"\x82\x95" + v._avr_subi(24, 0x11) + v._avr_ret())
        a.label("stock")
        a.emit(v._avr_jmp(read_profile))
        return a.link()

    # The native profile 1 pulse normally comes from the background loop.
    # With no loop tick between E5 and D5 19 it can be a previous exposure,
    # including a preceding test. Refresh it at the normal firing site, never
    # on the HSS path. Do not enter the voltage division with a zero sample.
    def refresh(pc):
        ps = spec["power_spec"]
        a = v._AvrAsm(pc)
        a.emit(v._avr_lds(24, ps["vcap_addr"]) + v._avr_lds(25, ps["vcap_addr"] + 1))
        a.emit(v._avr_or(24, 25))
        a.breq("skip")
        if extended or overdrive:
            a.emit(v._avr_sts(ps["last_pwr_ram"], 1))
        a.emit(v._avr_call(s.normal) + v._avr_jmp(s.fire + 4))
        a.label("skip")
        a.emit(v._avr_jmp(s.exit))
        return a.link()

    def selector():
        # Keep the original function entry for Multi. Hoist its three
        # identical RX checks so the last 24 bytes fit the TTL-only dispatch.
        a = v._AvrAsm(s.select - 2)
        a.label("done")
        a.emit(v._avr_ret())
        a.emit(v._avr_lds(24, s.rx_mode) + v._avr_cpi(24, 4))
        a.brne("done")
        a.emit(v._avr_lds(24, s.profile) + v._avr_subi(24, 4) + v._avr_cpi(24, 2))
        a.brcs("shared")
        a.brne("done")
        a.rjmp(s.lookup6)
        a.label("shared")
        a.rjmp(s.lookup45)
        command_entry = a.pc
        a.emit(v._avr_cpi(24, 9))
        a.breq("resume")
        a.emit(v._avr_cpi(24, 0x19))
        a.brne("stock")
        a.emit(v._avr_lds(24, state) + v._avr_sbrc(24, 0))
        a.emit(v._avr_jmp(refresh_entry))
        a.label("stock")
        stock_entry = a.pc
        a.emit(v._avr_rcall(a.pc, s.select))
        a.label("resume")
        a.emit(v._avr_jmp(s.fire + 4))
        original, code = bytes.fromhex(s.original), a.link()
        if len(code) != len(original):
            raise ValueError("Unexpected V860II pulse selector size")
        patches.append((s.select - 2, original, code, "普通 TTL 测光与试闪分派，保留原厂 Multi 入口"))
        return command_entry, stock_entry

    def normal_gate(pc):
        a = v._AvrAsm(pc)
        a.emit(v._avr_lds(24, s.mode) + v._avr_andi(24, 3))
        a.brne("stock")
        a.emit(v._avr_lds(24, s.rx_mode) + v._avr_cpi(24, 4))
        a.brne("stock")
        a.emit(v._avr_lds(24, s.buffer) + v._avr_cpi(24, 0xD5))
        a.brne("stock")
        a.emit(v._avr_lds(24, s.buffer + 1) + v._avr_jmp(command_entry))
        a.label("stock")
        a.emit(v._avr_jmp(stock_entry))
        return a.link()

    # The extended HSS table consolidates six duplicate lookup bodies.
    # Only use assembler-reported padding after a jump or return.
    slots = {}
    blocks = list(hss_avr.patches(spec, padding=slots)) if extended else []

    def place(fn, desc):
        for idx, (start, old, blob, label) in enumerate(blocks):
            size = slots.get(start, 0)
            if not size:
                continue
            pc = start + len(blob) - size
            code = fn(pc)
            if len(code) > size:
                continue
            if any(blob[-size:]):
                raise ValueError(f"{model} {desc} overlaps HSS instructions")
            del slots[start]
            blocks[idx] = start, old, blob[:-size] + code.ljust(size, b"\0"), label + " / " + desc
            return pc
        return pool.alloc_code(fn, desc)

    mark_entry = place(mark, "Direct EV mark")
    meter_entry = place(meter, "Direct EV group")
    frame_entry = place(frame, "Direct EV source")
    refresh_entry = place(refresh, "TTL pulse refresh")
    command_entry, stock_entry = selector()
    normal_entry = place(normal_gate, "TTL normal dispatch")
    # The fully equipped C board only has 6, 18 and 8 contiguous bytes
    # for the display, spread over three regions. Tail jumps keep one return.
    read_profile = place(lambda _: v._avr_lds(24, s.profile) + v._avr_ret(), "TTL stock display")
    choose_id = place(display_id, "TTL source display")
    display_entry = place(lambda _: v._avr_lds(24, state) + v._avr_jmp(choose_id), "TTL source read")
    patches.extend(blocks)
    patches.append((s.fire, v._avr_call(s.select), v._avr_jmp(normal_entry),
                    "普通 TTL 试闪保留原厂试闪值，精细主闪按本次测光刷新"))
    for pc in ((0x2B60, 0x2CCE) if model == "v860iin" else (0x2E80, 0x2FFE)):
        patches.append((pc, v._avr_lds(24, s.profile), v._avr_call(display_entry),
                        "X3 Pro-O/N 精细 TTL 按来源显示，不改变快门接收配置"))
    patches.extend(_g1_scales(model, state))
    return frame_entry


def _g1_scales(model, state):
    from . import g1_fri as v

    def scale(a, floor):
        # r18 is already clamped. For B9 this is exactly the vendor
        # floor(10 * (v - floor) / 8). For E5 use the project's Direct EV
        # index (5 * (v - floor) + 1) / 4. Preserve the zero register.
        a.emit(v._avr_mov(24, 18) + v._avr_subi(24, floor))
        a.emit(v._avr_ldi(18, 5) + v._avr_mul(24, 18))
        a.emit(v._avr_movw(24, 0) + v._avr_eor(1, 1))
        a.emit(v._avr_lds(18, state) + v._avr_sbrc(18, 0) + v._avr_adiw(24, 1))
        a.emit((v._avr_lsr(25) + v._u16(0x9407 | 24 << 4)) * 2)  # ror r24
        a.emit(v._avr_movw(18, 24))

    if model == "v860iin":
        start = 0x79A2
        original = bytes.fromhex(
            "813e08f080ee813c08f4855e803728f0282f813c18f020ec01c020e7822f90e0880f991f"
            "9c01220f331f220f331f820f931f805694409c0112f4295f3f4f359527953595279535952795")
        a = v._AvrAsm(start)
        a.emit(v._avr_lds(18, state) + v._avr_sbrc(18, 0))
        a.rjmp("clamp")
        # The stock profile adds 27 only through C0 inclusive. Inputs
        # above that saturate to C0, including the vendor E0 cap.
        a.emit(v._avr_cpi(24, 193))
        a.brcc("clamp")
        a.emit(v._avr_subi(24, 256 - 27))
        a.label("clamp")
        a.emit(v._avr_cpi(24, 112))
        a.brcc("top")
        a.emit(v._avr_ldi(24, 112))
        a.label("top")
        a.emit(v._avr_cpi(24, 193))
        a.brcs("scale")
        a.emit(v._avr_ldi(24, 192))
        a.label("scale")
        a.emit(v._avr_mov(18, 24))
        scale(a, 112)
        a.rjmp(start + len(original))
        yield start, original, a.link().ljust(len(original), b"\0"), "HSS 仅标准 B9 应用原厂 +27 修正"
        return

    # C has a second camera/head correction before the normal and HSS
    # table lookups. Skip it for E5 only. Retain all stock clamps.
    for gate, start, floor, clamp, threshold in (
        (0x807C, 0x80E0, 104, 0x80B4, 0xE0),
        (0x8A4C, 0x8AA6, 112, 0x8A7A, 0xD9),
    ):
        original = bytes.fromhex("822f90e0880f991f9c01220f331f220f331f820f931f"
                                 + ("8051" if floor == 104 else "8056")
                                 + "94409c0112f4295f3f4f359527953595279535952795")
        a = v._AvrAsm(start)
        scale(a, floor)
        a.rjmp(start + len(original))
        guard = a.pc
        a.emit(v._avr_lds(18, state) + v._avr_sbrc(18, 0))
        a.rjmp(clamp)
        a.emit(v._avr_cpi(24, threshold))
        a.brcc(gate + 30)
        a.rjmp(gate + 4)
        code = a.link()
        if len(code) != len(original):
            raise ValueError("Unexpected C metering scale size")
        yield start, original, code, "精细 E5 线性映射，B9 沿用机头和机身补偿"
        yield gate, v._avr_cpi(24, threshold) + v._avr_brcc(gate + 2, gate + 30), \
            v._avr_rjmp(gate, guard) + v._avr_nop(), "区分原厂与精细 TTL 测光"


def g3_scales(raw):
    """Share the positive table-index calculation between the two C0=1 paths."""
    from . import cm0_flash as m, legacy_direct

    # Keep the stock table and all post-lookup limiters in place. All three
    # call sites have saved LR. Both meter paths supply r0 = active group B9.
    high, normal, display = 0x08003C56, 0x08003E5E, 0x08006E06
    marker = 0x20000000 + legacy_direct.RECEIVERS["v860iin_g3"].saved + 1
    calc = normal + 8
    tag = normal + 62
    a = m.Asm(high)
    a.emit(m.t_movs_imm(3, 1))
    a.bl(calc)
    a.branch("b", high + 58)
    scale = a.here()
    a.emit(m.t_cmp_imm(0, 112))
    a.branch("bhs", "top")
    a.emit(m.t_movs_imm(0, 112))
    a.label("top")
    a.emit(m.t_cmp_imm(0, 192))
    a.branch("bls", "scale")
    a.emit(m.t_movs_imm(0, 192))
    a.label("scale")
    a.emit(m.t_subs_imm8(0, 112) + m.t_movs_imm(1, 5) + m.t_muls(0, 1))
    a.emit(m.t_adds_reg(0, 0, 2) + m.t_lsrs_imm(0, 0, 2))
    a.ldr_pc(1, 0x08003CF4)
    a.emit(m.t_bx_lr())

    # Keep C0=1 for the full D5 19 trigger. Only an addressed E5 allows the
    # LCD to use the O/N sender. Reuse the stock pointer in this page to
    # read profile 0x200004A0 in the original 58-byte instruction budget.
    if raw and raw[0xCDC:0xCE0] != struct.pack("<I", 0x20000482):
        raise ValueError("Unexpected V860II G3 display base")
    show = a.here()
    a.ldr_pc(0, tag)
    a.emit(m.t_ldrb_imm(0, 0) + m.t_cmp_imm(0, 0x51))
    a.branch("beq", "brand")
    a.emit(m.t_cmp_imm(0, 0x31))
    a.branch("beq", "brand")
    a.ldr_pc(0, 0x08003CDC)
    a.emit(m.t_ldrb_imm(0, 0, 30) + m.t_bx_lr())
    a.label("brand")
    a.emit(m.t_lsrs_imm(0, 0, 4) + m.t_subs_imm8(0, 1) + m.t_bx_lr())
    high_code = a.finish()

    a = m.Asm(normal)
    a.emit(m.t_movs_imm(3, 0))
    a.bl(calc)
    a.branch("b", normal + 66)
    a.ldr_pc(2, tag)
    a.emit(m.t_ldrb_imm(2, 2) + m.t_lsls_imm(2, 2, 31) + m.t_lsrs_imm(2, 2, 31))
    a.branch("bne", "done")
    a.emit(m.t_cmp_imm(0, 207))
    a.branch("bls", "valid")
    a.emit(m.t_movs_imm(0, 207))
    a.label("valid")
    a.emit(m.t_cmp_imm(3, 0))
    a.branch("bne", "offset")
    a.ldr_pc(1, 0x08003EC4)
    a.emit(m.t_ldrb_imm(1, 1) + m.t_lsls_imm(1, 1, 28) + m.t_lsrs_imm(1, 1, 28))
    a.emit(m.t_cmp_imm(1, 14))
    a.branch("beq", "done")
    a.label("offset")
    a.ldr_pc(1, 0x08003EC8)
    a.emit(m.t_ldrb_imm(1, 1) + m.t_subs_reg(0, 0, 1) + b"\xc0\xb2")  # uxtb r0
    a.emit(m.t_cmp_imm(3, 0))
    a.branch("beq", "done")
    a.emit(m.t_cmp_imm(0, 192))
    a.branch("bhi", "done")
    a.emit(m.t_adds_imm8(0, 35))
    a.label("done")
    a.branch("b", scale)
    a.align4()
    if a.here() != tag:
        raise ValueError(f"Unexpected V860II G3 marker literal {a.here():#x}")
    a.word(marker)
    for start, count, expected, code, desc in (
        (high, 58, "4ea81e3af4339e33", high_code, "HSS"),
        (normal, 66, "be8c1a248e2c65d9", a.finish(), "正常"),
        (display, 6, "823eb11c4c98914b", m.t_bl(display, show) + m.t_movs_imm(6, 0x77), "来源显示"),
    ):
        off = start - 0x08003000
        original = raw[off:off + count] if raw else bytes(count)
        if len(code) != count or (raw and hashlib.sha256(original).hexdigest()[:16] != expected):
            raise ValueError(f"Unexpected V860II G3 site {start:#x} ({len(code)}/{count})")
        yield start, original, code, "精细 TTL 与原厂 B9 分开处理：" + desc
