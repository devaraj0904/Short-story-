"""Blender (Cycles) அடிப்படை: பொருள் தன்மை (materials), மெஷ் கருவிகள், SDF -> மெஷ், ரெண்டர் அமைப்பு."""
import math, random
import numpy as np
import bpy
from mathutils import Matrix, Vector

TAU = math.pi * 2


def reset(w, h, samples=32, exposure=0.0, look="AgX - Medium High Contrast", bounces=6):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear(); _cache.clear()
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces = bounces; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 8
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4.0; c.sample_clamp_direct = 12.0
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 95
    s.view_settings.view_transform = "AgX"
    try: s.view_settings.look = look
    except Exception: pass
    s.view_settings.exposure = exposure
    s.world = bpy.data.worlds.new("W"); s.world.use_nodes = True
    return s


# ------------------------------------------------------------------ materials
_mats, _cache = {}, {}


def rgb(c):
    """'#rrggbb' அல்லது (r,g,b) sRGB -> linear"""
    if isinstance(c, str):
        c = c.lstrip("#"); c = tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c[:3])


def mat(name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, bump=0.0, bscale=40.0, stretch=(1, 1, 1), vary=0.0, vscale=6.0, color2=None,
        sss=0.0, sss_r=(0.9, 0.35, 0.2), sheen=0.0, coat=0.0, trans=0.0, ior=1.45, emis=0.0, emis_col=None, alpha=1.0, rvary=0.0, kind="noise", coords="Object"):
    key = name
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    col = (*rgb(color), 1)
    I = b.inputs
    I["Base Color"].default_value = col; I["Roughness"].default_value = rough; I["Metallic"].default_value = metal
    I["IOR"].default_value = ior; I["Alpha"].default_value = alpha
    if sss: I["Subsurface Weight"].default_value = sss; I["Subsurface Radius"].default_value = sss_r; I["Subsurface Scale"].default_value = 0.03
    if sheen: I["Sheen Weight"].default_value = sheen; I["Sheen Roughness"].default_value = 0.4
    if coat: I["Coat Weight"].default_value = coat; I["Coat Roughness"].default_value = 0.08
    if trans: I["Transmission Weight"].default_value = trans
    if emis: I["Emission Strength"].default_value = emis; I["Emission Color"].default_value = (*rgb(emis_col or color), 1)
    if bump or vary or rvary:
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch
        L.new(tc.outputs[coords], mp.inputs["Vector"])

        def tex(sc, detail=4):
            if kind == "wave":
                t = N.new("ShaderNodeTexWave"); t.inputs["Scale"].default_value = sc; t.inputs["Distortion"].default_value = 3; t.inputs["Detail"].default_value = detail
            elif kind == "voronoi":
                t = N.new("ShaderNodeTexVoronoi"); t.inputs["Scale"].default_value = sc
            else:
                t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = sc; t.inputs["Detail"].default_value = detail
            L.new(mp.outputs["Vector"], t.inputs["Vector"])
            return t.outputs["Distance"] if kind == "voronoi" else (t.outputs["Fac"] if "Fac" in t.outputs else t.outputs[0])
        if bump:
            bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = min(1, bump); bp.inputs["Distance"].default_value = 0.01 if bump <= 1 else 0.01 * bump
            L.new(tex(bscale), bp.inputs["Height"]); L.new(bp.outputs["Normal"], I["Normal"])
        if vary or rvary:
            f = tex(vscale, 6)
            if vary:
                mx = N.new("ShaderNodeValToRGB")
                c2 = rgb(color2) if color2 is not None else tuple(x * (1 - vary) for x in col[:3])
                mx.color_ramp.elements[0].position = 0.32; mx.color_ramp.elements[1].position = 0.68
                mx.color_ramp.elements[0].color = (*c2, 1); mx.color_ramp.elements[1].color = col
                L.new(f, mx.inputs["Fac"]); L.new(mx.outputs["Color"], I["Base Color"])
            if rvary:
                mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
                mr.inputs["To Min"].default_value = max(0.02, rough - rvary); mr.inputs["To Max"].default_value = min(1, rough + rvary)
                L.new(f, mr.inputs["Value"]); L.new(mr.outputs["Result"], I["Roughness"])
    m.diffuse_color = col
    _mats[key] = m
    return m


