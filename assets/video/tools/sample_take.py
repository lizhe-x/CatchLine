"""造一份占位的「实录」，在真机录制之前先把整条流程跑通、给负责人看节奏和样子。

**全是造出来的，不能拿去发布**：示范语音是 macOS 自带的 say 念的，识别结果和翻译是这个脚本按假设的延迟编的，
manifest 里 meta.placeholder = true，片子每一帧角上都会写「占位，非真实速度」。

造出来的会话文件夹和 App 调试版「录下这次会话」存出来的**一模一样**（ios/Catchline/Debug/SessionRecorder.swift，
格式见 manifest-format.md 第 1 节）：info.json、mic.wav、session.jsonl（start / audio_first / audio / stream_open /
stream_audio / message / stop，全在同一个单调钟 t_ms 上，Soniox 的结果原样放在 message.response 里）。
之后走的是真机那条路，一步不差：
  1. say 念 M1～M5，拼成示范语音 M.wav（句间停顿 1.3 秒）；
  2. 造会话文件夹 session/：mic.wav（会话开头先空 1.2 秒再放示范语音）+ session.jsonl + info.json；
  3. 跑 envelope.py、manifest.py（offset 不给，让 align.py 自己比对 mic.wav 和 M.wav，顺带检查它）。

用法：python3 -I assets/video/tools/sample_take.py [--pair en-zh|en-es] [--script v2|v3] [--out assets/video/takes/sample-en-zh]
（--script v3 用第三版剧本的台词，默认存到 takes/sample-v3-en-zh，三维片的屏幕贴图用）
  --voice voice/M.wav：示范语音不用 say，用合成好的录制日语音（tts.py 出的 wav，旁边要有同名 .json 的每句起止、
  有 .envelope.json 就直接用它的音量曲线，有 .envelope-<who>.json 也一起抄进来：谁的嘴跟谁的声音动）。
  每句的开口、说完照那份 json，识别和翻译的延迟还是按下面假设的编。Lin 自己的 L1 也照 App 的样子出字幕（第四版 3.3：App 谁说话都听）。
  --lines M1,M2,M3,L1 只要这几句（A 版不用 M4）；--lead-ms 会话开头空多久再放语音（三维小样 m_open 要在开口前 4 秒就有画面）。
  例：python3 -I tools/sample_take.py --script v3 --voice voice/M.wav --lines M1,M2,M3,L1 --lead-ms 4200 --out takes/sample-v4-en-zh
  餐厅（第四版第 10 节）：同一份台词表里也有 R1 R2 L2 R3 和译文，用 --lines 选，关键词不填（--terms ''）：
  python3 -I tools/sample_take.py --script v3 --voice voice/R.wav --lines R1,R2,L2 --lead-ms 3200 --terms '' --out takes/sample-v4-r-en-zh
  （--script v3 不给 --lines 时只出开会那五句，和以前一样。）
  英→西（西语、英语两个字版共用，英文界面）：同样两条命令加 --pair en-es，存到 takes/sample-v4-en-es、takes/sample-v4-r-en-es
  （3d/tools/preview.sh a es 会自己造）。
"""
import argparse, array, json, os, subprocess, sys, tempfile, wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from envelope import pcm, envelope  # noqa: E402

