"""算片子里唯一跟着实录走的时刻 PULL，写进 3d/timeline.json（剧本第四版 4.2、第 10 节）。进 git，定下来以后是死数。

    python3 -I 3d/tools/timeline.py --take takes/<主版英→中那条> [--voice voice/M.wav]

开会：PULL = d3 + 0.6（M3 的翻译落定后 0.6 秒开始拉镜头）。秒数记在语音文件的钟上（WAV 第 0 秒 = a），所有语言一样；
三维镜头（bl/meet.py）用的时候再加上那条实录的 audio.offset_ms 换到会话的钟上。
餐厅（PULL = d2 + 0.6）等餐厅的镜头做了再加。别的语言不许跑这个改 PULL，拿 check_take.py（还没写）去核。
现在只有占位实录（sample_take.py 编的延迟，d ≈ e + 1.3），所以 placeholder = true：录制日选定主版那条以后要重跑一次。
"""
import argparse, json, os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))      # assets/video
OUT = os.path.join(ROOT, '3d', 'timeline.json')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--take', required=True); ap.add_argument('--voice', default='voice/M.wav')
    a = ap.parse_args()
    man = json.load(open(os.path.join(ROOT, a.take, 'manifest.json')))
    off = man['audio']['offset_ms']
    by = {s.get('line'): s for s in man['sentences'] if s.get('line')}
    d = [round((by[k]['target_done_ms'] - off) / 1000, 3) for k in ('M1', 'M2', 'M3')]
    tl = json.load(open(OUT)) if os.path.exists(OUT) else {}
    tl['meeting'] = {
        'voice': a.voice, 'clock': '秒，语音文件的钟（WAV 第 0 秒 = a）',
        'pull': round(d[2] + .6, 3), 'rule': 'PULL = d3 + 0.6',
        'd': d, 'from_take': a.take, 'placeholder': bool(man['meta'].get('placeholder')),
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(tl, f, ensure_ascii=False, indent=1); f.write('\n')
    print(f'{OUT}：开会 PULL = {tl["meeting"]["pull"]} 秒（d3 = {d[2]}，{a.take}{"，占位" if tl["meeting"]["placeholder"] else ""}）')


if __name__ == '__main__':
    main()
