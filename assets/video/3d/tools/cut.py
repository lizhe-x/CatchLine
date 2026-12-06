"""把几个三维镜头背靠背接起来，配上示范语音，出一条小样（照 CouchShip team/tools/cut.py，简化：不叠时间条、字幕、片尾）。

    python3 -I 3d/tools/cut.py --shots out/3d/draft --order m_open,m_talk,m_turn --start 0.600 \
        --take takes/sample-v3-en-zh-kiara --voice voice/M-kiara.wav [--label out/3d/draft/label.png] --out out/3d/draft/meeting-draft.mp4

--start：第一个镜头第一格在会话的钟上是第几秒（preview.sh 从 run.py --need-frames 拿）。镜头之间没有空档、会话的钟一直往前走，
所以语音只要整体挪一下：它在会话的钟上从 manifest 的 audio.offset_ms 开始。语音用录制日的原文件（不是 take 里 16 kHz 的那份），
只放 take 里有的几句，最后一句说完 0.25 秒以后静音（A 版不用 M4）。路径相对 assets/video/。
"""
import argparse, json, os, subprocess

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))      # assets/video
FF = ['ffmpeg', '-v', 'error', '-y']


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shots', required=True); ap.add_argument('--order', required=True); ap.add_argument('--start', type=float, required=True)
    ap.add_argument('--take', required=True); ap.add_argument('--voice', required=True); ap.add_argument('--label'); ap.add_argument('--out', required=True)
    ap.add_argument('--crf', default='20')
    a = ap.parse_args()
    P = lambda p: os.path.join(ROOT, p)
    shots = [P(os.path.join(a.shots, s + '.mp4')) for s in a.order.split(',')]
    total = sum(dur(s) for s in shots)
    man = json.load(open(P(os.path.join(a.take, 'manifest.json'))))
    vj = json.load(open(os.path.splitext(P(a.voice))[0] + '.json'))
    used = [s['line'] for s in man['sentences'] if s.get('line')]
    at = {x['id']: x for x in vj['sentences']}
    last = max(at[i]['end'] for i in used); later = [x['start'] for x in vj['sentences'] if x['start'] > last]
    quiet = min(last + .25, later[0] - .2) if later else last + .25
    delay = man['audio']['offset_ms'] - a.start * 1000         # 语音第 0 秒在片子的第几毫秒
    ins = []; fl = []
    for s in shots: ins += ['-i', s]
    n = len(shots)
    fl.append(''.join(f'[{i}:v]' for i in range(n)) + f'concat=n={n}:v=1[base]'); v = '[base]'
    if a.label:
        ins += ['-i', P(a.label)]; fl.append(f'{v}[{n}:v]overlay=14:14[lab]'); v = '[lab]'; n += 1
    fl.append(f'{v}format=yuv420p[vout]')
    ins += ['-i', P(a.voice)]
    fl.append(f'[{n}:a]atrim=0:{quiet:.3f},afade=t=out:st={quiet - .08:.3f}:d=0.08,adelay={max(0, round(delay))}:all=1,apad[aout]')
    out = P(a.out); os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(FF + ins + ['-filter_complex', ';'.join(fl), '-map', '[vout]', '-map', '[aout]', '-t', f'{total:.3f}',
                               '-c:v', 'libx264', '-preset', 'medium', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                               '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-movflags', '+faststart', out], check=True)
    t = 0
    for s in shots:
        d = dur(s); print(f'  {os.path.basename(s):12s} {t:6.2f}–{t + d:6.2f}  ({d:.2f} 秒)'); t += d
    print(f'{a.out}：{total:.2f} 秒，语音从 {delay / 1000:.2f} 秒开始（{", ".join(used)}），{os.path.getsize(out) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