LINES_V2 = [
    ('M1', "Morning, everyone. Let's start with the launch date."),
    ('M2', "We're moving it from Friday to next Wednesday."),
    ('M3', 'Lin, can your team finish testing by Monday?'),
    ('M4', "If not, tell me today and we'll adjust the plan."),
    ('M5', 'One more thing: the Atlas dashboard ships with this release.'),
]
# 占位译文（我们自己写的，不是 App 出的）
TR_V2 = {
    'zh': ['大家早上好。我们先说上线日期。', '我们把它从周五改到下周三。', 'Lin，你们团队周一前能测完吗？',
           '如果不行，今天告诉我，我们来调整计划。', '还有一件事：Atlas 仪表盘会随这个版本一起发布。'],
    'es': ['Buenos días a todos. Empecemos con la fecha de lanzamiento.', 'La vamos a mover del viernes al próximo miércoles.',
           'Lin, ¿tu equipo puede terminar las pruebas para el lunes?', 'Si no, avísame hoy y ajustamos el plan.',
           'Una cosa más: el panel de Atlas sale con esta versión.'],
}
# 第三版、第四版剧本的会议台词（第四版 3.1：M1 M2 M3，Lin 答 L1，M4 备用；所有语言都叫 Lin）。顺序和 voice/M.wav 一样。
# 译文是我们自己写的占位（真机实录里是 App 自己出的翻译，这里只给小样看样子、量排版）。
# 西语译文是草稿（2026-12-06 改短、改口语），要请西语母语者看过；英→西小样（preview.sh a es / a en）的手机特写里用的是 M1～M3、L1、R1、R2、L2。
LINES_V3 = [
    ('M1', 'Okay, quick update on Atlas before we run out of time.'),
    ('M2', "We're moving the launch up from Friday to Wednesday, so all testing has to finish by Monday."),
    ('M3', 'Lin, can your team get the checkout tests done by then?'),
    ('L1', "Yes, understood. We'll finish by Monday."),
    ('M4', "If that's too tight, tell me today and we'll shift things around."),
    # 餐厅（voice/R.wav：R1 R2 L2 R3）
    ('R1', 'Hi, welcome in! Our specials today are the Baja fish tacos and a mushroom risotto.'),
    ('R2', 'Both come with soup or salad. Which would you like?'),
    ('L2', 'The risotto, please. With salad.'),
    ('R3', 'And any allergies I should let the kitchen know about?'),
]
MEETING_V3 = ['M1', 'M2', 'M3', 'L1', 'M4']
TR_V3 = {
    'zh': ['好，趁时间还够，快速说一下 Atlas 的进展。', '我们把上线从周五提前到周三，所以所有测试必须在周一前完成。',
           'Lin，你们团队能在那之前把结账测试做完吗？', '好的，明白。我们周一前完成。', '如果太紧，今天就告诉我，我们再调整安排。',
           '你好，欢迎光临！今天的特色菜是巴哈炸鱼塔可和蘑菇烩饭。', '两道都配汤或沙拉。您想要哪个？', '烩饭，谢谢。配沙拉。',
           '有什么过敏需要我告诉厨房吗？'],
    'es': ['Bueno, un repaso rápido de Atlas antes de que se nos acabe el tiempo.',                       # M1（草稿）
           'Adelantamos el lanzamiento del viernes al miércoles, así que todas las pruebas tienen que estar listas para el lunes.',  # M2
           'Lin, ¿tu equipo puede terminar las pruebas de pago para entonces?',                                # M3
           'Sí, entendido. Lo terminamos para el lunes.',                                                       # L1
           'Si es muy justo, dímelo hoy y reorganizamos las cosas.',                                            # M4（片子不用）
           '¡Hola, bienvenidos! Los especiales de hoy son tacos de pescado estilo Baja y un risotto de champiñones.',  # R1
           'Los dos vienen con sopa o ensalada. ¿Cuál le gustaría?',                                            # R2
           'El risotto, por favor. Con ensalada.',                                                              # L2
           '¿Alguna alergia de la que deba avisar a la cocina?'],                                                 # R3（片子不用）
}
LINES, TR = LINES_V2, TR_V2
RATE = 16000
CHUNK = 1600                     # App 每块声音约 100 毫秒（1600 个采样）
LEAD_MS, GAP_MS, TAIL_MS, SESSION_LEAD_MS = 700, 1300, 1500, 1200
CAPTURE_T0 = 80                  # mic.wav 第一个采样在会话的钟上是第几毫秒（开始以后麦克风起来要一会儿）
STREAM_OPEN = 340                # 识别连接什么时候连上（之前的声音 App 攒着，连上后从第 0 个采样发）
# 假设的延迟（毫秒），只为了占位片看起来像回事，不是测出来的
NET, PARTIAL, FINAL, SENT_END, TRANSLATE, PIECE = 220, 160, 650, 420, 380, 120


def say(text, path):
    for voice in ('Samantha', 'Ava (Premium)', 'Alex', None):
        cmd = ['say', '-r', '175', '-o', path] + (['-v', voice] if voice else []) + [text]
        if subprocess.call(cmd, stderr=subprocess.DEVNULL) == 0:
            return
    sys.exit('say 念不出来')


