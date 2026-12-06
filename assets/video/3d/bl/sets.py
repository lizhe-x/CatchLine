# 两个场景（剧本第三版第 4 节）：desk() 家里的工作角，diner() 白天的小馆子。每个场景一个函数，所有镜头都调同一个。
# 单位：1 = 10 厘米（照 CouchShip）。小人用 size=SQ。地面 z = 0。
import math, bpy
from mathutils import Vector, Matrix, Euler
from kit3d import srgb, mat, rbox, slab, bsdf, phone, laptop, area, world, parent, new_obj, smooth, image_screen
from people import clay, lathe, ball, glowy
from cast import C
import tex

SQ = 7.0                 # 小人的大小
K = 12.5                 # 笔记本、手机放大多少（真实尺寸 × K / 10）：小人是大头的软陶，道具跟着放大一点才不显得是玩具屋
LID = 106                # 屏幕盖张开的角度

def wood(name, a='#E8C9A0', b='#CFA477', scale=(.35, 5, 1)):
    m = mat(name, a, .45); N = m.node_tree.nodes; L = m.node_tree.links; tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1.6; no.inputs['Detail'].default_value = 8
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = srgb(a); mx.inputs['B'].default_value = srgb(b)
    L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], no.inputs['Vector']); L.new(no.outputs['Fac'], mx.inputs['Factor']); L.new(mx.outputs['Result'], bsdf(m).inputs['Base Color']); return m

def screen_strength():
    """场景压暗了多少，屏幕就提亮多少，白的还是白的（照 CouchShip closeup.PhoneCU）"""
    return 1.12/2**bpy.context.scene.view_settings.exposure

def plant(x, y, z, s=1.0, pot=None):
    pm = clay('pot'+str(x), pot or C['coral'], .5); lf = clay('leaf', '#5E9A6B', .55, bump=.1); lf2 = clay('leaf2', '#7DB384', .55, bump=.1)
    P = [lathe('pot', [(0, 0), (.42, 0), (.50, .62), (.54, .66), (.54, .74), (0, .74)], pm, 36), lathe('soil', [(0, .70), (.49, .70), (0, .71)], clay('soil', '#5B4334', .8), 24)]
    for i in range(9):
        a = i*2.4; r = .18+.05*(i % 3); b = ball('lf', .22, lf if i % 2 else lf2, (.55, 1, .32), (r*math.cos(a), r*math.sin(a), .95+.12*(i % 4)), 20); b.rotation_euler = (math.radians(55), 0, a+math.pi/2); P.append(b)
    g = parent(P, 'plant'); g.location = (x, y, z); g.scale = (s,)*3; return g

def mug(x, y, z, color, s=1.0, yaw=0):
    m = clay('mug'+color, color, .42); o = lathe('mug', [(0, 0), (.36, 0), (.40, .04), (.41, .12), (.41, .92), (.39, .95), (.365, .92), (.36, .16), (0, .14)], m, 48)
    bpy.ops.mesh.primitive_torus_add(major_radius=.24, minor_radius=.055, major_segments=32, minor_segments=12, location=(.43, 0, .50), rotation=(math.pi/2, 0, 0)); h = bpy.context.object; h.data.materials.append(m); smooth(h)
    cf = lathe('coffee', [(0, .78), (.365, .78), (0, .781)], clay('coffee', '#6B4A33', .25, bump=0), 32)
    g = parent([o, h, cf], 'mug'); g.location = (x, y, z); g.scale = (s,)*3; g.rotation_euler = (0, 0, yaw); return g

