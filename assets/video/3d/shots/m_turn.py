# m_turn（A5、B4 后半；剧本第三版 5.3）：同一张书桌，从电脑后面看 Lin 的脸。镜头不动，65 毫米。
# 0.0 她的眼睛在手机上（专心看，不是偷看）；0.5 眼睛回到屏幕正中；1.0 点头；1.4 开口回答，嘴按一条固定的小曲线动 2 秒，右手抬起比划一下。
# 接在 m_talk 后面：片子第 0 秒 = M3 的翻译落定后 1 秒（会话的钟），屏幕贴图照这一刻取（从这边看不到屏幕，只为前后一致）。
# 电脑屏幕盖比她的眼睛高，正后方拍会被挡住，所以机位在手机那一侧、电脑后面斜着看她。手机立在屏幕前面的支架上，比屏幕盖矮，
# 从正后方看会整个被盖子挡住；机位偏到右边，手机背面和支架从盖子右沿旁边露出来，她看手机时眼睛往下、往右一点。
import math
from kit3d import *
from people import *
from anim import *
import tex, sets, cast

s3, = tex.lines('M3')
T0 = s3['target_done_ms']+1000
def MS(t): return T0+t*1000
DUR = 3.5; CUTS = ()
STILLS = {'02-desk-front': 0.2}

def build():
    global D, lin, cam
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    D = sets.Desk(MS(0)); lin = cast.lin()
    merge_static([D.lap, lin.root])
    cam = camera((12.4, 10.2, 12.6), (.5, -.2, 7.8), 44, .6, (0, 1.3, 9.0))

def pose(t):
    ms = MS(t); tex.show(D.screen, 'phone', ms); tex.show(D.call, 'call', ms)
    back = ramp(t, .5, .8); nod = kf(t, (1.0, 0), (1.18, 1), (1.45, 0)); talk = 1.4 <= t < 3.4
    m = (.35+.35*math.sin((t-1.4)*13)*math.sin((t-1.4)*3.1)) if talk else 0
    gest = kf(t, (1.5, 0), (1.9, 1), (2.9, 1), (3.3, 0))
    hr = lerp((.125, -.30, .09), (.20, -.32, .26), gest)
    lin.pose(pos=(0, 0, sets.Desk.SEAT), yaw=math.pi, size=sets.SQ, hip=.145,
             hl=(-.125, -.30, .09), hr=hr, bl=(-.10, .02, -.06), br=(.10, .02, -.06),
             fl=(-.10, -.38, -.12), fr=(.10, -.38, -.12), kl=(0, -.14, .10), kr=(0, -.14, .10), lean=(.05, 0),
             head=(lerp(.20, .06, back)+.07*nod, 0, lerp(-.22, 0, back)), look=(lerp(-.020, 0, back), lerp(-.028, -.004, back)), blink=blink(t, 4), smile=.6)
    lin.mouthK.set(m)
