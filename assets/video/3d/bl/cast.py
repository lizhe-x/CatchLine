# 人物（剧本第三版第 4 节）：都是 CouchShip people.py 的 human 小个子人，发型、衣服另做，和 CouchShip 的「你」（乱头发、圆眼镜、青色毛衣）拉开。
# 每个人一个函数，所有镜头都调同一个，颜色只在这里定。坐标是小人自己的（高约 1，脸朝 -Y，+X 是小人自己的左边），headp 是头的父级。
import math, bpy, bmesh
from mathutils import Vector
from kit3d import srgb, mat, rbox, slab, smooth, new_obj
from people import Person, clay, ball, lathe, fuse, Tube

C = dict(
    teal='#1F4A4E', teal_dk='#123236', coral='#FF9A7A', sun='#FFD27A', sky='#9DBBE3', paper='#F4F7FB', cream='#F6EFE3',
    mustard='#D9A441', apron='#2F3640', shirt='#F7F5F0',
    lin_hair='#211D1F',             # 黑发：软的近黑，不是纯黑，软陶的高光还在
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
    # Lin：黑色齐肩短发（波波头）。头发从她右边（-X）分开，斜刘海往她左边扫；左边垂下来盖住耳朵，右边别到耳后，露出耳朵和珊瑚色耳钉。
    # 发尾一圈大致齐平（z ≈ -.045，落在肩上），只比头大一层，不是一大坨。别到耳后的一边朝着镜头（书桌两个机位、餐厅都在她右边）。
    'bob': [(.232, (1.03, 1.0, 1.0), (0, .010, .200), [fringe(.262, -.24, back=.75),                       # 头顶到后脑，前面斜着切出刘海（她左边低）
                                                       ((-.172, .0, .228), (.55, .30, .78))]),              # 右边耳朵上面剪掉，头发贴着头往后走
            (.25, (.96, .84, 1.0), (.0, .030, .095), [((0, -.070, 0), (0, 1, -.10)),                       # 后面和左边垂下来的一圈：前面切开露脸
                                                      ((0, 0, -.045), (0, .05, 1)),                         # 发尾齐平
                                                      ((-.150, .055, 0), (1, .62, 0))]),                     # 右边：耳朵前面没有头发
            (.10, (.62, 1.25, 1.50), (.196, -.045, .085), [((0, 0, -.045), (0, .05, 1))]),                  # 左边垂下来，盖住耳朵，发尾和后面一样高
            (.075, (.55, 1.0, 1.75), (-.168, .118, .085), [((0, 0, -.040), (0, .05, 1))]),                   # 右边别到耳后的那一缕，在耳朵后面
            ],
    # Priya：黑发往后梳，低发髻
    'lowbun': [(.236, (1.04, 1.0, 1.0), (0, .012, .205), [((0, -.2, .295), (0, .8, 1))]),
               (.17, (1.08, .9, .75), (0, .09, .12), [((0, -.02, 0), (0, 1, .1))]),
               (.085, (1.15, .95, .95), (0, .225, .075), [])],
    # Sam（第四版：女服务员）：棕发全往后梳，额头露出来，在后脑勺高处扎一个马尾，马尾先往后翘一点再垂到后颈。
    # 和 Lin 的齐肩波波头（盖住脸两边）、Priya 贴着后颈的低发髻，侧影一眼分得开
    'pony': [(.236, (1.04, 1.0, 1.0), (0, .012, .205), [((0, -.2, .300), (.22, .75, 1)),                     # 发际线：额头露出来，往她右边斜一点（侧分）
                                                        ((0, 0, .02), (0, .35, 1))]),                         # 后面剪到后颈上
             (.075, (1.05, 1.0, 1.0), (0, .150, .405), []),                                                    # 头顶偏后扎马尾的地方（正面看从头顶冒出来一点）
             (.090, (.90, 1.05, 1.25), (0, .265, .345), []),                                                   # 马尾往后翘
             (.080, (.86, .95, 1.30), (0, .305, .265), []),                                                    # 两段之间接上，不是一节一节的
             (.078, (.82, .92, 1.60), (0, .330, .175), [((0, 0, .015), (0, -.25, 1))]),                        # 往下垂，发尾到后颈
             ],
}
# Sam 原来是棕色卷发（第三版），第四版改成女服务员、马尾；CURLY 远处的客人还在用，一团一团的才像卷（照 CouchShip 的 curly 排法，不抹圆）
CURLY = tuple((.20*math.cos(a), .05+.15*math.sin(a)*.6, .33+.05*math.sin(a*3), .088, 1, 1, 0) for a in [k*.6 for k in range(11)]) \
    + tuple((-.15+.075*k, -.14, .36-.012*abs(k-2), .064, 1, 1, 0) for k in range(5)) + ((0, .02, .42, .12, 1.4, 1, 0), (-.11, .0, .40, .10, 1, 1, 0), (.11, .0, .40, .10, 1, 1, 0))