def stand_phone(lap_group, ms, x=.094, tilt=10, turn=-6):
    """手机支架：立在笔记本键盘区最上沿（合页和键盘之间），手机竖着、略偏右、往后仰 tilt 度、朝 Lin 转一点（负数 = 朝她那边）。
    Lin 看手机时眼睛还落在屏幕那一块，看起来是在「看会议」。坐标在笔记本里（米，没放大）：x 右，y 往屏幕那边是 +，z 上；键帽顶约 z .0135。
    支架是软陶的：底板压在最上面一两排键上（键被盖住，不穿插），后面一块斜撑，前面一道小托边托住手机底边。"""
    PW, PH, PD = .0719, .1496, .0082
    cm = clay('pstandc', '#2E3B3D', .45, bump=.03)
    st = bpy.data.objects.new('pstand', None); bpy.context.scene.collection.objects.link(st); st.parent = lap_group
    st.location = (x, -.031, .0137); st.rotation_euler = (0, 0, math.radians(turn))
    up = Vector((0, math.sin(math.radians(tilt)), math.cos(math.radians(tilt)))); back = Vector((0, math.cos(math.radians(tilt)), -math.sin(math.radians(tilt))))
    bot = Vector((0, .002, .0075))                                           # 手机底边（背面那条棱往前一点）
    c = bot+up*(PH/2)+back*(PD/2)
    ph, node, sm = phone(tex.path('phone', ms), strength=screen_strength()); bsdf(sm).inputs['Specular IOR Level'].default_value = .05
    ph.parent = st; ph.location = c; ph.rotation_euler = (math.radians(90-tilt), 0, 0)
    cb = rbox('cambump', (.026, .026, .0018), (.019, .057, -.0049), clay('cbump', '#3A4042', .35, bump=0), .006, 3); cb.parent = ph      # 背面的镜头模组：正面机位里认得出是手机背面
    P = [rbox('sbase', (.064, .036, .0045), (0, .001, .00225), cm, .0018, 3),                                   # 底板
         rbox('slip', (.060, .0055, .0075), (0, bot.y-.0030, .0045+.0030), cm, .0022, 3),                     # 前面托住手机底边的小托边
         rbox('sback', (.050, .0045, .085), tuple(bot+up*.046+back*(PD+.0024)), cm, .0018, 3, (math.radians(-tilt), 0, 0)),   # 斜撑，贴着手机背面
         rbox('sfoot', (.040, .016, .006), (0, .010, .0045+.003), cm, .002, 3)]                               # 斜撑脚下的一块
    for o in P: o.parent = st
    return ph, node, st

