"""Bridge between the local Studio and a separately imported, pinned firmware engine."""
from __future__ import annotations

import functools
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from .targets import TARGETS, OPENFLASH_ONLY, REVISION

WORKER = Path(__file__).resolve().with_name("worker.py")
_slots = threading.BoundedSemaphore(2)


def edition(value):
    if value not in ("openflash", "luma"):
        raise ValueError("未知固件版本，请重新选择")
    return value


def enabled(selected, device):
    return edition(selected) == "luma" and device not in OPENFLASH_ONLY and device in TARGETS


def _request(folder, request):
    if getattr(sys, "frozen", False):
        raise ValueError("并行版需要从带 Python 的源码工坊运行")
    env = {k: v for k, v in os.environ.items() if k not in
           ("GODOX_AR_SECRET", "GODOX_DATA_DIR", "OPENFLASH_ACTIVE_CONTENT", "PYTHONPATH")}
    try:
        with _slots:
            proc = subprocess.run(
                [sys.executable, "-E", "-B", "-X", "utf8", str(WORKER)],
                input=json.dumps(request).encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                cwd=folder, env=env, timeout=180, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        result = json.loads(proc.stdout) if proc.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
        raise ValueError("并行引擎启动或验证失败，未切换至其他版本") from exc
    if not result or not result.get("ok"):
        detail = (result or {}).get("error", "进程异常")
        raise ValueError("LumaFlash 并行引擎未完成：" + detail[:280])
    return result["result"]


@functools.lru_cache(maxsize=1)
def catalog():
    with tempfile.TemporaryDirectory(prefix="of-profile-") as temp:
        return _request(temp, {"action": "catalog"})


def build(name, source, key, secret, fingerprint, options, unified=None):
    if not enabled("luma", name):
        raise ValueError("此机型只使用 OpenFlash")
    with tempfile.TemporaryDirectory(prefix="of-luma-") as temp:
        root = Path(temp)
        (root/"stock").write_bytes(source)
        if name.startswith("v100"):
            from devices import v100_thiery_delta
            baseline = v100_thiery_delta.apply_v100_baseline(name, source)
            (root/"baselines").mkdir()
            (root/"baselines"/(name+".bin")).write_bytes(baseline)
        result = _request(temp, {"action": "build", "device": name, "options": options,
                                "key": key, "secret": secret, "fingerprint": fingerprint, "unified": unified})
        out = (root/"output").read_bytes()
        if hashlib.sha256(out).hexdigest() != result["digest"]:
            raise ValueError("并行引擎输出不一致")
        for field in ("filename", "container"):
            if result[field]:
                path = Path(result[field])
                if path.name != result[field] or path.suffix.lower() not in (".bin", ".dfu"):
                    raise ValueError("并行版文件名无效")
                result[field] = path.stem + "_LF-" + REVISION[:8] + path.suffix
        return out, result
