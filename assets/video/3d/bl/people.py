# 照搬 CouchShip（PocketPane/assets/video/team/bl/people.py），只加了 pocket、cap 两个开关（CatchLine 的人穿开衫、西装、衬衫，不要卫衣口袋；发型在 cast.py 另做，不要默认那顶头发），
# 和 human 的腮红：贴在脸上、薄一点、淡一点，pose(blush=0) 能关掉（剧本第四版第 8 节第 3 条）。
# 小人：三种样子（win 窗口头 / human 小个子人 / bean 豆子人）。
# 每个小人高约 1 个单位，原点在两脚中间的地上，脸朝 -Y。pose() 给出姿势，四肢是会弯的软管。
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix, Euler
from kit3d import srgb, mat, new_obj, smooth, rbox, slab, bsdf
from anim import clamp, lerp

FONT = '/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf'

def clay(name, color, rough=.52, sss=.0, sheen=.12, bump=.12):
    """软陶：表面有一点点不平和柔光"""
    m = mat(name, color, rough, sheen=sheen, spec=.35, sss=sss)
    N = m.node_tree.nodes; L = m.node_tree.links; b = bsdf(m)
    tc = N.new('ShaderNodeTexCoord'); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 9; no.inputs['Detail'].default_value = 3
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .012
    L.new(tc.outputs['Object'], no.inputs['Vector']); L.new(no.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def lathe(name, prof, m, seg=40):
    """车削：prof 是 (半径, 高) 一串"""
    vs, fs = [], []
    for r, z in prof:
        for k in range(seg):
            a = 2*math.pi*k/seg; vs.append((r*math.cos(a), r*math.sin(a), z))
    for i in range(len(prof)-1):
        for k in range(seg): fs.append((i*seg+k, i*seg+(k+1) % seg, (i+1)*seg+(k+1) % seg, (i+1)*seg+k))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); o = new_obj(name, me, m); smooth(o); return o

def ball(name, r, m, scale=(1, 1, 1), loc=(0, 0, 0), seg=32):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg//2, radius=r); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = new_obj(name, me, m, loc); o.scale = scale; smooth(o); return o

def glyph(name, ch, size, depth, m, font=FONT):
    c = bpy.data.curves.new(name, 'FONT'); c.body = ch; c.size = size; c.extrude = depth; c.bevel_depth = depth*.6; c.bevel_resolution = 3; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.resolution_u = 8
    try: c.font = bpy.data.fonts.load(font, check_existing=True)
    except Exception: pass
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); return o

def puffy(name, ch, size, depth, m, font=FONT, fat=.155, vox=.055):
    """鼓鼓的字母：先按字体挤出来，再整个重新捏一遍、抹圆，拐角不会有豁口。左边对齐原点"""
    c = bpy.data.curves.new(name, 'FONT'); c.body = ch; c.size = size; c.extrude = depth; c.bevel_depth = fat; c.bevel_resolution = 2; c.align_x = 'LEFT'; c.align_y = 'CENTER'; c.resolution_u = 16; c.font = bpy.data.fonts.load(font, check_existing=True); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    def bake(ob): bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); return me
    me = bake(o); bpy.data.objects.remove(o, do_unlink=True); t = new_obj(name, me); r = t.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = vox; s_ = t.modifiers.new('s', 'SMOOTH'); s_.factor = .5; s_.iterations = 26; me2 = bake(t); bpy.data.objects.remove(t, do_unlink=True); me2.materials.clear(); n = new_obj(name, me2, m); smooth(n); return n

