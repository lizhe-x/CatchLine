"""把一次真机识别整理成片子和网页演示用的 manifest.json（格式见 assets/video/manifest-format.md）。

输入是 App 调试版「录下这次会话」存出来的文件夹（session.jsonl + mic.wav），加上干净的示范语音。
分行规则和 kit/replay.js 是同一套（照 App 的 Transcript），两边改一处要改另一处。

用法（仓库根目录）：
  python3 -I assets/video/tools/manifest.py 会话文件夹 --audio 示范语音.wav --out assets/video/takes/M-zh-03/manifest.json \
      [--offset-ms 1200 | 不写就用 align.py 自动比对 mic.wav] [--lines M1,M2,M3,M4,M5] \
      [--screen-dir screen --screen-fps 30 --screen-offset-ms 0] [--take 3 --takes 5 --rank 3] [--placeholder]
会顺带在终端打出每句三个延迟（第一个词、英文定稿、翻译落定），抄进 takes/<编号>/notes.md。
"""
import argparse, json, os, subprocess, sys, wave

HERE = os.path.dirname(os.path.abspath(__file__))
CONTROL = {'<end>', '<fin>'}


def target_text(segs, closed):
    if not any(s['translated'] for s in segs):
        return ''
    out = ''
    for s in segs:
        if s['translated'] and not s['text'] and not closed:
            break
        out += s['text']
    return out.lstrip()


class Transcript:
    """App 的 Transcript 的 Python 版，只留重放要用的部分。"""

    def __init__(self):
        self.rows, self.live_source, self.live_target = [], '', ''

    def _new(self):
        r = {'source': '', 'target': '', 'segments': [], 'has_t': False, 'closed': False, 't0': None, 't1': None}
        self.rows.append(r)
        return r

    def _fix(self, r):
        r['target'] = target_text(r['segments'], r['closed'])

    def apply(self, tokens):
        ls = lt = ''
        for tok in tokens:
            text = tok.get('text', '')
            if text in CONTROL:
                if text == '<end>' and self.rows and not self.rows[-1]['closed']:
                    self.rows[-1]['closed'] = True
                    self._fix(self.rows[-1])
                continue
            is_t = tok.get('translation_status') == 'translation'
            if not tok.get('is_final'):
                if is_t:
                    lt += text
                else:
                    ls += text
                continue
            if is_t:
                r = self.rows[-1] if self.rows else self._new()
                i = next((j for j, s in enumerate(r['segments']) if s['translated'] and not s['done']), None)
                if i is None:
                    r['segments'].append({'translated': True, 'text': text, 'done': False})
                else:
                    r['segments'][i]['text'] += text
                r['has_t'] = True
                self._fix(r)
            else:
                untranslated = tok.get('translation_status') == 'none'
                r = self.rows[-1] if self.rows else None
                if r is None or r['closed'] or (r['has_t'] and not untranslated):
                    r = self._new()
                segs = r['segments']
                if segs and segs[-1]['translated'] == (not untranslated):
                    if untranslated:
                        segs[-1]['text'] += text
                else:
                    segs.append({'translated': not untranslated, 'text': text if untranslated else '', 'done': False})
                r['source'] = r['source'] + text if r['source'] else text.lstrip()
                if r['t0'] is None and tok.get('start_ms') is not None:
                    r['t0'] = tok['start_ms']
                if tok.get('end_ms') is not None:
                    r['t1'] = tok['end_ms']
                self._fix(r)
        if self.rows:
            r = self.rows[-1]
            for j, s in enumerate(r['segments']):
                if s['translated'] and not s['done'] and s['text'] and any(n['translated'] for n in r['segments'][j + 1:]):
                    s['done'] = True
            self._fix(r)
        self.live_source, self.live_target = ls, lt

    def display(self):
        out = []
        n = len(self.rows)
        for i, r in enumerate(self.rows):
            here = i == n - 1 and not r['closed'] and not r['has_t']
            src = self.live_source if here else ''
            out.append({'src_final': r['source'], 'src_live': src if r['source'] else src.strip(),
                        'tgt_final': r['target'], 'tgt_live': self.live_target if here else '', 't0': r['t0'], 't1': r['t1']})
        last = self.rows[-1] if self.rows else None
        if (last and (last['closed'] or last['has_t']) and (self.live_source or self.live_target)) or (not last and self.live_source):
            out.append({'src_final': '', 'src_live': self.live_source.strip(), 'tgt_final': '', 'tgt_live': self.live_target, 't0': None, 't1': None})
        return out


