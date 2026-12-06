"""把一段（开会或餐厅）的几个三维镜头背靠背接起来，叠上二维的字（T 字、角标 K、Lin 的对话气泡），配上示范语音，出一条小样
（照 CouchShip team/tools/cut.py，简化：还没有时间条，也还不会一个镜头只取一段——preview.sh 渲的时候就只渲要的那段；
两段和片尾接成整条 A 版在 preview.sh a 里做）。

    python3 -I 3d/tools/cut.py --shots out/3d/draft --order m_open,m_talk,m_turn --start 2.200 \
        --take takes/sample-v4-en-zh --voice voice/M.wav [--cues out/3d/draft/cues.json --text zh] \
        [--label out/3d/draft/label/000000.png] --out out/3d/draft/meeting-draft-2.mp4

--shots：镜头在哪个文件夹；可以给几个，冒号隔开，按先后找（各语言版：手机看得清的 m_talk、r_talk 在那种实录自己的文件夹，
  别的镜头共用主版的，preview.sh 给的是 out/3d/draft/en-es:out/3d/draft）。叠加层的逐格图存在第一个文件夹里。
--text zh|es|en：画面上的字用哪一份（kit/text.js 的 TEXT_V4）。
--start：第一个镜头第一格在会话的钟上是第几秒（preview.sh 从 run.py --need-frames 拿）。镜头之间没有空档、会话的钟一直往前走，
所以语音只要整体挪一下：它在会话的钟上从 manifest 的 audio.offset_ms 开始。语音用录制日的原文件（不是 take 里 16 kHz 的那份），
只放 take 里有的几句，最后一句说完 0.5 秒以后静音（A 版不用 M4）。路径相对 assets/video/。
--cues：run.py --cues 打出来的时刻（bl/meet.py 或 bl/dine.py 的 CUES，会话的毫秒；m_turn、r_reply 的 mouth、face_front、head_top =
  Lin 的嘴、脸前面、头顶在画面里的位置）。给了就按第四版 4.5 排字（--scene 选哪一段）：
  开会：T1 在全景；T2 从开始推到 s2；T3 从 e2 到 s3+0.5；T4 从 e3+0.3 到开始拉；T8 和 L1 的气泡在 m_turn（气泡从 L1 开口到镜头结束，
        字按 L1 的起止平均一个词一个词出）；角标 K 在 m_talk 整段（手机屏幕在画面里）。
  餐厅：T5 在全景；T6 从推到手机上（推完）到开始拉；T7 和 L2 的气泡在 r_reply；角标 K 在 r_talk 整段。
  角标 K「真机实录，未加速」只在真机实录时出：占位实录（manifest 的 meta.placeholder）不出。
  用 3d/tools/overlay.html（透明底）逐格截图，再叠上去。
--audio-end：语音放到哪一句说完后 0.5 秒（默认这条实录里最后一句），之后静音。
--audio-wav：另外把同一条声音（同样的裁剪、淡出、挪位、补静音，长度和画面一样）存一份无损 wav，
  给 preview.sh 的 AUDIO=1 接整条有声版用（免得从 AAC 再压一遍）。
"""
import argparse, glob, json, os, shutil, subprocess, sys, urllib.parse

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))      # assets/video
FF = ['ffmpeg', '-v', 'error', '-y']


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).decode())


