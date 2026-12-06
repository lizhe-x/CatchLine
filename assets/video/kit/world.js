/*
 * 一张桌面和镜头（照 CouchShip kit/world.js 的做法，去掉光点和九个窗口）。
 * 桌上左边一台线框笔记本（开着会议窗口），右边一台手机斜靠在小支架上，离笔记本一拳远。
 * 每一帧：场景给出这一刻的世界（HTML）和镜头 {x, y, s}，W.render 把世界重画一遍，再按镜头放大、平移。
 * 画面只由 t 决定，不用 CSS 过渡、不靠真实时钟。坐标是世界坐标（放大 1 倍时的像素）。
 * 镜头规矩（CouchShip 负责人定的，剧本照用）：每个镜头要么停着，要么平稳地推近或拉远一次，正弦缓入缓出，不晃、不回头。
 */
window.W = (function () {
  /* ---------- 东西摆在哪（全片不变） ---------- */
  const L = {
    lid: { x: 120, y: 170, w: 1040, h: 660 },          // 笔记本屏幕盖
    bez: { x: 16, y: 18 },                              // 屏幕在盖里的偏移
    phone: { x: 1250, y: 280, k: .6 },                  // 手机屏幕左上角、缩放（屏幕按 393×852 点画，乘 k）
    desk: 872,                                          // 桌沿
  };
  L.scr = { x: L.lid.x + L.bez.x, y: L.lid.y + L.bez.y, w: L.lid.w - 2 * L.bez.x, h: L.lid.h - 2 * L.bez.y };
  L.ph = { w: 393 * L.phone.k, h: 852 * L.phone.k, pad: 10 };
  L.speaker = { x: L.lid.x + L.lid.w + 6, y: L.lid.y + L.lid.h + 12 };

  /* ---------- 小工具 ---------- */
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const ease = (p) => 0.5 - 0.5 * Math.cos(Math.PI * clamp(p));    // 正弦缓入缓出
  const easeOut = (p) => 1 - Math.pow(1 - clamp(p), 3);
  const lerp = (a, b, p) => a + (b - a) * p;
  const fade = (t, a, d) => clamp((t - a) / d);
  const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  /* ---------- 镜头 ---------- */
  /* 几个机位：全景、第一句（左边会议格子、右边手机）、手机特写（左边缘留一条格子和声波） */
  /* 笔记本和手机一起占的地方（世界坐标，含底座、支架和阴影）：全景、说话、让位这三个机位都要把它整个装下，左右不裁 */
  const BOX = { x0: 60, x1: 1510, y0: 165, y1: 860 };
  const SH = {
    wide: { x: 790, y: 530, s: 1.15 },
    talk: { x: 787, y: 495, s: 1.26 },                  // 推近一点，笔记本左沿仍在画面里（世界 x 60 → 画面 x 44），屏幕上沿在字幕条下面
    /* 底部时间条升起时的机位：笔记本和手机缩小、上移，整个落在字幕条（上沿约 125）和时间条（上沿 846）之间 */
    lanes: { x: 785, y: 572, s: .955 },
    phone: { x: 1205, y: 522, s: 1.62 },
  };
  /* 两个机位之间走一次：缩放按对数插值，位置按「看到的画面」插值，正弦缓入缓出 */
  const move = (a, b, p) => {
    const e = ease(p);
    const s = Math.exp(lerp(Math.log(a.s), Math.log(b.s), e));
    return { x: lerp(a.x, b.x, e), y: lerp(a.y, b.y, e), s };
  };
  /* keys：[[秒, 机位], …]，两个键之间平稳地走，键上停住 */
  const cam = (t, keys) => {
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) {
      const [t0, a] = keys[i - 1], [t1, b] = keys[i];
      if (t <= t1) return move(a, b, (t - t0) / (t1 - t0 || 1));
    }
    return keys[keys.length - 1][1];
  };

  /* ---------- 画桌面、笔记本、手机 ---------- */
  const desk = () => `<div class="desk" style="top:${L.desk}px"></div>`;
  const laptop = (screenHTML) => `
    <div class="lid" style="left:${L.lid.x}px;top:${L.lid.y}px;width:${L.lid.w}px;height:${L.lid.h}px"><span class="cam"></span>
      <div class="scr" style="left:${L.bez.x}px;top:${L.bez.y}px;right:${L.bez.x}px;bottom:${L.bez.y}px">${screenHTML}</div></div>
    <div class="base" style="left:${L.lid.x - 46}px;top:${L.lid.y + L.lid.h - 2}px;width:${L.lid.w + 92}px"></div>`;
  /* 手机：普通圆角手机框（不画苹果标志），屏幕里按 393×852 点画，整体缩放 k；斜靠在小支架上 */
  const phone = (screenHTML) => {
    const { x, y, k } = L.phone, p = L.ph.pad;
    return `<div class="stand" style="left:${x + 12}px;top:${y + L.ph.h - 30}px;width:${L.ph.w - 24}px"></div>
      <div class="phone" style="left:${x - p}px;top:${y - p}px;width:${L.ph.w + 2 * p}px;height:${L.ph.h + 2 * p}px;border-radius:${56 * k + p}px">
        <div class="pscr" style="left:${p}px;top:${p}px;width:393px;height:852px;transform:scale(${k});border-radius:${56}px">${screenHTML}</div></div>`;
  };

  /* ---------- 画一帧 ----------
     scene(t) 返回 { world: 世界里的 HTML, cam: {x,y,s}, overlay: 贴在画面上的 HTML（字、角标、时间条、片尾） } */
  const render = (root, scene, t) => {
    const out = scene(t);
    const c = out.cam || SH.wide;
    root.innerHTML = `<div class="world" style="transform:translate(${960 - c.x * c.s}px,${540 - c.y * c.s}px) scale(${c.s})">${out.world || ''}</div><div class="overlay">${out.overlay || ''}</div>`;
    return c;
  };

  return { L, BOX, SH, clamp, ease, easeOut, lerp, fade, esc, move, cam, desk, laptop, phone, render };
})();