def glow(name, color, strength):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*rgb(color), 1); e.inputs[1].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0])
    _mats[name] = m
    return m


def set_glow(m, strength):
    for n in m.node_tree.nodes:
        if n.type == "EMISSION": n.inputs[1].default_value = strength
        elif n.type == "BSDF_PRINCIPLED": n.inputs["Emission Strength"].default_value = strength


STEEL = lambda: mat("steel", (0.72, 0.74, 0.77), 0.28, 1.0, bump=0.08, bscale=180, stretch=(1, 1, 14), rvary=0.1)
CHROME = lambda: mat("chrome", (0.88, 0.89, 0.91), 0.08, 1.0)
DARK = lambda: mat("darkmetal", (0.13, 0.14, 0.16), 0.42, 0.8, bump=0.1, bscale=90, rvary=0.12)
RUBBER = lambda: mat("rubber", (0.045, 0.047, 0.052), 0.62, 0, bump=0.25, bscale=260, rvary=0.1)
YELLOW = lambda: mat("safety", (0.98, 0.66, 0.04), 0.32, 0, coat=0.5, bump=0.03, bscale=60)
WHITEP = lambda: mat("whitepaint", (0.86, 0.88, 0.9), 0.3, 0, coat=0.4, bump=0.02)
BLUEP = lambda: mat("bluepaint", (0.05, 0.25, 0.6), 0.3, 0, coat=0.5, bump=0.02)


# ------------------------------------------------------------------ objects
def obj(name, verts, faces, material=None, smooth=True, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces]); me.update()
    if smooth: me.shade_smooth()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if material: me.materials.append(material)
    if parent: o.parent = parent
    return o


def dup(o, loc=(0, 0, 0), rotz=0.0, scale=1.0, rot=None, parent=None):
    n = bpy.data.objects.new(o.name, o.data); bpy.context.scene.collection.objects.link(n)
    for m in o.modifiers:                                       # bevel / subsurf அப்படியே
        k = n.modifiers.new(m.name, m.type)
        for p in ("width", "segments", "levels", "render_levels", "limit_method", "angle_limit", "harden_normals"):
            if hasattr(m, p):
                try: setattr(k, p, getattr(m, p))
                except Exception: pass
    n.location = loc; n.rotation_euler = rot or (0, 0, rotz)
    n.scale = (scale,) * 3 if np.isscalar(scale) else scale
    if parent: n.parent = parent
    return n