def overlay_cues(c, start, total, scene='meeting', real=False):
    """第四版 4.5 的字，换成片子的秒。real：真机实录（不是占位）才出角标 K"""
    f = lambda ms: round(ms / 1000 - start, 3)
    s, e = c['s'], c['e']
    bub = lambda i, text: {'k': 'bub', 'words': text.split(), 't0': f(s[i]), 't1': f(e[i]), 't2': round(total, 3),
                               'mouth': c['mouth'], 'face': c['face_front'], 'top': c['head_top'], 'mode': c.get('bubble', 'side')}
    if scene == 'restaurant':
        out = [
            {'k': 't', 'id': 't5', 't0': 0, 't1': f(c['talk0'])},
            {'k': 't', 'id': 't6', 't0': f(c['push'] + 900), 't1': f(c['pull'])},
            {'k': 'k', 't0': f(c['talk0']), 't1': f(c['reply0'])},
            {'k': 't', 'id': 't7', 't0': f(c['reply0']), 't1': round(total, 3)},
            bub(2, c['l2']),
        ]
    else:
        out = [
            {'k': 't', 'id': 't1', 't0': 0, 't1': f(c['talk0'])},
            {'k': 't', 'id': 't2', 't0': f(c['push']), 't1': f(s[1])},
            {'k': 't', 'id': 't3', 't0': f(e[1]), 't1': f(s[2] + 500)},
            {'k': 't', 'id': 't4', 't0': f(e[2] + 300), 't1': f(c['pull'])},
            {'k': 'k', 't0': f(c['talk0']), 't1': f(c['turn0'])},
            {'k': 't', 'id': 't8', 't0': f(c['turn0']), 't1': round(total, 3)},
            bub(3, c['l1']),
        ]
    return [x for x in out if x['k'] != 'k' or real]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shots', required=True); ap.add_argument('--order', required=True); ap.add_argument('--start', type=float, required=True)
    ap.add_argument('--take', required=True); ap.add_argument('--voice', required=True); ap.add_argument('--label'); ap.add_argument('--out', required=True)
    ap.add_argument('--cues'); ap.add_argument('--text', default='zh', choices=['zh', 'es', 'en']); ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--crf', default='20'); ap.add_argument('--scene', default='meeting', choices=['meeting', 'restaurant'])
    ap.add_argument('--audio-end', help='语音放到这一句说完后 0.5 秒（句子编号，如 L2），默认实录里最后一句')
    ap.add_argument('--audio-wav', help='同一条声音另存一份无损 wav（48 kHz 单声道，长度和画面一样）')
    a = ap.parse_args()
    P = lambda p: os.path.join(ROOT, p)
    dirs = a.shots.split(':')
    find = lambda s: next((p for p in (P(os.path.join(d, s + '.mp4')) for d in dirs) if os.path.exists(p)), None) or sys.exit(f'找不到镜头 {s}.mp4（在 {a.shots}）')
    shots = [find(s) for s in a.order.split(',')]
    total = sum(dur(s) for s in shots)
    man = json.load(open(P(os.path.join(a.take, 'manifest.json'))))
    vj = json.load(open(os.path.splitext(P(a.voice))[0] + '.json'))
    used = [s['line'] for s in man['sentences'] if s.get('line')]
    at = {x['id']: x for x in vj['sentences']}
    last = at[a.audio_end]['end'] if a.audio_end else max(at[i]['end'] for i in used); later = [x['start'] for x in vj['sentences'] if x['start'] > last]
    quiet = min(last + .5, later[0] - .2) if later else last + .5
    delay = man['audio']['offset_ms'] - a.start * 1000         # 语音第 0 秒在片子的第几毫秒
    ins = []; fl = []
    for s in shots: ins += ['-i', s]
    n = len(shots)
    fl.append(''.join(f'[{i}:v]' for i in range(n)) + f'concat=n={n}:v=1[base]'); v = '[base]'
    W, H = map(int, subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', shots[0]]).decode().strip().split(','))
    if a.cues:
        cues = overlay_cues(json.load(open(P(a.cues))), a.start, total, a.scene, real=not man['meta'].get('placeholder'))
        odir = P(os.path.join(dirs[0], 'overlay-' + a.scene + ('' if a.text == 'zh' else '-' + a.text))); shutil.rmtree(odir, ignore_errors=True)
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
    achain = f'atrim=0:{quiet:.3f},afade=t=out:st={quiet - .08:.3f}:d=0.08,adelay={max(0, round(delay))}:all=1,apad'
    fl.append(f'[{n}:a]{achain}[aout]')
    out = P(a.out); os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(FF + ins + ['-filter_complex', ';'.join(fl), '-map', '[vout]', '-map', '[aout]', '-t', f'{total:.3f}',
                               '-c:v', 'libx264', '-preset', 'medium', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                               '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-movflags', '+faststart', out], check=True)
    if a.audio_wav:
        subprocess.run(FF + ['-i', P(a.voice), '-af', achain, '-t', f'{total:.3f}', '-ar', '48000', '-ac', '1', '-c:a', 'pcm_s16le', P(a.audio_wav)], check=True)
    t = 0
    for s in shots:
        d = dur(s); print(f'  {os.path.basename(s):12s} {t:6.2f}–{t + d:6.2f}  ({d:.2f} 秒)'); t += d
    print(f'{a.out}：{total:.2f} 秒，语音从 {delay / 1000:.2f} 秒开始（{", ".join(used)}），{os.path.getsize(out) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
