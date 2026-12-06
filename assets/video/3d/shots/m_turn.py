# m_turn（第四版 A3、B3）：同一张书桌，从电脑后面看 Lin 的脸。镜头不动，44 毫米。
# 0.0 她的眼睛已经在屏幕上（看 Priya）；s4−0.3 吸一口气，身子直一点；s4～e4 说 L1：嘴 = L1 的音量，「Yes」时轻点头，右手抬起比划一下；
# e4+0.2 笑，肩膀松下来。到 e4+0.6 结束。动作都在 bl/meet.py 的 lin_pose（和 m_talk 同一个函数、同一个钟，切过来时姿势接得上）。
# 片子第 0 秒 = PULL+1.1（会话的钟）。屏幕贴图照这一刻取（从这边看不到屏幕，只为前后一致）。
# 电脑屏幕盖比她的眼睛高，正后方拍会被挡住，所以机位在手机那一侧、电脑后面斜着看她；手机背面和支架从盖子右沿旁边露出来。
# cues()：Lin 的嘴、脸前面、头顶在画面里的位置（0～1），给 3d/tools/cut.py 摆对话气泡：气泡在她脸朝的那一边（画面右边），尖角从旁边指到嘴，不压脸。
import math
from kit3d import *
from people import *
from anim import *
import tex, sets, cast, meet

T0 = meet.TURN0
def MS(t): return T0+t*1000
DUR = meet.TURN_DUR; CUTS = ()
STILLS = {'02-desk-front': round((meet.S4-T0)/1000+.6, 2)}

def build():
    global D, lin, cam
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    D = sets.Desk(MS(0)); lin = cast.lin()
    merge_static([D.lap, lin.root])
    cam = camera((13.6, 9.6, 12.4), (.6, -.3, 7.7), 44, .6, (0, 1.3, 9.0))

def pose(t):
    ms = MS(t); tex.show(D.screen, 'phone', ms); tex.show(D.call, 'call', ms)
    meet.lin_pose(lin, ms)

def cues():
    """L1 说到一半时 Lin 的嘴、脸前面、头顶在画面里的位置（x 从左往右、y 从上往下，0～1）"""
    from bpy_extras.object_utils import world_to_camera_view
    pose((meet.S4+meet.E4)/2000-T0/1000); bpy.context.view_layer.update(); sc = bpy.context.scene
    def at(v): p = world_to_camera_view(sc, cam, v); return [round(p.x, 4), round(1-p.y, 4)]
    mo = lin.mouthK.o.matrix_world.translation; hp = lin.headp.matrix_world
    return dict(mouth=at(mo), face_front=at(hp @ Vector((0, -.26, .13))), head_top=at(hp @ Vector((0, 0, .46))), bubble='side')