def melt(name, objs, m, vox=.05, it=14):
    """把几个零件化成一整块、抹圆（对号的拐角就不会鼓一个包）"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new()
    for o in objs: me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); bm.from_mesh(me)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); t = new_obj(name, me); r = t.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = vox; s_ = t.modifiers.new('s', 'SMOOTH'); s_.factor = .5; s_.iterations = it; bpy.context.view_layer.update(); me2 = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); me2.materials.clear()
    for o in list(objs)+[t]: bpy.data.objects.remove(o, do_unlink=True)
    n = new_obj(name, me2, m); smooth(n); return n

def check_mesh(name, s, th, m):
    """对号：两段圆头粗线"""
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = th; c.bevel_resolution = 6; c.use_fill_caps = True
    sp = c.splines.new('POLY'); sp.points.add(2)
    for p, q in zip(sp.points, ((-.5, .02), (-.14, -.34), (.52, .38))): p.co = (q[0]*s, q[1]*s, 0, 1)
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.materials.append(m)
    g = [o]
    for q in ((-.5, .02), (-.14, -.34), (.52, .38)):
        b = ball(name+'c', th, m, loc=(q[0]*s, q[1]*s, 0), seg=16); b.parent = o; g.append(b)
    return o

class Tube:
    """软管：三次曲线上的一圈圈圆环，两端收圆"""
    def __init__(self, name, m, r0, r1, rings=22, seg=16):
        self.n, self.s, self.r0, self.r1 = rings, seg, r0, r1
        fs = [(i*seg+k, i*seg+(k+1) % seg, (i+1)*seg+(k+1) % seg, (i+1)*seg+k) for i in range(rings-1) for k in range(seg)]
        fs += [tuple(range(seg))[::-1], tuple((rings-1)*seg+k for k in range(seg))]
        me = bpy.data.meshes.new(name); me.from_pydata([(0, 0, 0)]*(rings*seg), [], fs); me.update(); self.o = new_obj(name, me, m); smooth(self.o)
        a = np.linspace(0, 2*np.pi, seg, endpoint=False); self.cs = np.stack([np.cos(a), np.sin(a)], 1)
    def set(self, p0, p1, p2, p3):
        P = np.array([p0, p1, p2, p3], float); t = np.linspace(0, 1, self.n)[:, None]
        c = (1-t)**3*P[0]+3*(1-t)**2*t*P[1]+3*(1-t)*t**2*P[2]+t**3*P[3]
        d = 3*(1-t)**2*(P[1]-P[0])+6*(1-t)*t*(P[2]-P[1])+3*t**2*(P[3]-P[2]); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        ref = np.array([0, 1, 0.]) if abs(d[0][1]) < .9 else np.array([1, 0, 0.]); u = np.cross(d[0], ref); u /= np.linalg.norm(u); out = np.empty((self.n, self.s, 3))
        e = np.clip(np.minimum(t[:, 0], 1-t[:, 0])/.05, 0, 1); cap = np.sqrt(np.maximum(1-(1-e)**2, 0))*.98+.02
        for i in range(self.n):
            u = u-d[i]*np.dot(u, d[i]); u /= np.linalg.norm(u); v = np.cross(d[i], u); r = (self.r0+(self.r1-self.r0)*t[i, 0])*cap[i]
            out[i] = c[i]+r*(self.cs[:, :1]*u+self.cs[:, 1:]*v)
        self.o.data.vertices.foreach_set('co', out.reshape(-1)); self.o.data.update()

def glowy(name, color, k):
    """气泡：自己带一点光，夜里也是干净的黄和绿"""
    m = clay(name, color, .4, bump=.04); b = bsdf(m); b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = k; return m

INK = None
def shared():
    global INK
    if INK and INK['ink'].name in bpy.data.materials: return INK
    INK = dict(ink=mat('ink', '#1D1C1A', .38, coat=.12, spec=.3), cream=clay('cream_c', '#FFF8EC', .45), shoe=clay('shoe', '#FBF4E7', .5), yel=glowy('yel', '#FFC02E', .42), grn=glowy('grn', '#2DC653', .42),
               red=clay('dr', '#FF5F57', .4, bump=0), dy=clay('dy', '#FEBC2E', .4, bump=0), dg=clay('dg', '#28C840', .4, bump=0), white=clay('wht', '#FFFFFF', .4, bump=0), blush=clay('blush', '#FFB59C', .75, bump=0), hat=clay('hat', '#F28A24', .38, bump=.05), skin={})
    return INK

def fuse(par, objs):
    """把同一个父级下、彼此不动的零件并成一个物体（材质各留各的），少画很多次"""
    objs = [o for o in objs if o and o.type in ('MESH', 'CURVE', 'FONT')]
    if len(objs) < 2: return objs[0] if objs else None
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); mats = []; inv = par.matrix_world.inverted()
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(inv @ o.matrix_world); rm = []
        for m in (list(o.data.materials) or [None]):
            if m not in mats: mats.append(m)
            rm.append(mats.index(m))
        n0 = len(bm.faces); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]: f.material_index = rm[min(f.material_index, len(rm)-1)]; f.smooth = True
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(par.name+'_f'); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    n = bpy.data.objects.new(par.name+'_f', me); bpy.context.scene.collection.objects.link(n); n.parent = par; return n

class Person:
    def __init__(self, kind, color, skin='#E7A77C', hair='#4A2C1B', hat=False, name='p', bubble=True, pocket=True, cap=True):
        S = shared(); self.kind = kind; n = name; self.root = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(self.root)
        self.body = bpy.data.objects.new(n+'_b', None); self.headp = bpy.data.objects.new(n+'_h', None)
        for o in (self.body, self.headp): bpy.context.scene.collection.objects.link(o)
        self.body.parent = self.root; self.headp.parent = self.body
        C = clay(n+'_c', color); self.C = C; arm = C; hand = S['cream']; leg = clay(n+'_leg', '#3B4353' if kind != 'bean' else color)
        if kind == 'human':
            if skin not in S['skin']: S['skin'][skin] = clay('skin'+skin, skin, .5, sss=.06)
            hand = S['skin'][skin]
        self.sh = (.155, 0, .395) if kind != 'bean' else (.215, 0, .40); self.hip = (.075, 0, .16)
        if kind != 'bean':
            t = lathe(n+'_t', [(0, .13), (.10, .132), (.15, .15), (.168, .20), (.166, .28), (.15, .36), (.115, .425), (.07, .455), (0, .46)], C); t.scale = (1, .82, 1); t.parent = self.body
            h = lathe(n+'_hood', [(.075, .425), (.125, .42), (.145, .445), (.13, .475), (.09, .475), (.075, .45), (.075, .425)], C); h.scale = (1, .9, 1); h.parent = self.body; h.location = (0, .012, 0)
            if pocket: pk = rbox(n+'_pk', (.17, .03, .075), (0, -.128, .225), clay(n+'_pk', color, .6), .014, 4); pk.parent = self.body
        if kind == 'win':
            hd = slab(n+'_head', .50, .44, .25, .115, S['cream'], .045, 14, 6); me = hd.data; me.materials.append(C)
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, .105, 0), plane_no=(0, 1, 0))
            for f in bm.faces: f.material_index = 1 if f.calc_center_median().y > .105 else 0
            bm.to_mesh(me); bm.free(); smooth(hd); hd.rotation_euler = (math.pi/2, 0, 0); hd.location = (0, 0, .22); hd.parent = self.headp
            for i, k in enumerate(('red', 'dy', 'dg')):
                d = ball(n+'_d', .0205, S[k], (1, .55, 1), (-.155+i*.062, -.121, .22+.158), 16); d.parent = self.headp
            self.fy, self.fz, self.ex, self.er = -.128, .175, .088, .030; self.htop = .46; self.neck = .455
        elif kind == 'human':
            sk = hand; hd = ball(n+'_head', .215, sk, (1.0, .94, .98), (0, 0, .19), 40); hd.parent = self.headp
            for sx in (-1, 1): e = ball(n+'_ear', .042, sk, (.6, 1, 1), (sx*.212, .01, .17), 16); e.parent = self.headp
            hm = clay(n+'_hair', hair, .6, bump=.3); hr = ball(n+'_hair', .232, hm, (1.0, .97, 1.0), (0, .012, .20), 40)
            bm = bmesh.new(); bm.from_mesh(hr.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, -.02, .075), plane_no=Vector((0, .75, 1)), clear_inner=True); bm.to_mesh(hr.data); bm.free(); smooth(hr); hr.parent = self.headp
            so = hr.modifiers.new('so', 'SOLIDIFY'); so.thickness = .022; so.offset = -1
            if not cap: bpy.data.objects.remove(hr, do_unlink=True)      # 发型另做时不要这顶帽子似的头发
            no = ball(n+'_nose', .022, sk, (1, 1, .85), (0, -.207, .155), 14); no.parent = self.headp
            self.fy, self.fz, self.ex, self.er = -.196, .185, .078, .024; self.htop = .43; self.neck = .455
        else:
            b = lathe(n+'_bean', [(0, .10), (.10, .105), (.175, .135), (.225, .20), (.243, .30), (.24, .45), (.235, .60), (.215, .72), (.17, .815), (.10, .865), (0, .88)], C); b.scale = (1, .86, 1); b.parent = self.body
            fp = ball(n+'_patch', .17, S['cream'], (1.0, .34, .86), (0, -.163, .60), 36); fp.parent = self.body
            self.fy, self.fz, self.ex, self.er = -.222, .625, .072, .029; self.htop = .88; self.neck = 0
        self.headp.location = (0, 0, self.neck)
        if hat or kind == 'bean':
            hz = {'win': .43, 'human': .255, 'bean': .735}[kind]; hr_ = {'win': .2, 'human': .238, 'bean': .205}[kind]
            if kind != 'win':
                h1 = lathe(n+'_hat', [(hr_*1.30, -.005), (hr_*1.31, .012), (hr_*1.02, .022), (hr_*1.0, .05), (hr_*.93, .12), (hr_*.72, .178), (hr_*.4, .21), (0, .22)], S['hat']); h1.scale = (1, .97, 1); h1.location = (0, 0, hz); h1.parent = self.headp
                rg = rbox(n+'_hr', (.05, hr_*1.75, .045), (0, 0, hz+.185), S['hat'], .02, 4); rg.parent = self.headp; rg.scale = (1, .8, 1)
        self.eyes = []; self.blushes = []; self.earrings = []      # earrings：cast.py 挂上的耳钉，pose(ear=0) 藏起来
        for sx in (-1, 1):
            e = ball(n+'_eye', self.er, S['ink'], (.86, .42, 1.18), (sx*self.ex, self.fy, self.fz), 20); e.parent = self.headp; self.eyes.append(e)
            g = ball(n+'_gl', self.er*.3, S['white'], (1, .5, 1), (sx*self.ex+self.er*.26, self.fy-self.er*.36, self.fz+self.er*.5), 10); g.parent = self.headp; self.eyes.append(g)
            k = ball(n+'_bl', .027, S['blush'], (1.15, .25, .72), (sx*(self.ex+.058), self.fy+(.012 if kind == 'human' else .004), self.fz-.048), 16); k.parent = self.headp
            if kind == 'human':
                # 腮红贴在脸上（CatchLine 改的，剧本第四版第 8 节第 3 条）：原来那颗压扁的球浮在脸外面，从后侧面看像伸出来的舌头。
                # 挪到头的表面上、按表面的朝向转过去，厚度只剩四成，薄薄一片嵌进脸里；单独留着（不并进头里），pose(blush=0) 能关掉
                c0 = Vector((0, 0, .19)); ax = Vector((.215, .215*.94, .215*.98)); d = Vector(k.location)-c0
                d = d/math.sqrt(sum((d[i]/ax[i])**2 for i in range(3))); nrm = Vector([d[i]/ax[i]**2 for i in range(3)]).normalized()
                k.location = c0+d+nrm*.0004; k.scale = (1.15, .10, .72); k.rotation_euler = nrm.to_track_quat('-Y', 'Z').to_euler()
                self.blushes.append(k)
        self.mouthT = Tube(n+'_m', S['ink'], .0068, .0068, 16, 12); self.mouth = self.mouthT.o; self.mouth.parent = self.headp; self.mouth.location = (0, self.fy-.004, self.fz-.052)      # 嘴：两头是圆的
        self.smile(1)
        ar = .036 if kind != 'bean' else .033
        self.arm = [Tube(n+'_al', arm, ar*1.15, ar), Tube(n+'_ar', arm, ar*1.15, ar)]; self.leg = [Tube(n+'_ll', leg, .048, .042), Tube(n+'_lr', leg, .048, .042)]
        self.hand, self.foot = [], []
        for i in (0, 1):
            h = ball(n+'_hd', .05, hand if kind != 'bean' else S['cream'], (1, .9, 1.06)); th = ball(n+'_th', .021, hand if kind != 'bean' else S['cream'], (1, 1, 1.5), ((.042 if i == 0 else -.042), -.012, .012), 16); th.parent = h; self.hand.append(h)
            f = ball(n+'_ft', .062, S['shoe'], (.92, 1.45, .72)); self.foot.append(f)
        for o in [t.o for t in self.arm+self.leg]+self.hand+self.foot: o.parent = self.root
        self.bub = None
        if bubble:
            self.bub = bpy.data.objects.new(n+'_bub', None); bpy.context.scene.collection.objects.link(self.bub); self.bub.parent = self.root
            def mk(m, sym):
                g = bpy.data.objects.new(n+'_bg', None); bpy.context.scene.collection.objects.link(g); g.parent = self.bub
                a = slab(n+'_bb', .25, .25, .07, .118, m, .025, 14, 5); a.rotation_euler = (math.pi/2, 0, 0); a.parent = g
                tl = lathe(n+'_btl', [(.036, .0), (.02, -.04), (0, -.062)], m, 20); tl.scale = (1, .6, 1); tl.location = (0, 0, -.108); tl.parent = g
                sym.rotation_euler = (math.pi/2, 0, 0); sym.location = (0, -.044, .0); sym.parent = g; return g
            self.bq = mk(S['yel'], glyph(n+'_q', '?', .205, .010, S['ink'])); self.bc = mk(S['grn'], check_mesh(n+'_ck', .13, .0165, S['white']))
        fuse(self.body, [c for c in self.body.children if c is not self.headp]); fuse(self.headp, [c for c in self.headp.children if c not in self.eyes and c is not self.mouth and c not in self.blushes])
        for i, h in enumerate(self.hand): e = bpy.data.objects.new(n+'_hg', None); bpy.context.scene.collection.objects.link(e); e.parent = self.root; h.parent = e; th = list(h.children); [setattr(x, 'parent', h) for x in th]; fuse(e, [h]+th); self.hand[i] = e
        if bubble:
            for g in (self.bq, self.bc): fuse(g, list(g.children_recursive))
        self.pose()
    def smile(self, k, w=.034):
        if self.kind == 'human': f = clamp(k/.75); w = lerp(.019, w, f); self.mouth.location = (0, self.fy-.004+.0125*(1-f), self.fz-.052-.037*(1-f))      # 不笑时嘴小一点、往下挪，别贴着鼻子
        self.mouthT.set((-w, 0, .006*k), (-w*.35, 0, -.018*k), (w*.35, 0, -.018*k), (w, 0, .006*k))
    def pose(self, pos=(0, 0, 0), yaw=0, size=None, hl=None, hr=None, fl=None, fr=None, bl=None, br=None, lean=(0, 0), hop=0, squash=1, head=(0, 0, 0), look=(0, 0), blink=0, smile=1, q=0, ok=0, hlr=None, hrr=None, hip=0, kl=None, kr=None, bubz=0, blush=1, ear=1):
        """hl/hr 左右手位置，fl/fr 左右脚，bl/br 手臂往哪边弯；q / ok 问号和对号气泡的大小 0～1；hip 屁股放低多少（坐下）"""
        R = self.root; R.location = pos; R.rotation_euler = (0, 0, yaw)
        if size: R.scale = (size,)*3
        w = 1/math.sqrt(max(.2, squash)); z = hop-hip; self.body.location = (0, 0, z); self.body.scale = (w, w, squash); self.body.rotation_euler = (lean[0], lean[1], 0); self.headp.rotation_euler = head
        M = Matrix.Translation((0, 0, z)) @ Euler((lean[0], lean[1], 0)).to_matrix().to_4x4() @ Matrix.Diagonal((w, w, squash, 1))
        hl = hl or (-.235, -.04, .22+z); hr = hr or (.235, -.04, .22+z); fl = fl or (-.085, -.02, .045+hop*.8); fr = fr or (.085, -.02, .045+hop*.8)
        for i, (sx, h, bend, rot) in enumerate(((-1, hl, bl, hlr), (1, hr, br, hrr))):
            s = M @ Vector((sx*self.sh[0]*.80, self.sh[1], self.sh[2])); h = Vector(h); L = (h-s).length; b = Vector(bend) if bend else Vector((sx*.10, .03, -.05))
            self.arm[i].set(s, s+(h-s)*.33+b, s+(h-s)*.68+b*.8, h); self.hand[i].location = h
            self.hand[i].rotation_euler = rot if rot else ((h-s).to_track_quat('Z', 'Y').to_euler() if L > 1e-6 else (0, 0, 0))
        for i, (sx, f, k) in enumerate(((-1, fl, kl), (1, fr, kr))):
            s = M @ Vector((sx*self.hip[0], 0, self.hip[2])); f = Vector(f); a = f+Vector((0, .028, .03)); b = Vector(k) if k else Vector((sx*.012, -.02, 0)); self.leg[i].set(s, s+(a-s)*.35+b, s+(a-s)*.68+b, a); self.foot[i].location = f; self.foot[i].rotation_euler = (0, 0, sx*.12)
        for i, e in enumerate(self.eyes):
            sx = -1 if i < 2 else 1; gl = i % 2; bx = sx*self.ex+look[0]; bz = self.fz+look[1]
            if gl: e.location = (bx+self.er*.26, self.fy-self.er*.36, bz+self.er*.5); e.scale = (1, .5, 1) if blink < .5 else (.001, .001, .001)
            else: e.location = (bx, self.fy, bz); e.scale = (.86+.30*blink, .42, 1.18*(1-blink)+.22*blink)
        self.smile(smile)
        for b in self.blushes: b.hide_render = blush < .5
        for b in self.earrings: b.hide_render = ear < .5
        if self.bub:
            self.bub.location = (0, 0, z+self.neck+self.htop*(1 if self.kind != 'bean' else 1)+.22+bubz); self.bq.scale = (max(q, .0001),)*3; self.bc.scale = (max(ok, .0001),)*3
            self.bq.hide_render = q < .01; self.bc.hide_render = ok < .01
            for g in (self.bq, self.bc):
                for c in g.children_recursive: c.hide_render = g.hide_render
