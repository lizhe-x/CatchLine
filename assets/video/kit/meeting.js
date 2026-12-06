/*
 * 笔记本屏幕里的远程会议窗口：一个大格子是说话的人（简笔画 Maya），下面一条声波，再下面四个小格子是别的与会人（只有首字母）。
 * 说话时大格子外面一圈亮框。不照任何一家会议软件的样子画，不放任何商标和真实界面。
 */
window.MEETING = (function () {
  const OTHERS = [['L', '#9DBBE3'], ['D', '#FFD27A'], ['K', '#cfe3d9'], ['S', '#e3d6f0']];
  /* ms：会话的钟（毫秒）；t：片子的秒（眨眼用）；o.lit：别的小格子哪个亮（B2 用，-1 不亮）；
     o.name：大格子里的人叫什么（默认 Maya）；o.img：大格子里放一张图代替简笔画（三维片放 Blender 渲的同事半身，见 scenes/screen-call.html） */
  const screen = (ms, t, o = {}) => {
    const { w, h } = W.L.scr;
    const v = D.vol(ms), talking = D.volMax(ms) > .08;
    const tileW = 760, tileH = 340, x0 = (w - tileW) / 2, top = 46;
    const small = OTHERS.map(([c, col], i) => `<div class="mt-small${o.lit === i ? ' on' : ''}" style="left:${x0 + i * (175 + 20)}px;top:${top + tileH + 70}px;width:175px;height:104px">
        <span style="background:${col}">${c}</span></div>`).join('');
    return `<div class="meet" style="width:${w}px;height:${h}px">
      <div class="mt-bar"><i></i><i></i><i></i><b>Weekly sync</b><span class="mt-rec"></span></div>
      <div class="mt-big${talking ? ' on' : ''}" style="left:${x0}px;top:${top}px;width:${tileW}px;height:${tileH}px">
        ${o.img ? `<img src="${o.img}" style="display:block;width:${tileW}px;height:${tileH}px;object-fit:cover">` : TALKER.svg('maya', v, t, tileW, tileH)}<span class="mt-name">${W.esc(o.name || 'Maya')}</span></div>
      <div class="mt-wave" style="left:${x0}px;top:${top + tileH + 12}px;width:${tileW}px;height:46px">${WAVE.bar(ms, tileW, 46)}</div>
      ${small}
    </div>`;
  };
  return { screen };
})();
