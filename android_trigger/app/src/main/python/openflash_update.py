# -*- coding: utf-8 -*-
"""OpenFlash Studio 更新客户端（桌面 EXE / Android / 源码运行共用）。

功能：
- 从 studio.zero-ai.cloud 更新中心获取 manifest / 公告 / 内容包 / Core 安装包信息；
- 校验内容包与 Core 清单的 RSA-2048 PKCS#1 v1.5 (SHA-256) 签名与 SHA-256；
- 原子安装固件内容包（keypatch/devices、families 等纯 Python 内容），下次启动生效；
- 支持下载 Core 更新包（EXE 安装器 / APK），校验后交给调用方安装。

仅使用 Python 标准库；不依赖 cryptography / requests，方便打包进 EXE 与 APK。
"""
from __future__ import annotations

import base64
import hashlib
import http.client
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

UPDATE_BASE = os.environ.get("OPENFLASH_UPDATE_BASE", "https://studio.zero-ai.cloud/openflash").rstrip("/")
CHANNEL = os.environ.get("OPENFLASH_CHANNEL", "stable")
PLATFORM_WINDOWS = "windows"
PLATFORM_ANDROID = "android"
CORE_VERSION_WINDOWS = "9.1.2-r13"
CORE_VERSION_ANDROID = "4.4.2"
# Only dated, commit-addressed GitHub sync snapshots are comparable with this build.
BUNDLED_RULES_DATE = "2026.12.31"

# 与服务器 /opt/zero-studio/shared/openflash/signing/private.pem 对应的 RSA-2048 公钥
PUBLIC_N_B64 = (
    "06ggtTDhRss8Hs3ZwadINLG4p3ckiUnbphs/46jlx9mYV9AOq5Kqb0VyUV5Aznfhs7NROMEd53qQaSwSiUPqzpH4kvtmprU2dkF3SlQ679kIMbTE0dmn419/4QFdqqGDy5lXvS/tDeazI29A8VNmiGbw4SKGHK0tewUICHBzKEj5hwE1Tap56ous7r1LgdRjvsgHFxFokxpVrB47Gc7I7Sek9W76gBVNRkBKlw33CufJ6W7QNJTrS7gULMh2itjqW680k/AY0ybnuWRwdZX4bIIbvVUmwGR1blPFi6oRKr3e5kTt+xveb3bPxr5AJWpukT/61n9pMfZdFnjmzitg3Q=="
)
PUBLIC_E = 65537
_SHA256_DIGESTINFO_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")
_SERVICE_TIMEOUT = 15.0  # seconds; slow links can take over 10 s to return the first byte
_MAX_MANIFEST_BYTES = 4 * 1024 * 1024
_MAX_PACK_BYTES = 128 * 1024 * 1024
_UA = "OpenFlashStudio-Updater/1.0"


