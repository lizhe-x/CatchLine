# 照搬 CouchShip（PocketPane/assets/video/team/bl/kit3d.py），没改。
# 三维零件：材质、圆角盒、靠垫、沙发、手机、笔记本。单位：米。
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler

def srgb(h):
    h = h.lstrip('#'); h = ''.join(x*2 for x in h) if len(h) == 3 else h; c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(((x/12.92) if x <= .04045 else ((x+.055)/1.055)**2.4) for x in c) + (1.0,)

def wipe():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)

def mat(name, color='#ffffff', rough=.5, metal=0, sheen=0, coat=0, emis=None, strength=0, sss=0, spec=.5):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = srgb(color) if isinstance(color, str) else color
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Coat Weight'].default_value = coat
    b.inputs['Specular IOR Level'].default_value = spec
    if sss: b.inputs['Subsurface Weight'].default_value = sss
    if emis:
        b.inputs['Emission Color'].default_value = srgb(emis); b.inputs['Emission Strength'].default_value = strength
    return m

def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def fabric(name, color, color2=None, thread=620, bump=.5, sheen=.5):
    """布：两个方向的细线（拉长的噪点）叠成粗织布，加大块深浅和一点绒毛亮边"""
    m = mat(name, color, rough=.9, sheen=sheen, spec=.15)
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = bsdf(m); b.inputs['Sheen Roughness'].default_value = .45
    tc = N.new('ShaderNodeTexCoord')
    def threads(scale, rot=(0, 0, 0)):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale; mp.inputs['Rotation'].default_value = rot
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 2; n.inputs['Roughness'].default_value = .5
        L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    k = thread
    t1 = threads((k, k*.09, k)); t2 = threads((k*.09, k, k)); t3 = threads((k, k, k*.09))
    mx = N.new('ShaderNodeMath'); mx.operation = 'ADD'; L.new(t1.outputs['Fac'], mx.inputs[0]); L.new(t2.outputs['Fac'], mx.inputs[1])
    mx2 = N.new('ShaderNodeMath'); mx2.operation = 'ADD'; L.new(mx.outputs[0], mx2.inputs[0]); L.new(t3.outputs['Fac'], mx2.inputs[1])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .0011
    L.new(mx2.outputs[0], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    base = srgb(color); dk = srgb(color2) if color2 else tuple(x*.72 for x in base[:3]) + (1,)
    no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 3.2; no.inputs['Detail'].default_value = 5; L.new(tc.outputs['Object'], no.inputs['Vector'])
    big = N.new('ShaderNodeMapRange'); big.inputs['From Min'].default_value = .3; big.inputs['From Max'].default_value = .7; big.inputs['To Min'].default_value = .0; big.inputs['To Max'].default_value = .45; L.new(no.outputs['Fac'], big.inputs['Value'])
    fine = N.new('ShaderNodeMapRange'); fine.inputs['From Min'].default_value = 1.1; fine.inputs['From Max'].default_value = 1.9; fine.inputs['To Min'].default_value = 0; fine.inputs['To Max'].default_value = .6; L.new(mx2.outputs[0], fine.inputs['Value'])
    ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.use_clamp = True; L.new(big.outputs['Result'], ad.inputs[0]); L.new(fine.outputs['Result'], ad.inputs[1])
    ramp = N.new('ShaderNodeMix'); ramp.data_type = 'RGBA'; ramp.inputs['A'].default_value = dk; ramp.inputs['B'].default_value = base
    L.new(ad.outputs[0], ramp.inputs['Factor']); L.new(ramp.outputs['Result'], b.inputs['Base Color'])
    return m

def image_screen(name, path, strength=.85, glass=True):
    """屏幕：图片自己发光，上面一层玻璃反光"""
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = bsdf(m)
    img = bpy.data.images.load(path); t = N.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Cubic'; t.extension = 'EXTEND'
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = .06 if glass else .5
    b.inputs['Specular IOR Level'].default_value = .5 if glass else 0
    L.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = strength
    return m, t

def new_obj(name, me, m=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    if m: me.materials.append(m)
    return o

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

def rbox(name, size, loc, m=None, bevel=.01, seg=5, rot=(0, 0, 0), sub=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x*size[0], v.co.y*size[1], v.co.z*size[2]))
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, profile=.5, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = new_obj(name, me, m, loc, rot); smooth(o)
    if sub:
        s = o.modifiers.new('s', 'SUBSURF'); s.levels = sub; s.render_levels = sub
    return o

def grid_box(size, n):
    """细分盒（靠垫的毛坯）：每面均匀分格，顶点合并成一张连着的皮"""
    nx, ny, nz = n; sx, sy, sz = size; verts, faces, idx = [], [], {}
    def vid(p):
        k = tuple(round(c, 6) for c in p)
        if k not in idx: idx[k] = len(verts); verts.append(p)
        return idx[k]
    def face(o, u, v, nu, nv):
        for i in range(nu):
            for j in range(nv):
                q = [(i, j), (i+1, j), (i+1, j+1), (i, j+1)]
                faces.append([vid(tuple(o[k]+u[k]*a/nu+v[k]*b/nv for k in range(3))) for a, b in q])
    x, y, z = sx/2, sy/2, sz/2
    face((-x, -y, z), (sx, 0, 0), (0, sy, 0), nx, ny); face((-x, y, -z), (sx, 0, 0), (0, -sy, 0), nx, ny)
    face((-x, -y, -z), (sx, 0, 0), (0, 0, sz), nx, nz); face((x, y, -z), (-sx, 0, 0), (0, 0, sz), nx, nz)
    face((-x, y, -z), (0, -sy, 0), (0, 0, sz), ny, nz); face((x, -y, -z), (0, sy, 0), (0, 0, sz), ny, nz)
    me = bpy.data.meshes.new('gb'); me.from_pydata(verts, [], faces); me.update(); return me

_cache = {}
def cushion(name, size, loc, m, rot=(0, 0, 0), puff=3.0, frames=28, seed=0, cell=.028, shrink=-.06, stiff=8):
    """靠垫：布料充气，自己长出真实的鼓包和缝边褶皱"""
    key = (tuple(round(s, 3) for s in size), puff, frames, seed, shrink, stiff)
    if key not in _cache:
        n = [max(3, round(s/cell)) for s in size]
        me = grid_box(size, n); o = new_obj(name + '_sim', me)
        rnd = random.Random(seed)
        for v in me.vertices: v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))*.0012
        c = o.modifiers.new('c', 'CLOTH'); s = c.settings
        s.quality = 7; s.mass = .25; s.tension_stiffness = stiff; s.compression_stiffness = stiff; s.shear_stiffness = stiff*.5; s.bending_stiffness = .6
        s.use_pressure = True; s.uniform_pressure_force = puff; s.shrink_min = shrink; s.effector_weights.gravity = 0; s.air_damping = 4
        c.collision_settings.use_collision = False
        c.point_cache.frame_start = 1; c.point_cache.frame_end = frames
        sc = bpy.context.scene
        for f in range(1, frames+1): sc.frame_set(f)
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); out = bpy.data.meshes.new_from_object(ev)
        bpy.data.objects.remove(o, do_unlink=True); sc.frame_set(1); _cache[key] = out
    me = _cache[key].copy(); me.materials.clear(); o = new_obj(name, me, m, loc, rot); smooth(o)
    s = o.modifiers.new('s', 'SUBSURF'); s.levels = 1; s.render_levels = 2
    return o

