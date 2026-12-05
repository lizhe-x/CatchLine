/*
 * 声波条和喇叭弧线。数据都来自示范语音本身的音量曲线（D.vol，envelope.json），不是随便画的。
 */
window.WAVE = (function () {
  /* 一条往左滚的声波：最右边是此刻，往左是过去 span 毫秒；n 根竖条 */
  const bar = (ms, w, h, { n = 64, span = 1800, color = '#FF9A7A', idle = '#C9D4DF' } = {}) => {
    const gap = w / n, bw = Math.max(2, gap * .55);
    let out = '';
    for (let i = 0; i < n; i++) {
      const at = ms - (n - 1 - i) * span / n;
      const v = D.vol(at);
      const bh = Math.max(3, v * (h - 4));
      out += `<rect x="${(i * gap + (gap - bw) / 2).toFixed(1)}" y="${((h - bh) / 2).toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" rx="${(bw / 2).toFixed(1)}" fill="${v > .04 ? color : idle}"/>`;
    }
    return `<svg class="wavebar" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${out}</svg>`;
  };
  /* 笔记本喇叭：小喇叭图标，说话时往手机那边（右边）散出两道弧线，亮度跟音量走 */
  const speaker = (x, y, v) => {
    const a = Math.min(1, v * 1.6);
    return `<svg class="speaker" style="left:${x}px;top:${y - 30}px" width="90" height="60" viewBox="0 0 90 60">
      <circle cx="20" cy="30" r="18" fill="#fff" stroke="#C9D4DF" stroke-width="1.5"/>
      <path d="M12 25h5l7-6v22l-7-6h-5z" fill="#163B3F"/>
      <path d="M44 18 q10 12 0 24" stroke="#FF9A7A" stroke-width="4" fill="none" stroke-linecap="round" opacity="${a.toFixed(2)}"/>
      <path d="M56 9 q18 21 0 42" stroke="#FF9A7A" stroke-width="4" fill="none" stroke-linecap="round" opacity="${(a * .7).toFixed(2)}"/></svg>`;
  };
  /* 一段时间里的声波（时间条上轨用）：from～to 毫秒画满 w，只画到 upTo 为止 */
  const span = (from, to, upTo, w, h, { step = 40, color = '#FF9A7A' } = {}) => {
    const n = Math.floor((to - from) / step), gap = w / n, bw = Math.max(2, gap * .6);
    let out = '';
    for (let i = 0; i < n; i++) {
      const at = from + i * step;
      if (at > upTo) break;
      const v = Math.max(D.vol(at), D.vol(at + step / 2));
      const bh = Math.max(2, v * (h - 2));
      out += `<rect x="${(i * gap).toFixed(1)}" y="${((h - bh) / 2).toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" rx="1" fill="${v > .04 ? color : '#C9D4DF'}"/>`;
    }
    return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="display:block">${out}</svg>`;
  };
  return { bar, speaker, span };
})();