# --------------------------------------------------------------------------- #
# 基础工具
# --------------------------------------------------------------------------- #
def _bool_env(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _b64d(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"))


def _version_key(version: str) -> tuple:
    """把 '9.1.2-r6' / '4.4.0' 转成可比较 tuple；非法值返回 ()。"""
    v = (version or "").strip().lower().lstrip("v")
    main, _, rev = v.partition("-r")
    nums = []
    for part in main.replace("_", ".").split("."):
        try:
            nums.append(int(part))
        except ValueError:
            return ()
    while len(nums) < 3:
        nums.append(0)
    try:
        rev_num = int(rev) if rev else 0
    except ValueError:
        rev_num = 0
    return (nums[0], nums[1], nums[2], rev_num)


def version_ge(current: str, required: str) -> bool:
    if not required:
        return True
    c, r = _version_key(current), _version_key(required)
    if not c or not r:
        return True
    return c >= r


def verify_signature(data: bytes, signature_b64: str) -> bool:
    """RSA-2048 PKCS#1 v1.5 + SHA-256 验签（纯 Python）。"""
    try:
        n = int.from_bytes(_b64d(PUBLIC_N_B64), "big")
        k = (n.bit_length() + 7) // 8
        sig = _b64d(signature_b64)
        if len(sig) != k:
            return False
        em = pow(int.from_bytes(sig, "big"), PUBLIC_E, n).to_bytes(k, "big")
        digest = hashlib.sha256(data).digest()
        tail = _SHA256_DIGESTINFO_PREFIX + digest
        expect_len = k - 3 - len(tail)
        if expect_len < 8:
            return False
        expected = b"\x00\x01" + b"\xff" * expect_len + b"\x00" + tail
        return em == expected
    except Exception:
        return False


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# --------------------------------------------------------------------------- #
# 数据目录 / 内容包加载
# --------------------------------------------------------------------------- #
def default_data_dir() -> str:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "OpenFlashStudio")
    return os.path.join(os.path.expanduser("~"), ".local", "share", "OpenFlashStudio")


def data_dir() -> str:
    d = (
        os.environ.get("OPENFLASH_DATA_DIR")
        or os.environ.get("GODOX_DATA_DIR")
        or default_data_dir()
    )
    return os.path.abspath(d)


def set_data_dir(path: str | os.PathLike[str]) -> str:
    d = os.path.abspath(str(path))
    os.environ["OPENFLASH_DATA_DIR"] = d
    os.makedirs(os.path.join(d, "openflash", "content"), exist_ok=True)
    os.makedirs(os.path.join(d, "openflash", "updates"), exist_ok=True)
    return d


def openflash_root(root: str | None = None) -> str:
    return os.path.join(root or data_dir(), "openflash")


def content_root(root: str | None = None) -> str:
    return os.path.join(openflash_root(root), "content")


def _read_json(path: str, default: Any = None) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def _write_json_atomic(path: str, data: Any) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Multiple HTTP workers in the same process can finish at the same time.
    tmp = tempfile.NamedTemporaryFile("w", dir=target.parent, prefix=target.name + ".tmp.",
                                      encoding="utf-8", delete=False)
    try:
        with tmp:
            json.dump(data, tmp, ensure_ascii=False, indent=2)
        os.replace(tmp.name, target)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _valid_version(version: Any) -> bool:
    return (isinstance(version, str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,63}", version))
            and not version.endswith(".") and version.casefold() != "current.json")


def current_pointer(root: str | None = None) -> dict[str, Any]:
    current = _read_json(os.path.join(content_root(root), "current.json"), {})
    return current if isinstance(current, dict) and _valid_version(current.get("version")) else {}


def bundled_rules_are_newer(pointer: dict[str, Any]) -> bool:
    """Keep a deliberate, manually named release eligible, including explicit rollbacks."""
    commit = pointer.get("commit")
    if not isinstance(commit, str) or not re.fullmatch(r"[a-f0-9]{40}", commit):
        return False
    match = re.fullmatch(r"(\d{4}\.\d{2}\.\d{2})-" + commit[:7] + r"(?:-\d+)?",
                         str(pointer.get("version") or ""))
    return bool(match and match.group(1) < BUNDLED_RULES_DATE)


def active_content_version(root: str | None = None) -> str:
    current = current_pointer(root)
    return "" if bundled_rules_are_newer(current) else str(current.get("version") or "")


def active_content_dir(root: str | None = None) -> str:
    version = active_content_version(root)
    if not version:
        return ""
    d = os.path.join(content_root(root), version)
    if _is_link(Path(d)) or not os.path.isdir(os.path.join(d, "keypatch")):
        return ""
    return d


def checkout_supersedes_pack(root: str) -> bool:
    """Prefer newer checked-out source over its own older automatic snapshot.

    Explicit/manual packs, packaged clients and unknown histories keep normal
    priority. Never delete or rewrite the installed pointer.
    """
    if getattr(sys, "frozen", False) or not (Path(root) / ".git").exists():
        return False
    ptr = current_pointer(root)
    commit = ptr.get("commit")
    if not isinstance(commit, str) or len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
        return False
    if not str(ptr.get("version", "")).endswith("-" + commit[:7]):
        return False
    import subprocess
    try:
        return subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, "HEAD^"], cwd=root,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3,
        ).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def activate_content(root: str | None = None) -> str:
    """把已安装内容包的 keypatch 目录放到 sys.path 最前，必须在 import keypatch 之前调用。"""
    if root:
        set_data_dir(root)
    active = active_content_dir(root)
    if not active:
        return ""
    try:
        pointer = current_pointer(root)
        _validate_tree(Path(active), pointer["version"], pointer.get("pack_sha256"))
    except (OSError, KeyError, ValueError, TypeError, RecursionError):
        # Never put a partial or damaged installation on the import path.
        return ""
    kp = os.path.join(active, "keypatch")
    os.environ["OPENFLASH_ACTIVE_CONTENT"] = active
    # 同时支持 "import devices" 与 "import keypatch.xxx"（后者需要内容包的父目录）
    parent = active
    for p in (parent, kp):
        while p in sys.path:
            sys.path.remove(p)
    sys.path.insert(0, parent)
    sys.path.insert(0, kp)
    return active_content_version(root)


