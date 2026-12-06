# r_talk（第四版 A5、B6）：小馆子，一个连续镜头，会话的钟和片子的钟一比一。时刻都在 bl/dine.py（和 r_open、r_reply 共用一个钟）。
#   越肩 OTS：a 到 s1+1.0（1.5 秒）。从 Lin 身后、靠 Sam 那一侧的肩膀上面看过去：站着的 Sam 的脸和上身、桌面、斜靠在桌牌上的手机（屏幕朝 Lin，也朝镜头）。
#              Lin 的后脑勺和肩膀在画面右下角。s1 Sam 开口；s1+0.5 Lin 低头看手机（看得到她的头低下去）。
#              （剧本写「右肩」「50 毫米」。Sam 站在 Lin 的左手边（全景里定的），从她右肩后面看过去 Sam 和手机都被她的头挡住，所以从左肩上面看；
#              小人头大、屋里退不远，用 35 毫米，见 build() 里的说明）
#   推 0.9 秒 → 看手机 PHONE：手机占画面高度 85%，在画面右半边；左上角是 Sam 的围裙和点菜本，虚掉。停留期间一直很慢地推近，到 PULL 时近 8%（PHONE2）。
#   PULL 起拉 0.9 秒 → 回到越肩。PULL+0.5 Lin 抬头看 Sam。拉回一停就切 r_reply。
# 从背后拍，Lin 的腮红、耳钉关掉。
import math, os, json
from kit3d import *
from people import *
from anim import *
import tex, sets, cast, dine

T0 = dine.TALK0
def F(ms): return (ms-T0)/1000
def MS(t): return T0+t*1000
T = dict(push=F(dine.PUSH), pull=F(dine.PULL))
DUR = dine.TALK_DUR
STILLS = {'r-ots': round(T['push']-.1, 2), 'r-phone': round(F(dine.D[1])+.3, 2), 'r-back': round(DUR-.05, 2)}
CUTS = ()

def build():
    global R, lin, sam, cam, OTS, PHONE, PHONE2
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    R = sets.Diner(MS(0)); lin = cast.lin(); sam = cast.sam()
    merge_static([R.menu, R.stand, lin.root, sam.root])
    sc.render.film_transparent = False
    cam = camera((0, 8, 10), (0, 0, 6), 50, 4.0)
    bpy.context.view_layer.update()
    M = R.phone.matrix_world; c = M.translation.copy(); n = (M.to_3x3() @ Vector((0, 0, 1))).normalized(); up = (M.to_3x3() @ Vector((0, 1, 0))).normalized(); right = n.cross(up).normalized()*-1
    ov = json.loads(os.environ.get('RCAM', '{}'))                # 试机位用：RCAM='{"ots": [x,y,z, tx,ty,tz, 毫米], "phone": [...]}' 覆盖下面两组数
    # 越肩：Lin 左肩后上方，看 Sam 的脸和桌上的手机之间。小人头大，50 毫米要退到十几米外才放得下 Sam 的脸和上身，屋里退不了那么远，
    # 所以机位在 Lin 身后那排窗外面（窗框之间，没有玻璃），35 毫米，高一点从卡座靠背上面看过去：靠背在画面下沿，Lin 的头在右边
    o = ov.get('ots', [1.8, 10.8, 11.8, 2.5, .8, 6.2, 35])
    OTS = dict(loc=Vector(o[:3]), tgt=Vector(o[3:6]), lens=o[6], f=2.8, foc=c)
    # 看手机：手机屏幕正对着 Lin 的脸，正着拍就得穿过她的头，所以从 Lin 右手边、略高一点斜着看（约 30 度，和开会的看手机差不多），
    # 手机占画面高度 85%、在右半边；Sam 的围裙和手在左上方虚着，Lin 的头发在左边沿虚着露一点
    p = ov.get('phone', [4.6, 2.9, .70, .55])                      # 离屏幕多远、往 Lin 右手边偏多少、往上偏多少、目标往左偏多少
    PHONE = dict(loc=c+n*p[0]+right*p[1]+up*p[2], tgt=c-right*p[3], lens=50, f=.6, foc=c)
    tg2 = c-right*(p[3]-.04)-up*.06; PHONE2 = dict(loc=tg2+(PHONE['loc']-tg2)*.92, tgt=tg2, lens=50, f=.6, foc=c)
    R.focus = c

def aim_at(v):
    cam.location = v['loc']; cam.rotation_euler = (v['tgt']-v['loc']).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = v['lens']
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = v['f']; cam.data.dof.focus_distance = (v['foc']-v['loc']).length

def mix(a, b, k): return dict(loc=a['loc'].lerp(b['loc'], k), tgt=a['tgt'].lerp(b['tgt'], k), lens=lerp(a['lens'], b['lens'], k), f=lerp(a['f'], b['f'], k), foc=a['foc'].lerp(b['foc'], k))

def pose(t):
    ms = MS(t); tex.show(R.screen, 'phone', ms)
    dine.sam_pose(sam, ms); dine.lin_pose(lin, ms, blush=0, ear=0); dine.menu_pose(R, ms)
    k1 = ramp(t, T['push'], T['push']+dine.PUSH_DUR)                     # 推，缓起缓停
    k2 = ramp(t, T['push']+dine.PUSH_DUR, T['pull'], 'lin')               # 停留期间很慢地推近
    k3 = ramp(t, T['pull'], T['pull']+dine.PULL_DUR)                      # 拉回越肩
    v = mix(mix(mix(OTS, PHONE, k1), PHONE2, k2), OTS, k3)
    # 推、拉的直线会穿过 Lin 的头（她坐在越肩机位和手机之间），所以走一道往上拱的弧，从她头顶上越过去
    v['loc'] = v['loc']+Vector((0, 0, 2.6*(math.sin(math.pi*k1)*(k3 == 0)+math.sin(math.pi*k3))))
    aim_at(v)