class Desk:
    """家里的工作角：浅木桌、浅灰蓝的墙（#F4F7FB）、左边一扇窗。笔记本开着会议窗口，手机立在键盘区最上沿的小支架上（屏幕前面、略偏右）。
    Lin 坐在原点，脸朝 +Y（看笔记本）；她的右手边是 +X，手机也在 +X 那边。"""
    SEAT = 5.4; TOP = 5.75; LAPY = 4.4      # 椅面高、桌面高、笔记本合页离 Lin 多远
    def __init__(self, ms, call_ms=None):
        sc = bpy.context.scene
        # 房间：地、前墙（笔记本后面）、后墙（Lin 身后，正面镜头看得到）、左墙开窗
        rbox('floor', (60, 60, .4), (0, 4, -.2), wood('floor', '#D9BE9A', '#BE9C73', (.25, 3, 1)), 0)
        wallm = mat('wall', C['paper'], .92, spec=.2)
        rbox('wallF', (60, .4, 30), (0, 13.5, 15), wallm, 0); rbox('wallB', (60, .4, 30), (0, -24, 15), mat('wallB', '#E9EFF5', .92, spec=.2), 0)
        # 左墙：窗洞两边、上下各一块墙，中间是窗
        WX = -11.5; WY0, WY1, WZ0, WZ1 = 1.0, 11.0, 6.0, 17.0
        for (y0, y1, z0, z1) in ((-24, WY0, 0, 30), (WY1, 14, 0, 30), (WY0, WY1, 0, WZ0), (WY0, WY1, WZ1, 30)):
            rbox('wallL', (.4, y1-y0, z1-z0), (WX, (y0+y1)/2, (z0+z1)/2), wallm, 0)
        fm = clay('frame', '#FFFFFF', .5, bump=0)
        for (y, z, sy, sz) in ((WY0, (WZ0+WZ1)/2, .35, WZ1-WZ0+.35), (WY1, (WZ0+WZ1)/2, .35, WZ1-WZ0+.35), ((WY0+WY1)/2, WZ0, WY1-WY0, .45), ((WY0+WY1)/2, WZ1, WY1-WY0, .35), ((WY0+WY1)/2, (WZ0+WZ1)/2, .18, WZ1-WZ0), ((WY0+WY1)/2, (WZ0+WZ1)/2+1.5, WY1-WY0, .16)):
            rbox('wf', (.5, sy, sz), (WX+.05, y, z), fm, .05, 3)
        sky = new_obj('sky', bpy.data.meshes.new('sky')); sky.data.from_pydata([(WX-6, -20, -5), (WX-6, 30, -5), (WX-6, 30, 40), (WX-6, -20, 40)], [], [(0, 1, 2, 3)]); sky.data.materials.append(mat('skym', '#000000', 1, emis='#EAF3FB', strength=1.6))
        rbox('sill', (1.4, WY1-WY0+.6, .25), (WX+.5, (WY0+WY1)/2, WZ0-.1), fm, .06, 3)
        plant(WX+.55, 3.2, WZ0+.02, 1.2, C['sky'])
        # 桌子
        T = self.TOP; wd = wood('desk')
        rbox('desk', (13, 7.0, .45), (0, 5.2, T-.225), wd, .12, 4)
        for sx in (-1, 1):
            for sy in (-1, 1): rbox('leg', (.45, .45, T-.45), (sx*6.0, 5.2+sy*3.0, (T-.45)/2), wd, .08, 3)
        # 椅子（Lin 身后，正面镜头里看得到椅背）
        chm = clay('chair', C['sun'], .5); rbox('seat', (3.4, 3.2, .5), (0, -.35, self.SEAT-.25), chm, .22, 5); rbox('back', (3.5, .55, 2.1), (0, -2.0, self.SEAT+1.25), chm, .26, 5, (math.radians(-8), 0, 0))
        rbox('post', (.5, .5, self.SEAT-.5), (0, -.35, (self.SEAT-.5)/2), clay('chairleg', '#9AA7AE', .4), .1, 3)
        # 笔记本：合页离 Lin LAPY，屏幕朝 Lin（-Y）
        g, lid, node, sm = laptop(tex.path('call', call_ms if call_ms is not None else ms), strength=screen_strength()*.92, lid_angle=LID, color='#C4C7CB'); g.scale = (K,)*3; g.location = (0, self.LAPY, T)
        bsdf(sm).inputs['Specular IOR Level'].default_value = .08
        self.lap, self.lid, self.call = g, lid, node
        self.phone, self.screen, self.pstand = stand_phone(g, ms, x=.114, turn=-13)      # 往右挪一点、朝 Lin 多转一点：正面机位里手机背面和支架从屏幕盖右沿露出来
        # 桌上的东西：珊瑚色马克杯、本子和笔、小绿植
        mug(-4.3, 2.9, T, C['coral'], 1.0, .5)
        nb = rbox('notebook', (2.2, 2.9, .14), (3.9, 1.9, T+.07), clay('nb', C['sky'], .6, bump=.02), .06, 3, (0, 0, -.18)); rbox('pages', (2.05, 2.75, .02), (3.9, 1.9, T+.15), clay('pg', '#FFFDF7', .7, bump=0), .01, 2, (0, 0, -.18))
        rbox('pen', (.14, 2.1, .14), (5.15, 1.7, T+.1), clay('penb', C['teal_dk'], .4, bump=0), .06, 3, (0, 0, -.25))
        plant(4.9, 6.8, T, .85, C['cream'])
        # Lin 身后的墙（正面镜头的背景，虚掉）：一块搁板、几本书、一盆小植物、一幅只有色块的画
        sh = wood('shelf', '#EBD3B0', '#D8B88E'); rbox('shelf', (7, 1.3, .3), (-4.5, -23.1, 9.6), sh, .08, 3)
        for i, (c, h, tilt) in enumerate((('#9DBBE3', 1.9, 0), (C['coral'], 1.6, 0), (C['cream'], 2.1, 0), (C['teal'], 1.7, 0), (C['sun'], 1.5, -.28))):
            rbox('book', (.48, 1.0, h), (-7.2+i*.56+(.18 if tilt else 0), -23.1, 9.75+h/2), clay('book%d' % i, c, .6, bump=0), .06, 3, (0, tilt, 0))
        plant(-2.4, -23.1, 9.75, .9, C['coral'])
        fr = rbox('frame', (4.2, .2, 3.2), (6.2, -23.75, 10.6), clay('pframe', '#FFFFFF', .5, bump=0), .08, 3)
        rbox('art', (3.6, .1, 2.6), (6.2, -23.62, 10.6), clay('art', C['paper'], .8, bump=0), .02, 2)
        for (x, z, w, h, c) in ((5.2, 11.0, 1.4, 1.2, C['sky']), (6.8, 10.1, 1.6, .9, C['coral']), (7.3, 11.3, .7, .7, C['sun'])):
            rbox('blob', (w, .08, h), (x, -23.55, z), clay('art'+c, c, .7, bump=0), min(w, h)*.45, 4)
        # 光：左边窗户的大面光（主光），右前补一点，头顶一点柔光，屋里底色偏冷白
        self.key = area('key', (WX-3, 6.5, 12.5), (0, 3, 7), 10, 5200, srgb('#FFF1DE')[:3], 10)
        area('fill', (10, -9, 11), (0, 2, 7), 9, 1300, srgb('#E4EEFF')[:3])
        area('top', (1, 2, 20), (0, 2, 6), 12, 900, srgb('#FFF6EA')[:3])
        area('rim', (-3, 9, 13), (0, 0, 8), 4, 900, srgb('#FFF4E6')[:3])          # 屏幕那边打过来一点，头发后面不是一团黑
        world(C['paper'], .7)


