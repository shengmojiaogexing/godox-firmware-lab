"""Addressed radio mode control, independent of flash groups and shot state.

The A9 carrier fits boards with a fixed four-byte FIFO. Its twelve reserved
properties carry one complete, separately authenticated request. Even receivers
on the ordinary channel require their own matching pairing profile. AR radios
also verify every physical packet with the normal radio replay window.
"""
from __future__ import annotations

from dataclasses import dataclass, field

if __package__:
    from . import antireplay
else:
    import antireplay


OFF, KEY, AR = range(3)
NAMES = ("OFF", "KEY", "AR")
HEADER = b"\xa9\x50"
FIRST = 0x70
LENGTH = antireplay.SECURE_PKTLEN
DOMAIN = "LumaFlash-mode-link-v1"
VERSION = 0x40
ASSEMBLY_MS = 120
PENDING_MS = 750


def mode(key_enabled, ar_active):
    return AR if key_enabled and ar_active else KEY if key_enabled else OFF


def edit(target):
    """OFF pauses AR. Explicit KEY always clears the AR selection."""
    if type(target) is not int or target not in (OFF, KEY, AR):
        raise ValueError("请选择 OFF、KEY 或 AR")
    if target == OFF:
        return {"key_enabled": False}
    return {"key_enabled": True, "anti_replay": target == AR}


def fragment(raw):
    return len(raw) == 4 and raw[:2] == HEADER and FIRST <= raw[2] < FIRST + LENGTH


def encode(key, channel, rf_id, target, source, sequence, slot):
    """Use the established 12-byte authenticated codec with its own key domain."""
    edit(target)
    if not (1 <= channel <= 32 and 0 <= rf_id <= 99 and 0 <= source <= 65535
            and 0 <= slot < 4 and 0 < sequence < antireplay.MAX_SAFE_CTR):
        raise ValueError("无效的模式联动请求")
    request = bytes((0x4C, VERSION | target)) + source.to_bytes(2, "little")
    frame = antireplay.pack_secure_frame(
        0, request, sequence, channel=channel, rf_id=rf_id, tx_id=slot, k128=key)
    return tuple(HEADER + bytes((FIRST + i, value)) for i, value in enumerate(frame))


@dataclass(frozen=True)
class Request:
    target: int
    source: int
    sequence: int
    started: int


@dataclass
class Decoder:
    """One receive FIFO. A fragment never changes a setting by itself."""
    data: bytearray = field(default_factory=bytearray)
    started: int = 0
    last: dict[int, int] = field(default_factory=dict)
    pending: Request | None = None

    def cancel(self):
        self.data.clear()
        self.pending = None

    def feed(self, raw, key, channel, rf_id, now):
        if not fragment(raw):
            return None
        index = raw[2] - FIRST
        if index == 0:
            self.started = now
            self.data.clear()
        if index != len(self.data) or (now - self.started) & 0xFFFFFFFF > ASSEMBLY_MS:
            self.data.clear()
            return None
        self.data.append(raw[3])
        if len(self.data) < LENGTH:
            return None
        frame = bytes(self.data)
        self.data.clear()
        info = antireplay.unpack_secure_frame(0, frame, channel=channel, rf_id=rf_id, k128=key)
        if not info["ok"] or info["flags"]:
            return None
        tag, command, lo, hi = info["payload4"]
        if tag != 0x4C or not VERSION <= command <= VERSION + AR:
            return None
        source = (hi << 8) | lo
        sequence = info["ctr"]
        if not self.last.get(source, 0) < sequence < antireplay.MAX_SAFE_CTR:
            return None
        self.last[source] = sequence
        self.pending = Request(command - VERSION, source, sequence, self.started)
        return self.pending

    def take(self, now, *, busy):
        request = self.pending
        if request and (now - request.started) & 0xFFFFFFFF > PENDING_MS:
            self.pending = None
        if busy or not self.pending:
            return None
        self.pending = None
        return request
