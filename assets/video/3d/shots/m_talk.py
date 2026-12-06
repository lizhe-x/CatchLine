# m_talk（A2～A4、B1、B3、B4 前半；剧本第三版 5.3）：书桌，肩后机位 → 推到手机特写 → 再推近一点。一个连续镜头，会话的钟和片子的钟一比一。
# 静帧：01-desk-over-shoulder = M1 的翻译刚落定、还没推镜头那一刻；04-phone-closeup = M3 的翻译落定以后。
# 片子第 0 秒 = M1 开口前 0.6 秒。时刻都在 bl/meet.py（和 m_open、m_turn 共用一个钟）：e1+0.8 起 1.2 秒推到手机特写，e2+0.8 起 1.0 秒再推近 10%。
# 实录里翻译要说完后 1.3 秒左右才落定，所以 M1 的中文是在推镜头途中落下的，推到位时已经在屏幕上。
import math
from kit3d import *
from people import *
from anim import *
import tex, sets, cast, meet
from meet import s1, s2, s3

T0 = meet.TALK0                                       # 片子第 0 秒在会话的钟上是第几毫秒
def F(ms): return (ms-T0)/1000                        # 会话的毫秒 → 片子的秒
def MS(t): return T0+t*1000
T = dict(push=F(meet.PUSH), push2=F(meet.PUSH2))
DUR = meet.TALK_DUR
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
    tg2 = c-right*.55-up*.08; CLOSE2 = dict(loc=tg2+(CLOSE['loc']-tg2)*.9, tgt=tg2, lens=50, f=.5)      # 再推近 10%，往下一点，最新那句字幕留在画面里
    D.focus = c

def aim_at(v):
    cam.location = v['loc']; cam.rotation_euler = (v['tgt']-v['loc']).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = v['lens']
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = v['f']; cam.data.dof.focus_distance = (D.focus-v['loc']).length

def mix(a, b, k): return dict(loc=a['loc'].lerp(b['loc'], k), tgt=a['tgt'].lerp(b['tgt'], k), lens=lerp(a['lens'], b['lens'], k), f=lerp(a['f'], b['f'], k))

def pose(t):
    ms = MS(t)
    tex.show(D.screen, 'phone', ms); tex.show(D.call, 'call', ms)
    meet.lin_pose(lin, ms); D.rings_pose(ms)
    k1 = ramp(t, T['push'], T['push']+1.2); k2 = ramp(t, T['push2'], T['push2']+1.0)
    aim_at(mix(mix(SHOULDER, CLOSE, k1), CLOSE2, k2))