def read_session(folder):
    head, msgs, ui = {}, [], []
    with open(os.path.join(folder, 'session.jsonl'), encoding='utf-8') as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            kind = o.get('type')
            if kind == 'start':
                head = o
            elif kind == 'result':
                if 'recv_ms' not in o or 'tokens' not in o:
                    sys.exit(f'session.jsonl 第 {n} 行：result 缺 recv_ms 或 tokens')
                msgs.append({'recv_ms': o['recv_ms'], 'tokens': o['tokens']})
            elif kind == 'ui':
                ui.append(o)
            elif kind == 'reconnect':
                sys.exit(f'session.jsonl 第 {n} 行：录制中途重连过，词的时间和 mic.wav 对不上，这一条作废重录（manifest-format.md 1.4）')
    if not head:
        sys.exit('session.jsonl 第一行应该是 {"type":"start",…}')
    msgs.sort(key=lambda m: m['recv_ms'])
    return head, msgs, ui


def sentences(msgs, labels):
    tr, out = Transcript(), []
    for m in msgs:
        tr.apply(m['tokens'])
        for k, row in enumerate(tr.display()):
            while len(out) <= k:
                out.append({'source_events': [], 'target_events': [], 't0': None, 't1': None})
            s = out[k]
            src, tgt = (row['src_final'], row['src_live']), (row['tgt_final'], row['tgt_live'])
            if (src[0] or src[1]) and (not s['source_events'] or (s['source_events'][-1]['final'], s['source_events'][-1]['live']) != src):
                s['source_events'].append({'ms': m['recv_ms'], 'final': src[0], 'live': src[1]})
            if (tgt[0] or tgt[1]) and (not s['target_events'] or (s['target_events'][-1]['final'], s['target_events'][-1]['live']) != tgt):
                s['target_events'].append({'ms': m['recv_ms'], 'final': tgt[0], 'live': tgt[1]})
            if row['t0'] is not None:
                s['t0'], s['t1'] = row['t0'], row['t1']
    res = []
    for k, s in enumerate(out):
        se, te = s['source_events'], s['target_events']
        if not se or s['t0'] is None:
            continue
        res.append({
            'line': labels[len(res)] if len(res) < len(labels) else None,
            'speech_start_ms': s['t0'], 'speech_end_ms': s['t1'],
            'first_word_ms': se[0]['ms'],
            'source_events': se,
            'source_final_ms': next((e['ms'] for e in reversed(se) if not e['live']), se[-1]['ms']),
            'target_events': te,
            'target_first_ms': te[0]['ms'] if te else None,
            'target_done_ms': te[-1]['ms'] if te else None,
            'source': se[-1]['final'] + se[-1]['live'],
            'target': (te[-1]['final'] + te[-1]['live']) if te else '',
        })
    return res


def first_word_end(msgs, sentence):
    """这句第一个词（不管定没定稿）在声音里说完的时刻：第一次出现在屏幕上那条结果里，这句的第一个原文词。"""
    for m in msgs:
        if m['recv_ms'] == sentence['first_word_ms']:
            for tok in m['tokens']:
                if tok.get('translation_status') != 'translation' and tok.get('text') not in CONTROL and tok.get('start_ms', -1) >= sentence['speech_start_ms'] - 50:
                    return tok.get('end_ms')
    return None


