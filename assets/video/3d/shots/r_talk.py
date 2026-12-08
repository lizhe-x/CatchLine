# r_talk（第五版 A5）/ r_back（第五版 A7）：小馆子，看手机。会话的钟和片子的钟一比一。时刻都在 bl/dine.py（和 r_open、r_say、r_reply 共用一个钟）。
# 第五版拆成两段，同一个文件（r_back.py 设 R_PART=back 再 import 这里）：
#   前段 r_talk（a 到 SPEAK0）：开头直接是「看手机」PHONE，停留期间很慢地推近（到 SPEAK0 近 8%）。画面下沿有 Lin 的手（dine.PressHand）：
#              点顶部「面对面」、点一下说话条、缩回去；hold_down 再伸进来按住说话条（指尖在说话条中间，不挡字幕区），hold_up 松手缩出去。
#              这段 Lin 自己不在画面里（只有手），她说 LF 时嘴不用看。10.5（SPEAK0）让给 r_say。
#   后段 r_back（s(R2) 到 PULL+0.9）：越肩 OTS 0.8 秒 → 推 0.9 秒到 PHONE → 慢推到 PHONE2 → PULL 起拉 0.9 秒回 BACK（越肩，宽一点），拉到头切 r_reply。
#   越肩 OTS：平平地、比坐着的眼睛高一点，从 Lin 身后靠 Sam 那一侧看过去，站着的 Sam 的脸和上身、桌面、立在桌牌上的手机都清楚；
#              Lin 的后脑勺和肩膀只在画面右边沿露一小块（虚）。PULL+0.5 Lin 抬头看 Sam。
#   看手机 PHONE：一条直线推进去，手机正对镜头、竖得直（镜头按手机的「上」转正），占画面高度 85%，在画面右半边。
# 机位在 Lin 身后的窗外：卡座靠背、窗那面墙对镜头隐身（还挡光、投影子），推拉的直线从靠背上穿过去也看不出来。
# 从背后拍，Lin 的腮红、耳钉关掉。
import math, os, json
from kit3d import *
from people import *
from anim import *
import tex, sets, cast, dine

PART = os.environ.get('R_PART', 'front')
T0 = dine.TALK0 if PART == 'front' else dine.BACK0
def F(ms): return (ms-T0)/1000
def MS(t): return T0+t*1000
T = dict(push=F(dine.PUSH), pull=F(dine.PULL))
DUR = dine.TALK_DUR if PART == 'front' else dine.BACK_DUR
STILLS = ({'r-tap': round(F(dine.TAP_MODE), 2), 'r-hold': round(F(dine.HOLD_DOWN)+1.5, 2)} if PART == 'front' else
          {'r-ots': round(T['push']-.1, 2), 'r-phone': round(F(dine.D[1])+.3, 2), 'r-back': round(DUR-.05, 2)})
CUTS = ()
Z = Vector((0, 0, 1))

def build():
    global R, lin, sam, cam, OTS, PHONE, PHONE2, BACK, HAND
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    R = sets.Diner(MS(0)); R.front(); lin = cast.lin(); sam = cast.sam()
    R.hide_from_camera('benchBack', 'tuft', 'wallLow', 'wallTop', 'mull', 'sillD', 'headD')
    merge_static([R.menu, R.stand, lin.root, sam.root])
    dine.bind(R); HAND = dine.PressHand(R, lin) if PART == 'front' else None
    sc.render.film_transparent = False
    cam = camera((0, 8, 10), (0, 0, 6), 50, 4.0)
    bpy.context.view_layer.update()
    M = R.phone.matrix_world; c = M.translation.copy(); n = (M.to_3x3() @ Vector((0, 0, 1))).normalized(); up = (M.to_3x3() @ Vector((0, 1, 0))).normalized(); right = n.cross(up).normalized()*-1
    ov = json.loads(os.environ.get('RCAM', '{}'))                # 试机位用：RCAM='{"ots": [x,y,z, tx,ty,tz, 毫米], "back": [...], "phone": [离屏幕多远, 往右, 往上, 目标往左]}'
    o = ov.get('ots', [2.6, 16.0, 9.0, 4.2, .8, 6.9, 40])
    OTS = dict(loc=Vector(o[:3]), tgt=Vector(o[3:6]), lens=o[6], f=2.2, foc=c, up=Z)
    b = ov.get('back', [2.8, 17.6, 9.1, 4.0, .8, 6.85, 40])
    BACK = dict(loc=Vector(b[:3]), tgt=Vector(b[3:6]), lens=b[6], f=2.2, foc=c, up=Z)
    # 看手机：差不多顺着屏幕的法线拍（手机已经转过来朝着越肩机位），镜头的「上」= 手机的「上」，手机在画面里竖得直
    # 往 Sam 那边挪一点（斜 15 度）。桌牌也挪到了桌子中间（sets.Diner.PHONE_AT），Sam 的头、手、袖子都在画面左边沿外面
    p = ov.get('phone', [5.4, -1.4, 0, .55, 50])
    PHONE = dict(loc=c+n*p[0]+right*p[1]+up*p[2], tgt=c-right*p[3], lens=p[4], f=.6, foc=c, up=up)
    tg2 = c-right*(p[3]-.04)+up*.06; PHONE2 = dict(loc=tg2+(PHONE['loc']-tg2)*.92, tgt=tg2, lens=p[4], f=.6, foc=c, up=up)
    R.focus = c

def aim_at(v):
    f = (v['tgt']-v['loc']).normalized(); r = f.cross(v['up']).normalized(); u = r.cross(f)
    cam.location = v['loc']; cam.rotation_euler = Matrix((r, u, -f)).transposed().to_euler(); cam.data.lens = v['lens']
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = v['f']; cam.data.dof.focus_distance = (v['foc']-v['loc']).length

def mix(a, b, k): return dict(loc=a['loc'].lerp(b['loc'], k), tgt=a['tgt'].lerp(b['tgt'], k), lens=lerp(a['lens'], b['lens'], k), f=lerp(a['f'], b['f'], k),
                              foc=a['foc'].lerp(b['foc'], k), up=a['up'].lerp(b['up'], k).normalized())

def pose(t):
    ms = MS(t); tex.show(R.screen, 'phone', ms)
    dine.sam_pose(sam, ms); dine.lin_pose(lin, ms, blush=0, ear=0, reach=False); dine.menu_pose(R, ms)
    if PART == 'front':                                                   # 前段：一直在看手机，很慢地推近；Lin 的手按屏幕
        HAND.pose(ms); aim_at(mix(PHONE, PHONE2, ramp(t, 0, DUR, 'lin'))); return
    k1 = ramp(t, T['push'], T['push']+dine.PUSH_DUR)                     # 推，缓起缓停（直线）
    k2 = ramp(t, T['push']+dine.PUSH_DUR, T['pull'], 'lin')               # 停留期间很慢地推近
    k3 = ramp(t, T['pull'], T['pull']+dine.PULL_DUR)                      # 拉回（直线）
    aim_at(mix(mix(mix(OTS, PHONE, k1), PHONE2, k2), BACK, k3))
