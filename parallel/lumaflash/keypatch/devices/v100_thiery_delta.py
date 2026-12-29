# -*- coding: utf-8 -*-
"""External baselines for T.hiery (@ggssghatsys-beep) V100 RC9 five-mount release.

Requires the checked stock V100 C/N/S/F/O images and the published V100 RC9
RTC-Standby Test1 binaries (ggssghatsys-beep/godox-low-power-firmware commit 496027f /
tag v100-rc9-rtc-standby-test1).
"""
from __future__ import annotations

import hashlib

import baselines

RELEASE_TAG = "v100-rc9-rtc-standby-test1"
RELEASE_COMMIT = "496027f"

V100_DELTAS: dict[str, dict] = {
    "v100c": {
        "model": "V100 C",
        "stock_sha256": "a3a3107a7198eca7a5b642b299f27e99ccb7f002c29e19f21b48f1b22def75cd",
        "target_sha256": "5f6ee1fb09aed68c7b561f88d109a9414e0594d0796b4c5a40f7107a374eb36c",
        "file_size": 1007224,
        "chunk_count": 16455,
        "diff_bytes": 183244
    },
    "v100n": {
        "model": "V100 N",
        "stock_sha256": "f0c033412ac92a062c59f664fb933203c93386da3c80f405988ff4d421ee7b00",
        "target_sha256": "9500d136b2b34f0fe721605006f469d5668abe80d6e92becba6ffd735c3562de",
        "file_size": 1015808,
        "chunk_count": 14287,
        "diff_bytes": 132709
    },
    "v100s": {
        "model": "V100 S",
        "stock_sha256": "f11908d90e71f53fa5cf19329d27b330bffbe12ed5172376b5f82a1b977ecd02",
        "target_sha256": "7c84b1a1ae490a5dd8d65e96886b4df10645c4620f01ffe7451df9886885527a",
        "file_size": 1013192,
        "chunk_count": 16457,
        "diff_bytes": 183720
    },
    "v100f": {
        "model": "V100 F",
        "stock_sha256": "fe92fbacce29e2ec22784371900f73bbe3e5052c49cc7e66845c276ab5fc7787",
        "target_sha256": "b989ea5c1cabcc2e9efb1ae717883d8289e68af476348f7ad38270254ec92018",
        "file_size": 1002732,
        "chunk_count": 16471,
        "diff_bytes": 183788
    },
    "v100o": {
        "model": "V100 O",
        "stock_sha256": "ed75d761ba9ddc52f9bbc8855480a75298de539f2f48582d0157390e85c3b732",
        "target_sha256": "297992a16f56e28c121ca613b051e563816ea8f742e8685906b9b2f44164bf25",
        "file_size": 999956,
        "chunk_count": 16509,
        "diff_bytes": 186366
    }
}


def target_sha256(device_id: str) -> str:
    return V100_DELTAS[device_id]["target_sha256"]


def apply_v100_baseline(device_id: str, stock_image: bytes) -> bytes:
    """Load the original RC9 file separately after checking the stock version."""
    info = V100_DELTAS[device_id]
    if hashlib.sha256(stock_image).hexdigest() != info["stock_sha256"]:
        raise ValueError("输入不是已登记的 %s 镜像" % info["model"])
    return baselines.read(device_id, info["target_sha256"], info["file_size"])
