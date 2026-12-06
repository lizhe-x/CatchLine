# 出镜头（照 CouchShip team/bl/run.py）：
#   blender -b --factory-startup --python 3d/bl/run.py -- 镜头名 [--res 1920x1080] [--spp 48] [--fps 30] [--t0 0] [--t1 秒] [--mb 0/1] [--out 视频]
#   或 [--still 目录 --at 1.2,3.4 [--name 文件名]]；--need / --need-frames 只打出要哪几刻的屏幕图；--cues 打出排字要的时刻
# 镜头文件在 3d/shots/<名字>.py，里面有 DUR（长度）、build()（搭场景，只跑一次）、pose(t)（摆成 t 秒的样子）。画面只由 t 决定。
# 屏幕贴图（套件网页截的图）在 $TEX（默认 assets/video/out/3d/tex），先跑 3d/tools/screens.sh。
import sys, os, math, time, subprocess, importlib, argparse, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
import bpy
ap = argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('--res', default='960x540'); ap.add_argument('--spp', type=int, default=24); ap.add_argument('--fps', type=float, default=30); ap.add_argument('--t0', type=float, default=0); ap.add_argument('--t1', type=float, default=-1)
ap.add_argument('--out'); ap.add_argument('--still'); ap.add_argument('--at', default=''); ap.add_argument('--name'); ap.add_argument('--mb', type=int, default=0); ap.add_argument('--crf', type=int, default=12); ap.add_argument('--need', action='store_true'); ap.add_argument('--need-frames', action='store_true'); ap.add_argument('--cues', action='store_true')
a = ap.parse_args(sys.argv[sys.argv.index('--')+1:]); W, H = map(int, a.res.split('x'))
sys.path[:0] = [os.path.join(ROOT, 'shots'), HERE]
os.environ.setdefault('TEX', os.path.join(ROOT, '..', 'out', '3d', 'tex'))
import kit3d
kit3d.wipe(); kit3d.setup(W, H, a.spp); S = importlib.import_module(a.shot)
if a.need:      # 只打出静帧要哪几刻的屏幕图（会话的钟，秒），给 tools/stills.sh 先去截图
    print('NEED', ','.join(f'{S.MS(v)/1000:.3f}' for v in S.STILLS.values()), flush=True); sys.exit(0)
if a.need_frames:   # 出视频要的每一格的屏幕图时刻（会话的钟，秒），给 tools/preview.sh
    t1 = S.DUR if a.t1 < 0 else a.t1
    print('NEED', ','.join(f'{S.MS(a.t0+i/a.fps)/1000:.3f}' for i in range(round((t1-a.t0)*a.fps))), flush=True); sys.exit(0)
if a.cues:      # 画面上的字要的时刻（bl/meet.py 的 CUES，会话的毫秒）和镜头自己的 cues()（比如人嘴在画面里的位置），给 3d/tools/cut.py
    import json; d = dict(getattr(sys.modules.get('meet') or sys.modules.get('dine'), 'CUES', {}))
    if hasattr(S, 'cues'): S.build(); d.update(S.cues())
    print('CUES', json.dumps(d), flush=True); sys.exit(0)
t = time.time(); S.build(); print('BUILT', a.shot, round(time.time()-t, 1), 's', flush=True)
sc = bpy.context.scene; sc.render.fps = int(a.fps); BASE = 1000   # 帧号从 1000 起，负的时间也能算（动态模糊会往前看一点）
CUTS = sorted(v for v in list(getattr(S, 'T', {}).values())+list(getattr(S, 'CUTS', ())) if isinstance(v, (int, float))); CEN = a.t0
def at(scene, *_):
    """动态模糊会往前后各看半格。正好换镜头的那一格，不许看到另一个镜头去，不然整格糊成一团"""
    t = (scene.frame_current_final-BASE)/a.fps
    for c in CUTS:
        if c <= CEN+1e-6 and t < c: t = c
        elif c > CEN+1e-6 and t >= c: t = c-1e-4
    S.pose(t)
bpy.app.handlers.frame_change_pre.append(at)
if a.mb:
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .5; sc.eevee.motion_blur_steps = a.mb
def yield_machine(first=False):
    """这台机器好几个窗口共用：开工前等负载降到 20 以下；渲着渲着别人忙起来就停一停"""
    w = 0
    while os.getloadavg()[0] > (20 if first else 34) and w < (1800 if first else 240):
        if w % 60 == 0: print('让路：负载', round(os.getloadavg()[0]), flush=True)
        time.sleep(10); w += 10
def go(sec, path):
    global CEN; CEN = sec; f = BASE+sec*a.fps; sc.frame_set(int(math.floor(f)), subframe=f-math.floor(f)); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
if a.still:
    # --at 不给就出镜头文件里 STILLS 写的那几张（名字: 秒）；镜头有 still_name(t) 就按它起名
    os.makedirs(a.still, exist_ok=True); yield_machine(True)
    items = [(float(s), a.name or (S.still_name(float(s)) if hasattr(S, 'still_name') else f'{a.shot}-{float(s):05.2f}')) for s in a.at.split(',')] if a.at else [(v, k) for k, v in S.STILLS.items()]
    for s, name in items:
        t = time.time(); go(s, os.path.join(a.still, name+'.png')); print('STILL', name, s, round(time.time()-t, 1), 's', flush=True)
else:
    sc.render.image_settings.file_format = 'BMP'; tmp = a.out+'.frame.bmp'; t1 = S.DUR if a.t1 < 0 else a.t1; n = round((t1-a.t0)*a.fps)
    ff = subprocess.Popen([shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'bmp', '-r', str(a.fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(a.crf), '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-movflags', '+faststart', a.out], stdin=subprocess.PIPE)
    t = time.time()
    yield_machine(True)
    for i in range(n):
        if i % 8 == 7: yield_machine()
        go(a.t0+i/a.fps, tmp); ff.stdin.write(open(tmp, 'rb').read())
        if i % 15 == 14: print('FRAME', i+1, '/', n, round((time.time()-t)/(i+1), 2), 's/帧', flush=True)
    ff.stdin.close(); ff.wait(); os.unlink(tmp); print('VIDEO', a.out, n, '帧', round(time.time()-t, 1), 's', flush=True)
