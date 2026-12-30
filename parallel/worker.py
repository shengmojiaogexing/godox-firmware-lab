"""Offline, single-request LumaFlash worker. No USB, HTTP or release operations."""
from __future__ import annotations

import contextlib
from dataclasses import replace
import importlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "lumaflash" / "keypatch"), str(HERE)]
from targets import TARGETS
import common
import antireplay

NEW_N = "33b4c23add2be953e98f543a408ea182daea10bbc25ba57acd4964c6f66d0e56"
WORK_N = "8b68909543b61bf925a172a6996df26973c4b544509c491c5ff58200cd91f380"


def profile(name):
    if name not in TARGETS:
        raise ValueError("此机型不属于并行版")
    mod = importlib.import_module("devices." + name)
    if mod.DEVICE["id"] != name:
        raise ValueError("并行版注册信息不一致")
    return mod


def catalog():
    fields = ("id", "image", "sha256", "model", "contributor", "options", "usage", "notes", "out_size",
              "out_name", "container_name", "container_builtin")
    return {did: {k: v for k, v in profile(did).DEVICE.items() if k in fields} for did in TARGETS}


def build(req):
    name = req["device"]
    mod = profile(name)
    info = mod.DEVICE
    key = common.validate_key(req["key"])
    source = Path("stock").read_bytes()
    current_n = name == "x3pron" and common.sha256_hex(source) == NEW_N
    if not current_n:
        common.checked_source(info, source)
    original = Path(info["image"])
    original.parent.mkdir(parents=True, exist_ok=True)
    original.write_bytes(source)
    raw = req.get("options") or {}
    if req.get("unified"):
        import feature_config
        raw = {**feature_config.map_unified_options(info, req["unified"]), **raw}
    opts = common.normalize_options(info, raw)
    with antireplay.ar_secret_context(req["secret"]):
        if current_n:
            # LumaFlash guide.py uses a fixed layout with verified temporary padding.
            working = source.ljust(mod.SPEC.image_size, b"\xff")
            if len(source) != 1938720 or common.sha256_hex(working) != WORK_N:
                raise ValueError("X3 Pro N V1.14 版本不符")
            spec = replace(mod.SPEC, sha256=WORK_N)
            engine = mod.x3pros_group
            out, log = engine.apply_device(spec, info, working, key, opts)
            if out[len(source):] != working[len(source):]:
                raise ValueError("X3 Pro N 临时填充区改变")
            if not opts["native_ttl"] and out[0x1D4000:] != working[0x1D4000:]:
                raise ValueError("X3 Pro N 原厂热靴内容改变")
            checks = engine.verify_device(spec, info, out, key, opts)
            out = out[:len(source)]
        else:
            out, log = common.call_with_options(mod.apply, source, key, options=opts)
            checks = list(common.call_with_options(mod.verify, out, key, options=opts))
        common.validate_patch_output(info, source, out, options=opts)
    if not checks or not all(ok for ok, _ in checks):
        raise ValueError("并行版离线验证失败，已停止生成")
    filename, container = common.format_output_names(info, key, opts, req["fingerprint"])
    Path("output").write_bytes(out)
    return dict(filename=filename, container=container, checks=checks, log=log, options=opts,
                digest=common.sha256_hex(out))


def main():
    os.environ["GODOX_DATA_DIR"] = str(Path.cwd())
    os.environ["LUMAFLASH_BASELINES"] = str(Path.cwd() / "baselines")
    os.environ.pop("GODOX_AR_SECRET", None)
    try:
        req = json.loads(sys.stdin.buffer.read())
        with contextlib.redirect_stdout(sys.stderr):
            result = catalog() if req["action"] == "catalog" else build(req)
        response = {"ok": True, "result": result}
    except Exception as exc:
        response = {"ok": False, "error": str(exc) if isinstance(exc, (ValueError, common.PatchError)) else type(exc).__name__}
    sys.stdout.buffer.write(json.dumps(response, ensure_ascii=False).encode("utf-8"))


if __name__ == "__main__":
    main()