def voiced(samples, thr=500):
    """去掉 say 前后的空白：第一个和最后一个超过阈值的样本。"""
    idx = [i for i in range(0, len(samples), 80) if abs(samples[i]) > thr]
    return (idx[0], idx[-1]) if idx else (0, len(samples))


def write_wav(path, samples):
    with wave.open(path, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(samples.tobytes())


def pieces(text, n):
    """把译文切成几块，模拟翻译一块块到。"""
    k = max(1, -(-len(text) // n))
    return [text[i:i + k] for i in range(0, len(text), k)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pair', default='en-zh', choices=['en-zh', 'en-es'])
    ap.add_argument('--out')
    ap.add_argument('--script', default='v2', choices=['v2', 'v3'], help='用哪一版剧本的台词（v3：三维片 script-v3.md）')
    ap.add_argument('--voice', help='用这个语音文件当示范语音（旁边要有同名 .json：每句 start / end，秒）')
    ap.add_argument('--lines', help='只要这几句，逗号隔开，如 M1,M2,M3')
    ap.add_argument('--lead-ms', type=int, help='会话开头空多久再放示范语音，毫秒（默认 1200）')
    ap.add_argument('--terms', default='Atlas,Lin', help="App 里填的关键词，逗号隔开（餐厅不填：--terms ''）")
    a = ap.parse_args()
    global SESSION_LEAD_MS
    if a.lead_ms is not None:
        SESSION_LEAD_MS = a.lead_ms
    tgt = a.pair.split('-')[1]
    global LINES, TR
    if a.script == 'v3':
        LINES, TR = LINES_V3, TR_V3
    keep = a.lines.split(',') if a.lines else (MEETING_V3 if a.script == 'v3' else None)
    if keep:
        TR = {g: [x for (k, _), x in zip(LINES, v) if k in keep] for g, v in TR.items()}
        LINES = [(k, t) for k, t in LINES if k in keep]
    tag = '' if a.script == 'v2' else a.script + '-'
    out = os.path.abspath(a.out or os.path.join(HERE, '..', 'takes', f'sample-{tag}{a.pair}'))
    sess = os.path.join(out, 'session')
    os.makedirs(sess, exist_ok=True)

    # 1. 示范语音
    speech, words = array.array('h', [0] * (LEAD_MS * RATE // 1000)), []
    voice_env = None
    if a.voice:
        # 录制日的语音：整条原样用（开头的空白也留着），每句起止照旁边的 json，最后一句说完再留 TAIL_MS
        vj = json.load(open(os.path.splitext(a.voice)[0] + '.json'))
        at = {x['id']: x for x in vj['sentences']}
        speech = pcm(a.voice, RATE)
        for k, (line, text) in enumerate(LINES):
            x = at[line]
            if x['text'] != text:
                sys.exit(f'{line} 的台词和语音文件不一样：{x["text"]!r}')
            t0, dur = round(x['start'] * 1000), round((x['end'] - x['start']) * 1000) + 30   # +30：最后一个词的结束正好落在 end 上
            ws = text.split(' ')
            total = sum(len(w) + 1 for w in ws)
            acc = 0
            for j, w in enumerate(ws):
                st = t0 + dur * acc // total
                acc += len(w) + 1
                words.append({'line': k, 'text': (' ' if (k or j) else '') + w, 'start_ms': st, 'end_ms': t0 + dur * acc // total - 30})
        # 最后一句说完 0.25 秒以后（下一句开口前 0.2 秒以内）全是静音：没选的句子（比如 M4）一个音也不漏进来
        last = round(at[LINES[-1][0]]['end'] * 1000); later = [x['start'] for x in vj['sentences'] if x['start'] * 1000 > last]
        quiet = min(last + 250, round(later[0] * 1000) - 200) if later else last + 250
        end = last + TAIL_MS
        speech = speech[:quiet * RATE // 1000]
        speech.extend([0] * max(0, end * RATE // 1000 - len(speech)))
        ef = os.path.splitext(a.voice)[0] + '.envelope.json'
        if os.path.exists(ef):
            voice_env = json.load(open(ef)); hz = voice_env['hz']
            voice_env['values'] = [v if i < quiet * hz // 1000 else 0.0 for i, v in enumerate(voice_env['values'][:end * hz // 1000 + 1])]
        for who in sorted({x.get('who') for x in vj['sentences'] if x.get('who')}):      # 每个人一条（tts.py 出的），同样截掉没选的句子
            wf = f'{os.path.splitext(a.voice)[0]}.envelope-{who}.json'
            if os.path.exists(wf):
                we = json.load(open(wf)); hz = we['hz']
                we['values'] = [v if i < quiet * hz // 1000 else 0.0 for i, v in enumerate(we['values'][:end * hz // 1000 + 1])]
                os.makedirs(out, exist_ok=True)
                with open(os.path.join(out, f'envelope-{who}.json'), 'w') as f:
                    json.dump(we, f, separators=(',', ':'))
    else:
        with tempfile.TemporaryDirectory() as d:
            for k, (line, text) in enumerate(LINES):
                p = os.path.join(d, f'{line}.aiff')
                say(text, p)
                s = pcm(p, RATE)
                i0, i1 = voiced(s)
                s = s[i0:i1]
                t0 = len(speech) * 1000 // RATE
                dur = len(s) * 1000 // RATE
                speech.extend(s)
                speech.extend([0] * ((GAP_MS if k < len(LINES) - 1 else TAIL_MS) * RATE // 1000))
                # 词的起止：按字母数摊在这句的时长上（占位，粗略）
                ws = text.split(' ')
                total = sum(len(w) + 1 for w in ws)
                acc = 0
                for j, w in enumerate(ws):
                    st = t0 + dur * acc // total
                    acc += len(w) + 1
                    words.append({'line': k, 'text': (' ' if (k or j) else '') + w, 'start_ms': st, 'end_ms': t0 + dur * acc // total - 30})
    clean = os.path.join(out, os.path.basename(a.voice) if a.voice else 'M.wav')
    write_wav(clean, speech)
    mic = array.array('h', [0] * (SESSION_LEAD_MS * RATE // 1000)) + speech
    mic.extend([0] * (-len(mic) % CHUNK))              # 凑满整块
    write_wav(os.path.join(sess, 'mic.wav'), mic)
    mic_ms = len(mic) * 1000 // RATE

    # 2. session.jsonl，照 SessionRecorder.swift 一行一行写。
    #    这一条连接从 mic.wav 第 0 个采样开始发，所以 Soniox 的词时间（连接自己的钟）= 在 mic.wav 里的位置。
    for w in words:
        w['start_ms'] += SESSION_LEAD_MS; w['end_ms'] += SESSION_LEAD_MS
    line_end = {}
    for w in words:
        line_end[w['line']] = w['end_ms']
    jitter = lambda n: (n * 37) % 60                    # 网络抖动
    events = [(0.0, {'type': 'start', 't_ms': 0.0, 'wall': '2026-12-05T10:00:00.000+08:00'})]
    for k in range(len(mic) // CHUNK):
        t = CAPTURE_T0 + (k + 1) * CHUNK * 1000 / RATE + (0, 2, 5, 1, 3)[k % 5]   # 这块最后一个采样录下后稍晚到 App
        if k == 0:
            events.append((t, {'type': 'audio_first', 't_ms': t}))
        events.append((t, {'type': 'audio', 't_ms': t, 'sample': k * CHUNK, 'frames': CHUNK}))
    config = {'model': 'stt-rt-v5', 'audio_format': 'pcm_s16le', 'sample_rate': RATE, 'num_channels': 1,
              'language_hints': ['en'], 'enable_endpoint_detection': True, 'enable_language_identification': True,
              'translation': {'type': 'one_way', 'target_language': tgt}, 'context': {'terms': [x for x in a.terms.split(',') if x]}}
    events.append((STREAM_OPEN, {'type': 'stream_open', 't_ms': float(STREAM_OPEN), 'stream': 1, 'config': config}))
    events.append((STREAM_OPEN + .4, {'type': 'stream_audio', 't_ms': STREAM_OPEN + .4, 'stream': 1, 'stream_ms': 0.0, 'sample': 0}))

    tok = lambda w, final: {'text': w['text'], 'start_ms': w['start_ms'], 'end_ms': w['end_ms'], 'confidence': .97,
                            'is_final': final, 'language': 'en', 'translation_status': 'original'}
    finalized, tr_sent = set(), {}
    n = 0
    for pos in range(120, mic_ms + 600, 120):          # 每 120 毫秒的声音回一条结果
        new_final, live = [], []
        for i, w in enumerate(words):
            if i in finalized:
                continue
            if pos >= w['end_ms'] + FINAL or pos >= line_end[w['line']] + SENT_END:
                finalized.add(i); new_final.append(tok(w, True))
            elif pos >= w['end_ms'] + PARTIAL:
                live.append(tok(w, False))
        toks = new_final + live
        for k, e in line_end.items():                    # 翻译：整句定稿后分几块到，最后一块带 <end>
            parts = pieces(TR[tgt][k], 3)
            sent = tr_sent.get(k, 0)
            while sent < len(parts) and pos >= e + SENT_END + TRANSLATE + sent * PIECE:
                toks.append({'text': parts[sent], 'is_final': True, 'language': tgt, 'translation_status': 'translation',
                             'source_language': 'en'})
                sent += 1
                if sent == len(parts):
                    toks.append({'text': '<end>', 'is_final': True, 'translation_status': 'none'})
            tr_sent[k] = sent
        if toks:
            t = CAPTURE_T0 + pos + NET + jitter(n); n += 1
            events.append((t, {'type': 'message', 't_ms': float(t), 'stream': 1,
                               'response': {'tokens': toks, 'final_audio_proc_ms': pos, 'total_audio_proc_ms': pos}}))
    stop = CAPTURE_T0 + mic_ms + 40
    events.append((stop, {'type': 'stop', 't_ms': float(stop)}))
    events.append((stop + 300, {'type': 'message', 't_ms': float(stop + 300), 'stream': 1,
                                'response': {'tokens': [], 'finished': True, 'final_audio_proc_ms': mic_ms, 'total_audio_proc_ms': mic_ms}}))
    events.sort(key=lambda x: x[0])
    with open(os.path.join(sess, 'session.jsonl'), 'w', encoding='utf-8') as f:
        for _, o in events:
            f.write(json.dumps(o, ensure_ascii=False, sort_keys=True) + '\n')
    info = {'format': 'catchline-session-recording', 'version': 1, 'started_at': '2026-12-05T10:00:00.000+08:00',
            'clock': 't_ms = milliseconds since session start, monotonic host clock (DispatchTime.uptimeNanoseconds)',
            'audio': {'file': 'mic.wav', 'sample_rate': RATE, 'channels': 1, 'encoding': 'pcm_s16le',
                      'note': 'every chunk the app captured, in order, including silence it didn\'t stream'},
            'device_model': 'placeholder (sample_take.py)', 'system': None, 'app_version': None, 'app_build': None,
            'build_configuration': 'Debug', 'audio_file_input': None,
            'placeholder': True}   # 只有占位数据多这一个键，manifest.py 看到就标 meta.placeholder
    with open(os.path.join(sess, 'info.json'), 'w', encoding='utf-8') as f:
        json.dump(info, f, ensure_ascii=False, indent=2, sort_keys=True)

    # 3. envelope + manifest（offset 交给 align.py 比对，顺带检查它）
    with open(os.path.join(out, 'envelope.json'), 'w') as f:
        json.dump(voice_env or envelope(clean), f, separators=(',', ':'))
    subprocess.check_call([sys.executable, '-I', os.path.join(HERE, 'manifest.py'), sess, '--audio', clean,
                           '-o', os.path.join(out, 'manifest.json'), '--lines', ','.join(l for l, _ in LINES),
                           '--ui-lang', 'zh-Hans' if tgt == 'zh' else 'en', '--network', 'wifi',
                           '--placeholder', '--take', '1', '--takes', '1', '--rank', '1'])
    print(f'占位实录：{out}（真实 offset 是 {SESSION_LEAD_MS} 毫秒，和上面 align.py 比对出来的对一下）')


if __name__ == '__main__':
    main()