def glass(name, tint='#DDEEF2'):
    """水杯：一点点透、亮的边（EEVEE 里够用，不追求真玻璃）"""
    m = mat(name, tint, .05, spec=.9); b = bsdf(m); b.inputs['Transmission Weight'].default_value = .85; b.inputs['IOR'].default_value = 1.3
    return m

class Diner:
    """白天的小馆子，客人不多（剧本第三版第 4 节，第 7 节风险 2：实录在安静房间里做，所以不画成吵闹的饭点）。
    靠窗卡座：Lin 坐在长凳上，脸朝 -Y；桌子在她前面；窗在她身后那面墙（+Y），窗外是虚掉的街；窗光从右边（+X）来，头顶两盏暖色吊灯。
    手机斜靠在桌上的三角桌牌上，屏幕朝 Lin；菜单对折，上面只有色块，不写真字。"""
    TT = 4.75; SEAT = 3.4
    # 桌牌和手机（第四版 4.1「越肩」「看手机」）：从 Lin 正前方挪到桌子靠 Sam 那边一点，整个转过来，屏幕对着 Lin 的脸。
    # 这样越肩机位（Lin 身后、靠 Sam 那一侧）看得到屏幕和 Sam 的脸，看手机机位里 Sam 的围裙、点菜本在手机左上方的背景里
    # 第二版小样：屏幕不再正对 Lin 的脸（那样「看手机」正着拍就得穿过她的头），往卡座那边转回来一点，朝着 Lin 左肩后面的越肩机位；
    # Lin 斜着 30 度看它，「越肩」推进去就是一条直线，推到头手机正对镜头
    PHONE_AT = (1.0, .5, .22)
    MENU_DOWN = (-1.15, 1.6, 4.81)        # 菜单放下后在哪（Lin 面前的桌上）            # 桌牌中心 x、y，转多少（弧度，正数 = 屏幕往 Lin 那边转）
    FLOOR = 2.25          # 地面抬到这儿：坐着的人脚正好踩在地上（小人腿短，不抬地面脚就吊在半空，像小孩坐高凳）。桌面、凳面、镜头都不动
    def __init__(self, ms):
        T = self.TT
        F = self.FLOOR
        rbox('floor', (70, 60, .4), (0, 0, F-.2), wood('dfloor', '#D2B38C', '#B8946A', (.3, 2.5, 1)), 0)
        wm = mat('dwall', '#F6EFE3', .9, spec=.2); low = clay('wains', C['teal'], .55, bump=.04)
        # 后墙（窗户那面）：窗台以下是深青色护墙板，上面一整排大窗
        WY = 8.5; WZ0, WZ1 = 6.2, 16.5
        rbox('wallLow', (70, .5, WZ0), (0, WY, WZ0/2), low, .05, 2); rbox('wallTop', (70, .5, 8), (0, WY, WZ1+4), wm, 0)
        fm = clay('dframe', '#FFFDF8', .5, bump=0)
        for x in range(-30, 31, 6): rbox('mull', (.32, .6, WZ1-WZ0), (x, WY, (WZ0+WZ1)/2), fm, .05, 2)
        rbox('sillD', (70, 1.0, .3), (0, WY-.3, WZ0), fm, .06, 2); rbox('headD', (70, .6, .4), (0, WY, WZ1), fm, .05, 2)
        # 窗外的街：远处一张发光的面，上面几块淡色的楼和树（景深会把它们虚掉）
        st = new_obj('street', bpy.data.meshes.new('street')); st.data.from_pydata([(-120, 75, -10), (120, 75, -10), (120, 75, 70), (-120, 75, 70)], [], [(0, 1, 2, 3)]); st.data.materials.append(mat('streetm', '#000000', 1, emis='#EEF5FA', strength=1.5))
        for i, (x, w, h, c) in enumerate(((-46, 18, 44, '#F3E3CF'), (-24, 14, 34, '#E7EEF6'), (-6, 16, 50, '#F6D9C8'), (14, 18, 38, '#E2ECE4'), (35, 16, 46, '#F2E6D2'), (56, 14, 32, '#E5EAF3'))):
            rbox('bld', (w, 1, h), (x, 70, h/2-6), mat('bld%d' % i, '#000000', 1, emis=c, strength=1.25), .2, 2)
        # 卡座：长凳 + 深青色软包靠背
        uph = clay('booth', C['teal'], .62, bump=.15); bw = wood('boothw', '#E1C29A', '#C9A57B')
        rbox('benchBase', (9.0, 3.0, self.SEAT-.5-F), (-1.0, 3.9, F+(self.SEAT-.5-F)/2), bw, .1, 3)
        rbox('benchSeat', (9.0, 3.0, .7), (-1.0, 3.9, self.SEAT-.3), uph, .3, 5)
        rbox('benchBack', (9.0, .9, 4.6), (-1.0, 5.45, self.SEAT+2.0), uph, .42, 6, (math.radians(-6), 0, 0))
        for x in (-4.2, -1.0, 2.2): rbox('tuft', (.12, .1, 3.8), (x, 4.98, self.SEAT+2.0), clay('tuftc', C['teal_dk'], .6, bump=0), .05, 2, (math.radians(-6), 0, 0))
        # 桌子：浅木桌面，一根柱子
        tw = wood('dtable', '#EBCFA6', '#D4B184')
        rbox('dtop', (7.6, 4.2, .32), (-.8, .3, T-.16), tw, .12, 4)
        lathe('ped', [(0, 0), (.85, 0), (.85, .14), (.32, .34), (.3, T-.4-F), (0, T-.4-F)], clay('ped', '#3B4650', .4), 40).location = (-.8, .3, F)
        # 桌上：对折的菜单（色块，不写字）、两杯水、珊瑚色餐巾卷、盐和胡椒瓶、三角桌牌和靠着它的手机
        self.menu = self.make_menu()
        g1 = lathe('glass', [(0, 0), (.34, 0), (.37, .02), (.42, 1.25), (.38, 1.25), (.33, .06), (0, .06)], glass('glassm'), 40); g1.location = (-2.1, -1.2, T)
        lathe('water', [(0, .06), (.33, .06), (.39, .9), (0, .9)], glass('waterm', '#CFE6EE'), 32).location = (-2.1, -1.2, T)
        g2 = lathe('glass', [(0, 0), (.34, 0), (.37, .02), (.42, 1.25), (.38, 1.25), (.33, .06), (0, .06)], glass('glassm2'), 40); g2.location = (-3.3, 1.5, T)
        rbox('napkin', (1.6, .42, .42), (-3.6, -.6, T+.21), clay('napk', C['coral'], .7, bump=.1), .2, 5, (0, 0, .25))
        for i, c in enumerate(('#FFFFFF', '#3B3B3B')):
            s = lathe('shaker', [(0, 0), (.20, 0), (.22, .05), (.22, .55), (.16, .66), (.10, .70), (0, .72)], clay('sh'+c, c, .35, bump=0), 24); s.location = (-4.1+i*.55, 1.95, T)
        # 三角桌牌（只有一个色块圆点，不写餐厅名）和斜靠在上面的手机，屏幕朝 Lin
        PX, PY, PR = self.PHONE_AT; lean = math.radians(66)
        tg = bpy.data.objects.new('tentg', None); bpy.context.scene.collection.objects.link(tg); tg.location = (PX, PY, T); tg.rotation_euler = (0, 0, PR)
        cm = clay('tent', C['cream'], .55, bump=0)
        for sgn in (-1, 1):
            rbox('tentS', (1.15, .07, .95), (0, -.62+sgn*.15, .44), cm, .03, 2, (sgn*math.radians(17), 0, 0)).parent = tg
        ball('tentDot', .17, clay('tdot', C['coral'], .5, bump=0), (1, .3, 1), (0, -.62-.31, .48)).parent = tg
        st_ = bpy.data.objects.new('pstand', None); bpy.context.scene.collection.objects.link(st_); st_.location = (0, .02, .02); st_.rotation_euler = (lean, 0, math.pi); st_.scale = (K,)*3; st_.parent = tg
        ph, node, sm = phone(tex.path('phone', ms), strength=screen_strength()); bsdf(sm).inputs['Specular IOR Level'].default_value = .05
        ph.parent = st_; ph.location = (0, .0748+.0006, -.0041); self.phone, self.screen, self.stand = ph, node, st_
        cb = rbox('cambump', (.026, .026, .0018), (.019, .057, -.0049), clay('cbump', '#3A4042', .35, bump=0), .006, 3); cb.parent = ph      # 背面的镜头模组：从背后看也认得出是手机（不画任何标志）
        # 远处一桌客人的位置（不动，虚掉）：安静的白天
        rbox('dtop2', (5, 3.4, .3), (16, 3.2, T-.15), tw, .12, 4); lathe('ped2', [(0, 0), (.55, 0), (.55, .12), (.26, .3), (.26, T-.3-F), (0, T-.3-F)], clay('ped', '#3B4650', .4), 32).location = (16, 3.2, F)
        rbox('bench2', (6, 2.6, self.SEAT-F), (16, 5.9, F+(self.SEAT-F)/2), uph, .3, 4); rbox('back2', (6, .8, 4.2), (16, 7.3, self.SEAT+1.9), uph, .4, 5)
        rbox('cup2', (.6, .6, .7), (15.1, 2.9, T+.35), clay('cup2', C['sun'], .5), .25, 4); rbox('cup3', (.6, .6, .7), (17.0, 3.3, T+.35), clay('cup3', C['cream'], .5), .25, 4)
        # 光：右边窗光（主光）、后窗透进来的天光、两盏暖色吊灯、一点前面的补光
        self.key = area('dkey', (18, -2, 15), (-1, 1.5, 6), 12, 7200, srgb('#FFF1DC')[:3], 12)
        area('dwin', (0, 16, 13), (0, 0, 5), 30, 3600, srgb('#EAF2FA')[:3], 10)
        area('dfill', (-14, -14, 12), (0, 1, 6), 12, 1500, srgb('#FFF4E8')[:3])
        for x in (-2.6, 1.0):
            lathe('cord', [(0, 0), (.04, 0), (.04, 9), (0, 9)], clay('cord', '#2B2B2B', .5, bump=0), 8).location = (x, .6, 13.5)
            lathe('shade', [(.0, 1.25), (.25, 1.2), (.9, .55), (1.25, 0), (1.18, -.02), (.85, .5), (.2, 1.12), (0, 1.15)], clay('shadem', C['sun'], .45, bump=0), 36).location = (x, .6, 12.3)
            lathe('bulb', [(0, .25), (.3, .45), (0, .7)], mat('bulbm', '#FFF1D6', .3, emis='#FFD9A0', strength=6), 20).location = (x, .6, 12.15)
            l = bpy.data.lights.new('pend', 'POINT'); l.energy = 650; l.color = srgb('#FFCF96')[:3]; l.shadow_soft_size = .6; o = bpy.data.objects.new('pend', l); bpy.context.scene.collection.objects.link(o); o.location = (x, .6, 12.3)
        world('#FBF3E8', .75)

    def front(self):
        """店的另一头（-Y，Lin 对面）：越肩、看手机往那边看，背景要有东西。全景、侧面双人的机位都在它前面，看不到它。
        奶白的墙、下半截深青色护墙板（和窗户那面一样）、一条长吧台、墙上一排搁板（瓶瓶罐罐是色块）、两幅色块画、两盆绿植。离得远，景深会虚掉"""
        F = self.FLOOR; Y = -24.0
        wm = mat('dwallF', '#F6EFE3', .9, spec=.2); low = clay('wainsF', C['teal'], .55, bump=.04); bw = wood('barw', '#E1C29A', '#C9A57B')
        rbox('wallFr', (70, .5, 26), (0, Y, 13), wm, 0); rbox('wainsF', (70, .3, 6.2-F+F), (0, Y+.35, 3.1), low, .05, 2)
        rbox('bar', (22, 2.6, 5.0), (2, Y+5.5, F+2.5), bw, .15, 4); rbox('bartop', (22.6, 3.0, .35), (2, Y+5.5, F+5.15), clay('bartop', C['cream'], .5, bump=0), .12, 3)
        sh = wood('fshelf', '#EBD3B0', '#D8B88E')
        for z in (11.0, 13.6):
            rbox('fsh', (16, 1.0, .28), (2, Y+.8, z), sh, .08, 3)
            for i in range(9):
                c = (C['coral'], C['sun'], '#9DBBE3', C['cream'], C['teal'], '#A9C8A0')[(i*5+int(z)) % 6]; h = .9+.35*((i*7+int(z)) % 3)
                rbox('jar', (.8, .7, h), (-4.8+i*1.65, Y+.8, z+.14+h/2), clay('jar'+c, c, .5, bump=0), .3, 4)
        for (x, z, w, h, c) in ((-14, 11.5, 4.5, 3.4, C['sky']), (17, 11.8, 3.6, 4.4, C['coral'])):
            rbox('fpic', (w+.4, .2, h+.4), (x, Y+.4, z), clay('fpicf', '#FFFFFF', .5, bump=0), .08, 3); rbox('fpica', (w, .1, h), (x, Y+.55, z), clay('fpic'+c, c, .7, bump=0), .3, 4)
        plant(-9.5, Y+1.2, F, 2.6, C['coral']); plant(13.5, Y+1.2, F, 2.2, C['sun'])
        for x in (-6, 2, 10):
            lathe('fcord', [(0, 0), (.04, 0), (.04, 8), (0, 8)], clay('cord', '#2B2B2B', .5, bump=0), 8).location = (x, Y+5.5, 14.5)
            lathe('fshade', [(.0, 1.25), (.25, 1.2), (.9, .55), (1.25, 0), (1.18, -.02), (.85, .5), (.2, 1.12), (0, 1.15)], clay('shadem', C['sun'], .45, bump=0), 36).location = (x, Y+5.5, 13.3)
            lathe('fbulb', [(0, .25), (.3, .45), (0, .7)], mat('bulbm', '#FFF1D6', .3, emis='#FFD9A0', strength=6), 20).location = (x, Y+5.5, 13.15)

    def hide_from_camera(self, *prefixes):
        """镜头在它们后面（越肩机位在 Lin 身后的窗外）：这些东西镜头看不到，但还挡光、投影子。不并进 merge_static"""
        for o in bpy.context.scene.objects:
            if o.name.startswith(prefixes): o.visible_camera = False; o['keep'] = 1

    def make_menu(self):
        """对折的菜单：两片薄板，里面几条色块当菜名，不写真字。返回整个菜单的父级（Lin 手里拿着、或放在桌上）。
        两片的父级在 self.mhalves：拿着时折成 14 度，放到桌上时摊平（dine.menu_pose），不然外沿会插进桌面"""
        pm = clay('menuP', '#FFFBF3', .6, bump=0); cv = clay('menuC', C['teal'], .55, bump=.05)
        g = bpy.data.objects.new('menu', None); bpy.context.scene.collection.objects.link(g); self.mhalves = []
        rows = {-1: (C['coral'], '#C9D3D8', '#C9D3D8', C['teal'], '#C9D3D8'), 1: ('#C9D3D8', C['sun'], '#C9D3D8', '#C9D3D8', C['coral'])}
        for side in (-1, 1):
            h = bpy.data.objects.new('mhalf', None); bpy.context.scene.collection.objects.link(h); h.parent = g; h.rotation_euler = (0, side*math.radians(14), 0); h['side'] = side; self.mhalves.append(h)
            c = rbox('mcover', (1.75, 2.5, .06), (side*.9, 0, -.03), cv, .03, 2); c.parent = h
            pg = rbox('mpage', (1.62, 2.36, .02), (side*.88, 0, .01), pm, .01, 2); pg.parent = h
            for k in range(5):
                w = (1.1, .8, 1.25, .7, 1.0)[k]; col = rows[side][k]
                b = rbox('mline', (w, .13, .015), (side*.88, .85-k*.38, .03), clay('ml'+col, col, .6, bump=0), .05, 2); b.parent = h
        return g
