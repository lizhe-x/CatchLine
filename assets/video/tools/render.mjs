// 宣传片逐帧渲染（照 CouchShip assets/video/tools/render.mjs）：无头 Chrome 打开一个镜头网页（scenes/*.html），
// 一帧帧调 window.renderAt(t)、等图片解码、截图，再用 ffmpeg 合成 MP4；页面给了 window.AUDIO 就把音轨按时间对上混进去。
// 画面只由 t 决定，和机器快慢无关。一次只开一个浏览器，渲完就关。不用 Claude in Chrome，不碰负责人自己的浏览器（独立的临时用户目录）。
//
// 用法（在仓库根目录跑）：
//   node assets/video/tools/render.mjs scenes/a-home.html --query "take=takes/sample-en-zh&text=zh" --video 输出.mp4 [--from 0] [--to 长度] [--fps 30] [--no-audio]
//   node assets/video/tools/render.mjs scenes/a-home.html --query "…" --still 输出目录 1.2 6.0 9.5 …   （按这些秒数各截一张 PNG）
//   node assets/video/tools/render.mjs scenes/a-home.html --query "…" --info                        （只打出长度和各镜头时刻）
// 帧图放 assets/video/frames/<镜头名>/（不进 git），合成完删掉。要：Google Chrome（或 CHROME=路径）、ffmpeg。Node 22 以上（自带 WebSocket）。

import { spawn, execFileSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync, mkdirSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve, basename, dirname } from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(`--${k}`); return i < 0 ? d : args[i + 1]; };
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');   // assets/video
const scene = resolve(root, args[0] || '');
const query = opt('query', '');
const name = basename(args[0] || '', '.html') + (query ? '-' + query.replace(/[^a-z0-9]+/gi, '_') : '');
const video = opt('video'), stillDir = opt('still'), info = args.includes('--info');
const fps = +opt('fps', 30);
if (!args[0] || (!video && !stillDir && !info)) { console.error('用法见文件开头'); process.exit(1); }

