# call_bust（剧本第三版 5.2、5.3）：会议窗口大格子里的同事，半身、身后是她家里的一面墙。渲成小图，由套件的 scenes/screen-call.html 放进会议窗口。
# t 就是会话的钟（秒）：嘴 = 那一刻 Priya 自己那几句的音量（tex.vol(ms, 'priya')，Lin 说 L1 时她的嘴不动），隔几秒眨眼，说话时头轻轻动。
# 第四版第 5 节：s3 往前倾问人，e3 起看着镜头等回答（头微微歪一点），e4+0.2 笑、点头两下。
# 出图：tools/stills.sh 按别的镜头要的时刻出，文件名是会话的毫秒（$TEX/bust/<毫秒>.png）。大小照会议窗口的大格子（760×340 的 1.5 倍）。
import math
from kit3d import *
from people import *
from anim import *
import os
import tex, cast, sets, meet

DUR = 26.0; STILLS = {}; CUTS = ()
def MS(t): return t*1000
def still_name(t): return f'{round(t*1000):06d}'
RES = tuple(round(v*float(os.environ.get('BUST_SCALE', 1))) for v in (1140, 510))     # 小样用 BUST_SCALE=.5

def build():
    global p, cam
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = RES; sc.view_settings.exposure = .1
    p = cast.priya()
    wall = mat('bwall', '#E3E9EF', .9, spec=.15); rbox('bw', (40, .4, 30), (0, 6, 8), wall, 0)
    rbox('shelf', (4.5, 1.0, .3), (-4.4, 5.3, 6.1), clay('shelf', '#E8C9A0', .5), .08, 3)
    for i, (c, h) in enumerate((('#9DBBE3', 1.5), ('#FF9A7A', 1.2), ('#F6EFE3', 1.7), ('#1F4A4E', 1.3))): rbox('bk', (.42, .8, h), (-5.9+i*.5, 5.3, 6.25+h/2), clay('bk%d' % i, c, .6, bump=0), .06, 3, (0, 0 if i != 3 else -.25, 0))
    sets.plant(4.2, 4.6, 0, 3.0, '#F6EFE3')
    rbox('chairb', (4.6, .6, 4.2), (0, 1.9, 4.2), clay('pch', '#3E4B57', .55), .3, 5)
    area('key', (-6, -9, 10), (0, 0, 5), 6, 1700, srgb('#FFF0DC')[:3]); area('fill', (8, -8, 7), (0, 0, 5), 7, 650, srgb('#E2ECFF')[:3]); area('rim', (4, 7, 11), (0, 0, 6), 4, 700, srgb('#FFE3C4')[:3])
    world('#EEF2F7', .6)
    cam = camera((0, -16, 4.6), (0, 0, 4.0), 50, .45, (0, -1, 4.5))

def pose(t):
    ms = MS(t); v = tex.vol(ms, 'priya'); talk = min(1, v*1.35)
    nodk = .04*math.sin(t*2.3)*min(1, v*2)
    nod, lean, tilt, happy = meet.priya_motion(ms)       # a−1.2 点头、s3 往前倾、等回答歪头、Lin 答完笑着点头（第四版第 5 节）
    p.pose(pos=(0, 0, 0), yaw=0, size=sets.SQ*1.0, hl=(-.17, -.10, .14), hr=(.17, -.10, .14), bl=(-.08, 0, -.05), br=(.08, 0, -.05), lean=(.09*lean, 0),
           head=(nodk+.09*nod+.05*lean, .07*tilt, .04*wob(t, 3, .5)), look=(0, .002+.004*lean), blink=blink(t, 5, 3.6), smile=.75-.35*talk+.25*happy)
    p.mouthK.set(talk)
