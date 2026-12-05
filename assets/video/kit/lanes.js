/*
 * 双轨时间条（剧本 A3、B4）：画面底部升起一条，上轨是她的声波，下轨是字幕（英文一块、翻译一块），底下 1 秒一格的刻度。
 * 声波走到哪，下轨的英文块紧跟到哪；声波结束处画一道细线（说完），翻译块在细线后面落下。
 * 两轨之间那一小段空隙就是真实的延迟，按比例画；所有时刻都来自 manifest.json 的 sentences，不做任何调整。
 *
 * s：manifest 里的一句；ms：此刻（会话的钟）；o.rise：0～1 升起多少；o.alpha：整体透明度。
 */
window.LANES = (function () {
  const html = (s, ms, o = {}) => {
    const tl = TEXT[D.textLang()].lane;
    // 画面坐标：放在左下，不挡右边的手机（A3 构图里手机在画面右侧）；左边留 130 写轨道名字
    const left = o.left ?? 36, Wd = o.width ?? 1060, H = 200;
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
      src = `<div class="ln-blk src${fin ? '' : ' live'}" style="left:${px(s.first_word_ms).toFixed(1)}px;width:${Math.max(6, px(end) - px(s.first_word_ms)).toFixed(1)}px"><span>${tl.source}</span></div>`;
    }
    // 翻译块：第一个字出现 → 整句落定
    let tgt = '';
    if (s.target_first_ms != null && ms >= s.target_first_ms) {
      const end = Math.min(now, s.target_done_ms);
      tgt = `<div class="ln-blk tgt" style="left:${px(s.target_first_ms).toFixed(1)}px;width:${Math.max(6, px(end) - px(s.target_first_ms)).toFixed(1)}px"><span>${tl.target}</span></div>`;
    }
    const endLine = ms >= s.speech_end_ms ? `<i class="ln-end" style="left:${px(s.speech_end_ms).toFixed(1)}px"><em>${tl.end}</em></i>` : '';
    const rise = W.easeOut(o.rise ?? 1);
    return `<div class="lanes" style="left:${left}px;width:${Wd + 170}px;height:${H}px;transform:translateY(${((1 - rise) * (H + 40)).toFixed(1)}px);opacity:${(o.alpha ?? 1).toFixed(3)}">
      <div class="ln-name" style="top:40px">${tl.speech}</div><div class="ln-name" style="top:112px">${tl.caps}</div>
      <div class="ln-area" style="left:140px;width:${Wd}px">
        <div class="ln-track a">${WAVE.span(from, to, now, Wd, 56)}</div>
        <div class="ln-track b">${src}${tgt}</div>
        ${ticks}${endLine}
        <i class="ln-now" style="left:${px(now).toFixed(1)}px"></i>
      </div></div>`;
  };
  return { html };
})();
