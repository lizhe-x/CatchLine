/*
 * 每个镜头网页共用的启动：建 1920×1080 画框，给逐帧渲染用 window.renderAt(t)（照 CouchShip kit/stage.js）。
 * 页面里定义 window.SCENE(t)（返回 {world, cam, overlay}）和 window.DUR（秒）后引入本文件；
 * 要音轨的页面再定义 window.AUDIO = { file: 绝对地址, at: 声音第 0 秒在片子里的第几秒 }。
 * 地址带 ?t=秒 时只画那一刻（本地预览、看静帧用）。
 */
(function () {
  const f = document.createElement('div');
  f.className = 'vf still';
  f.innerHTML = '<div class="stage"></div>';
  document.body.appendChild(f);
  const stage = f.querySelector('.stage');
  window.renderAt = (t) => W.render(stage, window.SCENE, t);
  window.sceneDur = () => window.DUR;
  window.sceneAudio = () => window.AUDIO || null;
  /* 这一帧里的图片都解码好了再截图（录屏一帧一张图） */
  window.frameReady = () => Promise.all([...stage.querySelectorAll('img')].map((im) => (im.complete && im.naturalWidth ? null : im.decode().catch(() => null))));
  const q = new URLSearchParams(location.search).get('t');
  window.renderAt(q != null ? +q : 0);
  document.body.dataset.ready = '1';
})();
