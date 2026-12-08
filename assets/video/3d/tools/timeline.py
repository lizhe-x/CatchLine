"""算片子里跟着实录走的时刻，写进 3d/timeline.json（剧本第四版 4.2、第 10 节；第五版第 4 节）。进 git，定下来以后是死数。

    python3 -I 3d/tools/timeline.py --take takes/<主版英→中开会那条> [--voice voice/M.wav]
    python3 -I 3d/tools/timeline.py --scene restaurant --take takes/<主版中文面对面那条 F-zh> --voice voice/F-zh.wav
    （--if-missing：timeline.json 里已经有这个场景就不动，preview.sh 用）

开会：PULL = d(M3) + 0.6（M3 的翻译落定后 0.6 秒开始拉镜头；第五版去掉了 M1）。秒数记在语音文件的钟上（WAV 第 0 秒 = a），所有语言一样；
三维镜头（bl/meet.py）用的时候再加上那条实录的 audio.offset_ms 换到会话的钟上。
餐厅（第五版面对面）：PULL = d(R2) + 0.6（R2 的翻译落定后 0.6 秒）；另记 speak_start、speak_end（手机开始读、读完，
r_talk 让给 r_say 的那一段）：实录的 manifest.ui 有就用它（tools/cue.py inject 写的），没有就用语音 json 的 cues。别的语言不许跑这个改 PULL，拿 check_take.py（还没写）去核。
现在只有占位实录（sample_take.py 编的延迟，d ≈ e + 1.3），所以 placeholder = true：录制日选定主版那条以后要重跑一次。
"""
import argparse, json, os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))      # assets/video
OUT = os.path.join(ROOT, '3d', 'timeline.json')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--take', required=True); ap.add_argument('--voice', default='voice/M.wav')
    ap.add_argument('--scene', default='meeting', choices=['meeting', 'restaurant']); ap.add_argument('--if-missing', action='store_true')
    a = ap.parse_args()
    tl = json.load(open(OUT)) if os.path.exists(OUT) else {}
    if a.if_missing and a.scene in tl:
        return
    ids = ('M2', 'M3') if a.scene == 'meeting' else ('R1', 'R2')
    man = json.load(open(os.path.join(ROOT, a.take, 'manifest.json')))
    off = man['audio']['offset_ms']
    by = {s.get('line'): s for s in man['sentences'] if s.get('line')}
    d = [round((by[k]['target_done_ms'] - off) / 1000, 3) for k in ids]
    tl[a.scene] = {
        'voice': a.voice, 'clock': '秒，语音文件的钟（WAV 第 0 秒 = a）',
        'pull': round(d[-1] + .6, 3), 'rule': 'PULL = d(M3) + 0.6' if a.scene == 'meeting' else 'PULL = d(R2) + 0.6',
        'd': d, 'from_take': a.take, 'placeholder': bool(man['meta'].get('placeholder')),
    }
    if a.scene == 'restaurant':
        ev = {e['t']: e['ms'] for e in (man.get('ui') or {}).get('events', [])}
        cues = json.load(open(os.path.join(ROOT, os.path.splitext(a.voice)[0] + '.json'))).get('cues', {})
        for k in ('speak_start', 'speak_end'):
            tl[a.scene][k] = round((ev[k] - off) / 1000, 3) if k in ev else cues[k]
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(tl, f, ensure_ascii=False, indent=1); f.write('\n')
    x = tl[a.scene]
    print(f'{OUT}：{"开会" if a.scene == "meeting" else "餐厅"} PULL = {x["pull"]} 秒（{x["rule"]}，d = {d}，{a.take}{"，占位" if x["placeholder"] else ""}）')


if __name__ == '__main__':
    main()