def rrect(w, h, r, n=16):
    pts = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for i in range(n+1):
            a = math.radians(a0+90*i/n); pts.append((cx+r*math.cos(a), cy+r*math.sin(a)))
    return pts

def slab(name, w, h, d, r, m, bevel=.0006, n=20, seg=5):
    """圆角薄板，立在 XY 平面上，厚度沿 Z"""
    bm = bmesh.new(); vs = [bm.verts.new((x, y, -d/2)) for x, y in rrect(w, h, r, n)]; f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, d), verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel:
        es = [e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z) < 1e-9]
        bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=seg, profile=.5, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = new_obj(name, me, m); smooth(o)
    return o

def screen_plane(name, w, h, r, z, m, n=20):
    """带圆角的屏幕面，贴图坐标铺满"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); vs = [bm.verts.new((x, y, z)) for x, y in rrect(w, h, r, n)]; f = bm.faces.new(vs)
    for l in f.loops: l[uv].uv = (l.vert.co.x/w+.5, l.vert.co.y/h+.5)
    if f.normal.z < 0: f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return new_obj(name, me, m)

def parent(children, name='grp'):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    for c in children: c.parent = e
    return e

def phone(tex, frame='#c9c2b8', strength=.85):
    """手机：71.9×149.6×8.2 毫米，钛色边框、黑边玻璃、屏幕；正面朝 +Z，底边朝 -Y"""
    W, H, D = .0719, .1496, .0082
    ti = mat('ti', frame, rough=.32, metal=1); gl = mat('gl', '#050505', rough=.05, spec=.6); dark = mat('btn', frame, rough=.3, metal=1)
    body = slab('body', W, H, D, .0120, ti, .0011, 24, 6)
    face = slab('glass', W-.0016, H-.0016, .0006, .0113, gl, .0002, 24, 3); face.location.z = D/2+.00005
    sm, node = image_screen('phone_screen', tex, strength)
    scr = screen_plane('scr', W-.0046, (W-.0046)*852/393, .0098, D/2+.00042, sm, 24)
    parts = [body, face, scr]
    for y, h, side in ((.034, .0105, -1), (.018, .0105, -1), (.047, .006, -1), (.022, .017, 1)):
        parts.append(rbox('b', (.0007, h, .0026), (side*(W/2+.0001), y, 0), dark, .0003, 3))
    g = parent(parts, 'phone'); return g, node, sm

def laptop(tex, strength=.85, lid_angle=108, color='#b9bbbf'):
    """笔记本：底座、键盘、触控板、屏幕盖。原点在合页中间，键盘朝 -Y"""
    W, Dp, T = .3126, .2212, .0115
    al = mat('al', color, rough=.36, metal=1); blk = mat('kb', '#121214', rough=.5); pad = mat('pad', color, rough=.42, metal=1); bez = mat('bez', '#060606', rough=.08, spec=.6)
    base = slab('base', W, Dp, T, .011, al, .0018, 12, 5); base.location = (0, -Dp/2, T/2)
    parts = [base]
    well = slab('well', .272, .112, .0006, .004, blk, 0, 6); well.location = (0, -.072, T+.0001); parts.append(well)
    rows = [(14, .0135), (14, .0168), (14, .0168), (13, .0168), (12, .0168), (9, .0168)]
    y = -.0225
    for i, (n, kh) in enumerate(rows):
        kw = .266/n
        for k in range(n):
            o = rbox('k', (kw-.0026, kh-.0026, .0012), (-.133+kw*(k+.5), y-kh/2, T+.0012), blk, .0005, 2); parts.append(o)
        y -= kh+.0004
    tp = slab('tp', .135, .082, .0004, .004, pad, 0, 8); tp.location = (0, -.176, T+.0001); parts.append(tp)
    lid = slab('lid', W, .2180, .0045, .011, al, .0012, 12, 5); bz = slab('bz', W-.003, .2150, .0005, .0098, bez, 0, 12)
    sm, node = image_screen('mac_screen', tex, strength); sc = screen_plane('mscr', .3010, .3010*945/1512, .004, .00285, sm, 10)
    bz.location.z = .0024; sc.location.z = .0002
    for o in (lid, bz, sc): o.location.y += .109
    lg = parent([lid, bz, sc], 'lidg'); lg.location = (0, 0, T); lg.rotation_euler = (math.radians(180-lid_angle), 0, 0)
    g = parent(parts+[lg], 'laptop'); return g, lg, node, sm

def area(name, loc, target, size, power, color=(1, 1, 1), size_y=None, shadow=True):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = color; l.size = size
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    l.use_shadow = shadow
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def camera(loc, target, lens=50, fstop=None, focus=None):
    c = bpy.data.cameras.new('cam'); c.lens = lens; c.sensor_width = 36; o = bpy.data.objects.new('cam', c); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o
    c.clip_start = .12
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(focus or target)-Vector(loc)).length
    return o

def setup(w=1920, h=1080, samples=64, view='Khronos PBR Neutral', exposure=0, rt=True):
    s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.render.resolution_x = w; s.render.resolution_y = h; s.render.resolution_percentage = 100
    e = s.eevee; e.taa_render_samples = samples; e.use_raytracing = rt
    try: e.ray_tracing_options.resolution_scale = '2'
    except Exception: pass
    e.use_shadows = True; e.shadow_ray_count = 2; e.shadow_step_count = 8
    try: e.fast_gi_method = 'GLOBAL_ILLUMINATION'; e.fast_gi_ray_count = 3; e.fast_gi_step_count = 12; e.fast_gi_distance = 0
    except Exception as x: print('gi', x)
    try: s.view_settings.view_transform = view
    except Exception as x: print('view', x)
    s.view_settings.exposure = exposure; s.render.image_settings.file_format = 'PNG'
    return s

def world(color, strength):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w
    if not w.node_tree: w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = srgb(color) if isinstance(color, str) else color; bg.inputs[1].default_value = strength

def render(path):
    import time; t = time.time(); bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True); print('RENDERED', path, round(time.time()-t, 1), 's')

def merge_static(dynamic):
    """把不会动的东西按材质并成几个大网格（几百个零件各画一遍很慢）。dynamic：会动的物体，连同它们的孩子都不动"""
    import numpy as np
    dyn = set()
    for o in dynamic: dyn.add(o); dyn.update(o.children_recursive)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); G = {}; gone = []
    for o in list(bpy.context.scene.objects):
        if o in dyn or o.type not in ('MESH', 'CURVE', 'FONT') or o.get('keep'): continue
        ms = [m for m in o.data.materials if m]
        if len(ms) != 1 or any(n.type == 'TEX_IMAGE' or (n.type == 'TEX_COORD' and n.outputs['Generated'].is_linked) for n in ms[0].node_tree.nodes): continue
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        if not me or not len(me.polygons): continue
        nv, nl, np_ = len(me.vertices), len(me.loops), len(me.polygons); v = np.empty(nv*3, 'f'); me.vertices.foreach_get('co', v); li = np.empty(nl, 'i'); me.loops.foreach_get('vertex_index', li); ls = np.empty(np_, 'i'); me.polygons.foreach_get('loop_start', ls); sm = np.empty(np_, '?'); me.polygons.foreach_get('use_smooth', sm)
        M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; flip = np.linalg.det(M[:3, :3]) < 0; G.setdefault(ms[0].name, []).append((v, li, ls, sm, flip)); ev.to_mesh_clear(); gone.append(o)
    for name, parts in G.items():
        V = np.concatenate([p[0] for p in parts]); off = np.cumsum([0]+[len(p[0]) for p in parts[:-1]]); lo = np.cumsum([0]+[len(p[1]) for p in parts[:-1]])
        LI = np.concatenate([p[1]+o for p, o in zip(parts, off)]); LS = np.concatenate([p[2]+o for p, o in zip(parts, lo)]); SM = np.concatenate([p[3] for p in parts])
        me = bpy.data.meshes.new('st_'+name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f').reshape(-1)); me.loops.add(len(LI)); me.loops.foreach_set('vertex_index', LI.astype('i')); me.polygons.add(len(LS)); me.polygons.foreach_set('loop_start', LS.astype('i')); me.polygons.foreach_set('use_smooth', SM); me.update(calc_edges=True); me.validate(); new_obj('st_'+name, me, bpy.data.materials[name])
    for o in gone: bpy.data.objects.remove(o, do_unlink=True)
    print('并掉', len(gone), '个零件 →', len(G), '个；还剩', len(bpy.context.scene.objects), '个物体', flush=True)
