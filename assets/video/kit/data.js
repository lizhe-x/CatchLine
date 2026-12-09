/*
 * 场景要的数据：地址里的参数、一份 manifest.json（格式见 ../manifest-format.md）、音量曲线 envelope.json。
 *   ?take=takes/M-zh-03   用哪一条实录（相对 assets/video/），默认占位的 takes/sample-en-zh
 *   &text=zh|es|en        画面上压的字用哪一份（kit/text.js），默认跟着翻译语言走（zh→zh，其他→en）
 * 用同步请求读本地文件：无界面 Chrome 带 --allow-file-access-from-files（render.mjs 会带），本地预览用 http 服务也行。
 */
window.D = (function () {
  const q = new URLSearchParams(location.search);
  const base = new URL('..', document.currentScript.src);   // assets/video/
  const get = (rel, from = base) => {
    const url = new URL(rel, from);
    const x = new XMLHttpRequest();
    x.open('GET', url.href, false);
    x.overrideMimeType('application/json');
    x.send();
    if (!x.responseText) throw new Error(`读不到 ${url.href}（file:// 要带 --allow-file-access-from-files，或用本地 http 服务预览）`);
    return { json: JSON.parse(x.responseText), url };
  };
  const takeRel = (q.get('take') || 'takes/sample-en-zh').replace(/\/?$/, '/');
  let man = null, env = null, takeURL = null;
  const load = () => {
    if (man) return;
    const m = get(takeRel + 'manifest.json');
    man = m.json; takeURL = new URL('.', m.url);
    env = get(man.audio.envelope || 'envelope.json', takeURL).json;
  };

  /* 声音在会话的钟 ms 那一刻的音量（0～1） */
  const vol = (ms) => {
    const i = Math.floor((ms - man.audio.offset_ms) / 1000 * env.hz);
    return i >= 0 && i < env.values.length ? env.values[i] : 0;
  };
  /* 前后一小段里最大的音量：判断「正在说话」用，句中换气不会让亮框一闪一闪 */
  const volMax = (ms, before = 180, after = 60) => {
    let v = 0;
    for (let d = -before; d <= after; d += 1000 / env.hz) v = Math.max(v, vol(ms + d));
    return v;
  };

  return {
    q,
    load,
    get man() { load(); return man; },
    get env() { load(); return env; },
    take: (rel) => { load(); return new URL(rel, takeURL).href; },
    takeURL: () => { load(); return takeURL; },
    vol: (ms) => { load(); return vol(ms); },
    volMax: (ms, b, a) => { load(); return volMax(ms, b, a); },
    /* 用哪几句：manifest 里标了 line（M1、M2…，manifest.py --lines）就按标的找，没标就按先后取有说话时间的句子 */
    lines: (ids) => {
      load();
      const timed = man.sentences.filter((s) => s.speech_start_ms != null);
      return ids.map((id, k) => man.sentences.find((s) => s.line === id) || timed[k]);
    },
    /* 翻译成什么语言：录制开关存的是 Soniox 连接的配置，manifest.py 抄进 meta.target_language */
    target: () => { load(); return (man.meta.target_language || 'zh').split('-')[0]; },
    textLang: () => { load(); return q.get('text') || ((man.meta.target_language || 'zh').startsWith('zh') ? 'zh' : 'en'); },
    /* App 界面语言：App 不记，manifest.py --ui-lang 手填；没填就按翻译语言猜（英→中用中文界面，其他用英文）。
       地址里 &ui=zh-Hans|es|en 优先（第五版：英语字版 = 英文界面 + 英→西那条实录，和西语版共用实录、只换界面） */
    uiLang: () => { load(); return q.get('ui') || man.meta.ui_lang || ((man.meta.target_language || 'zh').startsWith('zh') ? 'zh-Hans' : 'en'); },
    placeholder: () => { load(); return !!man.meta.placeholder; },
    /* &clean=1（preview.sh 的 CLEAN=1，只有明说才开）：网站临时版不压「占位」标记——片尾两角的标、手机屏幕上的小标。
       数据还是占位的：placeholder() 照样是真，所以照样不出「真机实录，未加速」角标，也不加任何「真机实录」的话 */
    clean: () => q.get('clean') === '1',
    /* &audio=1（preview.sh 的 AUDIO=1）：有声版，片尾多一行「英语配音为 AI 合成」（只这半句，不写「真机实录」） */
    audio: () => q.get('audio') === '1',
  };
})();
