# m_talk（A2～A4、B1、B3、B4 前半；剧本第三版 5.3）：书桌，肩后机位 → 推到手机特写 → 再推近一点。一个连续镜头，会话的钟和片子的钟一比一。
# 静帧：01-desk-over-shoulder = M1 的翻译刚落定、还没推镜头那一刻；04-phone-closeup = M3 的翻译落定以后。
# 片子第 0 秒 = M1 开口前 0.6 秒。推镜头的时刻由 manifest 算：剧本写的是「说完 + 0.8 秒」，占位实录里翻译要说完后 1.3 秒左右才落定，
# 所以取「说完 + 0.8」和「翻译落定 + 0.5」里晚的那个，镜头不会在翻译还没出来时就推走。
import math
from kit3d import *
from people import *
from anim import *
import tex, sets, cast

s1, s2, s3 = tex.lines('M1', 'M2', 'M3')
T0 = s1['speech_start_ms']-600                       # 片子第 0 秒在会话的钟上是第几毫秒
def F(ms): return (ms-T0)/1000                        # 会话的毫秒 → 片子的秒
def MS(t): return T0+t*1000
T = dict(push=max(F(s1['speech_end_ms'])+.8, F(s1['target_done_ms'])+.5))
T['push2'] = max(F(s2['speech_end_ms'])+.8, F(s2['target_done_ms'])+.5)
DUR = F(s3['target_done_ms'])+1.0
STILLS = {'01-desk-over-shoulder': round(T['push']-.15, 2), '04-phone-closeup': round(F(s3['target_done_ms'])+.5, 2)}
CUTS = ()

def build():
    global D, lin, cam, SHOULDER, CLOSE, CLOSE2
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    D = sets.Desk(MS(0)); lin = cast.lin()
    merge_static([D.lap, lin.root])
    cam = camera((3, -6, 9.6), (1, 4.7, 7.3), 50, 4.0)
    bpy.context.view_layer.update()
    # 肩后：从 Lin 右肩后面、偏右一点看，电脑屏幕（连同屏幕前支架上的手机）整块露出来，她的头和肩只在画面左边沿
    SHOULDER = dict(loc=Vector((23.0, -19.0, 28.5)), tgt=Vector((1.2, 5.0, 7.05)), lens=158, f=.55)
    # 手机特写：手机占画面高度八成多，从手机右前方看（Lin 坐在手机正前方，镜头不能穿过她），左上留一条会议窗口
    M = D.phone.matrix_world; c = M.translation.copy(); n = (M.to_3x3() @ Vector((0, 0, 1))).normalized(); up = (M.to_3x3() @ Vector((0, 1, 0))).normalized(); right = n.cross(up).normalized()*-1
    CLOSE = dict(loc=c+n*4.7+right*3.0+up*.15, tgt=c-right*.62-up*.02, lens=50, f=.5)
    CLOSE2 = dict(loc=c+n*4.6+right*2.9+up*.15, tgt=c-right*.55+up*.0, lens=50, f=.5)
    D.focus = c

def aim_at(v):
    cam.location = v['loc']; cam.rotation_euler = (v['tgt']-v['loc']).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = v['lens']
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = v['f']; cam.data.dof.focus_distance = (D.focus-v['loc']).length

def mix(a, b, k): return dict(loc=a['loc'].lerp(b['loc'], k), tgt=a['tgt'].lerp(b['tgt'], k), lens=lerp(a['lens'], b['lens'], k), f=lerp(a['f'], b['f'], k))

def pose(t):
    ms = MS(t)
    tex.show(D.screen, 'phone', ms); tex.show(D.call, 'call', ms)
    look = ramp(t, F(s1['speech_start_ms'])+.4, F(s1['speech_start_ms'])+.9)        # s1+0.4：头转向手机 15 度
    nod = sum(kf(t, (F(s['target_done_ms']), 0), (F(s['target_done_ms'])+.18, 1), (F(s['target_done_ms'])+.45, 0)) for s in (s1, s2))
    brow = ramp(t, F(s3['target_done_ms']), F(s3['target_done_ms'])+.25)
    lin.pose(pos=(0, 0, sets.Desk.SEAT), yaw=math.pi, size=sets.SQ, hip=.145,
             hl=(-.125, -.30, .09), hr=(.125, -.30, .09), bl=(-.10, .02, -.06), br=(.10, .02, -.06),
             fl=(-.10, -.38, -.12), fr=(.10, -.38, -.12), kl=(0, -.14, .10), kr=(0, -.14, .10), lean=(.05, 0),
             head=(.05+.08*look+.06*nod, 0, -.13*look), look=(-.022*look, -.006-.012*look+.004*brow), blink=blink(t, 2), smile=.55+.25*brow)
    lin.mouthK.set(0)
    k1 = ramp(t, T['push'], T['push']+1.2); k2 = ramp(t, T['push2'], T['push2']+1.0)
    aim_at(mix(mix(SHOULDER, CLOSE, k1), CLOSE2, k2))
