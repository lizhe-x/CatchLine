"""录制日面对面那几段的提词器（剧本第五版 4「录制日要多录的」），和把这些时刻写进实录的 manifest。

一、录的时候（Mac 上，在 assets/video/ 下）：
    python3 tools/cue.py F-zh          放 voice/F-zh.wav，同时在终端里大字倒数「点面对面 / 点一下 / 按住 / 松手」
    python3 tools/cue.py F-es          西语版、英语字版（同一个 voice/F-es.wav）
    python3 tools/cue.py F-zh --dry    不出声，只看倒数（先练一遍手）
  时刻读自 voice/F-xx.json 的 cues（tts.py 写的）：tap_mode 点顶部「面对面」、tap_listen 点一下说话条（只开始听）、
  hold_down 按住说话条、hold_up 松手。早按晚按 0.2 秒以内都行（App 会往前多取 0.3 秒）。按住那 3.4 秒里 Mac 放的是 Lin 的那句（LF）。
  回车开始：先倒数 3 秒，然后 afplay 放 WAV（Mac 的喇叭外放，音量最大；不戴耳机），终端的钟和 WAV 的钟从同一刻起。
  手机会真的出声（系统语音读英文），读的时候 Mac 正好空着；R2 要等手机读完才开口（WAV 里已经排好）。

二、选定一条以后（manifest.py 出了 manifest.json）：
    python3 -I tools/cue.py inject takes/F-zh-02 [--voice voice/F-zh.wav] [--speak-start 10.62 --speak-end 13.80]
  在 manifest.json 里写 ui（界面事件：切模式、点、按住、松手、手机读，会话的毫秒），kit/phone.js 的占位画面、3d/bl/dine.py、
  3d/tools/timeline.py 都读它。点、按住、松手用计划的时刻（负责人照倒数按的）；手机开始读、读完（--speak-start/--speak-end，语音的钟上的秒）
  App 的会话文件里现在没有记，要从录屏里「正在读出…」出现、消失那两格找（tools/frames.sh 抽帧以后看），不给就用语音 json 的估计。
"""
import argparse, json, os, shutil, subprocess, sys, time

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))      # assets/video
ACTIONS = [('tap_mode', '点「面对面」', '点顶部切换条右边'), ('tap_listen', '点一下说话条', '轻点一下就松开（只开始听）'),
           ('hold_down', '按住！', '按住说话条中间，别松'), ('hold_up', '松手', '手指抬起来，手机会读出来')]


def load(voice):
    p = os.path.join(ROOT, os.path.splitext(voice)[0] + '.json')
    m = json.load(open(p, encoding='utf-8'))
    if 'cues' not in m:
        sys.exit(f'{p} 里没有 cues：先跑 tools/tts.py')
    return m


def big(text):
    """终端里的大字：清屏，居中，粗体反白"""
    w = shutil.get_terminal_size((80, 24)).columns
    return '\033[2J\033[H' + '\n' * 6 + f'\033[1;7m{text.center(w)}\033[0m'


def prompt(name, dry):
    wav = os.path.join(ROOT, 'voice', name + '.wav')
    m = load(os.path.join('voice', name + '.wav'))
    if m.get('placeholder'):
        print(f'注意：{name}.wav 里有静音占位（{"、".join(m["placeholder_lines"])}），不能拿来录。先 aws sso login --profile catchline，再跑 tools/tts.py')
        if not dry:
            sys.exit(1)
    if not dry and not os.path.exists(wav):
        sys.exit(f'没有 {wav}：先跑 tools/tts.py')
    cues = m['cues']; acts = [(cues[k], k, a, b) for k, a, b in ACTIONS]
    input(f'{name}：手机在字幕模式、没在听，手指放在手机旁边。准备好按回车（倒数 3 秒后放声音）… ')
    for i in (3, 2, 1):
        print(big(f'{i}')); time.sleep(1)
    p = None if dry else subprocess.Popen(['afplay', wav])
    t0 = time.monotonic(); dur = m['duration']
    try:
        while True:
            t = time.monotonic() - t0
            if t > dur + .3:
                break
            nxt = next((x for x in acts if x[0] + .35 > t), None)
            if nxt and t >= nxt[0] - .05:
                line = big(f'▶ {nxt[2]} ◀') + f'\n\n  {nxt[3]}'
            elif nxt:
                line = big(f'{nxt[0] - t:4.1f} 秒后：{nxt[2]}') + f'\n\n  {nxt[3]}'
            else:
                line = big('别碰手机，等手机读完、对方说完') + f'\n\n  {t:5.1f} / {dur:.1f} 秒'
            print(line, end='', flush=True)
            time.sleep(.05)
    finally:
        if p:
            p.wait()
    print(big('这一条放完了') + '\n\n  等最后一句字幕和翻译出来，再点停止。记录表里写上会话文件夹的名字。\n')


def inject(take, voice, s0, s1):
    mp = os.path.join(ROOT, take, 'manifest.json')
    man = json.load(open(mp, encoding='utf-8'))
    if not voice:
        voice = os.path.relpath(man['audio'].get('file') or '', ROOT) if man['audio'].get('file') else None
    if not voice or not os.path.exists(os.path.join(ROOT, os.path.splitext(voice)[0] + '.json')):
        sys.exit('用 --voice voice/F-zh.wav（或 F-es.wav）说明这条放的是哪个语音文件')
    cues = dict(load(voice)['cues'])
    if s0 is not None: cues['speak_start'] = s0
    if s1 is not None: cues['speak_end'] = s1
    off = man['audio']['offset_ms']; ms = lambda k: round(off + cues[k] * 1000)
    mine = (man['meta'].get('target_language') or os.path.basename(voice)[2:4]).split('-')[0]
    man['ui'] = {'mode': 'captions', 'listening_ms': None, 'mine': mine,
                 'events': [{'t': 'tap_mode', 'ms': ms('tap_mode')}, {'t': 'tap_listen', 'ms': ms('tap_listen')}, {'t': 'connected', 'ms': ms('tap_listen') + 400},
                            {'t': 'hold_down', 'ms': ms('hold_down')}, {'t': 'hold_up', 'ms': ms('hold_up')},
                            {'t': 'speak_start', 'ms': ms('speak_start')}, {'t': 'speak_end', 'ms': ms('speak_end')}],
                 'from': 'tools/cue.py inject：点、按住、松手是计划的时刻' + ('；手机读的起止从录屏量' if s0 is not None else '；手机读的起止是估计')}
    with open(mp, 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1); f.write('\n')
    print(f'{mp}：写了 ui（{len(man["ui"]["events"])} 个事件；手机 {cues["speak_start"]}～{cues["speak_end"]} 秒在读）')


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'inject':
        ap = argparse.ArgumentParser(prog='cue.py inject'); ap.add_argument('take'); ap.add_argument('--voice')
        ap.add_argument('--speak-start', type=float); ap.add_argument('--speak-end', type=float)
        a = ap.parse_args(sys.argv[2:]); inject(a.take, a.voice, a.speak_start, a.speak_end); return
    ap = argparse.ArgumentParser(description='面对面录制的提词器'); ap.add_argument('name', choices=['F-zh', 'F-es']); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args(); prompt(a.name, a.dry)


if __name__ == '__main__':
    main()
