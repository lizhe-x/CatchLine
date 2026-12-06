/*
 * 简笔画人物：嘴的开合 = 那一刻的音量（envelope.json），眨眼按固定节奏（只由 t 决定）。
 * 不像任何真人；名字是编的（Maya 开会、面试官另一个人）。
 */
window.TALKER = (function () {
  const LOOKS = {
    maya: { skin: '#F3C9A8', hair: '#3B2A22', top: '#FF9A7A', bg: ['#E7EEF6', '#D6E2EF'], bob: true },
    interviewer: { skin: '#D9A47E', hair: '#22262B', top: '#9DBBE3', bg: ['#EEF1E8', '#DDE5D3'], bob: false },
  };
  /* v：音量 0～1；t：秒（眨眼用）；w、h：画多大 */
  const svg = (who, v, t, w, h) => {
    const L = LOOKS[who] || LOOKS.maya;
    const open = Math.min(1, v * 1.25);
    const mouthH = 2 + open * 16, mouthW = 24 - open * 5;
    const blink = ((t + 0.37) % 3.7) < 0.12 ? 0.15 : 1;   // 每 3.7 秒眨一下
    const nod = Math.sin(t * 2.1) * 1.5 * Math.min(1, v * 2);  // 说话时头轻轻动
    const hair = L.bob
      ? `<path d="M-70 10 C-78 -62 -40 -92 0 -92 C42 -92 80 -62 70 10 C72 40 62 58 52 62 L50 -6 C30 -30 -30 -34 -50 -6 L-52 62 C-64 56 -74 40 -70 10Z" fill="${L.hair}"/>`
      : `<path d="M-62 -20 C-62 -70 -30 -88 0 -88 C34 -88 62 -70 62 -20 C50 -46 -50 -46 -62 -20Z" fill="${L.hair}"/>`;
    return `<svg viewBox="-200 -150 400 300" width="${w}" height="${h}" preserveAspectRatio="xMidYMid slice">
      <defs><linearGradient id="bg-${who}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${L.bg[0]}"/><stop offset="1" stop-color="${L.bg[1]}"/></linearGradient></defs>
      <rect x="-200" y="-150" width="400" height="300" fill="url(#bg-${who})"/>
      <path d="M-120 150 C-118 92 -70 70 0 70 C70 70 118 92 120 150Z" fill="${L.top}"/>
      <rect x="-16" y="40" width="32" height="40" rx="12" fill="${L.skin}"/>
      <g transform="translate(0 ${-14 + nod})">
        <ellipse cx="0" cy="-6" rx="58" ry="66" fill="${L.skin}"/>
        ${hair}
        <ellipse cx="-22" cy="-8" rx="5.5" ry="${7 * blink}" fill="#2A2522"/>
        <ellipse cx="22" cy="-8" rx="5.5" ry="${7 * blink}" fill="#2A2522"/>
        <path d="M-30 -26 q8 -6 16 0 M14 -26 q8 -6 16 0" stroke="#2A2522" stroke-width="3" fill="none" stroke-linecap="round" opacity=".55"/>
        <rect x="${-mouthW / 2}" y="${26 - mouthH / 2}" width="${mouthW}" height="${mouthH}" rx="${Math.min(mouthW, mouthH) / 2}" fill="#7A2E28"/>
      </g></svg>`;
  };
  return { svg };
})();
