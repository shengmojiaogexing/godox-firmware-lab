"""Opt-in smoke test for the actual desktop distribution, Edge and a local update server.

Set OPENFLASH_TEST_EXE to the newly built exe. Requires playwright and psutil.
OPENFLASH_TEST_INSTALLED=1 reproduces the installed.flag / LocalAppData layout.
OPENFLASH_TEST_OLD_CONTENT can point to a signed older content cache for the upgrade check.
OPENFLASH_TEST_REFERENCE can point to independent output from keypatch/selftest.py --strict --out.
OPENFLASH_TEST_LIVE_GODOX=1 and OPENFLASH_TEST_OFFICIAL_REVISIONS=<earlier stock tree>
also test the live manufacturer downloads and manual revision switches.
Uses a temporary database, random admin password, test stock and no USB hardware.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.name == "nt" and os.environ.get("OPENFLASH_TEST_LAUNCHERS"),
                     "opt-in real Windows batch launcher tests")
class WindowsLaunchers(unittest.TestCase):
    def test_inspect_batch_forwards_path_with_spaces_and_exit_status(self):
        stock = next((ROOT / "devices/x3c/firmware").glob("*.bin"), None)
        if not stock:
            self.skipTest("X3-C stock required")
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp, "X3 C sample.bin")
            shutil.copy2(stock, image)
            args = [str(ROOT / "godox_flash.bat"), "inspect", str(image), "--json"]
            run = subprocess.run(args, cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
            self.assertEqual(run.returncode, 0)
            result = json.loads(run.stdout)
            self.assertTrue(result["valid"])
            self.assertEqual(result["sha256"], hashlib.sha256(image.read_bytes()).hexdigest())
            image.write_bytes(b"invalid")
            bad = subprocess.run(args, cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
            self.assertNotEqual(bad.returncode, 0)

    def test_studio_batch_starts_actual_server(self):
        import psutil
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp, "launcher.log")
            env = dict(os.environ, GODOX_DATA_DIR=tmp, OPENFLASH_DATA_DIR=tmp,
                       OPENFLASH_UPDATE_BASE="http://127.0.0.1:1/openflash")
            with log.open("wb") as output:
                proc = subprocess.Popen([str(ROOT / "启动神牛密钥工坊.bat"), "--no-open"],
                                        env=env, cwd=tmp, stdin=subprocess.DEVNULL, stdout=output,
                                        stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
                try:
                    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                    until = time.monotonic() + 30
                    while proc.poll() is None and time.monotonic() < until:
                        port = re.search(rb"127\.0\.0\.1:(\d+)", log.read_bytes())
                        if port:
                            try:
                                url = "http://127.0.0.1:" + port[1].decode()
                                with opener.open(url + "/api/health", timeout=2) as response:
                                    health = json.load(response)
                            except OSError:
                                continue
                            self.assertTrue(health["ok"])
                            self.assertGreaterEqual(health["devices"], 127)
                            print(f"batch launcher: {health}", flush=True)
                            return
                        time.sleep(.1)
                    self.fail(f"Windows server did not start (exit={proc.poll()})")
                finally:
                    if proc.poll() is None:
                        for child in psutil.Process(proc.pid).children(recursive=True):
                            try:
                                child.terminate()
                            except psutil.NoSuchProcess:
                                pass
                        try:
                            proc.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                            proc.wait(timeout=5)


@unittest.skipUnless(os.environ.get("OPENFLASH_TEST_EXE"), "provide a packaged desktop client")
class DesktopPackage(unittest.TestCase):
    def setUp(self):
        import psutil
        from playwright.sync_api import sync_playwright
        from openflash_server import app, store
        from openflash_server.test_access_http import update_center, session

        tmp = self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))
        root = Path(tmp)
        self.password = secrets.token_urlsafe(18)
        self.enterContext(patch.dict(os.environ, {"ADMIN_USER": "lab", "ADMIN_PASSWORD": self.password,
                                                  "NO_PROXY": "localhost,127.0.0.1",
                                                  "OPENFLASH_COOKIE_SECURE": "0"}))
        self.enterContext(patch.object(store, "DATA_ROOT", root / "service"))
        self.enterContext(patch.object(store, "ENV_FILE", root / "no-env"))
        self.enterContext(patch.object(app, "_LOGIN_FAILS", {}))
        self.enterContext(patch.object(app, "_readme_payload", return_value={"ok": False}))
        self.center = self.enterContext(update_center())
        exe = Path(os.environ["OPENFLASH_TEST_EXE"]).resolve(strict=True)
        self.env = dict(os.environ, OPENFLASH_UPDATE_BASE=self.center,
                        OPENFLASH_DATA_DIR=tmp, GODOX_DATA_DIR=tmp, TMP=tmp, TEMP=tmp)
        self.env.pop("OPENFLASH_ACTIVE_CONTENT", None)
        if os.environ.get("OPENFLASH_TEST_INSTALLED") == "1":
            local = root / "本地应用数据"
            program = local / "Programs" / "OpenFlashStudio"
            program.mkdir(parents=True)
            shutil.copy2(ROOT / "installer/installed.flag", program)
            exe = Path(shutil.copy2(exe, program))
            self.env["LOCALAPPDATA"] = str(local)
            self.env.pop("OPENFLASH_DATA_DIR")
            self.env.pop("GODOX_DATA_DIR")
            root = local / "OpenFlashStudio"
        self.root = root
        root.mkdir(exist_ok=True)
        self.old_cache = os.environ.get("OPENFLASH_TEST_OLD_CONTENT")
        if self.old_cache:
            import openflash_update as updater
            source = Path(self.old_cache)
            pointer = json.loads((source / "current.json").read_bytes())
            self.assertTrue(updater.bundled_rules_are_newer(pointer))
            version = pointer["version"]
            pack, _ = updater._validate_tree(source / version, version, pointer["pack_sha256"])
            cache = root / "openflash/content"
            for name in [*pack["files"], "openflash-pack.json", "openflash-pack.sig"]:
                destination = cache / version / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source / version / name, destination)
            shutil.copy2(source / "current.json", cache)
        from studio import server
        self.ready = set()
        for source in (ROOT / "devices").glob("*/firmware/*"):
            if source.is_file() and source.suffix.lower() in {".bin", ".fri", ".dfu"}:
                target = root / source.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
        # Internal IDs (e.g. ad200) and the stock directory (ad200pro) may differ.
        for model in server._device_ids():
            info = server._load_device(model).DEVICE
            if (root / info["image"]).is_file():
                self.ready.add(model)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        self.base = f"http://127.0.0.1:{port}"
        self.exe = str(exe)
        proc = subprocess.Popen([self.exe, "--no-open", "--port", str(port)], cwd=tmp, env=self.env,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

        def stop():
            if proc.poll() is not None:
                print(f"Unexpected client exit {proc.returncode:#x}", flush=True)
            if proc.poll() is None:
                for child in psutil.Process(proc.pid).children(recursive=True):
                    try:
                        child.terminate()
                    except psutil.NoSuchProcess:
                        pass
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(timeout=5)

        self.addCleanup(stop)
        deadline = time.monotonic() + 40
        opener = session()
        while True:
            try:
                with opener.open(self.base + "/api/access", timeout=3) as response:
                    self.assertEqual(response.status, 200)
                    break
            except OSError:
                if proc.poll() is not None or time.monotonic() > deadline:
                    self.fail(f"Packaged client startup failed, exit={proc.poll()}")
                time.sleep(.15)
        pw = self.enterContext(sync_playwright())
        browser = pw.chromium.launch(channel="msedge", headless=True)
        self.addCleanup(browser.close)
        self.ctx = browser.new_context(viewport={"width": 1360, "height": 970})
        self.ctx.set_default_timeout(12000)
        self.ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(
            (self.center + "/", self.base + "/")) else r.abort())
        self.admin = self.ctx.new_page()
        self.page = self.ctx.new_page()
        self.errors = []
        for page in (self.admin, self.page):
            page.on("pageerror", lambda e: self.errors.append(e.name))

    def generated_archive(self, response):
        self.assertEqual(response.status, 200)
        self.assertIn("application/x-ndjson", response.headers["content-type"])
        messages = [json.loads(s) for s in response.body().splitlines()]
        self.assertTrue(messages[-1]["ok"], messages[-1].get("error"))
        files = messages[-1]["build"]["files"]
        events = [msg["progress"] for msg in messages[:-1]]
        self.assertEqual([evt["phase"] for evt in events], ["queued"] +
                         ["patch", "verify"] * len(files) + ["package", "confirm"])
        self.assertEqual([evt["device"] for evt in events if evt["phase"] == "verify"],
                         [item["device"] for item in files])
        self.assertEqual([evt["complete"] for evt in events if evt["phase"] == "patch"],
                         list(range(len(files))))
        self.assertTrue(all(evt["total"] == len(files) for evt in events))
        return messages[-1]["build"]

    def test_exe_authorize_generate_download_rotate(self):
        from playwright.sync_api import expect
        admin, page, api = self.admin, self.page, self.ctx.request
        admin.on("dialog", lambda dialog: dialog.accept())
        admin.goto(self.center + "/admin")
        admin.fill("#loginUser", "lab")
        admin.fill("#loginPass", self.password)
        admin.press("#loginPass", "Enter")
        admin.click("#accessRotate")
        admin.wait_for_selector("#accessCode")
        code = admin.inner_text("#accessCode").split()[-1]
        self.assertGreaterEqual(len(code), 6)
        admin.click("#accessHide")
        self.assertFalse(admin.text_content("#accessCode"))
        self.assertEqual(api.post(self.base + "/api/generate", data={}).status, 403)
        self.assertEqual(subprocess.run([self.exe, "--cli", "pack-v2", "missing", "output"],
                                        cwd=self.root, env=self.env, timeout=25).returncode, 3)
        page.goto(self.base + "/?view=studio&desktop=1")
        page.click("#runtime-access-btn")
        page.fill("#runtime-access-code", "wrong")
        page.click("#runtime-access-submit")
        page.wait_for_selector("#runtime-access-error")
        self.assertFalse(api.get(self.base + "/api/access").json()["authorized"])
        page.fill("#runtime-access-code", code)
        page.click("#runtime-access-submit")
        expect(page.locator("#runtime-access-btn")).to_have_text("已授权")
        self.assertNotIn(code, (self.root / "openflash" / "access.json").read_text("utf8"))
        self.assertTrue(api.get(self.base + "/api/access").json()["authorized"])
        if self.old_cache:
            self.assertEqual(api.get(self.base + "/api/update/check?force=1").json()["current_content"], "")
            self.assertEqual((self.root / "openflash/content/current.json").read_bytes(),
                             (Path(self.old_cache) / "current.json").read_bytes())
        admin.click("#accessClose")
        expect(admin.locator("#accessState")).to_contain_text("关闭")
        page.reload()
        expect(page.locator("#runtime-access-btn")).to_have_text("已授权")
        ready = api.get(self.base + "/api/devices").json()["devices"]
        self.assertGreaterEqual(len(ready), 127)
        self.assertTrue({"v1midf", "v1mids"} <= {row["id"] for row in ready})
        available = [d["id"] for d in ready if d["firmware"]["matches"]]
        print(f"packaged device count {len(ready)}, matched {len(available)}", flush=True)
        self.assertEqual(len(available), len(self.ready))
        self.assertEqual(api.get(self.base + "/docs/images/studio_ui.png").status, 200)
        self.assertEqual(api.get(self.base + "/api/sim/catalog").status, 200)
        for device in ("x3c", "x3s", "ad100", "ad200"):
            if device not in available:
                continue
            print(f"simulating {device}", flush=True)
            result = api.post(self.base + "/api/sim/nodes", data={"device_id": device,
                              "firmware_mode": "patched", "key": "0x6B21", "key_enabled": True, "rf_id": 5})
            self.assertEqual(result.status, 200, (device, result.json().get("error")))
            node = result.json()["node"]
            self.assertEqual(node["exec_mode"], "unicorn_full", device)
            self.assertEqual(node["sync_hex"].lower(), "0x6b24", device)
        download = "/api/builds"
        if "x3c" in available:
            page.locator('[data-testid="device-select"][data-device-id="x3c"]').evaluate("(e) => e.click()")
            page.click('[data-wiz-next="1"]')
            page.fill('[data-testid="key-input"]', "6B21")
            page.click("#btn-save-key-preset")
            page.fill("#kp-name-input", "本机回归")
            page.click("#kp-save-submit")
            chips = page.locator("#key-preset-chips [data-kp-del]")
            expect(chips).to_have_count(1)
            page.route("**/api/key/presets/*", lambda route: route.fulfill(
                status=500, json={"ok": False, "error": "本地写入失败"}), times=1)
            chips.click()
            expect(page.get_by_text("预设删除失败", exact=True)).to_be_visible()
            expect(chips).to_have_count(1)
            self.assertEqual(len(api.get(self.base + "/api/key/presets").json()["presets"]), 1)
            chips.click()
            expect(chips).to_have_count(0)
            self.assertFalse(api.get(self.base + "/api/key/presets").json()["presets"])
            with page.expect_response("**/api/generate", timeout=80000) as pending:
                page.click('[data-testid="generate-btn"]')
            build = self.generated_archive(pending.value)
            page.wait_for_selector('[data-testid="result-file"]')
            self.assertTrue(build["files"])
            download = build["zip"]
            with zipfile.ZipFile(io.BytesIO(api.get(self.base + download).body())) as zf:
                for item in build["files"]:
                    self.assertTrue(item["verify_results"])
                    self.assertTrue(all(r["ok"] for r in item["verify_results"]))
                    self.assertEqual(hashlib.sha256(zf.read(item["filename"])).hexdigest(), item["sha256"])
        admin.click("#accessRotate")
        admin.wait_for_selector("#accessCode")
        new = admin.inner_text("#accessCode").split()[-1]
        self.assertTrue(new != code)
        self.assertEqual(api.get(self.base + download).status, 403)
        page.locator("#btn-refresh-history").evaluate("button => button.click()")
        expect(page.locator("#runtime-access-btn")).not_to_have_text("已授权")
        expect(page.locator('[data-testid="result-file"]')).to_have_count(0)
        self.assertEqual(api.post(self.base + "/api/access/verify", data={"code": code}).status, 403)
        page.reload()
        page.click("#runtime-access-btn")
        page.fill("#runtime-access-code", new)
        page.click("#runtime-access-submit")
        expect(page.locator("#runtime-access-btn")).to_have_text("已授权")
        self.assertEqual(api.get(self.base + download).status, 200)
        self.assertFalse(self.errors, self.errors)

    @unittest.skipUnless(os.environ.get("OPENFLASH_FULL_MATRIX") == "1", "opt-in full stock pass")
    @unittest.skipUnless(os.environ.get("OPENFLASH_TEST_LIVE_GODOX") == "1"
                         and os.environ.get("OPENFLASH_TEST_OFFICIAL_REVISIONS"),
                         "opt-in manufacturer download and local revisions")
    def test_official_refresh_preserves_manual_revisions(self):
        from openflash_server.test_access_http import request, session
        from playwright.sync_api import expect
        from studio import server

        earlier = Path(os.environ["OPENFLASH_TEST_OFFICIAL_REVISIONS"])
        admin, page = session(), self.page
        request(admin, self.center, "admin/login", {"username": "lab", "password": self.password})
        fresh = request(admin, self.center, "admin/access/open", {})
        response = self.ctx.request.post(self.base + "/api/access/verify", data={"code": fresh["code"]})
        self.assertTrue(response.json()["authorized"])
        page.goto(self.base + "/?view=studio&desktop=1")
        expect(page.locator("#runtime-access-btn")).to_have_text("已授权")
        sources = json.loads((ROOT / "studio/official_sources.json").read_bytes())
        models = ("it32r", "x3pron")
        sync = page.locator("#btn-auto-fetch-fw")
        expect(sync).to_contain_text(f"重新下载官网固件 ({len(sources)})")
        for model in models:
            card = page.locator(f'.device-card[data-device-id="{model}"]')
            rel = server._load_device(model).DEVICE["image"]
            original = ROOT / rel
            self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(), sources[model]["sha256"])
            card.locator(".device-upload").click()
            with page.expect_response(f"**/api/firmware/upload?device={model}") as uploaded:
                page.locator("#upload-file").set_input_files(earlier / rel)
            item = uploaded.value.json()
            self.assertTrue(item["ok"])
            self.assertEqual((self.root / item["backup"]).read_bytes(), original.read_bytes())
            expect(card.locator(".device-fetch-one")).to_have_text("切换到官网版")
        expected = sources.keys() - set(models)
        expect(sync).to_contain_text(f"重新下载官网固件 ({len(expected)})")
        with page.expect_response("**/api/firmware/fetch", timeout=900000) as batch:
            sync.click()
        req = batch.value.request.post_data_json
        self.assertTrue(req["force"])
        self.assertEqual(set(req["devices"]), expected)
        body = batch.value.json()
        self.assertEqual([k for k, v in body["results"].items() if not v["ok"]], [])
        self.assertEqual(body["downloaded"], len(expected))
        for model in expected:
            part = body["results"][model]
            disk = self.root / part["path"]
            self.assertEqual(hashlib.sha256(disk.read_bytes()).hexdigest(), sources[model]["sha256"])
        expect(sync).to_be_enabled()
        for model in models:
            rel = server._load_device(model).DEVICE["image"]
            card = page.locator(f'.device-card[data-device-id="{model}"]')
            self.assertEqual((self.root / rel).read_bytes(), (earlier / rel).read_bytes())
            with page.expect_response("**/api/firmware/fetch", timeout=180000) as fetched:
                card.locator(".device-fetch-one").click()
            self.assertEqual(fetched.value.request.post_data_json, {"devices": [model], "force": True})
            item = fetched.value.json()["results"][model]
            self.assertEqual(item["status"], "downloaded")
            self.assertEqual((self.root / item["backup"]).read_bytes(), (earlier / rel).read_bytes())
            self.assertEqual((self.root / rel).read_bytes(), (ROOT / rel).read_bytes())
            expect(card.locator(".device-fetch-one")).to_have_text("重新下载")
        expect(sync).to_contain_text(f"重新下载官网固件 ({len(sources)})")
        self.assertFalse(self.errors, self.errors)

    def test_select_all_ready_and_download_single_archive(self):
        """Exercise the actual select-all, option merge and ZIP link in one operation."""
        from openflash_server.test_access_http import request, session
        from playwright.sync_api import expect

        admin, page = session(), self.page
        request(admin, self.center, "admin/login", {"username": "lab", "password": self.password})
        fresh = request(admin, self.center, "admin/access/open", {})
        response = self.ctx.request.post(self.base + "/api/access/verify", data={"code": fresh["code"]})
        self.assertTrue(response.json()["authorized"])
        self.assertGreaterEqual(len(self.ready), 127)
        page.goto(self.base + "/?view=studio&desktop=1")
        expect(page.locator("#runtime-access-btn")).to_have_text("已授权")
        boxes = page.locator('[data-testid="device-select"]')
        expect(boxes).to_have_count(len(self.ready))
        page.click("#btn-select-all")
        expect(page.locator('[data-testid="device-select"]:checked')).to_have_count(len(self.ready))
        page.click('[data-wiz-next="1"]')
        page.fill('[data-testid="key-input"]', "6B21")
        expect(page.locator("#opt-verify")).to_be_checked()
        page.locator("#opt-container").evaluate("(e) => { if (!e.checked) e.click() }")
        with page.expect_response("**/api/generate", timeout=600000) as pending:
            page.click('[data-testid="generate-btn"]')
        expect(page.locator(".progress-card progress")).to_be_visible(timeout=20000)
        expect(page.locator(".btn-zip-big")).to_be_visible(timeout=600000)
        files = self.generated_archive(pending.value)["files"]
        self.assertEqual({item["device"] for item in files}, self.ready)
        self.assertEqual(len(files), len(self.ready))
        expect(page.locator('[data-testid="result-file"]')).to_have_count(len(files), timeout=30000)
        with page.expect_download(timeout=60000) as download:
            page.locator(".btn-zip-big").click()
        with zipfile.ZipFile(download.value.path()) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(len(archive.namelist()), len(set(archive.namelist())))
            for entry in files:
                checks = entry["verify_results"]
                self.assertTrue(checks and all(r["ok"] for r in checks), entry["device"])
                body = archive.read(entry["filename"])
                self.assertEqual(hashlib.sha256(body).hexdigest(), entry["sha256"])
                for name in entry["extra_files"]:
                    self.assertIn(name, archive.namelist())
            print(f"One-click ZIP: {len(files)} devices, {len(archive.namelist())} entries", flush=True)
        expect(page.locator("#btn-direct-flash")).to_be_enabled()
        self.assertFalse(self.errors, self.errors)

    @unittest.skipUnless(os.environ.get("OPENFLASH_FULL_MATRIX") == "1", "opt-in full stock pass")
    def test_packaged_catalog_generation(self):
        from openflash_server.test_access_http import request, session
        from flasher.firmware_probe import inspect_firmware
        admin = session()
        request(admin, self.center, "admin/login", {"username": "lab", "password": self.password})
        fresh = request(admin, self.center, "admin/access/rotate", {"open": True})
        api = self.ctx.request
        result = api.post(self.base + "/api/access/verify", data={"code": fresh["code"]})
        self.assertTrue(result.json()["authorized"])
        devices = api.get(self.base + "/api/devices").json()["devices"]
        ready = [d["id"] for d in devices if d["firmware"]["matches"]]
        self.assertTrue(ready)
        self.assertEqual(len(ready), len(devices), "full matrix requires all registered stock images")
        # Optional independent output from keypatch/selftest.py --strict --out.
        # Do not settle for checking a ZIP against its own manifest.
        reference = os.environ.get("OPENFLASH_TEST_REFERENCE")
        total = 0
        for start in range(0, len(ready), 8):
            group = ready[start:start + 8]
            response = api.post(self.base + "/api/generate", timeout=300000,
                                data={"devices": group, "key": "6B21", "container": True,
                                      "verify": True, "auto_fetch": False})
            self.assertEqual(response.status, 200, response.json().get("error"))
            build = response.json()["build"]
            self.assertEqual([f["device"] for f in build["files"]], group)
            with zipfile.ZipFile(io.BytesIO(api.get(self.base + build["zip"]).body())) as zf:
                for entry in build["files"]:
                    self.assertTrue(entry["verify_results"] and all(r["ok"] for r in entry["verify_results"]))
                    raw = zf.read(entry["filename"])
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), entry["sha256"])
                    if reference:
                        expected = Path(reference) / entry["filename"]
                        self.assertTrue(expected.is_file(), expected.name)
                        self.assertEqual(hashlib.sha256(expected.read_bytes()).hexdigest(),
                                         entry["sha256"], entry["device"])
                    for name in [entry["filename"], *entry["extra_files"]]:
                        parsed = inspect_firmware(zf.read(name), filename=name)
                        self.assertTrue(parsed.valid, name)
                        if name in entry["extra_files"]:
                            self.assertTrue(parsed.g3_is_v2_container, name)
                            self.assertEqual(hashlib.sha256(parsed.payload).digest(),
                                             hashlib.sha256(raw).digest(), name)
                        total += 1
            print(f"packaged {start + len(group)}/{len(ready)}, parsed {total} images", flush=True)
        # The existing interactive smoke test drives a separate fresh headless browser.
        subprocess.run(["node", str(ROOT / "studio/tests/test_ui.mjs"), "--url", self.base + "/",
                        "--only", "x3c", "--out", str(self.root / "ui.png")], cwd=ROOT, check=True, timeout=180)
