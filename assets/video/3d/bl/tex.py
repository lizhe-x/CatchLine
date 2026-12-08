# 实录数据和屏幕贴图：读这条实录的 manifest.json、envelope.json（剧本第三版 5.1 第 4 步），按会话的钟找屏幕图。
# 实录用哪条：环境变量 TAKE（相对 assets/video/），默认占位的 takes/sample-v4-en-zh（tools/sample_take.py 造的）。
# 语音：环境变量 VOICE（默认 voice/M.wav）。每句的开口、说完、谁说的从它旁边的 .json 来（第四版 4.2：所有语言一样），
# 加上实录的 audio.offset_ms 换到会话的钟上。翻译落定 d 只能从实录来。
# 屏幕图：$TEX/phone/<毫秒>.png、$TEX/call/<毫秒>.png、$TEX/bust/<毫秒>.png，由 3d/tools/preview.sh 从套件网页截出来。
import os, json, glob, bisect
import bpy
VIDEO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))      # assets/video
TAKE = os.path.join(VIDEO, os.environ.get('TAKE', 'takes/sample-v4-en-zh'))
VOICE = os.path.join(VIDEO, os.environ.get('VOICE', 'voice/M.wav'))
_m = _v = None; _e = {}

def man():
    global _m
    if _m is None: _m = json.load(open(os.path.join(TAKE, 'manifest.json')))
    return _m

def voice():
    """语音文件旁边的 json：每句 id、who、start、end（秒，语音文件的钟）"""
    global _v
    if _v is None: _v = json.load(open(os.path.splitext(VOICE)[0]+'.json'))
    return _v

def offset(): return man()['audio']['offset_ms']        # 语音第 0 秒在会话的钟上是第几毫秒

def timeline():
    """3d/timeline.json（3d/tools/timeline.py 写的），没有就 None"""
    p = os.path.join(VIDEO, '3d', 'timeline.json')
    return json.load(open(p)) if os.path.exists(p) else None

def env(who=None):
    """音量曲线。who 给了：先找实录里这个人自己的那条（envelope-<who>.json），没有就用整条"""
    if who not in _e:
        f = man()['audio'].get('envelope') or 'envelope.json'
        if who and os.path.exists(os.path.join(TAKE, f'envelope-{who}.json')): f = f'envelope-{who}.json'
        _e[who] = json.load(open(os.path.join(TAKE, f)))
    return _e[who]

def lines(*ids):
    """每句的时刻（毫秒，会话的钟）：speech_start_ms、speech_end_ms、first_word_ms、source_final_ms、target_done_ms…（从实录的 manifest）"""
    ss = man()['sentences']; timed = [s for s in ss if s.get('speech_start_ms') is not None]
    return [next((s for s in ss if s.get('line') == i), timed[k] if k < len(timed) else None) for k, i in enumerate(ids)]

def line(i):
    """一句：s、e（开口、说完，会话的毫秒，从语音的 json）、who、text，d（翻译落定，从实录，没有就 None）"""
    x = next(x for x in voice()['sentences'] if x['id'] == i); m = next((s for s in man()['sentences'] if s.get('line') == i), None)
    return dict(id=i, who=x.get('who'), text=x['text'], s=offset()+x['start']*1000, e=offset()+x['end']*1000, d=m and m.get('target_done_ms'))

_win = {}
def windows(who):
    """这个人说话的那几段（会话的毫秒）"""
    if who not in _win: _win[who] = [(offset()+x['start']*1000, offset()+x['end']*1000) for x in voice()['sentences'] if x.get('who') == who]
    return _win[who]

def vol(ms, who=None):
    """会话的钟 ms 那一刻示范语音的音量 0～1（嘴张多大）。给了 who，只在这个人的句子里（开口前 40 毫秒到说完后 80 毫秒）有值，别处是 0：
    Lin 说 L1 时 Priya 的嘴不动，反过来也一样（第四版第 8 节）"""
    if who and not any(a-40 <= ms <= b+80 for a, b in windows(who)): return 0.
    e = env(who); i = int((ms-offset())/1000*e['hz'])
    return e['values'][i] if 0 <= i < len(e['values']) else 0.

def placeholder(): return bool(man()['meta'].get('placeholder'))

_files = {}
def path(kind, ms):
    """kind（phone / call / bust）里离 ms 最近的那张图"""
    if kind not in _files:
        fs = sorted(glob.glob(os.path.join(os.environ['TEX'], kind, '*.png')))
        if not fs: raise SystemExit(f'没有屏幕贴图 {os.environ["TEX"]}/{kind}/：先跑 3d/tools/preview.sh')
        _files[kind] = ([int(os.path.basename(f)[:-4]) for f in fs], fs)
    k, fs = _files[kind]; i = bisect.bisect_left(k, ms)
    if i == len(k) or (i > 0 and ms-k[i-1] <= k[i]-ms): i -= 1
    return fs[max(i, 0)]

def image(kind, ms): return bpy.data.images.load(path(kind, ms), check_existing=True)

def show(node, kind, ms):
    """把屏幕材质里的图换成 ms 那一刻的"""
    im = image(kind, ms)
    if node.image != im:
        old = node.image; node.image = im
        if old and old.users == 0: bpy.data.images.remove(old)      # 逐帧换图：用过的放掉，不然几百张图把内存吃光

def phone_line():
    """手机读出来的那句（第五版 P1）：voice/P1.json 的原文，没有就 None。手机的气泡逐词出它"""
    p = os.path.join(VIDEO, 'voice', 'P1.json')
    return json.load(open(p))['sentences'][0]['text'] if os.path.exists(p) else None