const CHROMES = [process.env.CHROME, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Chromium.app/Contents/MacOS/Chromium', '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge'].filter(Boolean);
const CHROME = CHROMES.find((p) => existsSync(p));
if (!CHROME) { console.error('找不到 Chrome。装了别的 Chromium 系浏览器就用 CHROME=路径 指定。'); process.exit(1); }

const work = mkdtempSync(join(tmpdir(), 'catchline-render-'));
const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${join(work, 'profile')}`,
  '--hide-scrollbars', '--mute-audio', '--no-first-run', '--no-default-browser-check', '--allow-file-access-from-files',
  '--force-color-profile=srgb', '--font-render-hinting=none', 'about:blank'],
{ stdio: ['ignore', 'ignore', 'pipe'] });
const wsUrl = await new Promise((ok, bad) => {
  let buf = '';
  chrome.stderr.on('data', (d) => { buf += d; const m = buf.match(/DevTools listening on (ws:\/\/\S+)/); if (m) ok(m[1]); });
  setTimeout(() => bad(new Error('Chrome 没起来')), 15000);
});
const ws = new WebSocket(wsUrl);
await new Promise((ok) => ws.addEventListener('open', ok));
let seq = 0; const waiting = new Map(), listeners = [];
ws.addEventListener('message', (e) => {
  const m = JSON.parse(e.data);
  if (m.id && waiting.has(m.id)) { const { ok, bad } = waiting.get(m.id); waiting.delete(m.id); m.error ? bad(new Error(JSON.stringify(m.error))) : ok(m.result); }
  else if (m.method) listeners.forEach((f) => f(m));
});
const send = (method, params = {}, sessionId) => new Promise((ok, bad) => {
  const id = ++seq; waiting.set(id, { ok, bad }); ws.send(JSON.stringify({ id, method, params, sessionId }));
  setTimeout(() => { if (waiting.has(id)) { waiting.delete(id); bad(new Error(`${method} 超时`)); } }, 30000);
});
const once = (method) => new Promise((ok) => { const f = (m) => { if (m.method === method) { listeners.splice(listeners.indexOf(f), 1); ok(m); } }; listeners.push(f); });
const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));

try {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId: s } = await send('Target.attachToTarget', { targetId, flatten: true });
  const S = (m, p) => send(m, p, s);
  const js = async (expression) => {
    const r = await S('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  await S('Page.enable'); await S('Runtime.enable');
  const errors = [];
  listeners.push((m) => { if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text); });
  await S('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
  const loaded = once('Page.loadEventFired');
  await S('Page.navigate', { url: pathToFileURL(scene).href + (query ? '?' + query : '') });
  await loaded; await sleep(400);
  if (!(await js('document.body.dataset.ready === "1"'))) throw new Error('镜头网页没起来：' + (errors.join('\n') || '不知道为什么'));
  await js('document.fonts.ready.then(() => 1)');
  const frame = () => js('window.frameReady().then(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(() => ok(1)))))');
  const shot = async (t, file, fmt) => {
    await js(`window.renderAt(${t})`); await frame();
    const { data } = await S('Page.captureScreenshot', fmt === 'png' ? { format: 'png' } : { format: 'jpeg', quality: 92 });
    writeFileSync(file, Buffer.from(data, 'base64'));
  };
  const dur = await js('window.sceneDur()');
  if (info) {
    console.log(JSON.stringify({ dur: +dur.toFixed(3), T: await js('window.T || null'), audio: await js('window.sceneAudio()') }, null, 1));
  } else if (stillDir) {
    mkdirSync(stillDir, { recursive: true });
    const ts = args.slice(args.indexOf('--still') + 2).filter((a) => !a.startsWith('--') && !isNaN(+a));
    for (const t of ts) { const f = join(stillDir, `${name}_${String(t).replace('.', '_')}.png`); await shot(+t, f, 'png'); console.log(f); }
  } else {
    const from = +opt('from', 0), to = +opt('to', dur);
    const dir = resolve(root, 'frames', name);
    rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true });
    const n = Math.round((to - from) * fps);
    const t0 = Date.now();
    for (let i = 0; i < n; i++) {
      await shot(from + i / fps, join(dir, `f${String(i).padStart(5, '0')}.jpg`), 'jpeg');
      if (i % 90 === 0) process.stderr.write(`  ${i}/${n} 帧 · ${((Date.now() - t0) / 1000).toFixed(0)} 秒\n`);
    }
    const shotSec = (Date.now() - t0) / 1000;
    // 音轨：声音第 0 秒放在片子的 at 秒（负数就从声音中间开始），until 以后淡掉，不足的地方补静音
    const au = args.includes('--no-audio') ? null : await js('window.sceneAudio()');
    const ff = ['-y', '-loglevel', 'error', '-framerate', String(fps), '-i', join(dir, 'f%05d.jpg')];
    const len = n / fps;
    if (au && au.file) {
      const at = au.at - from, until = (au.until ?? to) - from, fo = au.fadeOut ?? 0;
      const f = [at >= 0 ? `adelay=${Math.round(at * 1000)}:all=1` : `atrim=start=${(-at).toFixed(3)},asetpts=PTS-STARTPTS`,
        'apad', `atrim=0:${len.toFixed(3)}`];
      if (fo > 0 && until < len) f.push(`afade=t=out:st=${Math.max(0, until - fo).toFixed(3)}:d=${fo}`);
      ff.push('-i', fileURLToPath(au.file), '-filter_complex', `[1:a]aresample=48000,${f.join(',')}[a]`, '-map', '0:v', '-map', '[a]', '-c:a', 'aac', '-b:a', '160k');
    }
    ff.push('-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-t', len.toFixed(3), video);
    mkdirSync(dirname(resolve(video)), { recursive: true });
    execFileSync('ffmpeg', ff);
    rmSync(dir, { recursive: true, force: true });
    console.log(`${video}  ${n} 帧（${len.toFixed(2)} 秒），截图 ${shotSec.toFixed(0)} 秒，合计 ${((Date.now() - t0) / 1000).toFixed(0)} 秒${au ? '，带音轨' : ''}`);
  }
  if (errors.length) console.error('页面报错：\n' + errors.join('\n'));
} finally {
  ws.close();
  const exited = new Promise((ok) => chrome.once('exit', ok));
  chrome.kill(); await exited;
  rmSync(work, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
}
