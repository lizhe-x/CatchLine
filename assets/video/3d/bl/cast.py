# 人物（剧本第三版第 4 节）：都是 CouchShip people.py 的 human 小个子人，发型、衣服另做，和 CouchShip 的「你」（乱头发、圆眼镜、青色毛衣）拉开。
# 每个人一个函数，所有镜头都调同一个，颜色只在这里定。坐标是小人自己的（高约 1，脸朝 -Y，+X 是小人自己的左边），headp 是头的父级。
import math, bpy, bmesh
from mathutils import Vector
from kit3d import srgb, mat, rbox, slab, smooth, new_obj
from people import Person, clay, ball, lathe, fuse, Tube

C = dict(
    teal='#1F4A4E', teal_dk='#123236', coral='#FF9A7A', sun='#FFD27A', sky='#9DBBE3', paper='#F4F7FB', cream='#F6EFE3',
    mustard='#D9A441', apron='#2F3640', shirt='#F7F5F0',
)

# ---------- 发型 ----------
# 一顶头发 = 几个球（可以被几个平面切掉一块）并在一起，再整个重新捏一遍、抹圆（体素重建 + 平滑），没有一坨一坨的接缝。
# 球：(x, y, z, 半径, (sx, sy, sz), [(平面上一点, 法线：留下法线那一边), …])，坐标在头的父级里（头心约在 z .19，半径 .215）
def _ball_cut(r, sc, loc, cuts, seg=40):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg//2, radius=r)
    for v in bm.verts: v.co = Vector((v.co.x*sc[0]+loc[0], v.co.y*sc[1]+loc[1], v.co.z*sc[2]+loc[2]))
    for co, no in cuts:
        g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=co, plane_no=Vector(no).normalized(), clear_inner=True)
        edges = [e for e in g['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if edges: bmesh.ops.holes_fill(bm, edges=edges)
    return bm

def melt_hair(name, parts, m, vox=.009, it=10):
    bm = bmesh.new()
    for r, sc, loc, cuts in parts:
        b = _ball_cut(r, sc, loc, cuts); me = bpy.data.meshes.new('tmp'); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = new_obj(name, me)
    r_ = o.modifiers.new('r', 'REMESH'); r_.mode = 'VOXEL'; r_.voxel_size = vox; s_ = o.modifiers.new('s', 'SMOOTH'); s_.factor = .5; s_.iterations = it
    bpy.context.view_layer.update(); out = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o, do_unlink=True)
    out.materials.clear(); n = new_obj(name, out, m); smooth(n); return n

# 刘海的边：前面这一刀斜着切，一边低一边高（斜刘海）。HL(z0, k)：额头正中切在 z0，往小人右边（-X）每走 1 降 k
def fringe(z0, k, y0=-.2, back=.8): return ((0, y0, z0), (-k, back, 1))

HAIR = {
    # Lin：黑色齐肩短发，斜刘海从她左边分过来盖到右边；右边垂下来盖住耳朵，左边别到耳后，露出耳朵和珊瑚色耳钉
    'bob': [(.238, (1.04, 1.0, 1.0), (0, .012, .205), [fringe(.268, .26)]),       # 头顶到后脑，前面斜着切出刘海
            (.21, (1.12, 1.0, 1.0), (0, .06, .12), [((0, -.02, 0), (0, 1, .15))]),     # 后面垂到肩上
            (.10, (.62, 1.30, 1.80), (-.192, -.012, .085), []),                       # 右边垂下来
            (.085, (.55, 1.25, 1.55), (.180, .105, .105), []),                        # 左边别到耳后
            ],
    # Priya：黑发往后梳，低发髻
    'lowbun': [(.236, (1.04, 1.0, 1.0), (0, .012, .205), [((0, -.2, .295), (0, .8, 1))]),
               (.17, (1.08, .9, .75), (0, .09, .12), [((0, -.02, 0), (0, 1, .1))]),
               (.085, (1.15, .95, .95), (0, .225, .075), [])],
}
# Sam：棕色卷发，一团一团的才像卷（照 CouchShip 的 curly 排法，不抹圆）
CURLY = tuple((.20*math.cos(a), .05+.15*math.sin(a)*.6, .33+.05*math.sin(a*3), .088, 1, 1, 0) for a in [k*.6 for k in range(11)]) \
    + tuple((-.15+.075*k, -.14, .36-.012*abs(k-2), .064, 1, 1, 0) for k in range(5)) + ((0, .02, .42, .12, 1.4, 1, 0), (-.11, .0, .40, .10, 1, 1, 0), (.11, .0, .40, .10, 1, 1, 0))

def hair(p, name, style, color):
    hm = bpy.data.materials.get(name+'_hair') or clay(name+'_hair', color, .55, bump=.18); T = []
    if style == 'curly':
        for x, y, z, r, sx, sz, ry in CURLY:
            b = ball(name+'t', r, hm, (sx, .8, sz), (x, y, z), 24); b.rotation_euler = (0, ry, 0); b.parent = p.headp; T.append(b)
    else:
        h = melt_hair(name+'_hr', HAIR[style], hm); h.parent = p.headp; T.append(h)      # 球是按头的坐标摆的，直接挂上去
    return T

class Mouth:
    """说话的嘴：一个深色小椭球，k = 0～1 张多大（说话的人每帧 = 那一刻的音量）"""
    def __init__(self, p, name):
        self.p = p; self.o = ball(name+'_mo', .026, clay(name+'_moin', '#5A1F1A', .6, bump=0), (1, .35, 1.15), (0, p.fy-.006, p.fz-.058), 24); self.o.parent = p.headp; self.set(0)
    def set(self, k):
        k = max(0., min(1., k)); self.o.hide_render = k < .04; self.o.scale = (1-.25*k, .35, .25+1.0*k); self.p.mouth.hide_render = k >= .04

def person(name, style, top, skin, hair_c, inner=None, earrings=None, opening=False, bubble=False):
    p = Person('human', top, skin=skin, hair=hair_c, name=name, bubble=bubble, pocket=False, cap=(style == 'curly'))
    bpy.context.view_layer.update(); X = hair(p, name, style, hair_c)
    if earrings:
        em = clay(name+'_er', earrings, .35, bump=0)
        for sx in (-1, 1): X.append(ball(name+'_er', .019, em, (1, 1, 1), (sx*.214, -.004, .112), 14)); X[-1].parent = p.headp
    fuse(p.headp, X+[c for c in p.headp.children if c.name.startswith(name+'_h_f')])
    if inner:                       # 开衫 / 西装里面露出来的浅色上衣：V 领，开衫的话往下还有一条
        im = clay(name+'_in', inner, .55, bump=.08); B = []
        v = lathe(name+'_in', [(0, .325), (.03, .355), (.062, .41), (.07, .44), (0, .441)], im, 28); v.scale = (1, .34, 1); v.location = (0, -.118, 0); B.append(v)
        if opening:
            s = rbox(name+'_op', (.052, .03, .20), (0, -.138, .235), im, .012, 3); B.append(s)
            for z in (.30, .23, .16):
                for sx in (-1, 1): b = ball(name+'_bt', .011, clay(name+'_bt', C['teal_dk'], .4, bump=0), (1, .5, 1), (sx*.036, -.149, z), 12); B.append(b)
        for o in B: o.parent = p.body
    p.mouthK = Mouth(p, name)
    return p

def lin():
    """主角 Lin（英→中）：三十出头，黑色齐肩短发一边别在耳后，不戴眼镜；米白上衣，深青色开衫，珊瑚色小耳钉"""
    return person('lin', 'bob', C['teal'], '#EDC09A', '#33261F', inner=C['cream'], earrings=C['coral'], opening=True)

def priya():
    """同事 Priya（Kiara 的声音）：四十多岁，黑发低发髻，芥末黄西装外套；只出现在会议窗口里"""
    return person('priya', 'lowbun', C['mustard'], '#B47A55', '#1B1414', inner='#FBF6EC', earrings='#F3D9A0')

def sam():
    """服务员 Sam（Matthew 的声音）：二十七八，棕色卷发，白衬衫卷袖，深色围裙，拿着点菜本和笔"""
    p = person('sam', 'curly', C['shirt'], '#E3A77C', '#6B4128')
    ap = clay('sam_apron', C['apron'], .7, bump=.15)
    a = lathe('sam_ap', [(0, .135), (.112, .137), (.158, .155), (.172, .20), (.170, .27), (.163, .305), (0, .31)], ap, 40); a.scale = (1.04, .90, 1); a.parent = p.body
    s = rbox('sam_str', (.30, .02, .012), (0, -.02, .312), ap, .006, 2); s.parent = p.body
    for sx in (-1, 1): b = rbox('sam_nk', (.02, .02, .14), (sx*.06, -.10, .38), ap, .008, 2, (math.radians(-18), 0, sx*.2)); b.parent = p.body
    fuse(p.body, [c for c in p.body.children if c.name.startswith('sam_')])
    # 点菜本和笔：挂在手上（摆姿势时跟着手走）
    pad = rbox('sam_pad', (.11, .15, .018), (0, 0, 0), clay('pad', '#FFFDF7', .6, bump=0), .006, 2); pad.parent = p.hand[0]; pad.location = (.03, -.03, .05)
    pen = rbox('sam_pen', (.012, .012, .13), (0, 0, 0), clay('pen', C['teal_dk'], .4, bump=0), .005, 2); pen.parent = p.hand[0]; pen.location = (.06, -.05, .07); pen.rotation_euler = (0, 1.2, 0)
    p.pad, p.pen = pad, pen
    return p

def extra(name, top, skin, hair_c, style='lowbun'):
    """远处的客人：不动、虚掉，只要一个轮廓"""
    return person(name, style, top, skin, hair_c)