def empty(loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new("e", None); bpy.context.scene.collection.objects.link(e); e.location = loc
    if parent: e.parent = parent
    return e


def box(size, loc=(0, 0, 0), m=None, bevel=0.01, seg=3, rot=(0, 0, 0), parent=None):
    x, y, z = [s / 2 for s in size]
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = obj("box", v, f, m, smooth=bool(bevel), parent=parent)
    if bevel: add_bevel(o, min(bevel, min(size) * 0.45), seg)
    o.location = loc; o.rotation_euler = rot
    return o


def add_bevel(o, w, seg=3):
    b = o.modifiers.new("bev", "BEVEL"); b.width = w; b.segments = seg; b.limit_method = "ANGLE"; b.angle_limit = math.radians(35); b.harden_normals = True


def lathe(profile, m=None, n=64, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, sharp=40):
    """profile = [(ஆரம், உயரம்)...] கீழிருந்து மேல்"""
    P = [(max(r, 0.0), z) for r, z in profile]
    v, f = [], []
    for r, z in P:
        for k in range(n):
            a = TAU * k / n; v.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(len(P) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            f.append((a, b, b + n, a + n))
    ring = abs(P[0][0] - P[-1][0]) + abs(P[0][1] - P[-1][1]) < 1e-3          # மூடிய வளையம்: மூடி வேண்டாம்
    if P[0][0] > 1e-5 and not ring: f.append(tuple(range(n - 1, -1, -1)))
    if P[-1][0] > 1e-5 and not ring: f.append(tuple((len(P) - 1) * n + k for k in range(n)))
    o = obj("lathe", v, f, m, parent=parent)
    o.data.set_sharp_from_angle(angle=math.radians(sharp))
    o.location = loc; o.rotation_euler = rot
    return o


def slathe(profile, m=None, n=64, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, K=60):
    """வளைவான lathe: புள்ளிகள் வழியே மென்மையான கோடு"""
    from scipy.interpolate import CubicSpline
    P = np.array(profile, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** 0.5)]; Q = CubicSpline(d, P)(np.linspace(0, d[-1], K)); Q[:, 0] = np.maximum(Q[:, 0], 0)
    return lathe([tuple(q) for q in Q], m, n, loc, rot, parent, sharp=60)


def cyl(r, h, loc=(0, 0, 0), m=None, bevel=0.006, n=48, rot=(0, 0, 0), parent=None):
    b = min(bevel, r * 0.4, h * 0.4)
    k = [(r - b + b * math.sin(a), -h / 2 + b - b * math.cos(a)) for a in np.linspace(0, math.pi / 2, 4)]
    top = [(x, -z) for x, z in reversed(k)]
    return lathe(k + top, m, n, loc, rot, parent)


def sphere(r, loc=(0, 0, 0), m=None, n=32, scale=None, parent=None, rot=(0, 0, 0)):
    pr = [(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(0, math.pi, n // 2 + 1)]
    o = lathe(pr, m, n, loc, rot, parent, sharp=180)
    if scale: o.scale = scale
    return o


def tube(pts, r, m=None, n=12, parent=None, cap=True, closed=False, raw=False):
    """புள்ளிகள் வழியே குழாய் (r எண் அல்லது list)"""
    P = np.array(pts, float); K = len(P)
    R = np.full(K, r) if np.isscalar(r) else np.array(r, float)
    if 4 <= K < 8 and not raw:                                                 # சில புள்ளிகள் மட்டும்: மென்மையான வளைவாக்கு
        from scipy.interpolate import CubicSpline
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) + 1e-6)]; q = np.linspace(0, d[-1], 28); R = np.interp(q, d, R); P = CubicSpline(d, P)(q); K = 28
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    up = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
    v, f = [], []
    a = np.cross(T[0], up); a /= np.linalg.norm(a)
    for i in range(K):
        a = a - T[i] * a.dot(T[i]); a /= np.linalg.norm(a) + 1e-9
        b = np.cross(T[i], a)
        for k in range(n):
            q = TAU * k / n; v.append(P[i] + R[i] * (a * math.cos(q) + b * math.sin(q)))
    for i in range(K - 1):
        for k in range(n):
            x, y = i * n + k, i * n + (k + 1) % n
            f.append((x, y, y + n, x + n))
    if cap: f.append(tuple(range(n - 1, -1, -1))); f.append(tuple((K - 1) * n + k for k in range(n)))
    return obj("tube", v, f, m, parent=parent)


def join(objs, name="joined"):
    """பல objects -> ஒரே mesh (modifier உட்பட), instancing-க்கு"""
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    V, F, MI, M, n = [], [], [], [], 0
    for o in objs:
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
        V += [tuple(mw @ v.co) for v in me.vertices]
        for p in me.polygons:
            F.append(tuple(i + n for i in p.vertices))
            mt = o.data.materials[p.material_index] if o.data.materials else None
            if mt not in M: M.append(mt)
            MI.append(M.index(mt))
        n += len(me.vertices); ev.to_mesh_clear()
    r = obj(name, V, F)
    for mt in M: r.data.materials.append(mt)
    r.data.polygons.foreach_set("material_index", MI)
    r.data.set_sharp_from_angle(angle=math.radians(38))
    for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    return r


def hide(o, h=True):
    if o.hide_render != h: o.hide_render = h
    for c in o.children: hide(c, h)


# ------------------------------------------------------------------ SDF -> மெஷ் (மென்மையா இணைந்த வடிவங்கள்)
def s_ell(c, r):
    c, r = np.array(c, float), np.array(r, float)
    def f(p):
        q = (p - c) / r; k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / r, axis=-1) + 1e-9
        return k0 * (k0 - 1) / k1
    f.bb = (c - r, c + r); return f


