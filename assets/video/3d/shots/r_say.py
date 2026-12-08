# r_say（第五版 A6，重头镜头）：小馆子，侧面双人（和 r_reply 同一个机位），不动。手机读出 Lin 那句的英语（SPEAK0 到 s(R2)）。
# 手机背对 Lin 的脸、斜靠在桌牌上；画面里看得到手机、Sam 的脸和上身、Lin 的四分之三侧脸。
# 动作都在 bl/dine.py：Sam 身子往手机那边倾、头歪过去侧耳听，读完点头两下；Lin 看着 Sam，嘴闭着，手收在桌上。
# 手机在说话的三维提示：屏幕亮一点、整个手机轻轻一颤（主要靠二维叠加层的手机气泡和三道声波弧，3d/tools/overlay.html）。
# cues()：手机顶上、手机中心、Sam 的头在画面里的位置（0～1），给 3d/tools/cut.py 摆手机的气泡（尖角指着手机）和声波弧（从手机指向 Sam）。
import math, os
from kit3d import *
from people import *
from anim import *
import tex, sets, cast, dine
from r_reply import CAM, LENS

T0 = dine.SAY0
def MS(t): return T0+t*1000
DUR = dine.SAY_DUR; CUTS = ()
STILLS = {'r-say': round((dine.SPEAK0+dine.SPEAK1)/2000-T0/1000, 2)}

def build():
    global R, lin, sam, cam, BASE_ROT, BASE_K
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    R = sets.Diner(MS(0)); lin = cast.lin(); sam = cast.sam()
    g1 = cast.extra('g1', '#A7B3C2', '#E2B590', '#4A3A30', 'lowbun'); g2 = cast.extra('g2', '#A9B8A8', '#A47458', '#2E2420', 'curly')
    for g, x, yw in ((g1, 14.3, .45), (g2, 17.7, -.45)):
        cast.sit(g, (x, 5.6, sets.Diner.SEAT), yw, sets.SQ, sets.Diner.FLOOR, fy=-.24, hl=(-.15, -.30, .21), hr=(.15, -.30, .21), head=(.05, 0, -yw*.9), smile=.9)
    merge_static([R.menu, R.stand, lin.root, sam.root])
    dine.bind(R)
    sc.render.film_transparent = False
    cam = camera(CAM[0], CAM[1], LENS, 4.0, (1.0, 2.0, 6.5))
    BASE_ROT = tuple(R.stand.rotation_euler); BASE_K = scr_bsdf().inputs['Emission Strength'].default_value

def scr_bsdf(): return next(n for n in R.screen.id_data.nodes if n.type == 'BSDF_PRINCIPLED')

def speaking(ms): return ramp(ms/1000, dine.SPEAK0/1000, dine.SPEAK0/1000+.15)*(1-ramp(ms/1000, dine.SPEAK1/1000-.1, dine.SPEAK1/1000+.1))

def pose(t):
    ms = MS(t); tex.show(R.screen, 'phone', ms)
    dine.sam_pose(sam, ms); dine.lin_pose(lin, ms); dine.menu_pose(R, ms)
    k = speaking(ms)
    scr_bsdf().inputs['Emission Strength'].default_value = BASE_K*(1+.18*k)          # 屏幕亮一点
    j = .012*k*(math.sin(t*47)*.6+math.sin(t*83)*.4)                                             # 轻轻一颤（喇叭在响）
    R.stand.rotation_euler = (BASE_ROT[0]+j, BASE_ROT[1], BASE_ROT[2]+j*.5)

def cues():
    """手机读到一半时：手机顶上、中心，Sam 的头（耳朵那一侧）在画面里的位置（x 从左往右、y 从上往下，0～1）"""
    from bpy_extras.object_utils import world_to_camera_view
    pose((dine.SPEAK0+dine.SPEAK1)/2000-T0/1000); bpy.context.view_layer.update(); sc = bpy.context.scene
    def at(v): p = world_to_camera_view(sc, cam, v); return [round(p.x, 4), round(1-p.y, 4)]
    hp = sam.headp.matrix_world
    return dict(phone_top=at(dine.phone_at(R, 196, 0)), phone=at(dine.phone_at(R, 196, 426)), phone_bottom=at(dine.phone_at(R, 196, 852)),
                sam_head=at(hp @ Vector((0, 0, .20))), sam_ear=at(hp @ Vector((-.22, 0, .16))))