# --------------------------------------------------------------------------- #
# HTTP / Manifest
# --------------------------------------------------------------------------- #
def _open_response(req, timeout):
    """Close error replies too. HTTPError owns a live response until closed."""
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as exc:
        # A short JSON error can still be in flight when the client closes.
        # Read at most one small reply before propagating the status.
        with exc:
            try:
                exc.read(8192)
            except (OSError, http.client.HTTPException):
                pass
        raise


def _request_json(url: str, timeout: float = _SERVICE_TIMEOUT) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": _UA, "Accept": "application/json"})
    with _open_response(req, timeout) as resp:
        raw = resp.read(_MAX_MANIFEST_BYTES + 1)
    if len(raw) > _MAX_MANIFEST_BYTES:
        raise ValueError("manifest too large")
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("manifest is not an object")
    return data


def _download_to(url: str, dest: str, *, max_bytes: int = _MAX_PACK_BYTES, timeout: float = 120.0,
                 progress: Any = None, retries: int = 2) -> str:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    attempts = max(0, int(retries)) + 1
    for attempt in range(attempts):
        fd, tmp = tempfile.mkstemp(prefix=os.path.basename(dest) + ".part.", dir=os.path.dirname(dest))
        os.close(fd)
        total = 0
        try:
            with _open_response(req, timeout) as resp, open(tmp, "wb") as out:
                while True:
                    chunk = resp.read(1024 * 256)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise ValueError("download too large: %d > %d" % (total, max_bytes))
                    out.write(chunk)
                    if callable(progress):
                        try:
                            progress(total)
                        except Exception:
                            pass
                expected = getattr(resp, "headers", {}).get("Content-Length")
                if expected and int(expected) != total:
                    raise OSError("download incomplete")
            os.replace(tmp, dest)
            return dest
        except Exception as exc:
            retryable = isinstance(exc, (OSError, http.client.HTTPException))
            if isinstance(exc, urllib.error.HTTPError):
                retryable = exc.code in (408, 429) or 500 <= exc.code < 600
            if not retryable or attempt + 1 >= attempts:
                raise
            time.sleep(min(1.0 + attempt, 3.0))
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass
    raise RuntimeError("download retry loop exhausted")


def manifest_url(platform: str, core_version: str, channel: str = CHANNEL) -> str:
    qs = urllib.parse.urlencode({"platform": platform, "core": core_version, "channel": channel})
    return f"{UPDATE_BASE}/api/v1/manifest?{qs}"


def fetch_manifest(platform: str, core_version: str, channel: str = CHANNEL, timeout: float = _SERVICE_TIMEOUT) -> dict[str, Any]:
    return _request_json(manifest_url(platform, core_version, channel), timeout=timeout)


def announcements_url(platform: str = "", core_version: str = "", channel: str = CHANNEL) -> str:
    qs = urllib.parse.urlencode({"platform": platform, "core": core_version, "channel": channel})
    return f"{UPDATE_BASE}/api/v1/announcements?{qs}"


