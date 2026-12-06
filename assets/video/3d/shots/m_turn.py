# m_turn（A5、B4 后半；剧本第三版 5.3）：同一张书桌，从电脑后面看 Lin 的脸。镜头不动，65 毫米。
# 0.0 她的眼睛在手机上（专心看，不是偷看）；0.5 眼睛回到屏幕正中；1.0 点头；1.3 开口回答，嘴按一条固定的小曲线动 1.5 秒，右手抬起比划一下。
# 动作都在 bl/meet.py 的 lin_pose（和 m_talk 同一个函数、同一个钟，切过来时姿势接得上）。
# 接在 m_talk 后面：片子第 0 秒 = M3 的翻译落定后 1 秒（会话的钟），屏幕贴图照这一刻取（从这边看不到屏幕，只为前后一致）。
# 电脑屏幕盖比她的眼睛高，正后方拍会被挡住，所以机位在手机那一侧、电脑后面斜着看她。手机立在屏幕前面的支架上，比屏幕盖矮，
# 从正后方看会整个被盖子挡住；机位偏到右边，手机背面和支架从盖子右沿旁边露出来，她看手机时眼睛往下、往右一点。
import math
from kit3d import *
from people import *
from anim import *
import tex, sets, cast, meet

T0 = meet.TURN0
def MS(t): return T0+t*1000
DUR = meet.TURN_DUR; CUTS = ()
STILLS = {'02-desk-front': 0.2}

def build():
    global D, lin, cam
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    D = sets.Desk(MS(0)); lin = cast.lin()
    merge_static([D.lap, lin.root])
    cam = camera((13.6, 9.6, 12.4), (.6, -.3, 7.7), 44, .6, (0, 1.3, 9.0))

def pose(t):
    ms = MS(t); tex.show(D.screen, 'phone', ms); tex.show(D.call, 'call', ms)
    meet.lin_pose(lin, ms); D.rings_pose(ms)