def s_cap(a, b, ra, rb=None):
    a, b = np.array(a, float), np.array(b, float); rb = ra if rb is None else rb
    d = b - a; L2 = d.dot(d) + 1e-12
    def f(p):
        h = np.clip(((p - a) @ d) / L2, 0, 1)
        return np.linalg.norm(p - a - h[..., None] * d, axis=-1) - (ra + (rb - ra) * h)
    m = max(ra, rb); f.bb = (np.minimum(a, b) - m, np.maximum(a, b) + m); return f


def s_union(parts, k=0.02):
    """parts = [f அல்லது (f, k)]"""
    P = [(x if isinstance(x, tuple) else (x, k)) for x in parts]
    def f(p):
        d = P[0][0](p)
        for g, kk in P[1:]:
            e = g(p); h = np.maximum(kk - np.abs(d - e), 0) / kk
            d = np.minimum(d, e) - h * h * kk * 0.25
        return d
    f.bb = (np.min([g.bb[0] for g, _ in P], axis=0), np.max([g.bb[1] for g, _ in P], axis=0)); return f


def s_cut(a, b, k=0.01):
    def f(p):
        d, e = a(p), -b(p); h = np.maximum(k - np.abs(d - e), 0) / k
        return np.maximum(d, e) + h * h * k * 0.25
    f.bb = a.bb; return f


def polygonize(f, res):
    from skimage.measure import marching_cubes
    lo, hi = f.bb[0] - res * 3, f.bb[1] + res * 3
    n = np.maximum(((hi - lo) / res).astype(int) + 1, 4)
    g = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * res for i in range(3)], indexing="ij"), -1)
    vol = f(g.reshape(-1, 3)).reshape(n).astype(np.float32)
    v, t, _, _ = marching_cubes(vol, 0.0, spacing=(res,) * 3)
    return v + lo, t[:, ::1]


def sdf_obj(f, res, m=None, name="sdf", parent=None):
    v, t = polygonize(f, res)
    o = obj(name, v, t, m, parent=parent)
    fix_normals(o)
    return o


def fix_normals(o):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth()


