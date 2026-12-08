/*
 * 手机屏幕里放什么。
 *
 * 有真机录屏时（manifest.screen）：录屏先用 ffmpeg 抽成每秒 30 张 JPG（tools/frames.sh），这里按会话的钟换图：
 *   第几张 = round((ms − screen.offset_ms) / 1000 × fps)。一帧都不调快，录屏是几点，画面就是几点。
 * 没有录屏时（占位）：照 App 2.0.1 的字幕页用网页画一个占位画面，字由 kit/replay.js 按 manifest 重放出来，
 *   屏幕上压一个「占位」小标。剧本规定片子里的手机只能用真机录屏，所以这个只给小样和对节奏用。
 *
 * 第五版（docs/marketing/video/script-v5.md 2.3）照 2.0.1 画：
 *   顶部「字幕｜面对面」切换 → 状态行（圆点、状态、计时、A− A+、设置）→ 语言栏（左对方、右我；字幕模式 →，面对面 ↔）；
 *   每行译文是大字、原文是下面的灰色小字，译文没到时大字位置是浅色「…」；最新一句在最上面；
 *   面对面：没有「开始」，底部整条说话条（6 种样子）+ 停止；自己那行右边有喇叭、全屏两个按钮；空白区是模式说明。
 *   界面字全部来自 kit/appui.js（tools/appui.py 从 Localizable.xcstrings 抄的），不在这里写任何界面字。
 *   界面事件（切模式、点、按住、松手、手机读）在 manifest.ui（tools/sample_take.py 或 tools/cue.py inject 写的）；没有 ui 就是一直在听的字幕模式。
 * 点哪儿（三维里 Lin 的手指落点，3d/bl/dine.py 的 TAP 抄这里）：PHONE.TAP，屏幕的点（393×852）。
 */
