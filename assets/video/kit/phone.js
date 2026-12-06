/*
 * 手机屏幕里放什么。
 *
 * 有真机录屏时（manifest.screen）：录屏先用 ffmpeg 抽成每秒 30 张 JPG（tools/frames.sh），这里按会话的钟换图：
 *   第几张 = round((ms − screen.offset_ms) / 1000 × fps)。一帧都不调快，录屏是几点，画面就是几点。
 * 没有录屏时（占位）：照 App 的字幕页用网页画一个占位画面，字由 kit/replay.js 按 manifest 重放出来，
 *   屏幕上压一层「占位画面」。剧本规定片子里的手机只能用真机录屏，所以这个只给样片和对节奏用。
 */
window.PHONE = (function () {
  const pad = (n) => String(n).padStart(2, '0');
  const elapsed = (ms) => { const s = Math.max(0, Math.floor(ms / 1000)); return `${pad(Math.floor(s / 3600))}:${pad(Math.floor(s % 3600 / 60))}:${pad(s % 60)}`; };

  const recorded = (ms) => {
    const sc = D.man.screen;
    const i = Math.max(0, Math.min(sc.frames - 1, Math.round((ms - sc.offset_ms) / 1000 * sc.fps)));
    const name = sc.pattern.replace('%05d', String(i).padStart(5, '0'));
    return `<img class="rec" src="${D.take(sc.dir.replace(/\/?$/, '/') + name)}">`;
  };

  /* 占位：照 ios/Catchline/Views/CaptionScreen.swift 的样子画个大概。
     行的顺序照负责人说的 App 实际样子：最新的一句（含还在识别的浅色字）永远在字幕区最上面，翻译在它下面；
     旧的一句句往下挤，挤出屏幕底部（停止按钮上面）就看不见了。R.at 给的是从旧到新，这里倒过来摆。 */
  const placeholder = (ms) => {
    const m = D.man, ui = APPUI[D.uiLang()] || APPUI.en, tl = TEXT[D.textLang()];
    const rows = R.at(m, ms);
    const live = ms >= 0;
    const body = rows.length
      ? rows.slice(-6).reverse().map((r) => `<div class="cl-row"><div class="cl-src">${W.esc(r.srcFinal)}<i>${W.esc(r.srcLive)}</i></div>${r.tgtFinal || r.tgtLive ? `<div class="cl-tgt">${W.esc(r.tgtFinal)}<i>${W.esc(r.tgtLive)}</i></div>` : ''}</div>`).join('')
      : `<div class="cl-empty">${W.esc(ui.listening)}</div>`;
    return `<div class="cl">
      <div class="cl-sys"><b>9:41</b><span class="cl-island"></span><span class="cl-batt"></span></div>
      <div class="cl-top"><span class="cl-dot${live ? '' : ' off'}"></span><span>${ui.live}</span><span class="cl-time">${elapsed(ms)}</span>
        <span class="cl-sp"></span><span class="cl-btn">A−</span><span class="cl-btn">A+</span><span class="cl-gear"></span></div>
      <div class="cl-lang">${W.esc(ui.pair[D.target()] || '')}</div>
      <div class="cl-rows">${body}</div>
      <div class="cl-bottom"><div class="cl-stop">${ui.stop}</div><div class="cl-left">${ui.left} —</div></div>
      ${D.clean() ? '' : `<div class="cl-ph"><span>${W.esc(tl.placeholder)}</span><small>手机画面是网页画的占位，正式片换真机录屏</small></div>`}
    </div>`;
  };

  /* 会话的钟 ms 那一刻手机屏幕上的东西 */
  const screen = (ms) => (D.man.screen ? recorded(ms) : placeholder(ms));
  return { screen, elapsed };
})();