def wav_ms(path):
    with wave.open(path) as w:
        return round(w.getnframes() * 1000 / w.getframerate())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('--audio', required=True, help='干净的示范语音（片子音轨、网页演示播的那一个）')
    ap.add_argument('--out', required=True)
    ap.add_argument('--offset-ms', type=int, help='示范语音的第 0 毫秒在会话的钟里是第几毫秒；不写就跑 align.py 比对 mic.wav')
    ap.add_argument('--lines', default='M1,M2,M3,M4,M5')
    ap.add_argument('--envelope', default='envelope.json')
    ap.add_argument('--screen-dir')
    ap.add_argument('--screen-fps', type=float, default=30)
    ap.add_argument('--screen-offset-ms', type=int, default=0, help='录屏第 0 帧在会话的钟里是第几毫秒')
    ap.add_argument('--display-lag-ms', type=int, default=0, help='录屏上比 recv_ms 晚多少（第 5 步核对出来的，网页演示用）')
    ap.add_argument('--take', type=int)
    ap.add_argument('--takes', type=int)
    ap.add_argument('--rank', type=int)
    ap.add_argument('--placeholder', action='store_true', help='造出来的数据：片子每一帧都写「占位，非真实速度」')
    a = ap.parse_args()

    head, msgs, ui = read_session(a.folder)
    offset = a.offset_ms
    if offset is None:
        mic = os.path.join(a.folder, head.get('audio', {}).get('file', 'mic.wav'))
        offset = int(subprocess.check_output([sys.executable, '-I', os.path.join(HERE, 'align.py'), mic, a.audio]).decode().split()[0])
    out_dir = os.path.dirname(os.path.abspath(a.out))
    sents = sentences(msgs, [x for x in a.lines.split(',') if x])
    for s in sents:
        fwe = first_word_end(msgs, s)
        s['latency_ms'] = {
            'first_word': s['first_word_ms'] - fwe if fwe is not None else None,
            'source_final': s['source_final_ms'] - s['speech_end_ms'],
            'target_done': (s['target_done_ms'] - s['speech_end_ms']) if s['target_done_ms'] is not None else None,
        }
    meta = {k: head.get(k) for k in ('started_at', 'device', 'ios', 'app_version', 'app_build', 'network', 'source_lang', 'target_lang', 'ui_lang', 'keywords')}
    meta.update({'take': a.take, 'takes': a.takes, 'rank': a.rank, 'placeholder': bool(a.placeholder or head.get('placeholder'))})
    man = {
        'version': 1,
        'meta': meta,
        'audio': {'file': os.path.relpath(os.path.abspath(a.audio), out_dir), 'offset_ms': offset, 'duration_ms': wav_ms(a.audio), 'envelope': a.envelope},
        'messages': msgs,
        'sentences': sents,
    }
    if a.screen_dir:
        n = len([f for f in os.listdir(os.path.join(out_dir, a.screen_dir)) if f.endswith('.jpg')])
        man['screen'] = {'dir': a.screen_dir, 'fps': a.screen_fps, 'offset_ms': a.screen_offset_ms, 'frames': n, 'pattern': 'f%05d.jpg'}
    if a.display_lag_ms:
        man['display_lag_ms'] = a.display_lag_ms
    if ui:
        man['ui'] = ui
    os.makedirs(out_dir, exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, separators=(',', ':'))
    print(f'{a.out}：{len(msgs)} 条结果，{len(sents)} 句，示范语音从会话第 {offset} 毫秒开始')
    for s in sents:
        L = s['latency_ms']
        print(f"  {s['line'] or '-'}  第一个词 {L['first_word']} ms · 英文定稿 {L['source_final']} ms · 翻译落定 {L['target_done']} ms  | {s['source']} / {s['target']}")


if __name__ == '__main__':
    main()
