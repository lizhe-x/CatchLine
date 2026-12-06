# 人物对照表（不进片子，自查用）：Lin 正面、右后方、左侧，Priya，Sam 正面、左侧、右后方并排站，看发型、衣服从各个角度都对。
#   blender -b --factory-startup --python 3d/bl/run.py -- cast_sheet --res 1920x800 --spp 16 --still out/3d/draft --at 0
from kit3d import *
from people import *
import cast, sets
DUR = 1.0; STILLS = {'cast-sheet': 0}; CUTS = ()
def MS(t): return 0
def build():
    global P
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 1920, 800
    rbox('floor', (80, 40, .4), (0, 8, -.2), mat('fl', '#E9EFF5', .9), 0); rbox('bg', (80, .4, 40), (0, 12, 10), mat('bg', '#F4F7FB', .9), 0)
    P = [(cast.lin(), -12, 0), (cast.lin(), -6, math.pi*.80), (cast.lin(), 0, -math.pi/2), (cast.priya(), 6, 0), (cast.sam(), 12, 0), (cast.sam(), 18, -math.pi/2), (cast.sam(), 24, math.pi*.80)]
    area('key', (-10, -14, 16), (0, 0, 3), 10, 7000, srgb('#FFF1DE')[:3]); area('fill', (14, -10, 8), (0, 0, 3), 10, 2500, srgb('#E4EEFF')[:3]); world('#F4F7FB', .6)
    import os
    camera(*((Vector((18, -26, 6)), Vector((18, 0, 5.4)), 50) if os.environ.get('SHEET') == 'sam' else ((6, -52, 6), (6, 0, 3.4), 50)))
def pose(t):
    for p, x, yaw in P:
        p.pose(pos=(x, 0, 0), yaw=yaw, size=sets.SQ, smile=.9)
