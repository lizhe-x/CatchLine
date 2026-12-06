# r_open（A6、B5；剧本第三版 5.3）：白天的小馆子，全景 35 毫米，慢推。
# 0.0 Sam 从画面右边走进来（三步）；1.2 停在桌边，举手打招呼，笑；1.5 Lin 抬头，放下菜单。
# 静帧 03-restaurant-wide 取 1.7 秒：Sam 站在桌边、手还举着，Lin 刚抬头，菜单放在桌上，手机斜靠在桌牌上。
# 屏幕：餐厅这段之后有自己的实录（R-zh）；现在先用会议那条占位实录开头「正在听」的画面（远，看不清字）。
import math
from kit3d import *
from people import *
from anim import *
import tex, sets, cast
from cast import C as C2

def MS(t): return 600+t*1000            # 会话开头、还没人说话的时候：「实时」「正在听…」
DUR = 3.0; CUTS = ()
STILLS = {'03-restaurant-wide': 1.7}
LX, LY = -1.3, 3.75                     # Lin 坐在哪
SX, SY = 5.15, 1.9                       # Sam 停在哪
SAM = 8.2                               # Sam 比 Lin 大一号：站着的服务员要比坐着的客人高出一个头

def build():
    global R, lin, sam, cam
    sc = bpy.context.scene; sc.view_settings.exposure = .05
    R = sets.Diner(MS(0)); lin = cast.lin(); sam = cast.sam()
    # 远处一桌两位客人：不动、虚掉，安静地聊天
    g1 = cast.extra('g1', C2['sky'], '#E6B48E', '#5A3A28', 'lowbun'); g2 = cast.extra('g2', '#8FB59A', '#9C6B4E', '#2B1C14', 'curly')
    for g, x, yw in ((g1, 14.8, .8), (g2, 17.2, -.8)):
        g.pose(pos=(x, 5.6, sets.Diner.SEAT), yaw=yw, size=sets.SQ, hip=.145, hl=(-.15, -.30, .21), hr=(.15, -.30, .21), fl=(-.10, -.38, -.12), fr=(.10, -.38, -.12), kl=(0, -.14, .10), kr=(0, -.14, .10), head=(.05, 0, -yw*1.2), smile=.9)
    merge_static([R.menu, R.stand, lin.root, sam.root])
    sc.render.film_transparent = False
    cam = camera((-5.8, -17.5, 11.8), (.9, 1.8, 6.4), 35, .14, (.6, 1.4, 6.6))

def pose(t):
    tex.show(R.screen, 'phone', MS(t))
    k = ramp(t, 0, DUR, 'lin')
    # 镜头慢推 6%
    cam.location = Vector((-5.8, -17.5, 11.8)).lerp(Vector((-5.4, -16.6, 11.55)), k)
    # Sam：从右边走进来，1.2 秒停下，举手打招呼
    walk = 1-ramp(t, .9, 1.2); x = lerp(9.5, SX, ramp(t, 0, 1.2, 'out')); ph = t*2*math.pi*1.25
    wave = ramp(t, 1.15, 1.45); wv = math.sin((t-1.2)*9)*.05*wave
    L = 1.9/SAM                           # 腿拉长一点（软陶小人腿短，站着才比坐着的人高）
    sam.pose(pos=(x, SY, 1.9), yaw=-math.pi/2+.22, size=SAM,
             fl=(-.085, -.02+.10*math.sin(ph)*walk, .045-L+.05*max(0, math.cos(ph))*walk), fr=(.085, -.02-.10*math.sin(ph)*walk, .045-L+.05*max(0, -math.cos(ph))*walk),
             kl=(0, -.05, 0), kr=(0, -.05, 0),
             hl=(-.13, -.24, .30), hr=lerp((.22, -.05, .20), (.33+wv, -.10, .76), wave), bl=(-.10, .04, -.06), br=lerp((.10, .02, -.06), (.10, 0, -.06), wave),
             head=(.08, -.10*wave, -.10), look=(-.012, -.004), blink=blink(t, 7), smile=1.35)
    sam.hand[1].scale = lerp((1, 1, 1), (1.25, .62, 1.3), wave)      # 打招呼时手掌张开一点
    # Lin：低头看菜单 → 1.5 秒抬头，菜单放下
    up = ramp(t, 1.45, 1.8)
    lin.pose(pos=(LX, LY, sets.Diner.SEAT), yaw=.08, size=sets.SQ, hip=.145,
             hl=(-.17, -.30, lerp(.30, .20, up)), hr=(.17, -.30, lerp(.30, .20, up)), bl=(-.10, .02, -.06), br=(.10, .02, -.06),
             fl=(-.10, -.38, -.12), fr=(.10, -.38, -.12), kl=(0, -.14, .10), kr=(0, -.14, .10), lean=(lerp(.10, .03, up), 0),
             head=(lerp(.30, -.10, up), 0, lerp(0, .55, up)), look=(lerp(0, .022, up), lerp(-.02, .012, up)), blink=blink(t, 2), smile=lerp(.5, 1.1, up))
    lin.mouthK.set(0)
    R.menu.location = (LX+.15, LY-2.15, sets.Diner.TT+lerp(.95, .06, up)); R.menu.rotation_euler = (lerp(math.radians(62), math.radians(4), up), 0, .08)
