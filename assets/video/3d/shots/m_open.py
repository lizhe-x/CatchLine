# m_open（A1、B2；剧本第三版 5.3）：书桌全景，35 毫米，2.5 秒里慢推 8%。
# 0.0 Lin 看着屏幕，手在键盘边；0.8 同事在格子里点头（call_bust 按同一个钟渲）；1.5 Lin 眨眼；一直轻轻呼吸。
# 机位在 Lin 左后方、高一点：窗、桌子、Lin 的背影、开着会议的笔记本和屏幕前支架上的手机都在画面里；接下来的肩后机位在她右后方，切过去是换了个角度，不是跳一下。
# 片子第 0 秒 = meet.OPEN0（m_talk 开始前 2.5 秒）：手机上是「实时」「正在听」，还没人说话。
import math
from kit3d import *
from people import *
from anim import *
import tex, sets, cast, meet

T0 = meet.OPEN0
def MS(t): return T0+t*1000
DUR = meet.OPEN_DUR; CUTS = ()
STILLS = {'00-desk-wide': 1.0}
A = (Vector((17.0, -5.0, 14.5)), Vector((-.6, 3.0, 6.6)))      # 机位、看哪儿

def build():
    global D, lin, cam
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    D = sets.Desk(MS(0)); lin = cast.lin()
    merge_static([D.lap, lin.root])
    cam = camera(A[0], A[1], 35, 2.2, (.6, 4.0, 7.2))

def pose(t):
    ms = MS(t); tex.show(D.screen, 'phone', ms); tex.show(D.call, 'call', ms)
    meet.lin_pose(lin, ms); D.rings_pose(ms)
    cam.location = A[0].lerp(A[1], .08*ramp(t, 0, DUR, 'lin'))         # 慢推 8%（离目标近 8%）
