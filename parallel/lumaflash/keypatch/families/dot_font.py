"""Build lossless column dictionaries from the model's own 16-pixel character banks."""

from __future__ import annotations

import struct
from collections import Counter


def _join_glyphs(rows: list[bytes]) -> bytes:
    """Merge encoded suffixes and prefixes. Every glyph keeps its own start
    and column count, so no end marker or additional decoder is necessary.
    """
    unique = sorted(set(rows))
    pieces = [x for x in unique if not any(x != y and x in y for y in unique)]
    for size in range(max(map(len, pieces)) - 1, 0, -1):
        while True:
            starts = {part[:size]: part for part in pieces}
            for left in pieces:
                right = starts.get(left[-size:])
                if right and left != right:
                    pieces.remove(left)
                    pieces.remove(right)
                    pieces.append(left + right[size:])
                    break
            else:
                break
    return b"".join(pieces)


def pack_columns(table: bytes, widths: list[int], *, overlap=False) -> tuple[bytes, int]:
    """Return the bank and its dictionary offset. 0xff marks a literal pair."""
    if not widths or any(w not in (17, 33) for w in widths) or sum(widths) != len(table):
        raise ValueError("Invalid glyph bank dimensions")
    columns = []
    start = 0
    for width in widths:
        line = table[start : start + width]
        if not 0 < line[0] < 16 or 2 * line[0] >= len(line):
            raise ValueError("Invalid column count")
        columns.append(tuple(line[1 + 2 * i : 3 + 2 * i] for i in range(line[0])))
        start += width
    pairs = Counter(c for char in columns for c in char)
    lookup = {c: i for i, (c, _) in enumerate(pairs.most_common(255))}
    dictionary = b"".join(lookup)
    header = bytearray()
    rows = [b"".join(bytes([lookup[p]]) if p in lookup else b"\xff" + p for p in char)
            for char in columns]
    compressed = _join_glyphs(rows) if overlap else b"".join(rows)
    cursor = 0
    for char, row in zip(columns, rows, strict=True):
        offset = 2 * len(columns) + len(dictionary) + (compressed.index(row) if overlap else cursor)
        if offset > 4095:
            raise ValueError("Glyph overflow")
        header.extend(struct.pack("<H", len(char) << 12 | offset))
        cursor += len(row)
    return bytes(header) + dictionary + compressed, len(header)


# Only new labels use these letterforms. The stock W/X slots have a
# diagonal above the cap line, and W is clipped to six columns.
LABEL_EXTRAS = bytes.fromhex(
    "0703f003fe000e0070000e03fe03f00000"
    "06030e039e00f000f0039e030e00000000"
)


def menu_label(label: str, length: int, first_extra: int) -> bytes:
    """Encode a fixed-size label. The control on the right may use every byte."""
    if len(label) > length:
        raise ValueError("Label does not fit")
    special = {" ": 254, "W": first_extra, "X": first_extra + 1}
    return bytes(special.get(c, ord(c) - 55) for c in label).ljust(length, b"\xff")
