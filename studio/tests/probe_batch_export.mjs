// Exercise the real export reader with controlled HTTP framing and no device or account.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const js = fs.readFileSync(new URL('../static/app.js', import.meta.url), 'utf8');
const ctx = vm.createContext({
  window:{location:{search:''}}, document:{getElementById: () => null},
  ReadableStream, TextDecoder, setTimeout
});
vm.runInContext(js, ctx);
const app = ctx.window.StudioApp;
let sends = 0;
function exportRequest(parts, steps, type = 'application/x-ndjson; charset=utf-8') {
  ctx.fetch = async (path, init) => {
    sends++;
    assert.equal(path, '/api/generate');
    assert.equal(init.method, 'POST');
    assert.equal(init.headers.Accept, 'application/x-ndjson');
    const body = new ReadableStream({
      start(controller) {
        for (const part of parts) controller.enqueue(part);
        controller.close();
      },
    });
    return new Response(body, {headers:{'Content-Type':type}});
  };
  return app.apiPost('/api/generate', {}, event => steps.push(event.phase));
}
const step = phase => JSON.stringify({progress:{phase,total:1,complete:0,device:'测试机型'}}) + '\n';
const end = JSON.stringify({ok:true,build:{name:'中文机型'}}) + '\n';
const bytes = Buffer.from(step('patch') + step('verify') + end);
for (const parts of [[bytes], Array.from(bytes, byte => Uint8Array.of(byte))]) {
  const steps = [];
  const reply = await exportRequest(parts, steps);
  assert.deepEqual(steps, ['patch','verify']);
  assert.equal(reply.build.name, '中文机型');
}
const failed = JSON.stringify({ok:false,status:403,access_required:true,error:'授权已变更'}) + '\n';
await assert.rejects(exportRequest([Buffer.from(step('confirm') + failed)], []), {status:403});
assert.equal(app.getState().access.allowed, false);
for (const data of [step('queued'), end + end, end.slice(0,-2)]) {
  await assert.rejects(exportRequest([Buffer.from(data)], []), {network:true});
}
const legacy = await exportRequest([Buffer.from(end)], [], 'application/json');
assert.equal(legacy.build.name, '中文机型');
assert.equal(sends, 7, 'POST must never be replayed on a truncated reply');
console.log('PASS 生成进度、中文分片、换码、截断、中断不重发和普通 JSON 兼容');
