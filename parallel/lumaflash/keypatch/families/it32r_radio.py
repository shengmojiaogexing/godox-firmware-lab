"""Test5 radio overlay. Install after the lossless panel layout, undo before it."""

import struct
from types import SimpleNamespace

import common
import container

from . import cm4_proii as cm

# The fourth icon ends at 0x0808ABCC. Its compressed rows and decoder
# precede this aligned region. The last two bytes drive the TTL header.
START, END = 0x0808A7D0, 0x0808ABCC
RADIO = SimpleNamespace(
    set_ch_va=0x0802EA28, ftbl_f2=0x08061E36, ftbl_f1=0x08061E56, ftbl_f0=0x08061E76,
    rx_1a_va=0x08022FA8, rx_read_va=0x08022FAE, spi_rx_va=0x0803E3E4,
    tx4_ldbuf_va=0x08030B46, tx4_dly_va=None,
    tx4_v2_ldbuf_va=0x08030BBC, tx4_v2_dly_va=None,
)
SHORT = {
    "tx1_entry_va": 0x08030CA0,
    "tx2_hook_va": 0x08030D24,
}


def plan(spec, key, slot):
    a = cm._ThumbAsm(START, END - 2)
    cm._emit_boot_zero_init(a)
    cm._emit_it_radio(a, spec, RADIO, key, slot, SHORT)
    # STOP can reset the transceiver independently of retained MCU RAM.
    # Force one full register refresh on resume without losing replay state.
    a.label("resume")
    a.ldr_lit(0, cm.EXT_RAM_AR_SYNCED)
    a.movs(1, 255)
    a.strb_i(1, 0, 0)
    # Pending group writes can precede the tenth-tick poll. Finish TX
    # setup after the wake drivers, before interrupts and dispatch resume.
    a.ldr_lit(7, spec.rf_state_addr)
    a.ldrb_i(0, 7, 0)
    a.cmp_i(0, 3)
    a.bcc16("ne", "resume_done")
    a.bl("cave_it_poll")
    a.strb_i(0, 7, spec.poll_cache_off)
    a.bl(spec.s2.fn)
    a.label("resume_done")
    a.b(0x0802F0E2)
    # Test5 compares a four-byte logical packet on the caller's stack.
    # Never echo the twelve wire bytes into that four-byte destination.
    a.label("echo")
    a.cmp_i(6, 12)
    a.bcc16("eq", "secure_echo")
    a.b(0x080A5172)
    a.label("secure_echo")
    a.cmp_i(4, 4)
    a.bcc16("hs", "write")
    a.ldr_sp(1, 12)
    a.ldr_lit(2, 0x080A5165)
    a.cmp_r(1, 2)
    a.bcc16("ne", "write")
    a.ldr_lit(2, 0x20000863)
    a.ldrb_idx(2, 2, 4)
    a.add_sp_to(1, 16)
    a.strb_idx(2, 1, 4)
    a.label("write")
    a.b(spec.strobe)
    # Gate the wait at the call, leaving the original per-mount times
    # and the conditional instruction in the Nikon path intact.
    a.label("wait")
    a.ldr_lit(1, cm.EXT_RAM_KEY_MODE)
    a.ldrb_i(1, 1, 0)
    a.cmp_i(1, 2)
    a.bcc16("ne", "delay")
    a.movw(0, 1200)
    a.label("delay")
    a.b(spec.delay_us)
    code, labels = a.build()
    if len(code) > END - START - 2:
        raise ValueError("iT32R radio exceeds indexed row space")
    labels["tx1_entry_va"] = SHORT["tx1_entry_va"]
    patches = [
        (START - cm.BASE, b"\xff" * len(code), code, "iT32R AR"),
        (END - 2 - cm.BASE, b"\xff\xff", bytes([slot, 0xA5]), "iT32R TX ID"),
        (0x2AC, struct.pack("<I", 0x0800C189), struct.pack("<I", labels["boot_init"] | 1), "AR init"),
    ]
    for pc in (0x08030B88, 0x08030BFE, 0x08030D6C, 0x08030DC4):
        patches.append((pc - cm.BASE, cm.t32_bl(pc, spec.delay_us),
                        cm.t32_bl(pc, labels["wait"]), "iT32R airtime"))
    echo = 0x08030B5A
    patches.append((echo - cm.BASE, cm.t32_bl(echo, 0x080A5172),
                    cm.t32_bl(echo, labels["echo"]), "iT32R logical packet echo"))
    # Tail target of the native wake wrapper. R7 is restored by the
    # original epilogue at 0x0802F0E2.
    patches.append((0x080AA430 - cm.BASE, struct.pack("<I", 0x0802F0E3),
                    struct.pack("<I", labels["resume"] | 1), "iT32R wake"))
    # The existing dial adds either +1 or n-1, then wraps once.
    for off in (0, 4, 8):
        pc = 0x080A8138 + off
        old = (b"\x07\x20", b"\x08\x28", b"\x08\x38")[off // 4]
        patches.append((pc - cm.BASE, old, bytes([old[0] + 1, old[1]]), "TTL dial"))
    displaced = {
        (0x0802EA36, 30): bytes.fromhex("1848015d0d200ff0b8fc1648015d0e200ff0b3fc1548015d0f200ff0aefc"),
        (0x08022FB8, 24): bytes.fromhex("1bf014fa30701bf011fa70701bf00efab0701bf00bfaf070"),
    }
    cm._patch_it_radio(patches, spec, RADIO, labels, lambda va, n: displaced[va, n], slot, SHORT)
    old = cm.build_it_cave(spec, key)[1]["poll"]
    from .mode_host import ENTRIES
    site = ENTRIES["it32r"] + 18
    patches.append((site - cm.BASE, cm.t32_bw(site, old),
                    cm.t32_bw(site, labels["cave_it_poll"]), "iT32R KEY / AR"))
    return patches, labels


def transform(spec, info, image, key, options, undo=False):
    opts = common.normalize_options(info, options)
    if not opts["anti_replay"]:
        return image, []
    slot = int(opts["tx_id"])
    patches, labels = plan(spec, key, slot)
    meta = container.verify(image)
    if not meta["ok"] or meta["name"] != spec.embedded_name or len(image) != spec.file_size:
        raise ValueError("iT32R AR container")
    buf = bytearray(image[:spec.payload_size])
    log = []
    for off, before, after, name in patches:
        if undo:
            before, after = after, before
        if len(before) != len(after) or buf[off:off + len(before)] != before:
            raise ValueError(f"iT32R radio conflict at {cm.BASE + off:#x}")
        buf[off:off + len(after)] = after
        log.append(dict(addr=cm.BASE + off, offset=off, before=before[:4].hex(),
                        after=after[:4].hex(), desc=name))
    restored = container.build(bytes(buf), spec.embedded_name)
    if not undo:
        return restored, log

    checks = [(True, "iT32R radio patch bytes")]
    payload = image[:spec.payload_size]
    cm._verify_it_radio(payload, spec, RADIO, key, slot, labels,
                        lambda ok, msg: checks.append((bool(ok), msg)))
    for pc, mode in ((spec.poll_tx_va, 3), (spec.poll_rx_va, 4)):
        for previous, current in ((0, 1), (1, 2), (2, 1), (2, 0), (2, 2)):
            hit, sync, cache, regs = cm._emu_it_poll(
                payload, spec, pc, mode, 5, 133 if previous else 5, current, previous)
            expected = common.private_sync(key, 5) if current else common.ID_NUMERATOR // 6
            ok = cache == (133 if current else 5) and hit == (current != previous)
            if hit:
                phy = (12, 64, 66) if current == 2 else (4, 0, 34)
                ok &= sync == expected and tuple(regs.get(r) for r in (6, 8, 19)) == phy
            checks.append((ok, f"iT32R RF {mode} mode {previous} -> {current}"))
    return restored, checks