def hair_mat(name, color, part=None, n=44):
    """头发的软陶：一道道很浅的发丝沟（绕着分线那根竖轴转一圈 n 道），加一条分线。没有贴图，全是程序纹理。
    part = (x, y)：分线在头的父级里的位置（从额头往后到头顶），None 就不要分线"""
    from kit3d import bsdf
    m = clay(name, color, .5, sheen=.25, bump=.10); N = m.node_tree.nodes; L = m.node_tree.links; b = bsdf(m)
    bp = next(n_ for n_ in N if n_.type == 'BUMP'); nz = bp.inputs['Height'].links[0].from_socket
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    def op(o, a, b_=None):
        n_ = N.new('ShaderNodeMath'); n_.operation = o
        for i, v in enumerate((a, b_)):
            if v is None: continue
            if isinstance(v, (int, float)): n_.inputs[i].default_value = v
            else: L.new(v, n_.inputs[i])
        return n_.outputs[0]
    px, py = part or (0, 0)
    ang = op('ARCTAN2', op('SUBTRACT', sp.outputs['X'], px), op('SUBTRACT', sp.outputs['Y'], py))
    gro = op('MULTIPLY', op('POWER', op('ABSOLUTE', op('SINE', op('MULTIPLY', ang, n/2))), .45), .9)      # 1 是发丝的背，0 是沟
    h = op('ADD', op('MULTIPLY', nz, .25), gro)
    if part:      # 分线：额头到头顶一条窄沟，越往后越浅
        d = op('DIVIDE', op('SUBTRACT', sp.outputs['X'], px), .011)
        line = op('EXPONENT', op('MULTIPLY', op('MULTIPLY', d, d), -1))
        mask = op('MULTIPLY', op('GREATER_THAN', sp.outputs['Z'], .30), op('LESS_THAN', sp.outputs['Y'], .06))
        h = op('SUBTRACT', h, op('MULTIPLY', op('MULTIPLY', line, mask), 1.2))
    L.new(h, bp.inputs['Height']); bp.inputs['Strength'].default_value = .32; bp.inputs['Distance'].default_value = .006
    return m

def hair(p, name, style, color):
    hm = hair_mat(name+'_hairG', color, part=(-.085, -.05)) if style == 'bob' else hair_mat(name+'_hairG', color, n=56) if style == 'pony' else (bpy.data.materials.get(name+'_hair') or clay(name+'_hair', color, .55, bump=.18)); T = []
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

def person(name, style, top, skin, hair_c, inner=None, earrings=None, opening=False, bubble=False, earring_r=.019):
    p = Person('human', top, skin=skin, hair=hair_c, name=name, bubble=bubble, pocket=False, cap=(style == 'curly'))
    bpy.context.view_layer.update(); X = hair(p, name, style, hair_c)
    fuse(p.headp, X+[c for c in p.headp.children if c.name.startswith(name+'_h_f')])
    if earrings:                    # 耳钉单独留着（不并进头里）：pose(ear=0) 能藏起来，从背后拍的镜头里它离镜头太近，像一颗大球
        em = clay(name+'_er', earrings, .35, bump=0)
        for sx in (-1, 1): e = ball(name+'_er', earring_r, em, (1, 1, 1), (sx*.214, -.004, .112), 14); e.parent = p.headp; p.earrings.append(e)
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
    """主角 Lin（所有语言版本都是她）：三十出头，黑色齐肩短发一边别在耳后，不戴眼镜；米白上衣，深青色开衫，珊瑚色小耳钉（第四版缩小三成）"""
    return person('lin', 'bob', C['teal'], '#EDC09A', C['lin_hair'], inner=C['cream'], earrings=C['coral'], opening=True, earring_r=.019*.7)

def priya():
    """同事 Priya（Kiara 的声音）：四十多岁，黑发低发髻，芥末黄西装外套；只出现在会议窗口里"""
    return person('priya', 'lowbun', C['mustard'], '#B47A55', '#1B1414', inner='#FBF6EC', earrings='#F3D9A0')