window.PHONE = (function () {
  const pad = (n) => String(n).padStart(2, '0');
  const elapsed = (ms) => { const s = Math.max(0, Math.floor(ms / 1000)); return `${pad(Math.floor(s / 3600))}:${pad(Math.floor(s % 3600 / 60))}:${pad(s % 60)}`; };
  const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const fill = (s, v) => s.replace('%@', v);
  /* 版式（点）：切换条中心 y 78；说话条 top 708、高 110（App 的 TalkBar.height） */
  const TAP = { f2f: [287, 78], captions: [106, 78], bar: [196, 763], barLive: [164, 763] };

  const recorded = (ms) => {
    const sc = D.man.screen;
    const i = Math.max(0, Math.min(sc.frames - 1, Math.round((ms - sc.offset_ms) / 1000 * sc.fps)));
    const name = sc.pattern.replace('%05d', String(i).padStart(5, '0'));
    return `<img class="rec" src="${D.take(sc.dir.replace(/\/?$/, '/') + name)}">`;
  };

  /* ---------- 小图标（照 SF Symbols 的意思画，不照抄） ---------- */
  const I = {
    megaphone: '<svg viewBox="0 0 24 24"><path d="M3 10v4a1 1 0 0 0 1 1h2l1 4h2.4l-1-4H9l9 4V5L9 9H4a1 1 0 0 0-1 1z" fill="currentColor"/><path d="M20 9.5a3 3 0 0 1 0 5" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round"/></svg>',
    wave: '<svg viewBox="0 0 24 24" fill="currentColor"><rect x="2" y="10" width="2.4" height="4" rx="1.2"/><rect x="6" y="7" width="2.4" height="10" rx="1.2"/><rect x="10" y="3" width="2.4" height="18" rx="1.2"/><rect x="14" y="6" width="2.4" height="12" rx="1.2"/><rect x="18" y="9" width="2.4" height="6" rx="1.2"/></svg>',
    speaker: '<svg viewBox="0 0 24 24"><path d="M3 9h4l5-4v14l-5-4H3z" fill="currentColor"/><path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round"/></svg>',
    stop: '<svg viewBox="0 0 24 24"><rect x="5" y="5" width="14" height="14" rx="2.5" fill="currentColor"/></svg>',
    full: '<svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="M4 10V4h6M4 4l6 6M20 14v6h-6M20 20l-6-6"/></svg>',
    sliders: '<svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2" fill="none" stroke-linecap="round"><path d="M3 7h18M3 17h18"/><circle cx="9" cy="7" r="2.6" fill="#fff"/><circle cx="15" cy="17" r="2.6" fill="#fff"/></svg>',
    arrowR: '<svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h16M14 6l6 6-6 6"/></svg>',
    arrowLR: '<svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h16M8 7l-4 5 4 5M16 7l4 5-4 5"/></svg>',
    bubble: '<svg viewBox="0 0 24 24"><path d="M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-9l-5 4v-4H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z" fill="currentColor"/><path d="M7 10h4M7 13.5h3M13 10h4M13 13.5h4" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/></svg>',
    people: '<svg viewBox="0 0 24 24" fill="currentColor"><circle cx="8" cy="8" r="3.4"/><circle cx="16" cy="8" r="3.4"/><path d="M1.5 20c.6-4 3.3-6 6.5-6s5.9 2 6.5 6zM13.5 20c-.2-1.9-.9-3.6-2-4.9 1.3-.7 2.8-1.1 4.5-1.1 3.2 0 5.9 2 6.5 6z"/></svg>',
  };
  const icon = (k, cls = '') => `<span class="ap-ic ${cls}">${I[k]}</span>`;

  /* ---------- 那一刻 App 是什么状态（manifest.ui 的事件重放） ---------- */
  const state = (ms) => {
    const ui = D.man.ui || { mode: 'captions', listening_ms: 0, events: [] };
    const st = { mode: ui.mode === 'faceToFace' ? 'faceToFace' : 'captions', listening: ui.listening_ms != null && ms >= ui.listening_ms,
      connecting: false, since: ui.listening_ms || 0, talk: 'idle', chooser: false, pressed: null };
    for (const e of (ui.events || []).slice().sort((a, b) => a.ms - b.ms)) {
      if (e.ms > ms) break;
      if (e.t === 'tap_mode') st.mode = 'faceToFace';
      else if (e.t === 'tap_captions') { st.mode = 'captions'; st.chooser = false; }
      else if (e.t === 'tap_listen') st.connecting = true;
      else if (e.t === 'connected') { st.connecting = false; st.listening = true; st.since = e.ms; }
      else if (e.t === 'hold_down') st.talk = 'holding';
      else if (e.t === 'hold_up') st.talk = 'preparing';
      else if (e.t === 'speak_start') st.talk = 'speaking';
      else if (e.t === 'speak_end') st.talk = 'idle';
      else if (e.t === 'chooser_open') st.chooser = true;
      else if (e.t === 'chooser_close') st.chooser = false;
      if (['tap_mode', 'tap_captions', 'tap_listen'].includes(e.t) && ms - e.ms < 180) st.pressed = e.t;    // 点下去的那一下，按钮暗一点
    }
    return st;
  };

  /* 我的语言、对方的语言、哪几句是我自己说的（面对面：原文不是英语的那几句） */
  const mine = () => ((D.man.ui && D.man.ui.mine) || D.target());
  const sentences = () => D.man.sentences.filter((s) => s.line);
  const own = (rowText) => {
    const t = rowText.trim().slice(0, 4);
    return !!t && sentences().some((s) => /^LF/.test(s.line) && (s.source || '').trim().startsWith(t));
  };
  /* 面对面的「自动」认出对方的语言：对方第一句的翻译落定（≥12 个字母，F2F-02），这里只会是英语 */
  const detected = (ms) => sentences().some((s) => !/^LF/.test(s.line) && s.target_done_ms != null && ms >= s.target_done_ms) ? 'en' : null;

  /* ---------- 各块 ---------- */
  const modeBar = (ui, st) => `<div class="ap-seg"><span class="${st.mode === 'captions' ? 'on' : ''}">${esc(ui.captions)}</span>
      <span class="${st.mode === 'faceToFace' ? 'on' : ''}${st.pressed === 'tap_mode' ? ' press' : ''}">${esc(ui.f2f)}</span></div>`;
  const header = (ui, st, ms) => {
    const lab = st.listening ? ui.live : st.connecting ? ui.connecting : ui.ready;
    const dot = st.listening ? 'live' : st.connecting ? 'conn' : 'off';
    return `<div class="ap-top"><span class="ap-dot ${dot}"></span><span class="ap-stat">${esc(lab)}</span>${st.listening ? `<span class="ap-time">${elapsed(ms - st.since)}</span>` : ''}
      <span class="ap-sp"></span><span class="ap-btn">A−</span><span class="ap-btn">A+</span>${icon('sliders', 'blue')}</div>`;
  };
  const langBar = (ui, st, ms) => {
    const N = ui.names, me = (N[mine()] || {}).name || mine();
    const d = st.mode === 'faceToFace' ? detected(ms) : null;
    const theirs = d ? fill(ui.autoDetected, N[d].name) : ui.auto;
    return `<div class="ap-lang"><span>${esc(theirs)}</span>${icon(st.mode === 'faceToFace' ? 'arrowLR' : 'arrowR', 'arrow')}<span>${esc(me)}</span></div>`;
  };
  const emptyState = (ui, st) => {
    const f = st.mode === 'faceToFace';
    const how = f ? (st.listening ? ui.f2fHowLive : ui.f2fHow) : (st.listening ? ui.capHowLive : ui.capHow);
    return `<div class="ap-empty">${icon(f ? 'people' : 'bubble', 'big')}<div class="ap-et">${esc(f ? ui.f2fTitle : ui.capTitle)}</div>
      <div class="ap-eb">${esc(f ? ui.f2fBody : ui.capBody)}</div><div class="ap-eh">${esc(how)}</div></div>`;
  };
  const row = (r, st) => {
    const big = r.tgtFinal || r.tgtLive
      ? `${esc(r.tgtFinal)}<i>${esc(r.tgtFinal ? r.tgtLive : r.tgtLive.trim())}</i>` : '<i>…</i>';
    const small = `${esc(r.srcFinal)}<i>${esc(r.srcLive)}</i>`;
    const mineRow = st.mode === 'faceToFace' && own(r.srcFinal + r.srcLive);
    const btns = mineRow ? `<div class="ap-rb">${icon(st.talk === 'speaking' ? 'stop' : 'speaker', 'blue')}${icon('full', 'blue')}</div>` : '';
    return `<div class="ap-row${mineRow ? ' own' : ''}"><div class="ap-tx"><div class="ap-big">${big}</div><div class="ap-small">${small}</div></div>${btns}</div>`;
  };
  const talkBar = (ui, st, ms) => {
    const N = ui.names, d = detected(ms), their = d ? N[d].inline : null;
    let cls = 'idle', ic = icon('megaphone'), t = ui.hold, sub = ui.tapListen;
    if (st.talk === 'holding') { cls = 'hold'; ic = icon('wave'); t = ui.listening; sub = their ? fill(ui.releaseSayIn, their) : ui.releaseSay; }
    else if (st.talk === 'preparing') { cls = 'busy'; ic = '<span class="ap-spin"></span>'; t = ui.preparing; sub = null; }
    else if (st.talk === 'speaking') { cls = 'busy'; ic = icon('wave'); t = ui.saying; sub = null; }
    else if (st.connecting) { cls = 'busy'; ic = icon('wave'); t = ui.connecting; sub = null; }
    else if (st.listening) { sub = their ? fill(ui.releaseIn, their) : ui.release; }
    const pressed = st.talk === 'holding' || st.pressed === 'tap_listen';
    const stop = st.listening || st.connecting ? `<div class="ap-stopsq">${icon('stop')}</div>` : '';
    return `<div class="ap-ctl"><div class="ap-talk ${cls}${pressed ? ' press' : ''}">${ic}<div class="ap-tt"><b>${esc(t)}</b>${sub ? `<small>${esc(sub)}</small>` : ''}</div></div>${stop}</div>`;
  };
  const captionCtl = (ui, st) => `<div class="ap-ctl"><div class="ap-cbtn ${st.listening ? 'stop' : 'start'}">${esc(st.listening ? ui.stop : ui.start)}</div></div>`;
  /* B 版开头「你想做什么？」卡片（ModeChooser）：两行，每行图标、标题、说明、模式名 */
  const chooser = (ui) => `<div class="ap-dim"></div><div class="ap-sheet"><div class="ap-grab"></div><div class="ap-ct">${esc(ui.chooser)}</div>
      ${[['bubble', ui.capTitle, ui.capBody, ui.captions], ['people', ui.f2fTitle, ui.f2fBody, ui.f2f]].map(([k, t, b, n]) =>
        `<div class="ap-opt">${icon(k, 'big')}<div><div class="ap-ot">${esc(t)}</div><div class="ap-ob">${esc(b)}</div><span class="ap-on">${esc(n)}</span></div></div>`).join('')}</div>`;

  /* 占位：照 ios/Catchline/Views/CaptionScreen.swift（2.0.1）画个大概 */
  const placeholder = (ms) => {
    const m = D.man, ui = APPUI[D.uiLang()] || APPUI.en, st = state(ms);
    const rows = st.listening ? R.at(m, ms) : [];
    const body = rows.length ? rows.slice(-6).reverse().map((r) => row(r, st)).join('') : emptyState(ui, st);
    return `<div class="ap">
      <div class="ap-sys"><b>9:41</b><span class="ap-island"></span><span class="ap-batt"></span></div>
      ${modeBar(ui, st)}${header(ui, st, ms)}${langBar(ui, st, ms)}
      <div class="ap-rows${rows.length ? '' : ' empty'}">${body}</div>
      ${st.mode === 'faceToFace' ? talkBar(ui, st, ms) : captionCtl(ui, st)}
      ${st.chooser ? chooser(ui) : ''}
    </div>`;
  };

  /* 会话的钟 ms 那一刻手机屏幕上的东西 */
  const screen = (ms) => (D.man.screen ? recorded(ms) : placeholder(ms));
  return { screen, elapsed, state, TAP };
})();
