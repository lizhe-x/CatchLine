"""第五版 A 版每个镜头抽哪一格看（preview.sh a 用）：打出「镜头名 片子的秒」，一行一个。

    python3 -I 3d/tools/stillpoints.py cues-meeting.json cues-restaurant.json meeting-draft-5-zh.mp4

时刻都按排字的 cues（会话的毫秒）算：开会片子第 0 秒 = open0 + 2.4 秒（A 版只用 m_open 的后 1.6 秒），餐厅接在开会那段后面，
片子第 0 秒 = open0 + 1.4 秒。挑的是每个镜头最要紧的那一刻：A2 两句译文都在手机上；A3 Lin 说到一半；A5 按住说话、她的话在长；
A6 手机读到七成（手机气泡里字多）；A7 Sam 的回答译文落定。
"""
import json, subprocess, sys

m, r, mp4 = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
md = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mp4]).decode())
fm = lambda ms: (ms - m['open0'] - 2400) / 1000
fr = lambda ms: md + (ms - r['open0'] - 1400) / 1000
pts = [('A1', .8), ('A2', fm(min(m['d'][1] + 400, m['pull'] - 150))), ('A3', fm((m['s'][2] + m['e'][2]) / 2)),
       ('A5', fr(r['hold_down'] + 1900)), ('A6', fr(r['speak0'] + .7 * (r['speak1'] - r['speak0']))),
       ('A7', fr(min(r['d'][1] + 400, r['pull'] - 150)))]
for k, s in pts:
    print(k, f'{s:.3f}')
