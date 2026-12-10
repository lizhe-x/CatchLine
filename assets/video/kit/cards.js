/*
 * 贴在画面上的东西（不跟镜头动）：每个镜头那一行字、「真机实录，未加速」角标、占位标记、整屏文字卡片、片尾。
 * 片尾照 CouchShip：只放 App 图标、产品名、标语、App Store 徽章和一行小字，不放手机、不放会议画面。
 */
window.CARDS = (function () {
  const ICON = '../../../website/static/icon/catchline.svg';
  const BADGES = '../../../website/static/badges/';

  /* 一行字：画面上方居中（剧本：每个镜头最多一行字） */
  const caption = (text, a = 1) => (text && a > 0 ? `<div class="cap" style="opacity:${a.toFixed(3)}">${W.esc(text)}</div>` : '');

  /* 角标。正式片写「真机实录，未加速」；数据是占位的就不许写这句，换成占位标记 */
  const badge = (a = 1) => {
    if (a <= 0) return '';
    const tl = TEXT[D.textLang()];
    if (D.placeholder()) return '';
    return `<div class="badge" style="opacity:${a.toFixed(3)}"><i></i>${W.esc(tl.badge)}</div>`;
  };

  /* 占位标记：数据是造出来的（manifest.meta.placeholder），每一帧左上、右下两个角都写，片尾也不例外 */
  const placeholder = (force = false) => {
    if (!force && !D.placeholder()) return '';
    if (D.clean()) return '';        // CLEAN=1 的网站临时版：不压
    const tl = TEXT[D.textLang()];
    return `<div class="ph-tag tl">${W.esc(tl.placeholder)}<small>${W.esc(tl.placeholderSub)}</small></div>
      <div class="ph-tag br">${W.esc(tl.placeholder)}</div>`;
  };

  /* 整屏文字卡片：纯底色上一两行大字（B 版过场、说明用） */
  const card = (lines, a = 1) => `<div class="tcard" style="opacity:${a.toFixed(3)}">${[].concat(lines).map((l, i) => `<div class="${i ? 'sub' : 'big'}">${W.esc(l)}</div>`).join('')}</div>`;

  /* 片尾（第五版第 3 节）：图标、CatchLine、标语、功能行、App Store 徽章、小字 1；有声版再加小字 2（AI 配音声明）。k：0～1 的进场（图标轻轻放大到位） */
  const end = (a = 1, k = 1) => {
    const tl = TEXT[D.textLang()];
    const says = D.q.get('says')?.split('|');      // 旁白最后一句的后两截（film.py 给）：画面上的字和旁白一字不差、顺序也一样
    const z = .96 + .04 * W.easeOut(k);
    return `<div class="endcard${says ? ' says' : ''}" style="opacity:${a.toFixed(3)}"><div class="ec-in" style="transform:scale(${z.toFixed(4)})">
      <img class="ec-icon" src="${ICON}">
      <div class="ec-name">CatchLine</div>
      ${says ? `<div class="ec-feat ec-says">${W.esc(says[0])}</div><div class="ec-tag">${W.esc(says[1])}</div>` : `<div class="ec-tag">${W.esc(tl.tagline)}</div>${tl.feature ? `<div class="ec-feat">${W.esc(tl.feature)}</div>` : ''}`}
      <img class="ec-badge" src="${BADGES}${tl.badgeFile}">
      <div class="ec-small">${W.esc(tl.small)}</div>${D.audio() ? `<div class="ec-small ec-note">${W.esc(tl.aiVoice)}</div>` : ''}</div></div>`;
  };
  return { caption, badge, placeholder, card, end };
})();
