"""Cortex-M0 module register, channel, and detached FIFO layout."""
from __future__ import annotations

import hashlib
import struct

import antireplay
from native_ttl_rx import t16_bl

FLASH = 0x08000000
FIFO = (0x7880, 0x7760, 0x6D9C, 0x9934, 0x9128, 0x7870, 0x9A44)
FIRE = (0x7928, 0x77EC, 0x6DD0, 0x99F0, 0x915C, 0x7990, 0x9B00)
FREQ = (0x9030, 0x9570, 0x8BE8, 0xA8FA, 0xBAEE, 0x9148, 0xADD6)
PRELOAD = {0: (0x78EC, 0x668C), 1: (0x77B0, 0x6ADC), 5: (0x7948, 0x6A6C, 0x6AD2)}
BUDGET = (0x9A74, 0x9A34, 0x9534, 0, 0, 0x9734, 0xB334)


def layout(i, sub):
    wr = sub.write_reg_va
    ch = sub.fn_va - 64
    addr = FLASH + BUDGET[i]
    strobe = wr + (0xCE if i == 4 else 0xBE)
    sections = dict(radio=(wr - 0x232, 378), channel=(ch, 38))
    symbols = dict(wr=wr, send_fifo=wr-14, calibrate=ch+38, resume=wr-0x232+378,
                   sync=sub.fn_va, frequencies=FLASH+FREQ[i], strobe=strobe)
    if i in PRELOAD:
        symbols["preload"] = FLASH + PRELOAD[i][0]
    if i in (3, 4):
        gpio = (0x41A4, 0x4362, 0x44CC, 0x44B4) if i == 4 else (0x4420, 0x45DE, 0x4748, 0x4730)
        symbols.update(zip(("pin_init", "pin_write", "priority", "enable"), (FLASH+x for x in gpio)))
        if i == 3:
            sections.update(pins=(FLASH+0x5C20, 216), lease=(FLASH+0x5CF8, 204),
                            tune=(FLASH+0xAC98, 104), warm=(FLASH+0xAE34, 92), reply=(FLASH+0xAE90, 48))
        else:
            sections.update(pins=(FLASH+0x6088, 228), lease=(FLASH+0x616C, 172),
                            warm=(FLASH+0x6218, 100), groups=(FLASH+0xB960, 44),
                            tune=(FLASH+0xB98C, 104), pair=(FLASH+0x9128, 60), reply=(FLASH+0x9164, 44))
    else:
        sections.update(tune=(addr, 104), lease=(addr+104, 224), warm=(addr+328, 112),
                        reply=(addr+440, 64))
    return sections, symbols

# The two dense versions use their redundant GPIO setup code. The S
# decoder's last four groups and its two radio calls share a loop each.
# Check complete sections, including all literal rows, before using space.
_ORIGINAL = {
    (3, 0x5C20, 0x5DC4): "343c98e72aad93b2e0be2493b5f1cf7525c651650a78ef8b1f15defe6b8d289e",
    (4, 0x6088, 0x627C): "8256c34c1901cffa50816334d81268a6b03f1151567d30d30cf02f028b11eb2d",
    (4, 0xB960, 0xB9F4): "09554292fe9d59fd2dccddf12618271fc12637ee3264ace2196f09d4fd82ed52",
    (4, 0x9128, 0x9190): "f922a5cd0f700da4ba6e89d53472df95bfaea20ac1acc3b8f2b510df41a5b266",
}


def materialize(i, sub, payload, labels, parts, key, tx_id):
    off = sub.file_off - sub.sub_base
    layout_, links = layout(i, sub)
    ranges = []
    for (index, begin, end), digest in _ORIGINAL.items():
        if index == i:
            begin += FLASH
            end += FLASH
            if hashlib.sha256(payload[off+begin:off+end]).hexdigest() != digest:
                raise ValueError("Unexpected X5 local program")
            ranges.append((begin, end))
    for name, addr, code in parts:
        if name not in layout_:
            continue
        start, limit = layout_[name]
        if start != addr or not 0 < len(code) <= limit:
            raise ValueError(f"X5 {i} {name} layout mismatch")
        before = payload[off+addr:off+addr+len(code)]
        if name == "radio":
            old = payload[off+addr:off+addr+378]
            values = bytearray()
            if old[:2] != b"\x01\x24":
                raise ValueError("Unexpected X5 CC2500 init")
            for n in range(47):
                p = 2 + 8*n
                register = n ^ int(n in (30, 31))
                if (old[p+1:p+4] != bytes((0x21, register, 0x20))
                        or old[p+4:p+8] != t16_bl(addr+p+4, sub.write_reg_va)):
                    raise ValueError(f"X5 CC2500 config {n}")
                values.append(old[p])
            if [values[n] for n in (6, 8, 19)] != [4, 0, 34]:
                raise ValueError("Unexpected X5 packet profile")
            data = bytearray(code)
            for label, block in [
                ("table", values),
                ("params", struct.pack("<4I", *antireplay.derive_master_key_128(key))),
                ("block", antireplay.emit_speck64_128_thumb1()),
                ("station", bytes([tx_id])),
            ]:
                a = labels["x5_" + label] - addr
                if a < 0 or data[a:a+len(block)] != bytes(len(block)):
                    raise ValueError("X5 radio template bounds")
                data[a:a+len(block)] = block
            code = bytes(data)
        elif name == "channel":
            orig_table = struct.unpack_from("<I", payload, off + sub.fn_va - 4)[0]
            if before[:6] != bytes.fromhex("10b504460d48") or orig_table != links["frequencies"]:
                raise ValueError(f"X5 {i} channel table mismatch")
        elif not any(lo <= addr and addr + len(code) <= hi for lo, hi in ranges):
            if before != b"\xff" * len(code):
                raise ValueError(f"X5 {i} {name} not free")
        if name == "tune":
            p = labels["x5_delta"] - addr
            if p < 0 or code[p:p+4] != bytes(4):
                raise ValueError("X5 tuning template")
            code = code[:p] + struct.pack("<i", antireplay.derive_cc2500_freq_delta(key)) + code[p+4:]
        yield off+addr, before, code, f"X5 {i} radio {name}"

    def call(rel, old, name):
        va = FLASH + rel
        return off + va, t16_bl(va, old), t16_bl(va, labels["x5_" + name]), f"X5 {i} {name}"

    if i == 4:
        yield call(0x6832, FLASH + FIRE[i], "fire")
    else:
        for pc in (FIFO[i], FIRE[i]):
            yield call(pc + 14, links["send_fifo"], "fifo")
        waits = [FIRE[i] + 28]
        waits.extend([FIFO[i]+j for j in ((66, 116, 144, 160) if i in (3, 6) else (28,))])
        for pc in waits:
            yield call(pc, sub.delay_va, "wait")
    if i in PRELOAD:
        for site in PRELOAD[i][1:]:
            yield call(site, links["preload"], "short")
