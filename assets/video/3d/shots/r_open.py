# r_open（第五版 A4）：白天的小馆子，全景 35 毫米，慢推。机位是第三版的，不动。
# 镜头第 0 秒 = dine.OPEN0（a−3.0，B 版全用；A 版只用后 1.6 秒，preview.sh 用 --t0 1.4 渲）。2.55 起 Lin 的手伸向手机（第五版）。动作都在 bl/dine.py（和 r_talk、r_reply 同一个钟）：
# 0.4 Sam 从画面右边走进来；1.9 停在桌边，举手打招呼，笑；2.15 Lin 抬头，放下菜单。
# 静帧 03-restaurant-wide 取 2.45 秒：Sam 站在桌边、手还举着，Lin 刚抬头，菜单放在桌上，手机斜靠在桌牌上。
# 屏幕：餐厅自己的实录（占位：takes/sample-v4-r-en-zh），这时还没人说话，「实时」「正在听」（远，看不清字）。
import math
from kit3d import *
from people import *
from anim import *
import tex, sets, cast, dine
from cast import C as C2

T0 = dine.OPEN0
def MS(t): return T0+t*1000
DUR = dine.OPEN_DUR; CUTS = ()
STILLS = {'03-restaurant-wide': 2.45}
CAM = ((-5.8, -17.5, 11.8), (-5.4, -16.6, 11.55))      # 慢推 6%

def build():
    global R, lin, sam, cam
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    R = sets.Diner(MS(0)); lin = cast.lin(); sam = cast.sam()
    # 远处一桌两位客人：不动、虚掉，安静地聊天。和主角一样大，坐着脚踩地，衣服是灰一点的蓝和绿
    g1 = cast.extra('g1', '#A7B3C2', '#E2B590', '#4A3A30', 'lowbun'); g2 = cast.extra('g2', '#A9B8A8', '#A47458', '#2E2420', 'curly')
    for g, x, yw in ((g1, 14.3, .45), (g2, 17.7, -.45)):
        cast.sit(g, (x, 5.6, sets.Diner.SEAT), yw, sets.SQ, sets.Diner.FLOOR, fy=-.24, hl=(-.15, -.30, .21), hr=(.15, -.30, .21), head=(.05, 0, -yw*.9), smile=.9)
    merge_static([R.menu, R.stand, lin.root, sam.root])
    dine.bind(R)
    sc.render.film_transparent = False
    cam = camera(CAM[0], (.9, 1.8, 6.4), 35, .09, (.9, 1.6, 6.6))

def pose(t):
    ms = MS(t); tex.show(R.screen, 'phone', ms)
    cam.location = Vector(CAM[0]).lerp(Vector(CAM[1]), ramp(t, 0, DUR, 'lin'))
    dine.sam_pose(sam, ms); dine.lin_pose(lin, ms); dine.menu_pose(R, ms)
