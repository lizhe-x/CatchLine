"""把几个三维镜头背靠背接起来，叠上二维的字（T 字、角标 K、Lin 的对话气泡），配上示范语音，出一条小样
（照 CouchShip team/tools/cut.py，简化：还没有时间条、片尾，也还不会一个镜头只取一段——preview.sh 渲的时候就只渲要的那段）。

    python3 -I 3d/tools/cut.py --shots out/3d/draft --order m_open,m_talk,m_turn --start 2.200 \
        --take takes/sample-v4-en-zh --voice voice/M.wav [--cues out/3d/draft/cues.json --text zh] \
        [--label out/3d/draft/label/000000.png] --out out/3d/draft/meeting-draft-2.mp4

--start：第一个镜头第一格在会话的钟上是第几秒（preview.sh 从 run.py --need-frames 拿）。镜头之间没有空档、会话的钟一直往前走，
所以语音只要整体挪一下：它在会话的钟上从 manifest 的 audio.offset_ms 开始。语音用录制日的原文件（不是 take 里 16 kHz 的那份），
只放 take 里有的几句，最后一句说完 0.5 秒以后静音（A 版不用 M4）。路径相对 assets/video/。
--cues：run.py --cues 打出来的时刻（bl/meet.py 的 CUES，会话的毫秒；m_turn 的 mouth = Lin 的嘴在画面里的位置）。
  给了就按第四版 4.5 排字：T1 在全景；T2 从开始推到 s2；T3 从 e2 到 s3+0.5；T4 从 e3+0.3 到开始拉；角标 K 在 m_talk 整段（手机屏幕在画面里）；
  T8 和 L1 的气泡在 m_turn（气泡从 L1 开口到镜头结束，字按 L1 的起止平均一个词一个词出）。
  用 3d/tools/overlay.html（透明底）逐格截图，再叠上去。
"""
import argparse, glob, json, os, shutil, subprocess, urllib.parse

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))      # assets/video
FF = ['ffmpeg', '-v', 'error', '-y']


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).decode())


def overlay_cues(c, start, total):
    """第四版 4.5 的字，换成片子的秒"""
    f = lambda ms: round(ms / 1000 - start, 3)
    s, e = c['s'], c['e']
    return [
        {'k': 't', 'id': 't1', 't0': 0, 't1': f(c['talk0'])},
        {'k': 't', 'id': 't2', 't0': f(c['push']), 't1': f(s[1])},
        {'k': 't', 'id': 't3', 't0': f(e[1]), 't1': f(s[2] + 500)},
        {'k': 't', 'id': 't4', 't0': f(e[2] + 300), 't1': f(c['pull'])},
        {'k': 'k', 't0': f(c['talk0']), 't1': f(c['turn0'])},
        {'k': 't', 'id': 't8', 't0': f(c['turn0']), 't1': round(total, 3)},
        {'k': 'bub', 'words': c['l1'].split(), 't0': f(s[3]), 't1': f(e[3]), 't2': round(total, 3), 'x': c['mouth'][0], 'y': c['mouth'][1]},
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shots', required=True); ap.add_argument('--order', required=True); ap.add_argument('--start', type=float, required=True)
    ap.add_argument('--take', required=True); ap.add_argument('--voice', required=True); ap.add_argument('--label'); ap.add_argument('--out', required=True)
    ap.add_argument('--cues'); ap.add_argument('--text', default='zh'); ap.add_argument('--fps', type=int, default=30)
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
    quiet = min(last + .5, later[0] - .2) if later else last + .5
    delay = man['audio']['offset_ms'] - a.start * 1000         # 语音第 0 秒在片子的第几毫秒
    ins = []; fl = []
    for s in shots: ins += ['-i', s]
    n = len(shots)
    fl.append(''.join(f'[{i}:v]' for i in range(n)) + f'concat=n={n}:v=1[base]'); v = '[base]'
    W, H = map(int, subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', shots[0]]).decode().strip().split(','))
    if a.cues:
        cues = overlay_cues(json.load(open(P(a.cues))), a.start, total)
        odir = P(os.path.join(a.shots, 'overlay')); shutil.rmtree(odir, ignore_errors=True)
        times = ','.join(f'{i / a.fps:.4f}' for i in range(round(total * a.fps)))
        url = '3d/tools/overlay.html?' + urllib.parse.urlencode({'cues': json.dumps(cues, separators=(',', ':')), 'text': a.text})
        subprocess.run(['node', P('3d/tools/screens.mjs'), url, os.path.relpath(odir, ROOT), str(W), str(H), '1', times], check=True, stdout=subprocess.DEVNULL)
        ins += ['-framerate', str(a.fps), '-pattern_type', 'glob', '-i', os.path.join(odir, '*.png')]
        fl.append(f'{v}[{n}:v]overlay=0:0:eof_action=pass[ov]'); v = '[ov]'; n += 1
        with open(os.path.join(odir, 'cues.json'), 'w') as fo: json.dump(cues, fo, ensure_ascii=False, indent=1)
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
