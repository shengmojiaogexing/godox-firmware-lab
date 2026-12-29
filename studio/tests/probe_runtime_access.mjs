// node studio/tests/probe_runtime_access.mjs
// 用可控的 HTTP 响应顺序测试授权弹窗；不连接更新中心或 USB。
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const source = fs.readFileSync(new URL('../static/app.js', import.meta.url), 'utf8');
const noop = () => {};
const controls = { 'runtime-access-btn': {}, 'prompt-access': {} };
const requests = [];
let dialogs = 0, scans = 0;
const root = {
  classList: { add: noop, remove: noop },
  querySelector: () => ({ addEventListener: noop }),
  set innerHTML(html) {
    for (const id of Object.keys(controls)) {
      if (controls[id].isConnected) {
        controls[id].isConnected = false;
        delete controls[id];
      }
    }
    if (html.includes('id="access-form"')) dialogs++;
    const info = {};
    for (const [, id] of html.matchAll(/id="([\w-]+)"/g)) {
      controls[id] = { isConnected: true, value: '', querySelector: () => info,
        classList: { add: noop, remove: noop } };
    }
  }
};
const ctx = vm.createContext({
  window: { location: { search: '' }, scrollTo: noop },
  document: { getElementById: id => controls[id] },
  fetch: path => new Promise(resolve => requests.push({ path, resolve })),
  noop, root, setTimeout: noop, scan: () => scans++
});
// 仅替换无关的绘制和设备操作，实际执行 app.js 的导航、表单和请求逻辑。
vm.runInContext(source.replace('  window.StudioApp = {', `
  els.modalRoot = root;
  updateSelectionUI = stopFlasherWatch = cancelFlasherCountdown = noop;
  syncKeyPresetsFromServer = loadHistory = renderCatalog = noop;
  renderFlasherDirectOptions = renderFlasherQueue = renderFlasherQuickBuilds = noop;
  flasherScanDevices = scan;
  startFlasherWatch = noop;
  window.initAccessView = initAccessView;
  window.StudioApp = {`), ctx);
const app = ctx.window.StudioApp;
const form = () => controls['access-form'];
const input = () => controls['runtime-access-code'];
const denied = { authorized: false, open: true };
const allowed = { authorized: true };
async function respond(path, data, status = 200) {
  const index = requests.findIndex(req => req.path === path);
  assert.notEqual(index, -1, path);
  const [req] = requests.splice(index, 1);
  req.resolve({ status, ok: status === 200, text: async () => JSON.stringify(data) });
  await new Promise(resolve => setImmediate(resolve));
}

// 慢启动：用户先进入刷机台再关闭，迟到的初始化不得重新弹窗。
const boot = ctx.window.initAccessView('flasher');
app.setView('flasher');
assert.ok(form());
app.closeModal();
await respond('/api/access', denied);
await boot;
assert.equal(dialogs, 1);
assert.equal(form(), undefined);
assert.equal(scans, 0);

// 重查和输错码都保留原表单；连续回车、重查不能重复提交。
app.setView('flasher');
const original = form();
input().value = 'test-only';
const submit = () => original.onsubmit({ preventDefault: noop });
controls['retry-access'].onclick();
submit();
assert.equal(requests.length, 1);
await respond('/api/access', { ...denied, open: false });
assert.match(original.querySelector('.access-info').textContent, /关闭/);
assert.equal(input().value, 'test-only');
submit();
submit();
assert.equal(requests.length, 1);
await respond('/api/access/verify', { error: '无效' }, 403);
assert.equal(form(), original);
assert.equal(input().value, 'test-only');
assert.equal(scans, 0);
submit();
await respond('/api/access/verify', allowed);
assert.equal(form(), undefined);
assert.equal(scans, 1);

// 先前的 403 不能推翻后来的验证。当前 403 必须阻止访问，但不能弹窗。
const old = assert.rejects(app.apiGet('/api/builds'), { status: 403 });
app.setView('flasher');
await respond('/api/access', allowed);
await respond('/api/builds', { access_required: true }, 403);
await old;
assert.equal(app.getState().access.allowed, true);
const rejected = assert.rejects(app.apiGet('/api/key/presets'), { status: 403 });
await respond('/api/key/presets', { access_required: true }, 403);
await rejected;
assert.equal(app.getState().access.allowed, false);
assert.equal(app.getState().activeView, 'studio');
assert.equal(dialogs, 2);
app.setView('flasher');
await respond('/api/access', allowed);
assert.equal(app.getState().activeView, 'flasher');
assert.equal(dialogs, 2);

// 已改选其他页面、或在验证期间关闭，都不应自动进入刷机台。
const before = scans;
app.setView('flasher');
app.setView('catalog');
await respond('/api/access', denied);
assert.equal(app.getState().activeView, 'catalog');
assert.equal(form(), undefined);
app.setView('flasher');
input().value = 'test-only';
form().onsubmit({ preventDefault: noop });
app.closeModal();
await respond('/api/access/verify', allowed);
assert.equal(app.getState().activeView, 'catalog');
assert.equal(form(), undefined);
assert.equal(scans, before);
assert.equal(requests.length, 0);
console.log('PASS 授权弹窗：慢启动、重查、重复提交、旧响应、后台拒绝、恢复和取消跳转');
