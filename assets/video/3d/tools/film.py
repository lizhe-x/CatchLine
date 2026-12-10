"""宣传片定稿（2026-12-10 的 8 句旁白，中文、英语、西语）：镜头用第五版 B 版渲好的干净镜头，一格都不重渲；换的是旁白、画面上的大字、语言卡片和片尾。

    python3 -I 3d/tools/film.py zh|es|en [--size 1280x720] [--shots-root out/3d/clean] [--out out/3d/narr/film-zh.mp4] [--crf 22]

和 b.sh 的不同：整条片子的叠字只排一次（overlay.html，时间都是片子的秒），旁白大字跨得过镜头的切口。
  旁白念什么画面就写什么（narration.json，一字不差），一次只出一句；没有旁白的 A3（「手机不出声…」）、A6（「iPhone 用对方的语言读出来。」）
  和两种气泡照留；第五版的 T1～T7、T10 不再出。语言卡片、片尾的字就是最后两句旁白。片尾不写免费额度。
左 40%、从上往下 55%～80% 那一块不放字、不放手机屏幕：首页的「开声音」按钮压在那里。
时间从实录的 cues 算，旁白每句有固定的空档（narration.json 的 max）：长了就报错，不许压到角色说话。
镜头：<root>/b/r_open、r_reply（B 版的长镜头，所有语言共用），英语版手机看得清的在 <root>/en/，别的在 <root>/。
声音：对白 = B0 静音 + meeting-draft-5-<语言>.wav + b/<语言>/restaurant-b.wav（b.sh 出的，没有旁白），旁白调到比对白低 1 dB，整条 -16 LUFS。
同时写 srt 用的时刻：<out>.json（每句旁白、对白的起止）。
"""
import argparse, json, math, os, shutil, subprocess, urllib.parse

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
FF = ['ffmpeg', '-v', 'error', '-y']
BT709 = ['-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709']
P = lambda *p: os.path.join(ROOT, *p)
J = lambda *p: json.load(open(P(*p), encoding='utf-8'))
B0, OPEN_T0, FPS = 3.0, -.6, 30


def run(c): subprocess.run(c, check=True)
def dur(p): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))
def up(s): return math.ceil(s * FPS - 1e-6) / FPS


def loud(p):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    v = [x for x in e.splitlines() if x.strip().startswith('I:')]
    return float(v[-1].split()[1])


