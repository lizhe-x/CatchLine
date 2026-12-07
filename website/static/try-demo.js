/*
 * "Try it" on the home page (website/README.md, 试用功能): up to 30 seconds of real captions and translation.
 *
 * Flow: Start -> Cloudflare Turnstile (interaction-only, loaded on the first click, never before)
 *   -> microphone permission -> POST the token to the demo endpoint (stack CatchlineWebsiteDemo), which checks it
 *   and the daily limits and returns a single-use temporary key -> WebSocket straight to the speech service
 *   -> captions + translation -> stops by itself after maxSeconds -> App Store.
 *
 * Audio capture follows web/src/mic.ts (16 kHz mono Int16 PCM from an AudioWorklet; the AudioContext is created
 * inside the click so iOS Safari lets it run). The wire protocol is the one @soniox/client speaks
 * (web/src/captioner.ts): the key in the protocols list, a JSON config first, then binary audio, then an empty frame to finish.
 *
 * Local preview without the real services: data-try-sitekey="fake" skips Turnstile, and
 * website/tools/fake_demo_api.py stands in for the endpoint and the speech WebSocket.
 * No dependencies; the only outside script is Turnstile's.
 */
(function () {
  'use strict';
  var root = document.getElementById('try');
  if (!root || window.__clTry) return;
  window.__clTry = 1;

  var API = root.getAttribute('data-try-api');
  var SITEKEY = root.getAttribute('data-try-sitekey');
  var PAGE_LANG = root.getAttribute('data-try-lang'); // en, zh or es
  var ZH = PAGE_LANG === 'zh', ES = PAGE_LANG === 'es';
  var SAMPLE_RATE = 16000;
  var TURNSTILE_SRC = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=__clTurnstileReady';

  var T_ES = { // AI translation, to be checked by a native speaker (website-seo.md 4)
    agree: 'Primero marca la casilla de arriba.',
    verifying: 'Comprobando que no eres un robot…',
    mic: 'Permite el micrófono cuando tu navegador te lo pida.',
    connecting: 'Conectando…',
    live: 'Empieza a hablar.',
    left: function (s) { return 'Quedan ' + s + ' s'; },
    finishing: 'Terminando…',
    done: function (n) {
      return n > 0 ? 'Listo. Hoy puedes probar ' + n + (n === 1 ? ' vez más.' : ' veces más.')
        : 'Listo. Ya usaste los intentos de hoy.';
    },
    start: 'Empezar', stop: 'Detener', again: 'Probar otra vez',
    unsupported: 'Este navegador no puede grabar audio. Prueba con la versión más reciente de Safari, Chrome, Edge o Firefox.',
    noMic: 'No encontramos ningún micrófono. Conecta o activa un micrófono y vuelve a intentarlo.',
    micBusy: 'Otra app está usando el micrófono. Ciérrala y vuelve a intentarlo.',
    denied: 'Se bloqueó el acceso al micrófono, así que la demo no puede escuchar. Permítelo en los ajustes del sitio de tu navegador (junto a la barra de direcciones) y vuelve a tocar Empezar.',
    ipLimit: 'Ya usaste los intentos de hoy. Vuelve mañana o descarga la app: 3 minutos gratis cada día.',
    siteLimit: 'Hoy ya se agotaron los intentos de la demo. Vuelve mañana o descarga la app: 3 minutos gratis cada día.',
    verifyFail: 'La comprobación contra robots no se superó. Recarga la página y vuelve a intentarlo.',
    verifyTimeout: 'La comprobación contra robots no terminó. Toca Empezar para intentarlo de nuevo.',
    network: 'La conexión se cortó antes de que terminara la demo. Revisa tu red y vuelve a intentarlo.',
    service: 'El servicio de voz no responde en este momento. Inténtalo de nuevo en un rato.'
  };

  var T = ES ? T_ES : ZH ? {
    agree: '请先勾选上面的同意，再点开始。',
    verifying: '正在确认你不是机器人……',
    mic: '请在浏览器弹出的提示里允许使用麦克风。',
    connecting: '正在连接识别服务……',
    live: '请说话。',
    left: function (s) { return '还剩 ' + s + ' 秒'; },
    finishing: '正在收尾……',
    done: function (n) { return n > 0 ? '试用结束。今天还能再试 ' + n + ' 次。' : '试用结束。今天的试用次数用完了。'; },
    start: '开始', stop: '停止', again: '再试一次',
    unsupported: '这个浏览器不能录音。请换用最新版的 Safari、Chrome、Edge 或 Firefox 试试。',
    noMic: '没找到能用的麦克风。请接上或打开麦克风后再试。',
    micBusy: '麦克风正被别的程序占用。关掉那个程序后再试。',
    denied: '你没有允许使用麦克风，所以没法试。可以在浏览器地址栏左边的网站设置里改成「允许」，然后再点开始。',
    ipLimit: '你今天的试用次数已经用完了，明天再来，或者直接下载 App：每天免费 3 分钟。',
    siteLimit: '今天的试用名额已经被用完了，明天再来，或者直接下载 App：每天免费 3 分钟。',
    verifyFail: '人机验证没通过。请刷新页面再试一次。',
    verifyTimeout: '人机验证没有完成。请再点一次开始。',
    network: '网络断开了，试用没能完成。请检查网络后再试。',
    service: '识别服务暂时没响应，请过一会儿再试。'
  } : {
    agree: 'Please tick the box above first.',
    verifying: 'Checking that you are not a robot…',
    mic: 'Please allow the microphone when your browser asks.',
    connecting: 'Connecting…',
    live: 'Start talking.',
    left: function (s) { return s + ' s left'; },
    finishing: 'Finishing…',
    done: function (n) {
      return n > 0 ? 'That’s it. You can try ' + n + ' more time' + (n === 1 ? '' : 's') + ' today.'
        : 'That’s it. You’ve used today’s tries.';
    },
    start: 'Start', stop: 'Stop', again: 'Try again',
    unsupported: 'This browser can’t record audio. Try the latest Safari, Chrome, Edge or Firefox.',
    noMic: 'No microphone found. Connect or turn on a microphone and try again.',
    micBusy: 'Another app is using the microphone. Close it and try again.',
    denied: 'Microphone access was blocked, so the demo can’t listen. Allow it in your browser’s site settings (next to the address bar), then press Start again.',
    ipLimit: 'You’ve used today’s tries. Come back tomorrow, or get the app: 3 free minutes every day.',
    siteLimit: 'Today’s demo slots are all taken. Come back tomorrow, or get the app: 3 free minutes every day.',
    verifyFail: 'The robot check didn’t pass. Reload the page and try again.',
    verifyTimeout: 'The robot check wasn’t finished. Press Start to try again.',
    network: 'The connection dropped before the demo finished. Check your network and try again.',
    service: 'The speech service isn’t answering right now. Please try again in a little while.'
  };

  var $ = function (sel) { return root.querySelector(sel); };
  var btn = $('.try-start'), statusEl = $('.try-status'), timerEl = $('.try-timer'), agree = $('.try-agree');
  var srcFinal = $('.try-src .f'), srcLive = $('.try-src .p'), tgtFinal = $('.try-tgt .f'), tgtLive = $('.try-tgt .p');
  var screen = $('.try-screen'), doneEl = $('.try-done'), target = $('.try-target'), tsBox = $('.try-turnstile');

  // Translation target: the Chinese page keeps Chinese and the Spanish page Spanish (selected in the HTML). The
  // English page follows the browser language when we offer it; English (or anything we don't offer) gets Chinese.
  if (!ZH && !ES && target) {
    var langs = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || 'en'];
    var base = String(langs[0] || 'en').toLowerCase().split('-')[0];
    var offered = Array.prototype.some.call(target.options, function (o) { return o.value === base; });
    target.value = base !== 'en' && offered ? base : 'zh';
  }
  root.hidden = false;
  // The hero's "Try it here" link (build_site.py try_link) is hidden with the block; show it with the block.
  Array.prototype.forEach.call(document.querySelectorAll('.try-jump'), function (a) { a.hidden = false; });

  // ------------------------------------------------------------------ state
  var run = null; // the attempt in progress

  function say(msg, kind) {
    statusEl.textContent = msg || '';
    statusEl.className = 'try-status' + (kind ? ' ' + kind : '');
  }
  function setButton(label, busy) {
    btn.textContent = label;
    btn.disabled = !!busy;
  }
  function setTimer(s) { timerEl.textContent = s === null ? '' : T.left(s); }

  function fail(r, msg) {
    if (run !== r || r.over) return;
    cleanup(r);
    say(msg, 'err');
    setButton(T.start);
    setTimer(null);
  }

  function cleanup(r) {
    r.over = true;
    clearInterval(r.tick);
    clearTimeout(r.finishTimer);
    window.removeEventListener('offline', r.onOffline);
    if (r.stream) r.stream.getTracks().forEach(function (t) { t.stop(); });
    if (r.ctx) r.ctx.close().catch(function () {});
    if (r.ws && r.ws.readyState <= 1) { try { r.ws.close(); } catch (e) { /* closed */ } }
    root.classList.remove('is-live');
  }

  // ------------------------------------------------------------------ Turnstile (loaded only after a click)
  var widget = null, tsWaiter = null, tsLoading = null;

  function loadTurnstile() {
    if (window.turnstile) return Promise.resolve();
    if (tsLoading) return tsLoading;
    tsLoading = new Promise(function (resolve, reject) {
      window.__clTurnstileReady = function () { resolve(); };
      var s = document.createElement('script');
      s.src = TURNSTILE_SRC;
      s.async = true;
      s.onerror = function () { tsLoading = null; reject(new Error('network')); };
      document.head.appendChild(s);
    });
    return tsLoading;
  }

  function getToken() {
    if (SITEKEY === 'fake') return Promise.resolve('fake-token');
    return loadTurnstile().then(function () {
      return new Promise(function (resolve, reject) {
        var timer = setTimeout(function () { tsWaiter = null; reject(new Error('verifyTimeout')); }, 90000);
        tsWaiter = {
          ok: function (t) { clearTimeout(timer); tsWaiter = null; resolve(t); },
          no: function (why) { clearTimeout(timer); tsWaiter = null; reject(new Error(why)); }
        };
        if (widget === null) {
          widget = window.turnstile.render(tsBox, {
            sitekey: SITEKEY,
            action: 'try-demo',
            appearance: 'interaction-only',
            language: ZH ? 'zh-cn' : ES ? 'es' : 'auto',
            callback: function (t) { if (tsWaiter) tsWaiter.ok(t); },
            'error-callback': function () { if (tsWaiter) tsWaiter.no('verifyFail'); return true; },
            'expired-callback': function () { /* a fresh token is requested per attempt */ },
            'timeout-callback': function () { if (tsWaiter) tsWaiter.no('verifyTimeout'); }
          });
        } else {
          window.turnstile.reset(widget); // tokens are single use: one per attempt
        }
      });
    });
  }

  // ------------------------------------------------------------------ microphone (after web/src/mic.ts)
  var WORKLET = 'class Tap extends AudioWorkletProcessor{constructor(){super();this.buf=new Float32Array(Math.round(sampleRate/10));this.n=0}' +
    'process(i){var c=i[0]&&i[0][0];if(c)for(var k=0;k<c.length;k++){this.buf[this.n++]=c[k];if(this.n===this.buf.length){this.port.postMessage(this.buf.slice());this.n=0}}return true}}' +
    'registerProcessor("catchline-try-tap",Tap)';

  function openMic(r) {
    return navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: 1 }
    }).catch(function (err) {
      var name = err && err.name;
      if (name === 'NotAllowedError' || name === 'SecurityError') throw new Error('denied');
      if (name === 'NotReadableError' || name === 'AbortError') throw new Error('micBusy');
      throw new Error('noMic');
    }).then(function (stream) {
      r.stream = stream;
      if (r.over) throw new Error('stopped');
      var url = URL.createObjectURL(new Blob([WORKLET], { type: 'application/javascript' }));
      return r.ctx.audioWorklet.addModule(url).then(function () {
        URL.revokeObjectURL(url);
        if (r.over) throw new Error('stopped');
        var tap = new AudioWorkletNode(r.ctx, 'catchline-try-tap');
        var position = 0, carry = new Float32Array(0), rate = r.ctx.sampleRate, ratio = rate / SAMPLE_RATE;
        tap.port.onmessage = function (e) {
          // box-filter downsample to 16 kHz, Int16
          var input = e.data, samples = new Float32Array(carry.length + input.length);
          samples.set(carry); samples.set(input, carry.length);
          var count = Math.floor((samples.length - position) / ratio), out = new Int16Array(count);
          for (var i = 0; i < count; i++) {
            var start = position + i * ratio, from = Math.floor(start), to = Math.max(from + 1, Math.floor(start + ratio)), sum = 0;
            for (var j = from; j < to; j++) sum += samples[j];
            out[i] = Math.max(-32768, Math.min(32767, Math.round(sum / (to - from) * 32767)));
          }
          var consumed = position + count * ratio, keep = Math.floor(consumed);
          carry = samples.slice(keep); position = consumed - keep;
          if (count > 0) onAudio(r, out.buffer);
        };
        r.ctx.createMediaStreamSource(stream).connect(tap);
        return r.ctx.state === 'running' ? null : r.ctx.resume();
      });
    });
  }

  function onAudio(r, chunk) {
    if (r.over || r.finishing) return;
    if (r.ws && r.ws.readyState === 1 && r.configured) r.ws.send(chunk);
    else if (r.backlog.length < 100) r.backlog.push(chunk); // ~10 s while connecting
  }

  // ------------------------------------------------------------------ the endpoint
  function fetchKey(token) {
    return fetch(API, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ token: token })
    }).catch(function () { throw new Error('network'); }).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (body) {
        if (res.ok && body.apiKey) return body;
        var e = body && body.error;
        if (e === 'ip_daily_limit') throw new Error('ipLimit');
        if (e === 'site_daily_limit') throw new Error('siteLimit');
        if (e === 'verification_failed') throw new Error('verifyFail');
        throw new Error('service');
      });
    });
  }

  // ------------------------------------------------------------------ the speech stream
  function connect(r, key) {
    var to = target ? target.value : 'zh';
    var hints = ['en'];
    if (to !== 'en') hints.push(to);
    if (ZH && hints.indexOf('zh') < 0) hints.push('zh');
    if (ES && hints.indexOf('es') < 0) hints.push('es');
    // The key goes with the connection, as the protocols list (a browser cannot set headers); the service refuses a
    // key sent only in the config message from 2027-01-15.
    var ws = new WebSocket(key.websocketUrl, ['soniox-api-key', key.apiKey]);
    ws.binaryType = 'arraybuffer';
    r.ws = ws;
    r.max = key.maxSeconds || 30;
    r.remaining = typeof key.remainingToday === 'number' ? key.remainingToday : 0;
    ws.onopen = function () {
      if (r.over) return;
      ws.send(JSON.stringify({
        model: key.model || 'stt-rt-v5',
        audio_format: 'pcm_s16le',
        sample_rate: SAMPLE_RATE,
        num_channels: 1,
        language_hints: hints,
        enable_endpoint_detection: true,
        translation: { type: 'one_way', target_language: to }
      }));
      r.configured = true;
      r.backlog.forEach(function (c) { ws.send(c); });
      r.backlog = [];
      live(r);
    };
    ws.onmessage = function (e) {
      if (r.over || typeof e.data !== 'string') return;
      var msg;
      try { msg = JSON.parse(e.data); } catch (err) { return; }
      if (msg.error_code !== undefined || msg.error_message) {
        // Hitting the 30-second cap at the very end is the normal ending, not an error.
        if (nearEnd(r)) finish(r); else fail(r, T.service);
        return;
      }
      if (msg.tokens) show(r, msg.tokens);
      if (msg.finished) finish(r);
    };
    ws.onerror = function () { /* onclose follows */ };
    ws.onclose = function () {
      if (r.over) return;
      if (r.finishing || nearEnd(r)) finish(r);
      else fail(r, T.network);
    };
  }

  function nearEnd(r) { return r.startedAt && (Date.now() - r.startedAt) / 1000 >= r.max - 2; }

  function live(r) {
    r.startedAt = Date.now();
    root.classList.add('is-live');
    say(T.live);
    setButton(T.stop);
    setTimer(r.max);
    r.tick = setInterval(function () {
      var left = Math.max(0, r.max - Math.floor((Date.now() - r.startedAt) / 1000));
      setTimer(left);
      if (left <= 0) stopTalking(r);
    }, 250);
  }

  function show(r, tokens) {
    var sp = '', tp = '';
    tokens.forEach(function (t) {
      if (!t.text || /^<\w+>$/.test(t.text)) return; // <end>, <fin>
      var tr = t.translation_status === 'translation';
      if (t.is_final) { if (tr) r.tgt += t.text; else r.src += t.text; }
      else if (tr) tp += t.text; else sp += t.text;
    });
    srcFinal.textContent = r.src.replace(/^\s+/, '');
    srcLive.textContent = r.src ? sp : sp.replace(/^\s+/, '');
    tgtFinal.textContent = r.tgt.replace(/^\s+/, '');
    tgtLive.textContent = r.tgt ? tp : tp.replace(/^\s+/, '');
    screen.scrollTop = screen.scrollHeight;
  }

  /** Stop sending audio, ask for the last words, and give the server a moment to send them. */
  function stopTalking(r) {
    if (r.finishing || r.over) return;
    r.finishing = true;
    clearInterval(r.tick);
    setTimer(0);
    say(T.finishing);
    setButton(T.stop, true);
    if (r.stream) r.stream.getTracks().forEach(function (t) { t.stop(); });
    if (r.ws && r.ws.readyState === 1) { try { r.ws.send(''); } catch (e) { /* closing */ } }
    r.finishTimer = setTimeout(function () { finish(r); }, 4000);
  }

  function finish(r) {
    if (run !== r || r.over) return;
    cleanup(r);
    setTimer(null);
    say(T.done(r.remaining), 'ok');
    doneEl.hidden = false;
    setButton(T.again);
    btn.disabled = r.remaining <= 0;
  }

  // ------------------------------------------------------------------ start
  function start() {
    if (run && !run.over) { // Stop pressed
      if (run.startedAt) stopTalking(run);
      else fail(run, '');
      return;
    }
    if (agree && !agree.checked) { say(T.agree, 'err'); agree.focus(); return; }
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !AC || typeof AudioWorkletNode === 'undefined' ||
        typeof WebSocket === 'undefined') {
      say(T.unsupported, 'err');
      return;
    }
    var r = run = { src: '', tgt: '', backlog: [], over: false, finishing: false, configured: false };
    // Created and resumed inside the click: iOS Safari only lets audio start from a gesture.
    r.ctx = new AC();
    r.ctx.resume().catch(function () {});
    r.onOffline = function () { fail(r, T.network); };
    window.addEventListener('offline', r.onOffline);
    srcFinal.textContent = srcLive.textContent = tgtFinal.textContent = tgtLive.textContent = '';
    doneEl.hidden = true;
    setTimer(null);
    setButton(T.stop);
    say(T.verifying);

    getToken().then(function (token) {
      if (r.over) throw new Error('stopped');
      say(T.mic);
      return openMic(r).then(function () { return token; });
    }).then(function (token) {
      if (r.over) throw new Error('stopped');
      say(T.connecting);
      return fetchKey(token);
    }).then(function (key) {
      if (r.over) throw new Error('stopped');
      connect(r, key);
    }).catch(function (err) {
      var why = err && err.message;
      if (why === 'stopped') return;
      fail(r, T[why] || T.service);
      if (why === 'ipLimit' || why === 'siteLimit') doneEl.hidden = false; // point to the app instead
    });
  }

  btn.addEventListener('click', start);
})();
