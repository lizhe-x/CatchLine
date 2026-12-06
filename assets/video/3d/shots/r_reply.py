# r_reply（第四版 A6、B7）：小馆子，双人，50 毫米，不动。从 Lin 前面拍：她说话时看得到她的脸（四分之三正面）、点在菜单上的手指，
# Sam 在右边侧着身点头、写字。手机背对镜头（看不清字：Lin 说话时不拍手机特写，第四版 3.3）。
# 片子第 0 秒 = PULL+1.1（会话的钟；拉回 0.9 秒再停 0.2 秒），到 e3+0.6（A 版）；B 版渲到 e3+2.6（CUT=b）。动作都在 bl/dine.py：
# 0.0 Lin 看着 Sam，左手伸向菜单；s3 手指点在烩饭的色块上，说 L2，嘴 = L2 的音量；说到「With salad」抬头笑一下。e3+0.2 Sam 点头，低头在本子上写。
# cues()：Lin 的嘴、脸前面、头顶在画面里的位置（0～1），给 3d/tools/cut.py 摆对话气泡（在她脸朝的那一边、嘴的高度往上一点，短尖角从旁边指到嘴，不压脸）。
import math, os
from kit3d import *
from people import *
from anim import *
import tex, sets, cast, dine

T0 = dine.REPLY0
def MS(t): return T0+t*1000
DUR = dine.REPLY_DUR_B if os.environ.get('CUT') == 'b' else dine.REPLY_DUR; CUTS = ()
STILLS = {'r-reply': round((dine.S3-T0)/1000+.5, 2)}
CAM = ((-3.4, -17.0, 8.6), (1.2, 2.0, 6.75))      # 第二版小样：从 Lin 前面偏左一点拍，她转向 Sam 的脸是四分之三正面；Sam 是侧面（看得到眼睛、鼻子）

def build():
    global R, lin, sam, cam
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    R = sets.Diner(MS(0)); lin = cast.lin(); sam = cast.sam()
    g1 = cast.extra('g1', '#A7B3C2', '#E2B590', '#4A3A30', 'lowbun'); g2 = cast.extra('g2', '#A9B8A8', '#A47458', '#2E2420', 'curly')
    for g, x, yw in ((g1, 14.3, .45), (g2, 17.7, -.45)):
        cast.sit(g, (x, 5.6, sets.Diner.SEAT), yw, sets.SQ, sets.Diner.FLOOR, fy=-.24, hl=(-.15, -.30, .21), hr=(.15, -.30, .21), head=(.05, 0, -yw*.9), smile=.9)
    merge_static([R.menu, R.stand, lin.root, sam.root])
    sc.render.film_transparent = False
    cam = camera(CAM[0], CAM[1], 45, 4.0, (1.0, 2.0, 6.5))

def pose(t):
    ms = MS(t); tex.show(R.screen, 'phone', ms)
    dine.sam_pose(sam, ms); dine.lin_pose(lin, ms); dine.menu_pose(R, ms)

def cues():
    """L2 说到一半时 Lin 的嘴、脸前面、头顶在画面里的位置（x 从左往右、y 从上往下，0～1）"""
    from bpy_extras.object_utils import world_to_camera_view
    pose((dine.S3+dine.E3)/2000-T0/1000); bpy.context.view_layer.update(); sc = bpy.context.scene
    def at(v): p = world_to_camera_view(sc, cam, v); return [round(p.x, 4), round(1-p.y, 4)]
    mo = lin.mouthK.o.matrix_world.translation; hp = lin.headp.matrix_world
    return dict(mouth=at(mo), face_front=at(hp @ Vector((0, -.26, .13))), head_top=at(hp @ Vector((0, 0, .46))), bubble='side-small')
