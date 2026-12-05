/*
 * 重放一次真机识别：给 manifest 和一个时刻（会话的钟，毫秒），算出那一刻 App 屏幕上该有哪几行字。
 * 片子里的双轨时间条、占位手机画面，以后首页的网页演示，都用这一个函数（剧本第 6.2 节「一个算法」）。
 *
 * 分行规则逐条照 App：ios/Catchline/Captioning/Transcript.swift（网页版 web/src/transcript.ts 同一套），
 * 屏幕上怎么摆照 ios/Catchline/Views/CaptionScreen.swift 的 CaptionList：
 *   - 非定稿的词每条结果整批替换，定稿的词往后接；
 *   - 一行已经收到翻译以后，再来要翻译的原文就开新的一行；<end> 收掉当前行；
 *   - 还没定稿的字（浅色）挂在最后一行后面，那一行已有翻译或已收掉时，自己单起一行。
 * tools/manifest.py 里有同一套逻辑的 Python 版，用来算 sentences；两边改一处要改另一处。
 *
 * 浏览器里是 window.R，Node 里 require/import 得到同一个对象。
 */
(function (root) {
  const CONTROL = new Set(['<end>', '<fin>']);

  function targetText(segments, closed) {
    if (!segments.some((s) => s.translated)) return '';
    let out = '';
    for (const s of segments) {
      if (s.translated && !s.text && !closed) break;
      out += s.text;
    }
    return out.replace(/^\s+/, '');
  }

  function newTranscript() {
    const rows = [];
    let liveSource = '', liveTarget = '';
    const last = () => rows[rows.length - 1];
    const fix = (row) => { row.target = targetText(row.segments, row.closed); };
    const newRow = () => { const r = { source: '', target: '', segments: [], hasTranslation: false, closed: false, t0: null, t1: null }; rows.push(r); return r; };
    const appendSource = (tok, untranslated) => {
      let row = last();
      if (!row || row.closed || (row.hasTranslation && !untranslated)) row = newRow();
      const segs = row.segments, ls = segs[segs.length - 1];
      if (ls && ls.translated === !untranslated) { if (untranslated) ls.text += tok.text; }
      else segs.push({ translated: !untranslated, text: untranslated ? tok.text : '', done: false });
      row.source = row.source ? row.source + tok.text : tok.text.replace(/^\s+/, '');
      if (tok.start_ms != null && row.t0 == null) row.t0 = tok.start_ms;
      if (tok.end_ms != null) row.t1 = tok.end_ms;
      fix(row);
    };
    const appendTarget = (tok) => {
      const row = last() || newRow();
      const i = row.segments.findIndex((s) => s.translated && !s.done);
      if (i >= 0) row.segments[i].text += tok.text; else row.segments.push({ translated: true, text: tok.text, done: false });
      row.hasTranslation = true;
      fix(row);
    };
    const seal = () => {
      const row = last(); if (!row) return;
      row.segments.forEach((s, j) => { if (s.translated && !s.done && s.text && row.segments.slice(j + 1).some((n) => n.translated)) s.done = true; });
      fix(row);
    };
    const close = () => { const row = last(); if (row && !row.closed) { row.closed = true; fix(row); } };
    return {
      apply(tokens) {
        let ls = '', lt = '';
        for (const tok of tokens || []) {
          if (CONTROL.has(tok.text)) { if (tok.text === '<end>') close(); continue; }
          const isT = tok.translation_status === 'translation';
          if (!tok.is_final) { if (isT) lt += tok.text; else ls += tok.text; continue; }
          if (isT) appendTarget(tok); else appendSource(tok, tok.translation_status === 'none');
        }
        seal();
        liveSource = ls; liveTarget = lt;
      },
      /* 屏幕上从上往下的每一行：final 是定稿的字（深色），live 是还没定稿的字（浅色） */
      display() {
        const out = rows.map((row, i) => {
          const here = i === rows.length - 1 && !row.closed && !row.hasTranslation;
          const src = here ? liveSource : '', tgt = here ? liveTarget : '';
          return { srcFinal: row.source, srcLive: row.source ? src : src.trim(), tgtFinal: row.target, tgtLive: tgt, t0: row.t0, t1: row.t1 };
        });
        const lr = last();
        if ((lr && (lr.closed || lr.hasTranslation) && (liveSource || liveTarget)) || (!lr && liveSource)) {
          out.push({ srcFinal: '', srcLive: liveSource.trim(), tgtFinal: '', tgtLive: liveTarget, t0: null, t1: null });
        }
        return out;
      },
    };
  }

  /* 那一刻屏幕上的行。messages 按 recv_ms 排好（manifest.py 保证）；同一份 manifest 连着查时从上次的位置接着算 */
  const cache = new WeakMap();
  function at(manifest, ms) {
    const msgs = manifest.messages || [];
    let c = cache.get(manifest);
    if (!c || ms < c.ms) { c = { ms: -Infinity, i: 0, tr: newTranscript() }; cache.set(manifest, c); }
    while (c.i < msgs.length && msgs[c.i].recv_ms <= ms) { c.tr.apply(msgs[c.i].tokens); c.i++; }
    c.ms = ms;
    return c.tr.display();
  }

  /* 某一句在那一刻的状态（时间条用）：英文出没出、定没定，翻译出没出、落没落 */
  function lineState(sentence, ms) {
    const s = sentence;
    return {
      speaking: ms >= s.speech_start_ms && ms < s.speech_end_ms,
      spoken: ms >= s.speech_end_ms,
      sourceShown: ms >= s.first_word_ms,
      sourceFinal: ms >= s.source_final_ms,
      targetShown: s.target_first_ms != null && ms >= s.target_first_ms,
      targetDone: s.target_done_ms != null && ms >= s.target_done_ms,
    };
  }

  const api = { newTranscript, at, lineState, targetText };
  if (typeof module === 'object' && module.exports) module.exports = api; else root.R = api;
})(typeof window !== 'undefined' ? window : globalThis);
