"""造一份占位的「实录」，在真机录制之前先把整条流程跑通、给负责人看节奏和样子。

**全是造出来的，不能拿去发布**：示范语音是 macOS 自带的 say 念的，识别结果和翻译是这个脚本按假设的延迟编的，
manifest 里 meta.placeholder = true，片子每一帧角上都会写「占位，非真实速度」。

做的事和真机那条路一样，方便顺带检查 manifest.py、align.py、envelope.py：
  1. say 念 M1～M5，拼成示范语音 M.wav（句间停顿 1.3 秒）；
  2. 造 App 调试版会存出来的文件夹：mic.wav（会话开头先空 1.2 秒再放示范语音）+ session.jsonl（照 manifest-format.md 第 1 节）；
  3. 跑 envelope.py、manifest.py（offset 让 align.py 自己比对出来）。

用法：python3 -I assets/video/tools/sample_take.py [--pair en-zh|en-es] [--out assets/video/takes/sample-en-zh]
"""
import argparse, json, os, subprocess, sys, tempfile, wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from envelope import pcm, envelope  # noqa: E402

LINES = [
    ('M1', "Morning, everyone. Let's start with the launch date."),
    ('M2', "We're moving it from Friday to next Wednesday."),
    ('M3', 'Lin, can your team finish testing by Monday?'),
    ('M4', "If not, tell me today and we'll adjust the plan."),
    ('M5', 'One more thing: the Atlas dashboard ships with this release.'),
]
# 占位译文（我们自己写的，不是 App 出的）
TR = {
    'zh': ['大家早上好。我们先说上线日期。', '我们把它从周五改到下周三。', 'Lin，你们团队周一前能测完吗？',
           '如果不行，今天告诉我，我们来调整计划。', '还有一件事：Atlas 仪表盘会随这个版本一起发布。'],
    'es': ['Buenos días a todos. Empecemos con la fecha de lanzamiento.', 'La vamos a mover del viernes al próximo miércoles.',
           'Lin, ¿tu equipo puede terminar las pruebas para el lunes?', 'Si no, avísame hoy y ajustamos el plan.',
           'Una cosa más: el panel de Atlas sale con esta versión.'],
}
RATE = 16000
LEAD_MS, GAP_MS, TAIL_MS, SESSION_LEAD_MS = 700, 1300, 1500, 1200
# 假设的延迟（毫秒），只为了占位片看起来像回事，不是测出来的
NET, PARTIAL, FINAL, SENT_END, TRANSLATE = 220, 160, 650, 420, 520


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


def chunks(text, n):
    """把译文切成几块，模拟翻译一块块到。"""
    k = max(1, len(text) // n)
    return [text[i:i + k] for i in range(0, len(text), k)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pair', default='en-zh', choices=['en-zh', 'en-es'])
    ap.add_argument('--out')
    a = ap.parse_args()
    tgt = a.pair.split('-')[1]
    out = os.path.abspath(a.out or os.path.join(HERE, '..', 'takes', f'sample-{a.pair}'))
    sess = os.path.join(out, 'session')
    os.makedirs(sess, exist_ok=True)

    # 1. 示范语音
    import array
    speech, words = array.array('h', [0] * (LEAD_MS * RATE // 1000)), []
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
                words.append({'line': k, 'text': (' ' if (k or j) else '') + w, 'start_ms': st, 'end_ms': t0 + dur * acc // total - 30, 'last': j == len(ws) - 1})
    clean = os.path.join(out, 'M.wav')
    write_wav(clean, speech)
    mic = array.array('h', [0] * (SESSION_LEAD_MS * RATE // 1000)) + speech
    write_wav(os.path.join(sess, 'mic.wav'), mic)

    # 2. 识别结果：每 120 毫秒的声音发回来一条（recv = 声音位置 + 网络）
    for w in words:
        w['start_ms'] += SESSION_LEAD_MS; w['end_ms'] += SESSION_LEAD_MS
    line_end = {}
    for w in words:
        line_end[w['line']] = w['end_ms']
    tok = lambda w, final: {'text': w['text'], 'start_ms': w['start_ms'], 'end_ms': w['end_ms'], 'confidence': .97, 'is_final': final, 'language': 'en', 'translation_status': 'original'}
    finalized, sent_tr, lines_out = set(), set(), []
    total_ms = len(mic) * 1000 // RATE
    for pos in range(120, total_ms + 120, 120):
        new_final, live = [], []
        for i, w in enumerate(words):
            if i in finalized:
                continue
            end_of_line = pos >= line_end[w['line']] + SENT_END
            if pos >= w['end_ms'] + FINAL or end_of_line:
                finalized.add(i); new_final.append(tok(w, True))
            elif pos >= w['end_ms'] + PARTIAL:
                live.append(tok(w, False))
        toks = new_final + live
        for k, e in line_end.items():
            if k not in sent_tr and pos >= e + SENT_END + TRANSLATE:
                sent_tr.add(k)
                parts = chunks(TR[tgt][k], 3)
                for j, c in enumerate(parts):
                    toks.append({'text': c, 'is_final': True, 'language': tgt, 'translation_status': 'translation'})
                toks.append({'text': '<end>', 'is_final': True})
        if toks:
            jitter = (pos * 37) % 60
            lines_out.append({'type': 'result', 'recv_ms': pos + NET + jitter, 'tokens': toks})
    head = {'type': 'start', 'version': 1, 'placeholder': True, 'started_at': '2026-12-05T00:00:00Z', 'device': 'placeholder', 'ios': None,
            'app_version': None, 'app_build': None, 'network': None, 'source_lang': 'en', 'target_lang': tgt,
            'ui_lang': 'zh-Hans' if tgt == 'zh' else 'en', 'keywords': ['Atlas', 'Lin'],
            'audio': {'file': 'mic.wav', 'sample_rate': RATE, 'channels': 1, 'format': 'pcm_s16le'}}
    with open(os.path.join(sess, 'session.jsonl'), 'w', encoding='utf-8') as f:
        for o in [head] + lines_out:
            f.write(json.dumps(o, ensure_ascii=False) + '\n')

    # 3. envelope + manifest（offset 交给 align.py 比对，顺带检查它）
    with open(os.path.join(out, 'envelope.json'), 'w') as f:
        json.dump(envelope(clean), f, separators=(',', ':'))
    subprocess.check_call([sys.executable, '-I', os.path.join(HERE, 'manifest.py'), sess, '--audio', clean,
                           '--out', os.path.join(out, 'manifest.json'), '--placeholder', '--take', '1', '--takes', '1', '--rank', '1'])
    print(f'占位实录：{out}（真实 offset 是 {SESSION_LEAD_MS} 毫秒，和上面 align.py 比对出来的对一下）')


if __name__ == '__main__':
    main()
