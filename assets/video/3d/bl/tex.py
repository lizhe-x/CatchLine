# 实录数据和屏幕贴图：读这条实录的 manifest.json、envelope.json（剧本第三版 5.1 第 4 步），按会话的钟找屏幕图。
# 实录用哪条：环境变量 TAKE（相对 assets/video/），默认占位的 takes/sample-v3-en-zh（tools/sample_take.py --script v3 造的）。
# 屏幕图：$TEX/phone/<毫秒>.png、$TEX/call/<毫秒>.png、$TEX/bust/<毫秒>.png，由 3d/tools/screens.sh 从套件网页截出来。
import os, json, glob, bisect
import bpy
VIDEO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))      # assets/video
TAKE = os.path.join(VIDEO, os.environ.get('TAKE', 'takes/sample-v3-en-zh'))
_m = _e = None

def man():
    global _m
    if _m is None: _m = json.load(open(os.path.join(TAKE, 'manifest.json')))
    return _m

def env():
    global _e
    if _e is None: _e = json.load(open(os.path.join(TAKE, man()['audio'].get('envelope') or 'envelope.json')))
    return _e

def lines(*ids):
    """每句的时刻（毫秒，会话的钟）：speech_start_ms、speech_end_ms、first_word_ms、source_final_ms、target_done_ms…"""
    ss = man()['sentences']; timed = [s for s in ss if s.get('speech_start_ms') is not None]
    return [next((s for s in ss if s.get('line') == i), timed[k] if k < len(timed) else None) for k, i in enumerate(ids)]

def vol(ms):
    """会话的钟 ms 那一刻示范语音的音量 0～1（嘴张多大）"""
    e = env(); i = int((ms-man()['audio']['offset_ms'])/1000*e['hz'])
    return e['values'][i] if 0 <= i < len(e['values']) else 0.

def placeholder(): return bool(man()['meta'].get('placeholder'))

_files = {}
def path(kind, ms):
    """kind（phone / call / bust）里离 ms 最近的那张图"""
    if kind not in _files:
        fs = sorted(glob.glob(os.path.join(os.environ['TEX'], kind, '*.png')))
        if not fs: raise SystemExit(f'没有屏幕贴图 {os.environ["TEX"]}/{kind}/：先跑 3d/tools/screens.sh')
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
