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
    # 远处一桌两位客人：不动、虚掉，安静地聊天。和主角一样大，坐着脚踩地，衣服是灰一点的蓝和绿
    g1 = cast.extra('g1', '#A7B3C2', '#E2B590', '#4A3A30', 'lowbun'); g2 = cast.extra('g2', '#A9B8A8', '#A47458', '#2E2420', 'curly')
    for g, x, yw in ((g1, 14.3, .45), (g2, 17.7, -.45)):
        cast.sit(g, (x, 5.6, sets.Diner.SEAT), yw, sets.SQ, sets.Diner.FLOOR, fy=-.24, hl=(-.15, -.30, .21), hr=(.15, -.30, .21), head=(.05, 0, -yw*.9), smile=.9)
    merge_static([R.menu, R.stand, lin.root, sam.root])
    sc.render.film_transparent = False
    cam = camera((-5.8, -17.5, 11.8), (.9, 1.8, 6.4), 35, .09, (.9, 1.6, 6.6))

def pose(t):
    tex.show(R.screen, 'phone', MS(t))
    k = ramp(t, 0, DUR, 'lin')
    # 镜头慢推 6%
    cam.location = Vector((-5.8, -17.5, 11.8)).lerp(Vector((-5.4, -16.6, 11.55)), k)
    # Sam：从右边走进来，1.2 秒停下，举手打招呼
    walk = 1-ramp(t, .9, 1.2); x = lerp(9.5, SX, ramp(t, 0, 1.2, 'out')); ph = t*2*math.pi*1.25
    wave = ramp(t, 1.15, 1.45); wv = math.sin((t-1.2)*9)*.05*wave
    # 站在抬高了的地上（sets.Diner.FLOOR），腿是正常长度
    sam.pose(pos=(x, SY, sets.Diner.FLOOR), yaw=-math.pi/2+.22, size=SAM,
             fl=(-.085, -.02+.10*math.sin(ph)*walk, .045+.05*max(0, math.cos(ph))*walk), fr=(.085, -.02-.10*math.sin(ph)*walk, .045+.05*max(0, -math.cos(ph))*walk),
             kl=(0, -.05, 0), kr=(0, -.05, 0),
             # 右手（远的那只）在胸前拿着点菜本；左手（近镜头这只）弯着胳膊抬到脸旁边，手心朝 Lin、往镜头这边偏一点，左右摆
             hl=(-.07, -.25, .33), hlr=(-1.15, 0, .25), bl=(-.06, -.04, -.08),
             hr=lerp((.22, -.05, .20), (.345, -.12, .64), wave), br=lerp((.10, .02, -.06), (.15, .03, -.12), wave),
             head=(.08, -.10*wave, -.10), look=(-.012, -.004), blink=blink(t, 7), smile=1.35)
    # Lin：低头看菜单 → 1.5 秒抬头，菜单放下
    up = ramp(t, 1.45, 1.8)
    cast.sit(lin, (LX, LY, sets.Diner.SEAT), .08, sets.SQ, sets.Diner.FLOOR, fy=-.28, fx=.11,
             hl=(-.17, -.30, lerp(.30, .20, up)), hr=(.17, -.30, lerp(.30, .20, up)), bl=(-.10, .02, -.06), br=(.10, .02, -.06), lean=(lerp(.10, .03, up), 0),
             head=(lerp(.30, -.10, up), 0, lerp(0, .55, up)), look=(lerp(0, .022, up), lerp(-.02, .012, up)), blink=blink(t, 2), smile=lerp(.5, 1.1, up))
    lin.mouthK.set(0)
    R.menu.location = (LX+.15, LY-2.15, sets.Diner.TT+lerp(.95, .06, up)); R.menu.rotation_euler = (lerp(math.radians(62), math.radians(4), up), 0, .08)