# ------------------------------------------------------------------ ஒளி, உலகம், கேமரா
def area(loc, target, size, power, color=(1, 1, 1), size_y=None, spread=None):
    l = bpy.data.lights.new("a", "AREA"); l.energy = power; l.color = color[:3]
    l.shape = "RECTANGLE"; l.size = size; l.size_y = size_y or size
    if spread: l.spread = spread
    o = bpy.data.objects.new("a", l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def point(loc, power, color=(1, 1, 1), r=0.1, parent=None):
    l = bpy.data.lights.new("p", "POINT"); l.energy = power; l.color = color[:3]; l.shadow_soft_size = r
    o = bpy.data.objects.new("p", l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.visible_camera = o.visible_transmission = False
    if parent: o.parent = parent
    return o


def spot(loc, target, power, color=(1, 1, 1), angle=60, blend=0.5, r=0.1, parent=None):
    l = bpy.data.lights.new("s", "SPOT"); l.energy = power; l.color = color[:3]; l.spot_size = math.radians(angle); l.spot_blend = blend; l.shadow_soft_size = r
    o = bpy.data.objects.new("s", l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if parent: o.parent = parent
    return o


def sun(direction, power, color=(1, 1, 1), angle=1.0):
    l = bpy.data.lights.new("sun", "SUN"); l.energy = power; l.color = color[:3]; l.angle = math.radians(angle)
    o = bpy.data.objects.new("sun", l); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    return o


def world_grad(bottom, top, strength=1.0, horizon=None, stars=False, clouds=0.0, cloud_col=(1, 1, 1)):
    """மேல்-கீழ் வண்ண வானம் + (மேகம் / நட்சத்திரம்)"""
    nt = bpy.context.scene.world.node_tree; N, L = nt.nodes, nt.links; N.clear()
    tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sx.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*bottom, 1); e[1].position = 0.75; e[1].color = (*top, 1)
    if horizon: h = e.new(0.12); h.color = (*horizon, 1)
    L.new(sx.outputs["Z"], cr.inputs["Fac"]); out = cr.outputs["Color"]
    if clouds:
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.6, 1.6, 5.0); L.new(tc.outputs["Generated"], mp.inputs[0])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 9; nz.inputs["Roughness"].default_value = 0.55
        L.new(mp.outputs[0], nz.inputs["Vector"])
        r2 = N.new("ShaderNodeValToRGB"); r2.color_ramp.elements[0].position = 0.60 - clouds * 0.16; r2.color_ramp.elements[1].position = 0.74
        L.new(nz.outputs["Fac"] if "Fac" in nz.outputs else nz.outputs[0], r2.inputs["Fac"])
        mx = N.new("ShaderNodeMixRGB"); L.new(r2.outputs["Color"], mx.inputs[0]); L.new(out, mx.inputs[1]); mx.inputs[2].default_value = (*cloud_col, 1); out = mx.outputs[0]
    if stars:
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 130; L.new(tc.outputs["Generated"], vo.inputs["Vector"])
        r3 = N.new("ShaderNodeValToRGB"); r3.color_ramp.elements[0].position = 0.0; r3.color_ramp.elements[0].color = (1, 1, 1, 1)
        r3.color_ramp.elements[1].position = 0.045; r3.color_ramp.elements[1].color = (0, 0, 0, 1); L.new(vo.outputs["Distance"], r3.inputs["Fac"])
        ad = N.new("ShaderNodeMixRGB"); ad.blend_type = "ADD"; ad.inputs[0].default_value = 1; L.new(out, ad.inputs[1]); L.new(r3.outputs["Color"], ad.inputs[2]); out = ad.outputs[0]
    bg = N.new("ShaderNodeBackground"); bg.inputs[1].default_value = strength; L.new(out, bg.inputs[0])
    o = N.new("ShaderNodeOutputWorld"); L.new(bg.outputs[0], o.inputs[0])
    return bg


class Cam:
    def __init__(self, fov=38, fstop=None):
        c = bpy.data.cameras.new("c"); c.sensor_fit = "VERTICAL"; c.angle_y = math.radians(fov); c.clip_end = 600; c.clip_start = 0.02
        self.o = bpy.data.objects.new("c", c); bpy.context.scene.collection.objects.link(self.o); bpy.context.scene.camera = self.o
        self.c = c
        if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop

    def at(self, pos, target, focus=None, roll=0.0):
        p, t = Vector(pos), Vector(target)
        q = (t - p).to_track_quat("-Z", "Y")
        self.o.rotation_mode = "QUATERNION"; self.o.rotation_quaternion = q @ Matrix.Rotation(roll, 3, "Z").to_quaternion(); self.o.location = p
        self.c.dof.focus_distance = (Vector(focus) - p).length if focus is not None else (t - p).length


def ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def seg(t, a, b): return min(max((t - a) / (b - a + 1e-9), 0.0), 1.0)


def render(path):
    s = bpy.context.scene; s.render.filepath = path
    bpy.ops.render.render(write_still=True)
