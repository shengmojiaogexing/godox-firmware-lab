"""First-generation XPro: one LINK row after BEST, settings bit 4."""
from hashlib import sha256
import struct

import antireplay
import mode_link
from . import mode_space as space, mode_pro_code as engine, mode_pro_page_code as page

STATE = 0x20001600


def install(did, key, spec, opts, cfg, mode, channel, previous, last, data, expect, checking):
    rom = None if checking else data(space.BASE, spec.image_size if did == "xprop" else spec.payload_size)
    radio, menu = space.banks(did, rom)
    for module in (engine, page):
        if sha256(module.CODE).hexdigest() != module.SHA256:
            raise ValueError("Damaged XPro mode routines")
    service = radio.put(engine.CODE) + engine.OFFSETS["service"]
    block = radio.put(antireplay.emit_speck64_128_thumb1())
    digest = spec.sha256 if did == "xprop" else spec.device["sha256"]
    secure = opts.get("anti_replay", True)
    station = int(opts.get("tx_id", 0)) if secure else 0
    from cm0_dfuse_native_ttl import _MODEL_SPECS
    settings = cfg["settings"]
    config = menu.put(struct.pack(
        "<16IHBB3I2B2x", block | 1,
        *antireplay.derive_master_key_128(key, salt=mode_link.DOMAIN),
        STATE, cfg["user"], mode, channel, cfg["countdown"], cfg["sync"], 0, cfg["fifo"],
        space.R + space.BOARDS[did][3], spec.sync_fn | 1, _MODEL_SPECS[did]["send_prop"] | 1,
        int(digest[:4], 16), station, 3 if secure else 2,
        settings + 9, service | 1, previous | 1, last, 12 if did == "xpros" else 11,
    ))
    stub = struct.pack("<I", 0x0800ABC0)
    if page.CODE.count(stub) != 1:
        raise ValueError("Missing XPro radio binding")
    entry = menu.put(page.CODE.replace(stub, struct.pack("<I", config)))
    for region in (menu, radio):
        expect(region.address, data(region.address, region.size), region.image(), "XPro mode link")
    return entry + page.OFFSETS["page"]
