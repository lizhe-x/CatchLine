/*
 * 「60 种语言」那张卡片（剧本 B7）。**不是速度演示**：纯底色上一张大卡片，没有人、没有声波、没有时间条、
 * 没有「真机实录」角标，角上写明是剪在一起的。上面一行是 M2 的英文，固定不动；下面译文那一行每 0.4 秒换一种语言。
 * 每一种的译文都要来自 CatchLine 对同一段语音的真实识别（素材 R-ML），原样用；阿拉伯语等从右往左的文字照它的方向排。
 *
 * list：[{ lang: 'zh', name: '中文', text: '…', rtl: false }, …]，各版本把自己的目标语言放第一个。
 * t：片子的秒；start：卡片开始的秒；every：每种停几秒；note：卡片下面那行小字（默认 TEXT 的 b7badge，第五版 B 版换成「不用先选，自动认出来」）。
 */
window.LANGS = (function () {
  const RTL = new Set(['ar', 'he', 'fa', 'ur']);
  const card = (english, list, t, start, { every = .4, a = 1, note = null, title = null } = {}) => {
    const tl = TEXT[D.textLang()];
    const i = Math.max(0, Math.floor((t - start) / every)) % list.length, L = list[i];
    const rtl = L.rtl ?? RTL.has(L.lang.split('-')[0]);
    const dots = list.map((x, j) => `<i class="${j === i ? 'on' : ''}"></i>`).join('');
    return `<div class="langs" style="opacity:${a.toFixed(3)}">
      <div class="lg-title">${W.esc(title ?? tl.b7)}</div>
      <div class="lg-card">
        <div class="lg-src">${W.esc(english)}</div>
        <div class="lg-tgt" dir="${rtl ? 'rtl' : 'ltr'}" lang="${W.esc(L.lang)}">${W.esc(L.text)}</div>
        <div class="lg-foot"><span class="lg-name">${W.esc(L.name)}</span><span class="lg-dots">${dots}</span></div>
      </div>
      ${note === '' ? '' : `<div class="lg-note">${W.esc(note ?? tl.b7badge)}</div>`}</div>`;
  };
  return { card, RTL };
})();
