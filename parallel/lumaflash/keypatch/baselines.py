"""Resolve hash-pinned local inputs without downloading or embedding third-party images."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path


def location(device_id: str) -> Path:
    if not device_id.isascii() or not device_id.isalnum():
        raise ValueError("Invalid baseline ID")
    directory = os.environ.get("LUMAFLASH_BASELINES")
    if not directory:
        data = os.environ.get("GODOX_DATA_DIR")
        root = Path(data) if data else Path(__file__).resolve().parents[1] / ".local/inputs"
        directory = root / "baselines"
    return Path(directory) / (device_id + ".bin")


def read(device_id: str, digest: str, size: int) -> bytes:
    path = location(device_id)
    try:
        with path.open("rb") as stream:
            image = stream.read(size + 1)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"缺少 {device_id} 本地基线。请将匹配版本放到 baselines/{path.name} (SHA-256 {digest})。"
        ) from exc
    if len(image) != size or hashlib.sha256(image).hexdigest() != digest:
        raise ValueError(f"{device_id} 本地基线长度或 SHA-256 不匹配，期望 {digest}")
    return image