def check_updates(platform: str, core_version: str, channel: str = CHANNEL, timeout: float = _SERVICE_TIMEOUT,
                  root: str | None = None) -> dict[str, Any]:
    try:
        manifest = fetch_manifest(platform, core_version, channel, timeout=timeout)
    except Exception as exc:  # network / HTTP errors are non-fatal
        return {"ok": False, "error": str(exc), "platform": platform, "core_version": core_version}
    cur_content = active_content_version(root)
    content = manifest.get("content") or None
    core_map = manifest.get("core") or {}
    if ((content is not None and not isinstance(content, dict)) or not isinstance(core_map, dict)
            or (core_map.get(platform) is not None and not isinstance(core_map[platform], dict))):
        return {"ok": False, "error": "更新清单格式不正确", "platform": platform, "core_version": core_version}
    skipped = ""
    if content and bundled_rules_are_newer(content):
        skipped = content["version"]
        content = None
    content_update = None
    if content and cur_content and content.get("version") == cur_content:
        old_sha = current_pointer(root).get("sha256")
        if old_sha and content.get("sha256") and old_sha != content["sha256"]:
            return {"ok": False, "error": "同一版本的内容包摘要发生变化，请等待新的版本号",
                    "platform": platform, "core_version": core_version, "current_content": cur_content}
    damaged = ""
    if cur_content:
        directory = active_content_dir(root)
        try:
            if not directory:
                raise ValueError("missing installed content")
            _validate_tree(Path(directory), cur_content, current_pointer(root).get("pack_sha256"))
        except (OSError, ValueError, TypeError, RecursionError):
            damaged, cur_content = cur_content, ""
    if content and str(content.get("version") or "") and str(content["version"]) != cur_content:
        content_update = {
            "version": content.get("version"),
            "notes": content.get("notes", ""),
            "published_at": content.get("published_at", ""),
            "size": content.get("size"),
            "commit": content.get("commit", ""),
        }
    core = core_map.get(platform) or None
    core_update = None
    if core and str(core.get("version") or "") and _version_key(str(core.get("version"))) > _version_key(core_version):
        core_update = {
            "version": core.get("version"),
            "notes": core.get("notes", ""),
            "size": core.get("size"),
            "url": core.get("url"),
            "filename": core.get("filename"),
            "version_code": core.get("version_code"),
        }
    return {
        "ok": True,
        "platform": platform,
        "core_version": core_version,
        "channel": channel,
        "checked_at": _now_iso(),
        "current_content": cur_content,
        "damaged_content": damaged,
        "skipped_older_content": skipped,
        "content_update": content_update,
        "core_update": core_update,
        "announcements": manifest.get("announcements") or [],
        "manifest": manifest,
    }


# --------------------------------------------------------------------------- #
# 内容包安装
# --------------------------------------------------------------------------- #
_PACK_FILES = {"openflash-pack.json", "openflash-pack.sig"}
_INSTALL_LOCK = threading.RLock()


def _is_link(path: Path) -> bool:
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def _valid_pack_member(name: str) -> bool:
    return name in _PACK_FILES or bool(re.fullmatch(
        r"keypatch/(?:(?:devices|families)/)?[A-Za-z_][A-Za-z0-9_]*\.py", name))


