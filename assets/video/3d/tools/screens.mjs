// 把套件的屏幕网页（scenes/screen-phone.html、screen-call.html）在会话的某几个时刻截成图，给三维的手机、笔记本屏幕当贴图。
// 照 CouchShip team/tools/seq.mjs：无头 Chrome、临时用户目录、截完就关，不碰负责人自己的浏览器。
//   node 3d/tools/screens.mjs 'scenes/screen-phone.html?take=takes/sample-v3-en-zh' 输出目录 393 852 3 6.9,13.4,17.6
// 时刻是会话的钟（秒）；每张存成 输出目录/<毫秒，6 位>.png，三维镜头按毫秒找最近的一张（bl/tex.py）。
// 路径相对 assets/video/。Chrome 不在 /Applications 时用 CHROME=路径。
import { spawn } from 'node:child_process';
import { writeFileSync, mkdtempSync, mkdirSync, existsSync, rmSync } from 'node:fs';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';
import { join, resolve, dirname } from 'node:path';

const [,, inp, out, w, h, k, times] = process.argv;
if (!times) { console.error('用法见文件开头'); process.exit(1); }
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');           // assets/video
const CHROME = [process.env.CHROME, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium'].filter(Boolean).find((p) => existsSync(p));
if (!CHROME) { console.error('找不到 Chrome，用 CHROME=路径 指定'); process.exit(1); }
const outDir = resolve(root, out); mkdirSync(outDir, { recursive: true });
const dir = mkdtempSync(join(tmpdir(), 'cl3d-screens-'));
const c = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${dir}`, '--hide-scrollbars', '--mute-audio', '--no-first-run',
  '--no-default-browser-check', '--allow-file-access-from-files', '--force-color-profile=srgb', '--font-render-hinting=none', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const url = await new Promise((ok, bad) => { let b = ''; c.stderr.on('data', (d) => { b += d; const m = b.match(/DevTools listening on (ws:\/\/\S+)/); if (m) ok(m[1]); }); setTimeout(() => bad(new Error('Chrome 没起来')), 20000); });
const ws = new WebSocket(url); await new Promise((ok) => ws.addEventListener('open', ok));
let seq = 0; const wait = new Map(), ev = [];
ws.addEventListener('message', (e) => { const m = JSON.parse(e.data); if (m.id && wait.has(m.id)) { wait.get(m.id)(m); wait.delete(m.id); } else ev.forEach((f) => f(m)); });
const send = (method, params = {}, sessionId) => new Promise((ok) => { const id = ++seq; wait.set(id, (m) => ok(m.result || m)); ws.send(JSON.stringify({ id, method, params, sessionId })); });
try {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId: s } = await send('Target.attachToTarget', { targetId, flatten: true });
  await send('Page.enable', {}, s); await send('Runtime.enable', {}, s);
  await send('Emulation.setDeviceMetricsOverride', { width: +w, height: +h, deviceScaleFactor: +k, mobile: false }, s);
  await send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } }, s);      // 网页自己没铺底色的地方是透明的（overlay.html）
  const [file, q] = inp.split('?');
  const loaded = new Promise((ok) => ev.push((m) => m.method === 'Page.loadEventFired' && ok()));
  await send('Page.navigate', { url: pathToFileURL(resolve(root, file)).href + (q ? '?' + q : '') }, s); await loaded;
  const js = async (x) => { const r = await send('Runtime.evaluate', { expression: x, awaitPromise: true, returnByValue: true }, s); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result?.value; };
  await js('document.fonts.ready.then(()=>1)'); await new Promise((r) => setTimeout(r, 300));
  for (const t of times.split(',').map(Number)) {
    await js(`renderAt(${t});(window.frameReady?frameReady():Promise.resolve()).then(()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(1)))))`);
    const { data } = await send('Page.captureScreenshot', { format: 'png' }, s);
    const f = join(outDir, String(Math.round(t * 1000)).padStart(6, '0') + '.png'); writeFileSync(f, Buffer.from(data, 'base64')); console.log('ok', f);
  }
} finally { ws.close(); c.kill(); try { rmSync(dir, { recursive: true, force: true }); } catch {} }
