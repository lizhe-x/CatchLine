# r_reply（第五版 A8）：小馆子，侧面双人（和 r_say 同一个机位），50 毫米上下，不动。从 Lin 前面偏左拍：她的脸是四分之三正面，
# Sam 在右边侧着身。手机背对镜头。片子第 0 秒 = PULL+0.9（r_back 拉到头），A 版 1.2 秒；B 版 3.2 秒（CUT=b；Lin 说「Thank you!」还没进 WAV）。
# 动作都在 bl/dine.py：Lin 看完手机上的回答抬头，笑着点头；Sam 点头、低头在本子上写。
import math, os
from kit3d import *
from people import *
from anim import *
import tex, sets, cast, dine

T0 = dine.REPLY0
def MS(t): return T0+t*1000
DUR = dine.REPLY_DUR_B if os.environ.get('CUT') == 'b' else dine.REPLY_DUR; CUTS = ()
STILLS = {'r-reply': .6}
CAM = ((-3.4, -17.0, 8.6), (1.2, 2.0, 6.75))      # 第二版小样：从 Lin 前面偏左一点拍，她转向 Sam 的脸是四分之三正面；Sam 是侧面（看得到眼睛、鼻子）
LENS = 45

def build():
    global R, lin, sam, cam
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    R = sets.Diner(MS(0)); lin = cast.lin(); sam = cast.sam()
    g1 = cast.extra('g1', '#A7B3C2', '#E2B590', '#4A3A30', 'lowbun'); g2 = cast.extra('g2', '#A9B8A8', '#A47458', '#2E2420', 'curly')
    for g, x, yw in ((g1, 14.3, .45), (g2, 17.7, -.45)):
        cast.sit(g, (x, 5.6, sets.Diner.SEAT), yw, sets.SQ, sets.Diner.FLOOR, fy=-.24, hl=(-.15, -.30, .21), hr=(.15, -.30, .21), head=(.05, 0, -yw*.9), smile=.9)
    merge_static([R.menu, R.stand, lin.root, sam.root])
    dine.bind(R)
    sc.render.film_transparent = False
    cam = camera(CAM[0], CAM[1], LENS, 4.0, (1.0, 2.0, 6.5))

def pose(t):
    ms = MS(t); tex.show(R.screen, 'phone', ms)
    dine.sam_pose(sam, ms); dine.lin_pose(lin, ms); dine.menu_pose(R, ms)