def _safe_zip_extract(zf: zipfile.ZipFile, dest: str) -> None:
    entries = zf.infolist()
    if len(entries) > 5000 or sum(m.file_size for m in entries) > _MAX_PACK_BYTES:
        raise ValueError("content pack too large")
    seen = set()
    for info in entries:
        if info.is_dir():
            continue
        name = info.filename
        if not _valid_pack_member(name) or name.casefold() in seen:
            raise ValueError("invalid or duplicate content pack file")
        seen.add(name.casefold())
        target = Path(dest, *name.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(info) as src, target.open("xb") as out:
            shutil.copyfileobj(src, out)


def _validate_tree(directory: Path, version: str, pack_digest: str | None = None) -> tuple[dict, str]:
    if _is_link(directory):
        raise ValueError("content directory is a link")
    metadata = directory / "openflash-pack.json"
    signature = directory / "openflash-pack.sig"
    if metadata.stat().st_size > _MAX_MANIFEST_BYTES or signature.stat().st_size > 8192:
        raise ValueError("invalid content manifest size")
    raw = metadata.read_bytes()
    digest = _sha256_bytes(raw)
    if pack_digest and digest != pack_digest:
        raise ValueError("content manifest hash mismatch")
    pack = verify_content_pack(raw, signature.read_text(encoding="utf8").strip())
    if pack.get("version") != version:
        raise ValueError("content pack version mismatch")
    files = pack.get("files")
    if not isinstance(files, dict) or not {"keypatch/common.py", "keypatch/devices/__init__.py"} <= files.keys():
        raise ValueError("content pack files map missing")
    for name, expected in files.items():
        if not _valid_pack_member(name) or name in _PACK_FILES:
            raise ValueError("invalid signed file name")
        target = directory / name
        if target.is_symlink() or not target.is_file() or _sha256_file(str(target)) != expected:
            raise ValueError("content pack file hash mismatch: " + name)
    for item in directory.rglob("*"):
        if _is_link(item):
            raise ValueError("content pack link not allowed")
        if item.is_dir():
            continue
        rel = item.relative_to(directory)
        if rel.parent.name == "__pycache__" and item.suffix == ".pyc":
            continue
        if rel.as_posix() not in files and rel.as_posix() not in _PACK_FILES:
            raise ValueError("unlisted content pack file")
    return pack, digest


def _repair_content(base: Path, dest: Path, staging: Path, digest: str, current: dict, sha: str) -> None:
    """Replace only a known signed installation. Retain its damaged files outside import paths."""
    meta = dest / "openflash-pack.json"
    if (current.get("version") != dest.name or current.get("sha256") != sha
            or current.get("pack_sha256") != digest or not dest.is_dir() or _is_link(dest)
            or dest.resolve().parent != base.resolve() or _is_link(meta) or not meta.is_file()
            or meta.stat().st_size > _MAX_MANIFEST_BYTES or _sha256_file(meta) != digest):
        raise ValueError("内容目录与已签名安装不符，已保留原目录")
    recovery = base / "_recovery"
    recovery.mkdir(exist_ok=True)
    if _is_link(recovery) or recovery.resolve().parent != base.resolve():
        raise ValueError("无效的备份目录")
    backup = Path(tempfile.mkdtemp(prefix="damaged-", dir=recovery)) / dest.name
    os.replace(dest, backup)
    try:
        os.replace(staging, dest)
    except OSError:
        os.replace(backup, dest)
        raise


def verify_content_pack(pack_json_bytes: bytes, signature_b64: str) -> dict[str, Any]:
    if not verify_signature(pack_json_bytes, signature_b64):
        raise ValueError("content pack signature invalid")
    pack = json.loads(pack_json_bytes.decode("utf-8"))
    if not isinstance(pack, dict) or int(pack.get("schema", 0)) != 1:
        raise ValueError("unsupported content pack schema")
    if pack.get("kind") != "content":
        raise ValueError("not a content pack")
    return pack


def install_content_pack(manifest: dict[str, Any], platform: str, core_version: str,
                         root: str | None = None) -> dict[str, Any]:
    """下载、验签、校验并原子安装 manifest 中指定的内容包；下次启动生效。"""
    info = manifest.get("content")
    if not isinstance(info, dict) or not _valid_version(info.get("version")):
        raise ValueError("invalid content version")
    if bundled_rules_are_newer(info):
        raise ValueError("自动内容包早于内置固件规则，已保留当前版本")
    version = info["version"]
    url = info.get("url")
    sha = str(info.get("sha256") or "").lower()
    if not isinstance(url, str) or not url or not re.fullmatch(r"[a-f0-9]{64}", sha):
        raise ValueError("manifest has no content pack")
    if platform not in (PLATFORM_WINDOWS, PLATFORM_ANDROID):
        raise ValueError("invalid platform")
    base = Path(content_root(root))
    base.mkdir(parents=True, exist_ok=True)
    packs = Path(openflash_root(root), "tmp")
    packs.mkdir(parents=True, exist_ok=True)
    with _INSTALL_LOCK, tempfile.TemporaryDirectory(prefix="pack-", dir=packs) as work:
        current = current_pointer(root)
        previous = current.get("version", "")
        dest = base / version
        if previous == version:
            if current.get("sha256") and current["sha256"] != sha:
                raise ValueError("同一版本的内容包摘要发生变化，保留原安装")
            try:
                _validate_tree(dest, version, current.get("pack_sha256"))
            except (OSError, ValueError, TypeError, RecursionError):
                pass  # Verify the entire download before attempting repair.
            else:
                return {"version": version, "changed": False, "activated": False}
        archive = Path(work, "content.zip")
        staging = Path(work, "tree")
        _download_to(url, str(archive), max_bytes=_MAX_PACK_BYTES)
        if _sha256_file(str(archive)) != sha:
            raise ValueError("content pack sha256 mismatch")
        with zipfile.ZipFile(archive) as zf:
            _safe_zip_extract(zf, str(staging))
        pack, digest = _validate_tree(staging, version, info.get("pack_sha256"))
        if bundled_rules_are_newer(pack):
            raise ValueError("自动内容包早于内置固件规则，已保留当前版本")
        min_core = pack.get("min_core") or {}
        required = min_core.get(platform) if isinstance(min_core, dict) else str(min_core or "")
        if required and not version_ge(core_version, str(required)):
            raise ValueError(f"content pack requires core >= {required}, current {core_version}")
        if _is_link(dest):
            raise ValueError("content directory is a link")
        if dest.exists():
            # A rollback can reuse identical installed bytes, never replace an unrelated directory.
            try:
                _validate_tree(dest, version, digest)
            except (OSError, ValueError, TypeError, RecursionError):
                _repair_content(base, dest, staging, digest, current, sha)
        else:
            os.replace(staging, dest)
        if previous == version:
            previous = current.get("previous", "")
        pointer = {"version": version, "sha256": sha, "pack_sha256": digest,
                   "installed_at": _now_iso(), "commit": pack.get("commit", ""), "previous": previous}
        _write_json_atomic(str(base / "current.json"), pointer)
        # Keep the current, previous and running packs. Only prune verified app-owned packs.
        try:
            keep = {version, previous, os.path.basename(os.environ.get("OPENFLASH_ACTIVE_CONTENT", ""))}
            managed = [d for d in base.iterdir() if d.is_dir() and not _is_link(d)
                       and _valid_version(d.name) and (d / "openflash-pack.sig").is_file()]
            managed.sort(key=lambda d: d.stat().st_mtime_ns, reverse=True)
            for old in managed[3:]:
                if old.name not in keep:
                    _validate_tree(old, old.name)
                    shutil.rmtree(old)
        except (OSError, ValueError, TypeError):
            pass
        return {"version": version, "changed": True, "activated": False, "requires_restart": True,
                "notes": pack.get("notes", ""), "commit": pack.get("commit", ""), "previous": previous}


def download_core_update(platform: str, core_version: str, channel: str = CHANNEL,
                         root: str | None = None, progress: Any = None) -> dict[str, Any]:
    info = check_updates(platform, core_version, channel=channel, root=root)
    if not info.get("ok"):
        raise RuntimeError(info.get("error") or "update check failed")
    upd = info.get("core_update")
    if not upd:
        return {"available": False}
    manifest = info["manifest"]
    core = (manifest.get("core") or {}).get(platform) or {}
    core_json_url = core.get("manifest_url") or ""
    if not core_json_url:
        raise ValueError("core manifest_url missing")
    cj = _request_json(core_json_url, timeout=_SERVICE_TIMEOUT)
    sig = str(cj.get("signature") or "")
    core_meta = cj.get("core") or {}
    unsigned = dict(cj)
    unsigned.pop("signature", None)
    canonical = json.dumps(unsigned, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if not sig or not verify_signature(canonical, sig):
        raise ValueError("core manifest signature invalid")
    if (cj.get("schema") != 1 or cj.get("platform") != platform or not isinstance(core_meta, dict)
            or core_meta.get("version") != upd.get("version")
            or any(core.get(k) is not None and core[k] != core_meta.get(k)
                   for k in ("sha256", "filename", "version_code", "size"))):
        raise ValueError("core manifest does not match update")
    url = str(core_meta.get("url") or "")
    sha = str(core_meta.get("sha256") or "").lower()
    filename = str(core_meta.get("filename") or "")
    suffix = {"windows": ".exe", "android": ".apk"}.get(platform)
    size = core_meta.get("size")
    if (not url or not re.fullmatch(r"[0-9a-f]{64}", sha) or not suffix
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,120}", filename)
            or not filename.lower().endswith(suffix) or type(size) is not int or not 0 < size <= 256 * 1024 * 1024):
        raise ValueError("core metadata incomplete")
    updates = os.path.join(openflash_root(root), "updates")
    os.makedirs(updates, exist_ok=True)
    dest = os.path.join(updates, filename)
    with tempfile.TemporaryDirectory(prefix="download-", dir=updates) as tmp:
        candidate = os.path.join(tmp, filename)
        _download_to(url, candidate, max_bytes=size, progress=progress)
        if os.path.getsize(candidate) != size or _sha256_file(candidate) != sha:
            raise ValueError("core file sha256 mismatch")
        os.replace(candidate, dest)
    return {"available": True, "version": core_meta.get("version"), "path": dest, "filename": filename,
            "sha256": sha, "version_code": core_meta.get("version_code")}


# --------------------------------------------------------------------------- #
# CLI（便于服务器/本地自测）
# --------------------------------------------------------------------------- #
def _main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="OpenFlash Studio updater")
    ap.add_argument("--platform", default="windows", choices=["windows", "android"])
    ap.add_argument("--core", default=os.environ.get("OPENFLASH_CORE_VERSION"))
    ap.add_argument("--root", default="")
    ap.add_argument("--channel", default=CHANNEL)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--install-content", action="store_true")
    ap.add_argument("--download-core", action="store_true")
    ap.add_argument("--activate", action="store_true")
    ap.add_argument("--sign", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.core is None:
        args.core = CORE_VERSION_ANDROID if args.platform == PLATFORM_ANDROID else CORE_VERSION_WINDOWS
    root = args.root or None
    if args.activate:
        print(activate_content(root))
        return 0
    if args.check or args.install_content or args.download_core:
        res = check_updates(args.platform, args.core, args.channel, root=root)
        if not res.get("ok"):
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 2
        if args.install_content and res.get("content_update"):
            print(json.dumps(install_content_pack(res["manifest"], args.platform, args.core, root=root), ensure_ascii=False, indent=2))
        if args.download_core:
            print(json.dumps(download_core_update(args.platform, args.core, args.channel, root=root), ensure_ascii=False, indent=2))
        if not args.install_content and not args.download_core:
            out = {k: v for k, v in res.items() if k != "manifest"}
            print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    ap.print_help()
    return 1


class AccessUnavailable(ValueError):
    """The server could not confirm access. Keep the prior local receipt intact."""


_ACCESS_WRITE_LOCK = threading.Lock()
_DEFAULT_GROUP = "546820728"


def access_file(root=None):
    return os.path.join(openflash_root(root), "access.json")


def _access_request(route, body):
    req = urllib.request.Request(
        UPDATE_BASE + "/api/v1/access/" + route, data=json.dumps(body).encode(),
        headers={"User-Agent": _UA, "Content-Type": "application/json", "Cache-Control": "no-store"},
    )
    try:
        with _open_response(req, _SERVICE_TIMEOUT) as resp:
            raw = resp.read(8193)
            if len(raw) > 8192:
                raise ValueError("oversize response")
            data = json.loads(raw)
    except urllib.error.HTTPError as exc:
        if exc.code == 403 and route == "verify":
            raise ValueError("授权码不正确、已过期或新授权已关闭") from exc
        if exc.code == 429:
            raise AccessUnavailable("验证过于频繁，请稍后再试") from exc
        raise AccessUnavailable("授权服务暂不可用，请稍后重试") from exc
    except (OSError, http.client.HTTPException, ValueError, RecursionError) as exc:
        raise AccessUnavailable("无法连接授权服务，请联网重试") from exc
    if not isinstance(data, dict) or data.get("ok") is not True:
        raise AccessUnavailable("无效的授权响应")
    return data


def _valid_receipt(item, platform):
    if not isinstance(item, dict) or item.get("platform") != platform:
        return False
    token, client_id, epoch = item.get("token"), item.get("client_id"), item.get("epoch")
    return (type(epoch) is int and epoch > 0 and isinstance(token, str) and len(token) == 64
            and all(c in "0123456789abcdef" for c in token)
            and isinstance(client_id, str) and 1 <= len(client_id) <= 128 and client_id.isprintable()
            and client_id.strip() == client_id)


def _checked_access(item, platform):
    if item:
        data = _access_request("check", {"token": item["token"], "platform": platform,
                                         "client_id": item["client_id"]})
    else:
        data = _request_json(UPDATE_BASE + "/api/v1/access/status", timeout=_SERVICE_TIMEOUT)
    if (not isinstance(data, dict) or data.get("ok") is not True
            or type(data.get("open")) is not bool or type(data.get("epoch")) is not int
            or (item and type(data.get("authorized")) is not bool)):
        raise AccessUnavailable("无效的授权响应")
    allowed = bool(item and data.get("authorized") is True and data["epoch"] == item["epoch"])
    return {"ok": True, "authorized": allowed, "open": data["open"],
            "qq_group": data.get("qq_group") or _DEFAULT_GROUP, "epoch": data["epoch"]}


def access_status(root=None, platform="windows"):
    item = _read_json(access_file(root), {})
    try:
        return _checked_access(item if _valid_receipt(item, platform) else None, platform)
    except (ValueError, OSError, http.client.HTTPException, RecursionError):
        return {"ok": True, "authorized": False, "unavailable": True, "qq_group": _DEFAULT_GROUP,
                "message": "暂时无法确认授权，请联网重试"}


def access_allowed(root=None, platform="windows", *, raise_unavailable=False):
    item = _read_json(access_file(root), {})
    if not _valid_receipt(item, platform):
        return False
    try:
        return _checked_access(item, platform)["authorized"]
    except (ValueError, OSError, RecursionError) as exc:
        if raise_unavailable:
            raise AccessUnavailable("暂时无法确认授权，请联网重试") from exc
        return False


def authorize_access(code, platform="windows", root=None):
    import secrets
    if not isinstance(code, str) or not code.strip() or len(code) > 64:
        raise ValueError("请输入有效授权码")
    if platform not in ("windows", "android"):
        raise ValueError("不支持的客户端平台")
    # Serialize verification and publication so a slow reply cannot replace a newer receipt.
    with _ACCESS_WRITE_LOCK:
        client_id = secrets.token_hex(16)
        data = _access_request("verify", {"code": code.strip(), "platform": platform, "client_id": client_id})
        if not _valid_receipt(data, platform) or data["client_id"] != client_id:
            raise AccessUnavailable("授权响应与客户端不匹配")
        try:
            _write_json_atomic(access_file(root), {k: data[k] for k in ("token", "epoch", "client_id", "platform")})
        except OSError as exc:
            raise AccessUnavailable("授权凭据保存失败，请检查数据目录的可写权限") from exc
        return data


if __name__ == "__main__":
    raise SystemExit(_main())
