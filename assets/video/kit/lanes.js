/*
 * 双轨时间条（剧本 A3、B4）：画面底部升起一条，上轨是她的声波，下轨是字幕（英文一块、翻译一块），底下 1 秒一格的刻度。
 * 声波走到哪，下轨的英文块紧跟到哪；声波结束处画一道细线（说完），翻译块在细线后面落下。
 * 两轨之间那一小段空隙就是真实的延迟，按比例画；所有时刻都来自 manifest.json 的 sentences，不做任何调整。
 *
 * 版面：条子横在画面底部居中（上沿 y = 1080 − 34 − 200 = 846）。它升起时镜头同步拉到 W.SH.lanes，
 * 笔记本和手机缩小上移到条子上面，两边不互相压住（scenes/a-home.html 让 rise 和镜头用同一条缓动）。
 *
 * s：manifest 里的一句；ms：此刻（会话的钟）；o.rise：0～1 升起多少（已缓动过的值，这里不再缓动）；o.alpha：整体透明度；
 * o.width：时间轴多宽（像素），o.left：条子左边（默认居中）。
 */
window.LANES = (function () {
  const H = 200, PAD = 24;
  /* 估一段字在 18～19px 粗体下大概多宽：中日韩字一个 19px，其他一个 10.5px。只用来决定标签放块里还是块外、名字那一栏多宽 */
  const textW = (str) => [...String(str)].reduce((w, ch) => w + (/[⺀-鿿＀-￯]/.test(ch) ? 19 : 10.5), 0);

  /* 一块（英文或翻译）：块够宽就把标签写在块里，不够宽就写在块的右边，永远一行 */
  const block = (cls, x, w, label) => {
    const inside = w >= textW(label) + 2 * 12;
    return `<div class="ln-blk ${cls}" style="left:${x.toFixed(1)}px;width:${w.toFixed(1)}px"></div>`
      + `<span class="ln-lab ${cls}${inside ? '' : ' out'}" style="left:${(inside ? x + 12 : x + w + 10).toFixed(1)}px">${W.esc(label)}</span>`;
  };

  const html = (s, ms, o = {}) => {
    const tl = TEXT[D.textLang()].lane;
    const nameW = Math.max(110, Math.ceil(Math.max(textW(tl.speech), textW(tl.caps)))) + 20;   // 轨道名字那一栏，名字不折行
    // 默认宽度：和「让位」机位里笔记本左沿到手机右沿一样宽（画面 x 约 268～1652），右下角的占位标记也不压
    const Wd = o.width ?? 1180, total = PAD + nameW + Wd + PAD + 6;
    const left = o.left ?? Math.round((1920 - total) / 2);
    const from = s.speech_start_ms - 600;
    const to = Math.max(s.target_done_ms ?? s.source_final_ms, s.speech_end_ms) + 1400;
    const px = (t) => ((t - from) / (to - from)) * Wd;
    const now = Math.min(ms, to);
    // 刻度：从开口那一刻算 0，1 秒一格
    let ticks = '';
    for (let k = -1; s.speech_start_ms + k * 1000 <= to; k++) {
      const t = s.speech_start_ms + k * 1000;
      if (t < from) continue;
      ticks += `<i class="ln-tick" style="left:${px(t).toFixed(1)}px"></i>${k >= 0 ? `<b class="ln-tl" style="left:${px(t).toFixed(1)}px">${k}${k === 0 ? ' ' + tl.sec : ''}</b>` : ''}`;
    }
    // 英文块：第一个词出现 → 英文定稿（定稿前浅色）
    let src = '';
    if (ms >= s.first_word_ms) {
      const end = Math.min(now, s.source_final_ms), fin = ms >= s.source_final_ms;
      src = block(`src${fin ? '' : ' live'}`, px(s.first_word_ms), Math.max(6, px(end) - px(s.first_word_ms)), tl.source);
    }
    // 翻译块：第一个字出现 → 整句落定
    let tgt = '';
    if (s.target_first_ms != null && ms >= s.target_first_ms) {
      const end = Math.min(now, s.target_done_ms);
      tgt = block('tgt', px(s.target_first_ms), Math.max(6, px(end) - px(s.target_first_ms)), tl.target);
    }
    const endLine = ms >= s.speech_end_ms ? `<i class="ln-end" style="left:${px(s.speech_end_ms).toFixed(1)}px"><em>${tl.end}</em></i>` : '';
    const rise = W.clamp(o.rise ?? 1);
    return `<div class="lanes" style="left:${left}px;width:${total}px;height:${H}px;transform:translateY(${((1 - rise) * (H + 40)).toFixed(1)}px);opacity:${(o.alpha ?? 1).toFixed(3)}">
      <div class="ln-name" style="left:${PAD}px;top:40px">${W.esc(tl.speech)}</div><div class="ln-name" style="left:${PAD}px;top:112px">${W.esc(tl.caps)}</div>
      <div class="ln-area" style="left:${PAD + nameW}px;width:${Wd}px">
        <div class="ln-track a">${WAVE.span(from, to, now, Wd, 56)}</div>
        <div class="ln-track b">${src}${tgt}</div>
        ${ticks}${endLine}
        <i class="ln-now" style="left:${px(now).toFixed(1)}px"></i>
      </div></div>`;
  };
  return { html, H };
})();