def shots(url, out, size, times, scale=None):
    shutil.rmtree(out, ignore_errors=True)
    w, h = size
    a = [str(w), str(h), '1'] if scale is None else ['1920', '1080', str(scale)]
    subprocess.run(['node', P('3d/tools/screens.mjs'), url, os.path.relpath(out, ROOT), *a, ','.join(f'{t:.4f}' for t in times)], check=True, stdout=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('lang', choices=['zh', 'es', 'en']); ap.add_argument('--size', default='1280x720'); ap.add_argument('--shots-root', default='out/3d/clean')
    ap.add_argument('--out'); ap.add_argument('--crf', default='22')
    ap.add_argument('--vertical', action='store_true', help='9:16（1080x1920）：从横版镜头里截方形放中间，上面一条大字；--size 还是横版镜头排字的大小 1920x1080')
    a = ap.parse_args()
    vert = a.vertical; a.size = '1920x1080' if vert else a.size
    lang = a.lang; W, H = map(int, a.size.split('x')); R = a.shots_root; tl = 'zh' if lang == 'zh' else 'es'
    out = P(a.out or f'out/3d/narr/film-{lang}{"-vertical" if vert else ""}.mp4'); work = os.path.splitext(out)[0] + '-work'; os.makedirs(work, exist_ok=True)
    lout = R if lang == 'zh' else f'{R}/{lang}'
    cm, cr = J('out/3d/clean' + ('' if lang == 'zh' else '/' + lang), 'cues-meeting.json'), J('out/3d/clean' + ('' if lang == 'zh' else '/' + lang), 'cues-restaurant.json')
    vm, vr = ({x['id']: x for x in J('voice', f)['sentences']} for f in ('M.json', f'F-{tl}-b.json'))
    nj = J('voice', f'N-{lang}.json'); nv = {x['id'][:2]: x for x in nj['sentences']}; src = J('narration.json')[lang]
    text = {x['id']: x['text'] for x in src['lines']}
    for k, t in text.items():
        assert nv[k]['text'] == t, f'{k} 的配音是旧词（{nv[k]["text"]}），重跑 tts.py --only N-{lang}'
    nd = {k: v['end'] - v['start'] for k, v in nv.items()}
    tempo = {x['id']: max(1, nd[x['id']] / x['max']) if 'max' in x else 1 for x in src['lines']}
    for k, v in tempo.items():
        assert v <= 1.08, f'{k} 念了 {nd[k]:.2f} 秒，比空档长太多，改词'
        if v > 1: print(f'  {k} 念了 {nd[k]:.2f} 秒，加快 {v:.3f} 倍'); nd[k] /= v

    # 时间（片子的秒）
    find = lambda n: next(p for p in (P(d, n + '.mp4') for d in (f'{R}/b', lout, R)) if os.path.exists(p))
    meet = [find(n) for n in ('m_open', 'm_talk', 'm_turn')]; md = sum(map(dur, meet))
    rb0 = B0 + md
    ms0 = (cm['open0'] + 2400) / 1000; fm = lambda ms: B0 + ms / 1000 - ms0
    rs0 = cr['open0'] / 1000 + OPEN_T0; fr = lambda ms: rb0 + ms / 1000 - rs0
    ra = cr['a'] / 1000; fv = lambda k, e: rb0 + ra + vr[k][e] - rs0
    r0 = fr(cr['reply0'])
    at = {'N1': .35, 'N2': fm(cm['e'][1]) + .15, 'N3': rb0 + .2, 'N4': fv('R1', 'end') + .25, 'N5': fv('R2', 'end') + .2, 'N6': fv('L2', 'end') + .15}
    nxt = {'N1': fm(cm['s'][0]), 'N2': fm(cm['s'][2]), 'N3': fv('R1', 'start'), 'N4': fr(cr['s'][1]), 'N5': fv('L2', 'start')}
    for k, t in nxt.items(): assert at[k] + nd[k] <= t - .08, f'{k} {at[k] + nd[k]:.2f} 说完，压到 {t:.2f} 开口的角色'
    reply = max(3.2, up(at['N6'] + nd['N6'] + .45 - r0)); assert reply <= dur(find('r_reply')), 'r_reply 不够长'
    c0 = r0 + reply; at['N7'] = c0 + .3; card = max(3.0, up(nd['N7'] + .3 + .5))
    e0 = c0 + card; at['N8'] = e0 + .4; end = max(5.0, up(nd['N8'] + .4 + 1.6)); total = e0 + end
    assert total <= 60, f'全长 {total:.2f} 秒，超过 60'

    # 二维三段
    grid = lambda s: [i / FPS for i in range(round(s * FPS))]
    ui = {'zh': 'zh-Hans', 'es': 'es', 'en': 'en'}[lang]; tm, trr = f'takes/sample-v5-m-{tl}', f'takes/sample-v5-f-{tl}'
    qs = urllib.parse.urlencode
    for n, url, s in (('b0', f'scenes/b0-chooser.html?' + qs({'take': tm, 'ui': ui, 'text': lang, 'clean': 1, 'dur': B0, 'cx': 960 if vert else 1120}), B0),
                      ('langs', 'scenes/b5-langs.html?' + qs({'text': lang, 'take': trr, 'clean': 1, 'dur': card, 'title': text['N7'], **({'v': 1} if vert else {})}), card),
                      ('end', 'scenes/end.html?' + qs({'text': lang, 'take': trr, 'clean': 1, 'audio': 1, 'says': '|'.join(src['end'][1:]), **({'v': 1} if vert else {})}), end)):
        shots(url, f'{work}/{n}', (W, H), grid(s), W / 1920)

    # 叠字：整条排一次。en 字宽一点、小一号
    en = lang != 'zh'; sh = src['show']; N = lambda t, t0, t1, w, **k: {'k': 'n', 'text': t, 't0': round(t0, 3), 't1': round(t1, 3), 'w': w, 'en': en, **k}
    off = lambda c, g: {**c, 't0': round(g(c['t0']), 3), 't1': round(g(c['t1']), 3)}
    cues = [
        N(text['N1'], -1, B0, 680 if en else 640, x=72, y=80, hold='out'), N(text['N1'], B0, max(at['N1'] + nd['N1'] + .8, fm(cm['talk0'])), 1500, one=not en, hold='in'),
        {'k': 'ch', 'id': 'ch1', 't0': B0, 't1': rb0}, {'k': 'ch', 'id': 'ch2', 't0': rb0, 't1': c0},
        N(text['N2'], at['N2'] - .1, fm(cm['turn0']), 900),
        N(sh['t8'], fm(cm['turn0']), rb0, 1000),
        N(text['N3'], rb0 + .05, fr(cr['talk0']), 1250, one=not en, hold='out'), N(text['N3'], fr(cr['talk0']), fv('R1', 'start') - .1, 900, hold='in'),
        N(text['N4'], at['N4'] - .1, fr(cr['say0']), 900),
        N(sh['t9'], fr(cr['say0']), fr(cr['back0']), 1250),
        N(text['N5'], at['N5'] - .1, r0, 900),
        N(text['N6'], at['N6'] - .1, c0, 1250),
        {'k': 'bub', 'words': cm['l1'].split(), 't0': fm(cm['s'][2]), 't1': fm(cm['e'][2]), 't2': rb0, 'mouth': cm['mouth'], 'face': cm['face_front'], 'top': cm['head_top'], 'mode': cm.get('bubble', 'side')},
        {'k': 'pb', 'words': cr['p1'].split(), 't0': fr(cr['speak0']), 't1': fr(cr['speak1']), 't2': fr(cr['back0']), 'top': cr['phone_top'], 'bottom': cr['phone_bottom'], 'phone': cr['phone'], 'sam': cr['sam_ear']},
    ]
    if vert:      # 横版叠层只留两种气泡；章节标签和大字排到上面那条
        band = [c for c in cues if c['k'] in ('n', 'ch')] + [N(text['N7'], c0, e0, 0, hold='in')]; cues = [c for c in cues if c['k'] in ('bub', 'pb')]
        shots('3d/tools/band.html?' + qs({'cues': json.dumps(band, ensure_ascii=False, separators=(',', ':')), 'text': lang}), f'{work}/band', (1080, 1920), grid(e0))
    shots('3d/tools/overlay.html?' + qs({'cues': json.dumps(cues, ensure_ascii=False, separators=(',', ':')), 'text': lang}), f'{work}/over', (W, H), grid(c0))

    # 声音
    d = P(f'out/3d/clean/meeting-draft-5-{lang}.wav'); rw = P(f'out/3d/clean/b/{lang}/restaurant-b.wav')
    dia, raw = f'{work}/dialog.wav', f'{work}/raw.wav'
    run(FF + ['-i', d, '-i', rw, '-filter_complex', f'[0:a]apad,atrim=0:{md:.4f},adelay={B0 * 1000:.0f}:all=1[m];[1:a]adelay={rb0 * 1000:.0f}:all=1,apad[r];[r][m]amix=inputs=2:duration=first:normalize=0',
              '-t', f'{total:.4f}', '-ar', '48000', '-ac', '1', dia])
    nw = P(f'voice/N-{lang}.wav'); ph = nj.get('placeholder')
    gain = 0 if ph else round(loud(dia) - loud(nw) - 1, 2)
    fl = []
    for i, k in enumerate(text):
        s, e = nv[k]['start'], nv[k]['end']
        fl.append(f'[1:a]atrim={s - .03:.3f}:{e + .06:.3f},asetpts=N/SR/TB,atempo={tempo[k]:.4f},aresample=48000,volume={gain}dB,adelay={round((at[k] - .03) * 1000)}:all=1,apad[n{i}]')
    fl.append('[0:a]' + ''.join(f'[n{i}]' for i in range(len(text))) + f'amix=inputs={len(text) + 1}:duration=first:normalize=0')
    run(FF + ['-i', dia, '-i', nw, '-filter_complex', ';'.join(fl), '-t', f'{total:.4f}', '-ar', '48000', '-ac', '1', raw])
    LN = 'I=-16:TP=-2:LRA=11'
    e = subprocess.run(['ffmpeg', '-hide_banner', '-i', raw, '-af', f'loudnorm={LN}:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = json.loads(e[e.rindex('{'):e.rindex('}') + 1]); meas = ':'.join(f'measured_{k}={m["input_" + k]}' for k in ('i', 'tp', 'lra', 'thresh')) + f':offset={m["target_offset"]}'

    # 接起来
    rest = [find(n) for n in ('r_open', 'r_talk', 'r_say', 'r_back')]
    ins = []; seq = lambda n: ['-framerate', str(FPS), '-pattern_type', 'glob', '-i', f'{work}/{n}/*.png']
    ins += seq('b0')
    for p in meet + rest + [find('r_reply')]: ins += ['-i', p]
    ins += seq('langs') + seq('end') + seq('over') + ['-i', raw]
    sc = f'scale={W}:{H}:flags=lanczos,setsar=1,format=yuv420p,fps={FPS}'
    f = [f'[{i}:v]{"trim=end_frame=%d," % round(reply * FPS) if i == 8 else ""}{sc}[v{i}]' for i in range(11)]
    if vert:
        # 每段截 1080×1080 的左边从横版第几个像素起（b0、三段开会、r_open r_talk r_say r_back r_reply、语言卡片、片尾）
        X = [420, 150, 400, 790, 560, 660, 390, 600, 390, 420, 420]
        cut = [B0, *map(dur, meet), *map(dur, rest), reply, card, end]
        t = 0; seg = []
        for i in range(9):       # 气泡那层也按同一块截
            n0 = round(t * FPS); n1 = round((t + cut[i]) * FPS); t += cut[i]
            f.append(f'[o{i}]trim=start_frame={n0}:end_frame={n1},setpts=PTS-STARTPTS[p{i}];[v{i}][p{i}]overlay=0:0:eof_action=pass,crop=1080:1080:{X[i]}:0,pad=1080:1920:0:610:0x1F4A4E[w{i}]')
        f.append('[11:v]split=9' + ''.join(f'[o{i}]' for i in range(9)))
        f.append(f'[v9]crop=1080:1080:{X[9]}:0,pad=1080:1920:0:610:0x1F4A4E[w9];[v10]crop=1080:1080:{X[10]}:0,pad=1080:1920:0:420:0xF4F7FB[w10]')
        f.append(''.join(f'[w{i}]' for i in range(11)) + 'concat=n=11:v=1[base];[base][13:v]overlay=0:0:eof_action=pass,format=yuv420p[v]')
        ins += seq('band')
    else:
        f.append(''.join(f'[v{i}]' for i in range(11)) + 'concat=n=11:v=1[base];[base][11:v]overlay=0:0:eof_action=pass,format=yuv420p[v]')
    f.append(f'[12:a]loudnorm={LN}:{meas}:linear=true,aresample=48000,afade=t=in:d=0.015,afade=t=out:st={total - .4:.3f}:d=0.4[a]')
    run(FF + ins + ['-filter_complex', ';'.join(f), '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', a.crf, '-pix_fmt', 'yuv420p', *BT709,
                    '-c:a', 'aac', '-b:a', '128k', '-t', f'{total:.4f}', '-movflags', '+faststart', out])
    rows = [(at[k], at[k] + nd[k], k, text[k]) for k in text]
    rows += [(fm(cm['s'][i]), fm(cm['e'][i]), k, vm[k]['text']) for i, k in enumerate(('M2', 'M3', 'L1'))]
    rows += [(fv(x, 'start'), fv(x, 'end'), x, vr[x]['text']) for x in vr] + [(fr(cr['speak0']), fr(cr['speak1']), 'P1', cr['p1'])]
    rows.sort(); json.dump({'total': total, 'placeholder': bool(ph), 'gain_db': gain, 'c0': c0, 'e0': e0, 'rows': [dict(zip(('start', 'end', 'id', 'text'), (round(r[0], 3), round(r[1], 3), *r[2:]))) for r in rows]},
                           open(os.path.splitext(out)[0] + '.json', 'w'), ensure_ascii=False, indent=1)
    for r in rows: print(f'  {r[0]:6.2f}–{r[1]:6.2f}  {r[2]:6s} {r[3]}')
    print(f'{out}：{dur(out):.2f} 秒，{os.path.getsize(out) / 1e6:.1f} MB' + ('（旁白是静音占位）' if ph else f'，旁白调 {gain} dB'))


if __name__ == '__main__':
    main()
