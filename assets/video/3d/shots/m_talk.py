# m_talk（第五版 A2：去掉 M1 后时刻重算，PUSH = s(M2)+1.0、PULL = d(M3)+0.6；镜头照第四版）：书桌，一个连续镜头，会话的钟和片子的钟一比一。时刻都在 bl/meet.py（和 m_open、m_turn 共用一个钟）。
#   看屏幕 SCREEN：a 到 s1+1.0（1.5 秒）。从 Lin 右肩后面、和她的头差不多高的地方正着看：电脑屏幕占画面宽度六成，
#                 手机立在屏幕前偏右、整个在画面里，Lin 的后脑勺和右肩在画面最左边。
#   推 1.0 秒 → 看手机 PHONE：手机占画面高度 85%，在画面右半边，左边是虚掉的会议窗口（Priya 的嘴看得出在动）。
#                 推到手机上时 M2 说到一半。停留期间一直很慢地推近，到 PULL 时到 PHONE2（再近 8%，往上一点：App 里最新一句永远在字幕区最上面，慢推往那儿去）。
#   PULL 起拉 0.9 秒 → 拉回 BACK：比「看屏幕」宽 15%、往左偏，Lin 的头和右肩占左边三分之一，屏幕里的 Priya、手机都在。
#                 Lin 在拉的最后点头（PULL+0.5），头转回屏幕（PULL+0.8）。停 0.2 秒切 m_turn。
# 从背后拍，Lin 的腮红、耳钉关掉。
import math
from kit3d import *
from people import *
from anim import *
import tex, sets, cast, meet

T0 = meet.TALK0                                       # 片子第 0 秒在会话的钟上是第几毫秒
def F(ms): return (ms-T0)/1000                        # 会话的毫秒 → 片子的秒
def MS(t): return T0+t*1000
T = dict(push=F(meet.PUSH), pull=F(meet.PULL))
DUR = meet.TALK_DUR
STILLS = {'01-look-screen': round(T['push']-.1, 2), '04-phone-closeup': round(F(meet.D[1])+.3, 2), '05-pull-back': round(DUR-.05, 2)}
CUTS = ()

def build():
    global D, lin, cam, SCREEN, PHONE, PHONE2, BACK
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    D = sets.Desk(MS(0)); lin = cast.lin()
    merge_static([D.lap, lin.root])
    cam = camera((3, -6, 9.6), (1, 4.7, 7.3), 50, 4.0)
    bpy.context.view_layer.update()
    M = D.phone.matrix_world; c = M.translation.copy(); n = (M.to_3x3() @ Vector((0, 0, 1))).normalized(); up = (M.to_3x3() @ Vector((0, 1, 0))).normalized(); right = n.cross(up).normalized()*-1
    # 看屏幕：Lin 的头心约在 z 8.9；机位比她的头略高、在她右后方，只往下看十来度。她正对着屏幕坐，在她正后方拍，她的头会挡住半个屏幕
    # （转向手机时更挡），所以机位只能偏到右边。比第二版小样往后退、镜头 50 → 60 毫米：斜着看屏幕从约 33 度收到约 27 度，屏幕占画面六成，
    # 她的后脑勺、耳朵只占左边四分之一。再正就挡住 Priya（试过 18～23 度的几个机位，都挡）
    SCREEN = dict(loc=Vector((5.2, -4.6, 9.3)), tgt=Vector((.4, 4.6, 7.2)), lens=60, f=2.4, foc=c)
    # 看手机：从手机右前方看（Lin 坐在手机正前方，镜头不能穿过她），手机占画面高度 85%，在右半边，左边留会议窗口
    PHONE = dict(loc=c+n*4.65+right*3.02+up*.12, tgt=c-right*.60-up*.02, lens=50, f=.5, foc=c)
    tg2 = c-right*.56+up*.06; PHONE2 = dict(loc=tg2+(PHONE['loc']-tg2)*.92, tgt=tg2, lens=50, f=.5, foc=c)      # 再近 8%，往上一点（最新一句在字幕区最上面）
    # 拉回：比看屏幕宽 15%（离得远一点），往左偏，Lin 的头和右肩进来占左边三分之一
    BACK = dict(loc=Vector((4.3, -4.2, 9.1)), tgt=Vector((-.2, 4.6, 7.1)), lens=50, f=2.4, foc=c)
    D.focus = c

def aim_at(v):
    cam.location = v['loc']; cam.rotation_euler = (v['tgt']-v['loc']).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = v['lens']
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = v['f']; cam.data.dof.focus_distance = (v['foc']-v['loc']).length

def mix(a, b, k): return dict(loc=a['loc'].lerp(b['loc'], k), tgt=a['tgt'].lerp(b['tgt'], k), lens=lerp(a['lens'], b['lens'], k), f=lerp(a['f'], b['f'], k), foc=a['foc'].lerp(b['foc'], k))

def pose(t):
    ms = MS(t)
    tex.show(D.screen, 'phone', ms); tex.show(D.call, 'call', ms)
    meet.lin_pose(lin, ms, blush=0, ear=0)
    k1 = ramp(t, T['push'], T['push']+meet.PUSH_DUR)                     # 推，缓起缓停
    k2 = ramp(t, T['push']+meet.PUSH_DUR, T['pull'], 'lin')               # 停留期间很慢地推近
    k3 = ramp(t, T['pull'], T['pull']+meet.PULL_DUR)                      # 拉回
    aim_at(mix(mix(mix(SCREEN, PHONE, k1), PHONE2, k2), BACK, k3))