def sam():
    """服务员 Sam（第四版：女性，Danielle 的声音）：二十七八，棕发高马尾、珊瑚色发圈，小金耳钉；白衬衫，深色围裙，拿着点菜本和笔"""
    p = person('sam', 'pony', C['shirt'], '#E3A77C', '#6B4128', earrings='#F3D9A0', earring_r=.016)
    sc = ball('sam_scr', .052, clay('sam_scr', C['coral'], .7, bump=.2), (1.15, .75, 1.15), (0, .185, .425), 20)       # 发圈：扎马尾的地方一圈珊瑚色
    sc.rotation_euler = (math.radians(-35), 0, 0); sc.parent = p.headp
    fuse(p.headp, [sc]+[c for c in p.headp.children if c.name.startswith('sam_h_f')])
    # 睫毛：每只眼睛外上角两根短短的小翘，远景里也看得出是女孩子
    lm = bpy.data.materials['ink']
    for sx in (-1, 1):
        for k, (dx, dz, rz) in enumerate(((.022, .028, .55), (.030, .016, .95))):
            l = ball('sam_lash', .0075, lm, (2.0, .7, .75), (sx*(p.ex+dx), p.fy+.004, p.fz+dz), 10); l.rotation_euler = (0, -sx*rz, 0); l.parent = p.headp
    open_hand(p, 1)                                # 左手张开，打招呼用
    ap = clay('sam_apron', C['apron'], .7, bump=.15)
    a = lathe('sam_ap', [(0, .135), (.112, .137), (.158, .155), (.172, .20), (.170, .27), (.163, .305), (0, .31)], ap, 40); a.scale = (1.04, .90, 1); a.parent = p.body
    s = rbox('sam_str', (.30, .02, .012), (0, -.02, .312), ap, .006, 2); s.parent = p.body
    for sx in (-1, 1): b = rbox('sam_nk', (.02, .02, .14), (sx*.06, -.10, .38), ap, .008, 2, (math.radians(-18), 0, sx*.2)); b.parent = p.body
    fuse(p.body, [c for c in p.body.children if c.name.startswith('sam_')])
    # 点菜本和笔：挂在右手（hand[0]）上，摆姿势时跟着手走；左手（hand[1]）是张开的那只，打招呼、摊手用
    pad = rbox('sam_pad', (.11, .15, .018), (0, 0, 0), clay('pad', '#FFFDF7', .6, bump=0), .006, 2); pad.parent = p.hand[0]; pad.location = (.03, -.03, .05)
    pen = rbox('sam_pen', (.012, .012, .13), (0, 0, 0), clay('pen', C['teal_dk'], .4, bump=0), .005, 2); pen.parent = p.hand[0]; pen.location = (.06, -.05, .07); pen.rotation_euler = (0, 1.2, 0)
    p.pad, p.pen = pad, pen
    return p

def extra(name, top, skin, hair_c, style='lowbun'):
    """远处的客人：不动、虚掉，只要一个轮廓。和主角一样的小人、一样大，坐着脚踩地（用 sit），衣服用灰一点的颜色，不抢眼"""
    return person(name, style, top, skin, hair_c)

FOOT_H = .062*.72          # 鞋的半高（小人自己的单位）：people.Person 的脚是 .062 的球压扁到 .72

def sit(p, pos, yaw, size, floor, fy=-.30, fx=.10, **kw):
    """坐下：屁股在 pos（凳面），两只脚平放在 floor 那么高的地上（不吊在半空）。fy 脚往前多远、fx 两脚分开多少（小人自己的单位）。
    其余姿势参数（手、头、眼睛…）照 Person.pose 传。"""
    fz = (floor-pos[2])/size+FOOT_H
    kz = max(.10, min(.16, .10-fz*.1))
    kw.setdefault('kl', (0, -.14, kz)); kw.setdefault('kr', (0, -.14, kz))
    p.pose(pos=pos, yaw=yaw, size=size, hip=kw.pop('hip', .145), fl=(-fx, fy, fz), fr=(fx, fy, fz), **kw)

def open_hand(p, i, s=1.2):
    """张开的手（打招呼）：扁的手掌、四根短香肠手指、一根拇指，照 CouchShip hand.py 的做法用软管捏。
    手自己的坐标：手指朝 +Z，手心朝 -Y（摆姿势时用 hlr / hrr 转），拇指在靠身体中线那一边。换掉原来那个球。"""
    e = p.hand[i]; sk = next(c for c in e.children).data.materials[0]
    for c in list(e.children): bpy.data.objects.remove(c, do_unlink=True)
    sx = 1 if i == 1 else -1                     # i=1 是小人的左手（+X），拇指朝 -X
    P = [ball('oh_palm', .046, sk, (1.0, .42, 1.0), (0, 0, .004), 28)]
    for k, (x, ln) in enumerate(((-.027, .040), (-.009, .048), (.009, .046), (.026, .036))):
        t = Tube('oh_f', sk, .0115, .0105, 12, 12); fx = x*sx; spread = fx*.9
        t.set((fx, .0, .025), (fx+spread*.3, -.002, .025+ln*.4), (fx+spread*.65, -.004, .025+ln*.75), (fx+spread, -.006, .025+ln)); P.append(t.o)
    th = Tube('oh_t', sk, .0135, .0115, 12, 12); th.set((-sx*.030, -.004, -.010), (-sx*.045, -.010, .004), (-sx*.058, -.014, .020), (-sx*.066, -.016, .036)); P.append(th.o)
    for o in P: o.parent = e
    f = fuse(e, P); f.scale = (s,)*3       # 比原来那个球大一点，远景里也看得出是手
