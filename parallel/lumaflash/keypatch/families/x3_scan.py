"""Shared channel scoring for offline replay and checked native sort fixes."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import NamedTuple


class ScanResult(NamedTuple):
    """One-based recommendations and all 32 scores in ascending order."""

    channels: tuple[int, ...]
    scores: tuple[int, ...]


def rank_channels(scores: Sequence[int]) -> ScanResult:
    """Match the firmware's exchange order, including ties across the two banks."""
    if (
        not isinstance(scores, Sequence)
        or len(scores) != 32
        or any(type(s) is not int or not 12 <= s <= 139 for s in scores)
    ):
        raise ValueError("expected 32 valid channel scores")
    ranked = list(enumerate(scores, start=1))
    # A stable sort would change some ties: a swap with a lower score can
    # move one of two equal scores past the other.
    for i in range(31):
        for j in range(i + 1, 32):
            if ranked[i][1] > ranked[j][1]:
                ranked[i], ranked[j] = ranked[j], ranked[i]

    remaining = [3, 5]
    channels = []
    for channel, _ in reversed(ranked):
        bank = (channel - 1) // 16
        if remaining[bank]:
            channels.append(channel)
            remaining[bank] -= 1
    return ScanResult(tuple(channels), tuple(score for _, score in ranked))


# Every RSSI byte is valid. Halving the magnitude first preserves truncation
# toward zero for odd negative readings.
_RSSI = bytes(75 - x // 2 if x < 128 else 75 + (256 - x) // 2 for x in range(256))


class _ScanProfile(NamedTuple):
    samples: int
    rounds: int
    trim: int

    @property
    def sweep_size(self) -> int:
        return 32 * self.rounds * self.samples

    def score_round(self, raw: bytes | bytearray) -> int:
        if not isinstance(raw, (bytes, bytearray)) or len(raw) != self.samples:
            raise ValueError(f"expected {self.samples} RSSI bytes per round")
        middle = sorted(raw.translate(_RSSI))[self.trim : -self.trim]
        return sum(middle) // len(middle)

    def scan(
        self,
        raw: bytes | bytearray,
        *,
        cancelled: Callable[[int], bool] | None = None,
    ) -> ScanResult | None:
        """Score a channel-major capture without changing the manual channel.

        Check the completed round count before sampling and before publishing.
        Cancellation discards this sweep, including any fully scored channels.
        """
        if not isinstance(raw, (bytes, bytearray)) or len(raw) != self.sweep_size:
            raise ValueError(f"expected {self.sweep_size} RSSI bytes per sweep")
        scores = []
        completed = 0
        for _ in range(32):
            total = 0
            for _ in range(self.rounds):
                if cancelled is not None and cancelled(completed):
                    return None
                start = completed * self.samples
                total += self.score_round(raw[start : start + self.samples])
                completed += 1
            # Truncating each round before averaging is observable at ties.
            scores.append(total // self.rounds)
        if cancelled is not None and cancelled(completed):
            return None
        return rank_channels(scores)


X3 = _ScanProfile(samples=64, rounds=81, trim=8)
X3_PRO = _ScanProfile(samples=32, rounds=100, trim=4)
BUTTON_SCAN = _ScanProfile(samples=64, rounds=50, trim=8)
SHORT_SCAN = _ScanProfile(samples=6, rounds=4, trim=1)


# The X2T and XPro II button menus use 50 rounds and a byte scratch
# array. R5 holds the last swapped value, or the caller's R5 when a
# round is already sorted. Clear it before averaging the middle 48.
BUTTON_SITES = {
    "x2tc": 0xF680, "x2tc_v1": 0xC6F0, "x2tc_z01": 0xB2B4,
    "x2tf": 0xC10C, "x2tn": 0xBFE8, "x2tn_z01": 0xAB50,
    "x2to": 0xBAA4, "x2tp": 0xBD30, "x2ts": 0xABB4, "x2ts_v1": 0xC1DC,
    "xpro2c": 0xFACC, "xpro2f": 0xF4DC, "xpro2l": 0xF410,
    "xpro2n": 0xF5C4, "xpro2o": 0xF024, "xpro2s": 0xF770,
}


def button_region(spec):
    # The outer pass counter R1 is always in 1..64, so its UXTB can
    # become MOVS R5,#0. The following CMP supplies all branch flags.
    m4 = spec.device_id in {"x2tc_z01", "x2tn_z01", "x2ts"}
    before = bytes.fromhex(
        "02d923541546" + ("7a70" if m4 else "7270")
        + "401cc0b23f28f3d3491cc9b24029eed30820215c401c"
        + ("2944" if m4 else "4919") + "c0b28db23828f8d3"
    )
    address = 0x08000000 + BUTTON_SITES[spec.device_id] - 18
    return address, before, before[:18] + b"\x00\x25" + before[20:], "Clear RSSI round sum"


SITES = {
    "x3c": 0x08011696,
    "x3s": 0x08011632,
    "x3n": 0x08011632,
    "x3f": 0x08011632,
    "x3o": 0x080115F2,
    "x3l": 0x0801167A,
}


def regions(spec):
    # Guard both loops. The outer pass counter starts at 1 and is incremented
    # to at most 64 before the unsigned comparison. Its byte mask is redundant.
    # R4 is scratch on swaps. Clear it on every outer pass, including the last
    # one even when no swap happened. Keep the flags and register R12 intact.
    before = bytes.fromhex(
        "c8b2 3f28 f0d3 0cf1010c 0cf0ff0c bcf1400f e8d3 0820 38f81010 2144 8cb2"
    )
    after = before[:10] + bytes.fromhex("4ff00004") + before[14:]
    return [
        (
            SITES[spec.device_id] - 10,
            before,
            after,
            "X3 scan / clear RSSI sum after sorting",
        )
    ]
