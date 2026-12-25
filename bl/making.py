"""'எப்படி தயாராகுது?' - தொழிற்சாலைக் காட்சிகள் (Blender). ஒவ்வொரு shot_* ஒரு காட்சியை கட்டி update(t, ts) திருப்பும்.
t = 0..1 (காட்சி முன்னேற்றம்), ts = வினாடி. கன்வேயர் y-அச்சில், கேமராவை நோக்கி ஓடும்; அதன் மேல்பரப்பு z=0."""
import math, random
import numpy as np
from .core import *

COL = {"white": "#f2f0ea", "cream": "#f3e2bd", "brown": "#4a2411", "red": "#d0191c", "blue": "#1a5fd0", "green": "#1f9a4a", "yellow": "#f7b80a", "orange": "#f26a12",
       "pink": "#f27ba5", "purple": "#7a3cc2", "black": "#15161a", "grey": "#8a8d92", "gold": "#d9a02a", "silver": "#c9ccd2", "clay": "#a8502c", "tan": "#c99b63", "clear": "#e9f6f4"}


def colr(c): return COL.get(str(c).lower(), c if str(c).startswith("#") and len(str(c)) == 7 else "#c9ccd2")


def finish(name, color):
    """பொருளின் மேற்பரப்பு: chocolate/plastic/metal/glass/wood/clay/wax/dough/rubber/paper/gold"""
    c = colr(color); k = f"f_{name}_{c}"
    T = {"chocolate": dict(rough=0.28, coat=0.35, sss=0.05, bump=0.04, bscale=30, rvary=0.08), "plastic": dict(rough=0.25, coat=0.35),
         "metal": dict(rough=0.22, metal=1.0, bump=0.04, bscale=200, rvary=0.08), "gold": dict(rough=0.16, metal=1.0, rvary=0.05),
         "glass": dict(rough=0.02, trans=1.0, ior=1.47), "wood": dict(rough=0.55, bump=0.3, bscale=14, stretch=(1, 14, 14), vary=0.35, vscale=5),
         "clay": dict(rough=0.85, bump=0.5, bscale=70, vary=0.25, vscale=9), "wax": dict(rough=0.35, sss=0.35, coat=0.15), "soap": dict(rough=0.32, sss=0.3, coat=0.2),
         "dough": dict(rough=0.75, sss=0.2, bump=0.4, bscale=45, vary=0.18, vscale=12), "baked": dict(rough=0.7, sss=0.1, bump=0.7, bscale=40, vary=0.45, vscale=9),
         "rubber": dict(rough=0.55, bump=0.2, bscale=160), "paper": dict(rough=0.9, bump=0.15, bscale=120), "candy": dict(rough=0.08, trans=0.55, sss=0.2, coat=0.6, ior=1.5),
         "graphite": dict(rough=0.38, metal=0.6, bump=0.2, bscale=120), "stone": dict(rough=0.8, bump=0.8, bscale=20, vary=0.4, vscale=6)}
    return mat(k, c, **T.get(name, T["plastic"]))


# ================================================================== பொருள்கள் (item): {shape, color, finish, size...}
def item(spec):
    """-> ஒரே mesh object (அடி z=0, நடு x=y=0). அளவு ~0.2-0.45"""
    sh = spec.get("shape", "box"); m = finish(spec.get("finish", "plastic"), spec.get("color", "silver"))
    m2 = finish(spec.get("finish2", spec.get("finish", "plastic")), spec.get("color2", spec.get("color", "silver")))
    P = []
    if sh == "bar":                                                   # சாக்லேட் கட்டி (பிரிவுகளுடன்)
        P.append(box((0.30, 0.52, 0.045), (0, 0, 0.0225), m, 0.012))
        for i in range(3):
            for j in range(5):
                P.append(box((0.085, 0.09, 0.035), (-0.095 + i * 0.095, -0.2 + j * 0.1, 0.055), m, 0.014))
    elif sh == "bar_wrapped":
        P.append(box((0.31, 0.40, 0.085), (0, 0.0, 0.0425), m, 0.012)); P.append(box((0.312, 0.14, 0.087), (0, 0, 0.0435), m2, 0.012))
        for s in (-1, 1): P.append(box((0.30, 0.06, 0.02), (0, s * 0.225, 0.04), m, 0.004))
    elif sh == "pencil":
        n = 6; r = 0.034
        for i in range(int(spec.get("count", 1))):
            x = (i - (int(spec.get("count", 1)) - 1) / 2) * 0.085
            P.append(lathe([(r, -0.30), (r, 0.20)], m, n, (x, 0, r), (math.pi / 2, 0, 0), sharp=20))
            P.append(lathe([(r, 0.0), (0.011, 0.11)], finish("wood", "tan"), 24, (x, -0.20, r), (math.pi / 2, 0, 0)))
            P.append(lathe([(0.011, 0.0), (0.0015, 0.032)], finish("graphite", "black"), 16, (x, -0.31, r), (math.pi / 2, 0, 0)))
            P.append(cyl(r * 1.03, 0.05, (x, 0.32, r), finish("gold", "gold"), 0.003, 24, (math.pi / 2, 0, 0)))
            P.append(cyl(r * 0.95, 0.055, (x, 0.365, r), finish("rubber", "pink"), 0.012, 24, (math.pi / 2, 0, 0)))
    elif sh == "slat":                                                # பென்சில் மரப்பலகை (பள்ளங்களுடன்)
        P.append(box((0.40, 0.56, 0.03), (0, 0, 0.015), m, 0.003))
        for i in range(5):
            x = -0.16 + i * 0.08
            P.append(cyl(0.010, 0.55, (x, 0, 0.031), finish("graphite", "black") if spec.get("filled") else mat("groove", "#5b3a1e", 0.8), 0.002, 12, (math.pi / 2, 0, 0)))
    elif sh == "bottle":
        g = spec.get("finish") == "glass"
        pr = [(0.085, 0), (0.1, 0.012), (0.1, 0.27), (0.085, 0.33), (0.042, 0.39), (0.036, 0.47), (0.044, 0.475), (0.044, 0.50), (0.034, 0.503)]
        if g: pr += [(0.028, 0.50), (0.028, 0.40), (0.076, 0.325), (0.09, 0.268), (0.09, 0.03), (0.0, 0.022)]
        P.append(lathe(pr, m, 64))
        if spec.get("liquid"): P.append(lathe([(0.0, 0.024), (0.0885, 0.032), (0.0885, 0.262), (0.082, 0.30), (0, 0.30)], mat("liq" + colr(spec["liquid"]), colr(spec["liquid"]), 0.05, trans=0.75, ior=1.34), 48))
        if spec.get("cap"): P.append(cyl(0.05, 0.06, (0, 0, 0.51), finish("plastic", spec["cap"]), 0.006))
        if spec.get("label"): P.append(lathe([(0.1015, 0.09), (0.1015, 0.22)], finish("paper", spec["label"]), 64))
    elif sh == "jar":
        P.append(lathe([(0.12, 0), (0.135, 0.015), (0.135, 0.20), (0.115, 0.23)], m, 64)); P.append(cyl(0.12, 0.05, (0, 0, 0.25), m2, 0.008))
    elif sh == "candle":
        P.append(lathe([(0.115, 0), (0.12, 0.006), (0.12, 0.27), (0.112, 0.278), (0.0, 0.27)], m, 64)); P.append(tube([(0, 0, 0.27), (0.003, 0, 0.30), (0.012, 0, 0.325)], 0.005, finish("paper", "white"), 8))
        if spec.get("lit"): P.append(lathe([(0.001, 0), (0.014, 0.018), (0.012, 0.035), (0.001, 0.075)], glow("flame", "#ffb648", 28), 20, (0.012, 0, 0.318)))
    elif sh == "brick":
        P.append(box((0.24, 0.46, 0.15), (0, 0, 0.075), m, 0.010)); P.append(box((0.11, 0.26, 0.004), (0, 0, 0.1505), mat("bricklow", "#7d3a20", 0.95), 0.002))
    elif sh == "coin":
        P.append(cyl(0.15, 0.022, (0, 0, 0.011), m, 0.004, 96)); P.append(lathe([(0.128, 0.0), (0.128, 0.026), (0.12, 0.026), (0.12, 0.0)], m, 96))
        st = []
        for k in range(10):
            a = TAU * k / 10 + math.pi / 2; q = 0.085 if k % 2 == 0 else 0.036; st.append((q * math.cos(a), q * math.sin(a)))
        P.append(obj("star", [(x, y, 0.02) for x, y in st] + [(x, y, 0.029) for x, y in st], [tuple(range(10, 20))] + [(k, (k + 1) % 10, 10 + (k + 1) % 10, 10 + k) for k in range(10)], m, smooth=False))
    elif sh == "disc":
        P.append(cyl(spec.get("r", 0.16), spec.get("h", 0.03), (0, 0, spec.get("h", 0.03) / 2), m, 0.004, 72))
    elif sh == "biscuit":
        P.append(cyl(0.165, 0.04, (0, 0, 0.02), m, 0.012, 72))
        for k in range(24): a = TAU * k / 24; P.append(sphere(0.022, (0.16 * math.cos(a), 0.16 * math.sin(a), 0.02), m, 12))
        for k in range(9): a = TAU * k / 8; r = 0.085 if k < 8 else 0; P.append(cyl(0.008, 0.004, (r * math.cos(a), r * math.sin(a), 0.041), mat("hole", "#6b3d18", 0.9), 0.001, 10))
    elif sh == "sandwich_biscuit":
        P += [cyl(0.165, 0.035, (0, 0, 0.0175), m, 0.01, 72), cyl(0.15, 0.03, (0, 0, 0.05), m2, 0.01, 72), cyl(0.165, 0.035, (0, 0, 0.082), m, 0.01, 72)]
        for k in range(12): a = TAU * k / 12; P.append(cyl(0.012, 0.005, (0.11 * math.cos(a), 0.11 * math.sin(a), 0.1), m, 0.002, 12))
    elif sh == "ball":
        P.append(sphere(spec.get("r", 0.15), (0, 0, spec.get("r", 0.15)), m, 64))
    elif sh == "marble":
        P.append(sphere(0.12, (0, 0, 0.12), finish("glass", spec.get("color", "clear")), 48))
        for k in range(3):
            a0 = TAU * k / 3; pts = [(0.055 * math.cos(a0 + z * 2.2) * math.cos(z * 1.3), 0.055 * math.sin(a0 + z * 2.2) * math.cos(z * 1.3), 0.12 + z * 0.085) for z in np.linspace(-1, 1, 18)]
            P.append(tube(pts, [0.002 + 0.02 * math.cos(z * 1.5) for z in np.linspace(-1, 1, 18)], finish("plastic", [spec.get("color2", "blue"), "orange", "yellow"][k]), 10))
    elif sh == "crayon":
        for i in range(int(spec.get("count", 1))):
            x = (i - (int(spec.get("count", 1)) - 1) / 2) * 0.1; c = finish("wax", ["red", "orange", "yellow", "green", "blue", "purple"][i % 6] if int(spec.get("count", 1)) > 1 else spec.get("color", "red"))
            P.append(lathe([(0.036, -0.24), (0.04, -0.23), (0.04, 0.15), (0.024, 0.155), (0.015, 0.22), (0.009, 0.226)], c, 40, (x, 0, 0.04), (math.pi / 2, 0, 0)))
            if spec.get("label", True): P.append(lathe([(0.0412, -0.19), (0.0412, 0.12)], mat("wrap" + str(i % 6), tuple(0.55 + 0.45 * v for v in c.diffuse_color[:3]), 0.8), 40, (x, 0, 0.04), (math.pi / 2, 0, 0)))
    elif sh == "soapbar":
        P.append(sdf_obj(s_ell((0, 0, 0.05), (0.165, 0.25, 0.055)), 0.007, m)); P.append(box((0.15, 0.24, 0.05), (0, 0, 0.05), m, 0.024, 6))
    elif sh == "tyre":
        a = np.linspace(0, TAU, 40, endpoint=False)
        pr = [(0.2 + 0.062 * np.sign(math.cos(q)) * abs(math.cos(q)) ** 0.6, 0.075 + 0.07 * np.sign(math.sin(q)) * abs(math.sin(q)) ** 0.6) for q in a]; pr.append(pr[0])
        P.append(lathe(pr, m, 96, sharp=60))
        for k in range(44):
            for z in (0.035, 0.075, 0.115): q = TAU * (k + (0.5 if z == 0.075 else 0)) / 44; P.append(box((0.016, 0.026, 0.03), (0.263 * math.cos(q), 0.263 * math.sin(q), z), m, 0.003, 1, (0, 0, q)))
    elif sh == "nail":
        for i in range(5):
            x = (i - 2) * 0.07; P.append(lathe([(0.002, -0.24), (0.013, -0.19), (0.013, 0.2), (0.034, 0.205), (0.034, 0.218)], m, 24, (x, 0, 0.034), (math.pi / 2, 0, 0)))
    elif sh == "sheet":
        P.append(box((0.5, 0.62, 0.008), (0, 0, 0.004), m, 0.002))
    elif sh == "stack":
        P.append(box((0.36, 0.5, 0.17), (0, 0, 0.085), m, 0.002, 1))
        for k in range(16): P.append(box((0.3605, 0.5005, 0.001), (0, 0, 0.01 + k * 0.0100), mat("edge", "#cfcabb", 0.9), 0))
    elif sh == "lollipop":
        P.append(sphere(0.1, (0, -0.1, 0.1), m, 48)); P.append(cyl(0.0115, 0.34, (0, 0.15, 0.1), finish("paper", "white"), 0.003, 16, (math.pi / 2, 0, 0)))
    elif sh == "cylinder":
        P.append(cyl(spec.get("r", 0.1), spec.get("h", 0.25), (0, 0, spec.get("h", 0.25) / 2), m, 0.01))
    else:
        s = spec.get("size", (0.26, 0.38, 0.12)); P.append(box(s, (0, 0, s[2] / 2), m, 0.014))
    bpy.context.view_layer.update()
    o = join(P, "item_" + sh); hide(o); return o


import bpy


# ================================================================== கூடம்
def hall(tone="cool", fov=36, fstop=2.2):
    W = {"cool": ((0.9, 0.95, 1.0), (1.0, 0.93, 0.82)), "warm": ((1.0, 0.86, 0.68), (0.75, 0.86, 1.0))}[tone]
    world_grad((0.05, 0.055, 0.065), (0.16, 0.18, 0.21), 1.0)
    fl = mat("floor", (0.33, 0.36, 0.40), 0.22, 0, coat=0.35, bump=0.02, bscale=6, vary=0.18, vscale=0.8, rvary=0.12)
    f = box((40, 50, 0.1), (0, 10, -1.05), fl, 0)
    for x in (-1.5, 1.5): box((0.09, 40, 0.004), (x, 8, -0.998), mat("line", "#f3b70c", 0.4), 0)
    wall = mat("wall", (0.52, 0.56, 0.60), 0.7, bump=0.1, bscale=3); box((40, 0.2, 14), (0, 22, 5), wall, 0)
    for s in (-1, 1): box((0.2, 50, 14), (s * 11, 8, 5), wall, 0)
    R = random.Random(4); pal = [BLUEP(), WHITEP(), YELLOW(), DARK(), STEEL(), mat("greenp", "#1d7a58", 0.35, coat=0.4)]
    for k in range(26):                                                         # பின்னணி இயந்திரங்கள் (மங்கலாகத் தெரியும்)
        s = -1 if k % 2 else 1; x = s * R.uniform(2.6, 7.5); y = 2.5 + k * 0.72; h = R.uniform(1.0, 3.4); w = R.uniform(0.7, 1.7)
        box((w, R.uniform(0.7, 1.4), h), (x, y, -1 + h / 2), R.choice(pal), 0.05)
        cyl(R.uniform(0.1, 0.4), R.uniform(0.5, 1.6), (x + R.uniform(-.3, .3), y, h - 0.6), R.choice([STEEL(), CHROME(), WHITEP()]), 0.03)
        box((0.24, 0.02, 0.14), (x - s * w * 0.2, y - 0.72, R.uniform(0.0, 0.7)), glow("scr%d" % (k % 4), ["#39d0ff", "#48ff9b", "#ffb02e", "#ff5a4a"][k % 4], 5), 0.004)
    for s in (-1, 1):
        for z in (3.2, 3.55): tube([(s * 4.2, -4, z), (s * 4.2, 21, z)], 0.11, STEEL())
        for y in range(2, 20, 5): cyl(0.16, 7.5, (s * 3.4, y, 2.6), WHITEP(), 0.01)
    for y in range(-1, 20, 4):                                                       # கூரை விளக்குகள்
        for x in (-2.2, 2.2): box((0.35, 2.2, 0.05), (x, y, 5.4), glow("tube", W[0], 16), 0.01)
    area((-2.6, -1.8, 3.4), (0, 0.4, 0), 1.8, 190, W[0]); area((2.8, -0.6, 1.9), (0, 0.5, 0.1), 1.2, 70, W[1]); area((0.6, 5.0, 3.6), (0, 0.6, 0.1), 2.2, 210, (1, 1, 1))
    return Cam(fov, fstop)


class Belt:
    """y அச்சில் ஓடும் கன்வேயர். step=(gap, T): நின்று நின்று நகரும்; இல்லன்னா speed"""
    def __init__(self, width=0.72, y0=-2.6, y1=9.0, speed=0.42, step=None, cleat=0.24, x=0.0):
        self.w, self.y0, self.y1, self.v, self.step, self.cl = width, y0, y1, speed, step, cleat
        L = y1 - y0; cy = (y0 + y1) / 2
        box((width, L, 0.05), (x, cy, -0.026), RUBBER(), 0.012)
        for s in (-1, 1):
            box((0.05, L, 0.15), (x + s * (width / 2 + 0.035), cy, -0.05), STEEL(), 0.012); box((0.012, L, 0.012), (x + s * (width / 2 + 0.068), cy, -0.03), glow("led", "#3fc7ff", 5), 0)
            for k in range(int(L / 1.4) + 1):
                box((0.07, 0.07, 0.95), (x + s * (width / 2 - 0.03), y0 + 0.4 + k * 1.4, -0.53), DARK(), 0.01)
        for k in range(int(L / 0.5)): cyl(0.035, width + 0.02, (x, y0 + 0.2 + k * 0.5, -0.09), CHROME(), 0.004, 20, (0, math.pi / 2, 0))
        c = box((width * 0.96, 0.012, 0.004), (x, 0, 0.0005), mat("cleat", (0.09, 0.095, 0.105), 0.5), 0.001, 1)
        self.c = [c] + [dup(c) for _ in range(int(L / cleat) - 1)]; self.x = x

    def s(self, ts):
        if not self.step: return self.v * ts
        g, T = self.step; k = math.floor(ts / T); return g * (k + ease(seg(ts / T - k, 0.62, 1.0)))

    def update(self, ts):
        s = self.s(ts); L = self.cl * len(self.c)
        for i, c in enumerate(self.c): c.location.y = self.y0 + 0.05 + (i * self.cl - s) % L


class Flow:
    """பெல்ட்டில் வரிசையாக வரும் பொருள்கள்; station y=ys-ல் A -> B மாறும்"""
    def __init__(self, belt, A, B=None, ys=0.0, gap=0.7, z=0.0, rotz=0.0, jitter=0.0, lanes=1, off=0.0):
        self.b, self.ys, self.gap, self.z, self.off = belt, ys, gap, z, off
        L = belt.y1 - belt.y0; self.n = int(L / gap) + 1; self.I = []
        R = random.Random(3)
        for i in range(self.n):
            for l in range(lanes):
                x = belt.x + (l - (lanes - 1) / 2) * belt.w / max(lanes, 1); r = rotz + R.uniform(-jitter, jitter)
                a = dup(A, rotz=r); q = dup(B, rotz=r) if B else None
                self.I.append((i, x, a, q))

    def update(self, ts, zf=None):
        s = self.b.s(ts); L = self.n * self.gap
        for i, x, a, q in self.I:
            y = self.b.y0 + (self.off + i * self.gap - s - self.b.y0) % L
            y = self.ys + round((y - self.ys) / 1e-6) * 1e-6
            on = y < self.ys if q else False
            z = self.z + (zf(y) if zf else 0)
            for o, vis in ((a, not on), (q, on)):
                if o is None: continue
                o.hide_render = not vis or y > self.b.y1 - 0.2; o.location = (x, y, z)


def cam_move(cam, a, b, focus=None, sway=0.012):
    """a,b = (pos, target)"""
    def f(t, ts):
        e = ease(t); p = [lerp(x, y, e) for x, y in zip(a[0], b[0])]; q = [lerp(x, y, e) for x, y in zip(a[1], b[1])]
        p[0] += sway * math.sin(ts * 0.9); p[2] += sway * 0.7 * math.sin(ts * 1.3 + 1)
        cam.at(p, q, focus or q)
    return f


def steam(n, src, rise=0.9, spread=0.14, size=0.09, dens=0.16):
    """ஆவி: மெல்லிய ஒளிபுகும் உருண்டைகள்"""
    m = bpy.data.materials.new("steam"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.35; cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (dens,) * 3 + (1,); cr.color_ramp.elements[1].position = 0.75; cr.color_ramp.elements[1].color = (0, 0, 0, 1)
    tr = N.new("ShaderNodeBsdfTransparent"); df = N.new("ShaderNodeBsdfDiffuse"); df.inputs[0].default_value = (1, 1, 1, 1); mx = N.new("ShaderNodeMixShader"); o = N.new("ShaderNodeOutputMaterial")
    L.new(lw.outputs["Facing"], cr.inputs[0]); L.new(cr.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(df.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
    base = sphere(1, m=m, n=20); hide(base); S = []
    R = random.Random(8)
    for i in range(n): S.append((dup(base), R.random(), R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(0.7, 1.3)))
    def up(ts):
        for o, ph, a, b, k in S:
            u = (ts * 0.33 * k + ph) % 1; r = size * (0.5 + 1.7 * u) * math.sin(math.pi * u) ** 0.5
            o.hide_render = r < 0.01; o.scale = (r,) * 3
            o.location = (src[0] + a * spread * (0.4 + u) + 0.05 * math.sin(ts * 1.6 + ph * 9), src[1] + b * spread, src[2] + u * rise)
    return up


def grain_obj(kind, m):
    R = np.random.RandomState(1)
    if kind == "chips": return box((0.075, 0.045, 0.012), m=m, bevel=0.003, seg=1)
    if kind == "beans": return sphere(0.034, m=m, n=16, scale=(1, 0.62, 0.5))
    if kind == "pellets": return cyl(0.018, 0.034, m=m, bevel=0.005, n=14)
    o = sphere(0.03, m=m, n=10)                                                       # தூள் / கல் / மண்
    v = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3) * (1 + R.uniform(-0.28, 0.28, (len(o.data.vertices), 1))); o.data.vertices.foreach_set("co", v.ravel()); return o


# ================================================================== காட்சிகள்
def shot_raw(p):
    """மூலப்பொருள் குவியல் + மேலிருந்து கொட்டுதல். p: grain, color, finish"""
    cam = hall("warm", 34, 2.0); m = finish(p.get("finish", "stone"), p.get("color", "tan")); g = grain_obj(p.get("grain", "granules"), m)
    bpy.context.view_layer.update(); g = join([g], "grain"); hide(g)
    big = 1.0 if p.get("grain") in ("chips", "beans", "pellets") else 0.8
    lathe([(0.0, -0.36), (0.80, -0.36), (1.0, 0.0), (1.03, 0.0), (0.83, -0.40), (0, -0.40)], STEEL(), 96, (0, 0.5, 0)); cyl(0.12, 0.7, (0, 0.5, -0.72), DARK()); R = random.Random(2)
    H = lambda r: 0.46 * (1 - (r / 0.95)) ** 1.15 - 0.03
    for i in range(3400):
        r = 0.95 * math.sqrt(R.random()); a = R.random() * TAU; z = H(r) - R.random() * 0.03
        dup(g, (r * math.cos(a), 0.5 + r * math.sin(a), z), rot=(R.random() * 6, R.random() * 6, R.random() * 6), scale=big * R.uniform(0.8, 1.25))
    lathe([(0.10, 0), (0.12, 0.28), (0.55, 0.85), (0.6, 1.3), (0.57, 1.3), (0.52, 0.86), (0.09, 0.28), (0.08, 0)], STEEL(), 64, (0, 0.5, 1.15)); cyl(0.14, 0.05, (0, 0.5, 1.17), YELLOW())
    lathe([(0.0, 0.0), (0.93, -0.42), (0.95, -0.44)], m, 64, (0, 0.5, 0.40))
    F = [(dup(g, scale=big, rot=(R.random() * 6, R.random() * 6, 0)), R.random(), R.gauss(0, 0.030), R.gauss(0, 0.030), R.uniform(3, 9)) for _ in range(330)]
    S = [(dup(g, scale=big), R.random(), R.random() * TAU, R.uniform(0.35, 0.9)) for _ in range(90)]
    cm = cam_move(cam, ((1.5, -2.5, 1.35), (0, 0.4, 0.42)), ((0.55, -1.75, 1.05), (0, 0.45, 0.40)), (0, 0.15, 0.3))
    def up(t, ts):
        for o, ph, a, b, w in F:
            u = (ts * 1.9 + ph) % 1; o.location = (a * (1 + u), 0.5 + b * (1 + u), 1.13 - 0.74 * u * (0.35 + 0.65 * u)); o.rotation_euler = (ts * w, ts * w * 0.7, 0)
        for o, ph, a, k in S:
            u = (ts * 0.75 + ph) % 1; r = 0.9 * u * k; o.location = (r * math.cos(a), 0.5 + r * math.sin(a), H(r) + 0.03 + 0.04 * abs(math.sin(u * 14)) * (1 - u)); o.rotation_euler = (u * 14, 0, a)
        cm(t, ts)
    return up


def shot_melt(p):
    """சுழலும் திரவத் தொட்டி. p: color, glow(0/1 உருகிய கண்ணாடி/உலோகம்)"""
    hot = p.get("glow"); cam = hall("warm", 36, 2.0); c = colr(p.get("color", "brown"))
    lathe([(0.0, -0.9), (0.98, -0.9), (1.02, -0.86), (1.02, 0.22), (1.08, 0.24), (1.08, 0.29), (0.94, 0.29), (0.94, -0.8), (0, -0.8)], STEEL(), 96, (0, 0.6, 0))
    for k in range(18): a = TAU * k / 18; cyl(0.022, 0.03, (1.01 * math.cos(a), 0.6 + 1.01 * math.sin(a), 0.30), CHROME(), 0.004, 12)
    n, mr = 150, 46; rr = np.linspace(0, 0.94, mr); aa = np.linspace(0, TAU, n, endpoint=False)
    X = np.outer(rr, np.cos(aa)); Y = np.outer(rr, np.sin(aa)); fc = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(mr - 1) for k in range(n)]
    m = mat("molten" + c, c, 0.25, emis=9.0, emis_col=c, vary=0.6, vscale=5, color2="#5a1200") if hot else mat("vat" + c, c, 0.12, coat=0.6, sss=0.05)
    liq = obj("liq", [(x, y, 0) for x, y in zip(X.ravel(), Y.ravel())], fc, m); liq.location = (0, 0.6, 0.06)
    piv = empty((0, 0.6, 0)); cyl(0.05, 2.2, (0, 0, 1.1), CHROME(), parent=piv); cyl(0.09, 0.16, (0, 0, 0.42), YELLOW(), parent=piv)
    for k in range(3): a = TAU * k / 3; box((0.72, 0.035, 0.17), (0.40 * math.cos(a), 0.40 * math.sin(a), 0.10), STEEL(), 0.012, 3, (0.5, 0, a), parent=piv)
    box((2.6, 0.3, 0.24), (0, 0.6, 1.5), YELLOW(), 0.04); cyl(0.2, 0.5, (0, 0.6, 1.75), BLUEP(), 0.03)
    if hot: point((0, 0.6, 0.75), 95, (1, 0.45, 0.14), 0.5)
    st = steam(26, (0, 0.6, 0.15), 1.25, 0.45, 0.13, 0.11); rng = np.hypot(X, Y); ang = np.arctan2(Y, X)
    cm = cam_move(cam, ((1.35, -1.9, 1.75), (0, 0.55, 0.12)), ((0.5, -1.35, 1.35), (0, 0.55, 0.08)))
    pr = [(0.035, 0), (0.028, 0.9)]; stream = lathe(pr, m, 24, (-0.52, 0.45, 0.05)); cyl(0.06, 0.5, (-0.52, 0.45, 1.15), STEEL())
    def up(t, ts):
        w = 2.6 * ts; piv.rotation_euler.z = -w
        z = 0.020 * np.sin(3 * (ang + w) + rng * 16) * np.exp(-((rng - 0.45) / 0.3) ** 2) - 0.05 * np.exp(-(rng / 0.16) ** 2) + 0.007 * np.sin(rng * 32 - ts * 7) * (rng > 0.1)
        d = np.hypot(X + 0.52, Y + 0.15); z = z + 0.022 * np.sin(d * 46 - ts * 15) * np.exp(-d * 6)
        liq.data.vertices.foreach_set("co", np.stack([X, Y, z], -1).astype(np.float32).ravel()); liq.data.update(); stream.scale = (1 + 0.12 * math.sin(ts * 21), 1, 1); st(ts); cm(t, ts)
    return up


def _gantry(ys, h=1.5, w=1.5, col=None):
    col = col or YELLOW()
    for s in (-1, 1):
        box((0.16, 0.24, h + 1), (s * w / 2, ys, (h - 1) / 2), col, 0.02); box((0.34, 0.5, 0.04), (s * w / 2, ys, -0.98), DARK(), 0.01)
        for z in (0.2, 0.7): cyl(0.028, 0.03, (s * (w / 2 - 0.085), ys, z), CHROME(), 0.004, 14, (0, math.pi / 2, 0))
    box((w + 0.3, 0.34, 0.26), (0, ys, h), col, 0.03)
    for k in range(7): box((0.09, 0.345, 0.05), (-0.6 + k * 0.2, ys, h - 0.1), DARK(), 0, rot=(0, 0.6, 0))


def shot_pour(p):
    """அச்சுகளில் (mould) ஊற்றுதல். p: color, item(வடிவம்), glow"""
    cam = hall("cool", 34, 1.8); T = 1.7; b = Belt(step=(0.8, T)); hot = p.get("glow"); c = colr(p.get("color", "brown")); ys = 0.35
    m = mat("molten" + c, c, 0.2, emis=7, emis_col=c) if hot else mat("vat" + c, c, 0.12, coat=0.6, sss=0.05)
    rnd = p.get("item", {}).get("shape") in ("coin", "disc", "biscuit", "candle", "ball", "marble", "bottle", "jar", "cylinder", "lollipop")
    Q = []
    for i in range(10):                                                                        # அச்சுத் தட்டு
        e = empty(); box((0.6, 0.66, 0.02), (0, 0, 0.012), STEEL(), 0.004, parent=e); L = []
        for ix in (-1, 1):
            for iy in (-1, 1):
                x, y = ix * 0.145, iy * 0.155
                if rnd:
                    lathe([(0.115, 0), (0.115, 0.13), (0.127, 0.13), (0.127, 0.0)], CHROME(), 40, (x, y, 0.02), parent=e); q = cyl(0.113, 0.1, (x, y, 0.07), m, 0.008, 40, parent=e)
                else:
                    for dx, dy, sx, sy in ((0.115, 0, 0.012, 0.27), (-0.115, 0, 0.012, 0.27), (0, 0.13, 0.24, 0.012), (0, -0.13, 0.24, 0.012)): box((sx, sy, 0.13), (x + dx, y + dy, 0.085), CHROME(), 0.004, 2, parent=e)
                    q = box((0.216, 0.246, 0.1), (x, y, 0.07), m, 0.008, 2, parent=e)
                L.append(q)
        Q.append((e, L))
    _gantry(ys, 1.35); hd = empty((0, ys, 0)); box((0.62, 0.62, 0.18), (0, 0, 0.98), WHITEP(), 0.03, parent=hd); N = []
    for ix in (-1, 1):
        for iy in (-1, 1):
            x, y = ix * 0.145, iy * 0.155; lathe([(0.016, 0), (0.03, 0.05), (0.045, 0.12), (0.045, 0.22)], CHROME(), 28, (x, y, 0.70), parent=hd); N.append(lathe([(0.017, 0), (0.014, 0.6)], m, 16, (x, y, 0.1), parent=hd))
    if hot: point((0, ys, 0.45), 40, (1, 0.45, 0.15), 0.3)
    cm = cam_move(cam, ((1.35, -1.75, 1.15), (0, 0.15, 0.24)), ((0.75, -1.25, 0.85), (0, 0.22, 0.20)), (0, ys - 0.2, 0.15))
    def up(t, ts):
        b.update(ts); k = ts / T - math.floor(ts / T); pr = seg(k, 0.10, 0.50); s = b.s(ts); L = 8.0
        for i, (e, q) in enumerate(Q):
            y = b.y0 + (ys + i * 0.8 - s - b.y0) % L; e.location.y = y
            f = 1.0 if y < ys - 0.02 else (pr if abs(y - ys) < 0.02 else 0.0)
            for o in q: hide(o, f < 0.02); o.scale.z = max(f, 0.02); o.location.z = 0.022 + 0.05 * max(f, 0.02)
        for o in N:
            hide(o, not 0.07 < k < 0.52); top = 0.70; bot = lerp(top, 0.05, seg(k, 0.07, 0.12)); hi = lerp(top, 0.12, seg(k, 0.48, 0.52)); o.location.z = bot; o.scale.z = max((hi - bot) / 0.6, 0.01); o.scale.x = 1 + 0.1 * math.sin(ts * 30)
        cm(t, ts)
    return up


def shot_press(p):
    """ஹைட்ராலிக் அச்சு: item_in -> item_out"""
    cam = hall("cool", 34, 1.8); T = 1.35; gap = 0.8; ys = 0.35; b = Belt(step=(gap, T)); A, B = item(p["item_in"]), item(p["item_out"]); f = Flow(b, A, B, ys - 0.01, gap, off=ys)
    _gantry(ys, 1.45, col=BLUEP()); ram = empty((0, ys, 0)); cyl(0.09, 1.0, (0, 0, 0.75), CHROME(), parent=ram); box((0.66, 0.66, 0.16), (0, 0, 0.18), STEEL(), 0.02, parent=ram); box((0.5, 0.6, 0.07), (0, 0, 0.075), CHROME(), 0.012, parent=ram); cyl(0.17, 0.4, (0, ys, 1.75), WHITEP(), 0.02)
    for s in (-1, 1): cyl(0.03, 1.4, (s * 0.42, ys, 0.72), CHROME())
    pt = point((0, ys - 0.45, 0.2), 0, (1, 0.8, 0.5), 0.05); h0 = max(v.co.z for v in B.data.vertices)
    st = steam(12, (0, ys - 0.2, 0.05), 0.5, 0.35, 0.07, 0.14) if p.get("steam", True) else (lambda ts: None)
    cm = cam_move(cam, ((1.3, -1.8, 1.0), (0, 0.15, 0.28)), ((0.72, -1.35, 0.72), (0, 0.2, 0.2)), (0, ys - 0.25, 0.1))
    def up(t, ts):
        b.update(ts); k = ts / T - math.floor(ts / T); dn = ease(seg(k, 0.06, 0.2)) * (1 - ease(seg(k, 0.32, 0.55))); ram.location.z = lerp(0.62, h0 - 0.035, dn); hit = seg(k, 0.19, 0.2) * (1 - seg(k, 0.2, 0.32)); pt.data.energy = 18 * hit
        s = b.s(ts); L = f.n * gap
        for i, x, a, q in f.I:
            y = b.y0 + (ys + i * gap - s - b.y0) % L; done = y < ys - 0.02 or (abs(y - ys) <= 0.02 and k > 0.2)
            a.hide_render = done; q.hide_render = not done; a.location = q.location = (x, y, 0)
        st(ts); cm(t, ts)
        if hit: cam.o.location.z += 0.006 * math.sin(ts * 90)
    return up


def shot_tunnel(p):
    """சூடாக்கும் / குளிரூட்டும் / வண்ணம் பூசும் சுரங்கம். p: mode heat|cool|paint|wash, item_in, item_out"""
    md = p.get("mode", "heat"); cam = hall("warm" if md == "heat" else "cool", 35, 2.0); b = Belt(speed=0.46); ys = 1.0; f = Flow(b, item(p["item_in"]), item(p["item_out"]), ys, p.get("gap", 0.72), jitter=0.04)
    C = {"heat": ("#ff5a14", 16), "cool": ("#58c8ff", 9), "paint": (colr(p.get("color", "yellow")), 1.5), "wash": ("#bfe8ff", 5)}[md]
    body = {"heat": YELLOW(), "cool": WHITEP(), "paint": BLUEP(), "wash": WHITEP()}[md]
    for s in (-1, 1): box((0.22, 2.4, 1.15), (s * 0.62, ys + 0.9, 0.27), body, 0.05)
    box((1.46, 2.4, 0.3), (0, ys + 0.9, 0.92), body, 0.05); box((1.2, 0.05, 0.10), (0, ys - 0.31, 0.92), glow("sign" + md, C[0], 6), 0.01)
    for k in range(6): q = box((0.98, 0.035, 0.035), (0, ys - 0.05 + k * 0.38, 0.72), glow("bar" + md, C[0], C[1]), 0.008)
    for s in (-1, 1): box((0.02, 2.2, 0.05), (s * 0.5, ys + 0.9, 0.4), glow("bar" + md, C[0], C[1]), 0.005)
    point((0, ys + 0.2, 0.5), {"heat": 55, "cool": 28, "paint": 12, "wash": 16}[md], rgb(C[0]), 0.25); cyl(0.17, 1.6, (0.35, ys + 1.3, 1.8), STEEL())
    st = steam(20 if md in ("heat", "wash") else 14, (0, ys - 0.25, 0.25), 0.9, 0.42, 0.10, 0.10); D = []
    if md in ("paint", "wash"):
        dm = finish("plastic", p.get("color", "yellow")) if md == "paint" else mat("water", "#d8f2ff", 0.03, trans=0.9, ior=1.33); g = sphere(0.009, m=dm, n=10); hide(g); R = random.Random(5)
        for s in (-1, 1):
            for z in (0.62,): lathe([(0.012, 0), (0.035, 0.07), (0.035, 0.16)], CHROME(), 20, (s * 0.28, ys - 0.34, z), (0, s * 0.5, 0))
        for i in range(240): s = R.choice((-1, 1)); D.append((dup(g, scale=R.uniform(0.5, 1.3)), s, R.random(), R.gauss(0, 0.09), R.gauss(0, 0.07)))
        f.ys = ys - 0.34
    cm = cam_move(cam, ((1.25, -2.1, 1.05), (0, 0.55, 0.22)), ((0.55, -1.5, 0.75), (0, 0.6, 0.2)), (0, 0.1, 0.1))
    def up(t, ts):
        b.update(ts); f.update(ts); st(ts)
        for o, s, ph, a, y in D: u = (ts * 2.4 + ph) % 1; o.location = (s * 0.28 - s * 0.20 * u + a * u, ys - 0.34 + y * u, 0.61 - 0.55 * u)
        cm(t, ts)
    return up


def shot_cut(p):
    """நீளக் கட்டியை சுழலும் வாள் துண்டாக்குது. p: color, finish, item_out, width,height"""
    cam = hall("cool", 34, 1.8); v = 0.36; b = Belt(speed=v); ys = 0.45; B = item(p["item_out"]); ln = p.get("piece", 0.52); m = finish(p.get("finish", "clay"), p.get("color", "clay")); w, h = p.get("width", 0.26), p.get("height", 0.15)
    bar = box((w, 6.0, h), (0, ys + 3.0, h / 2), m, 0.01) if not p.get("round") else cyl(h / 2, 6.0, (0, ys + 3.0, h / 2), m, 0.01, 40, (math.pi / 2, 0, 0))
    Q = [dup(B) for _ in range(9)]; _gantry(ys + 0.28, 1.5, col=YELLOW()); arm = empty((0, ys, 0.8))
    n = 48; pv = [(0.34 * (1.0 if k % 2 else 0.93) * math.cos(TAU * k / n), 0.34 * (1.0 if k % 2 else 0.93) * math.sin(TAU * k / n)) for k in range(n)]
    bl = obj("blade", [(x, y, -0.005) for x, y in pv] + [(x, y, 0.005) for x, y in pv], [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], CHROME(), smooth=False, parent=arm); bl.rotation_euler = (math.pi / 2, 0, 0)
    cyl(0.07, 0.1, (0, 0, 0), DARK(), 0.01, 32, (math.pi / 2, 0, 0), parent=arm); box((0.12, 0.12, 0.7), (0, 0.13, 0.3), BLUEP(), 0.02, parent=arm); cyl(0.12, 0.26, (0, 0.18, 0.02), BLUEP(), 0.02, 32, (math.pi / 2, 0, 0), parent=arm)
    g = grain_obj("granules", m); hide(g); R = random.Random(3); D = [(dup(g, scale=R.uniform(0.12, 0.4)), R.random(), R.gauss(0, 0.5), R.uniform(0.4, 1.3), R.uniform(-1.3, -0.2)) for _ in range(150)]; T = ln / v
    cm = cam_move(cam, ((1.25, -1.6, 0.95), (0, 0.3, 0.25)), ((-0.65, -1.35, 0.75), (0, 0.32, 0.2)), (0, ys - 0.1, 0.15))
    def up(t, ts):
        b.update(ts); k = ts / T - math.floor(ts / T); dn = ease(seg(k, 0.62, 0.8)) * (1 - ease(seg(k, 0.86, 1.0))); arm.location = (0, ys - v * T * 0.0 , lerp(0.78, 0.34, dn)); bl.rotation_euler = (math.pi / 2, ts * 25, 0)
        cutp = (k - 0.83) % 1.0; front = ys - cutp * ln                                              # வெட்டின பிறகு முனை
        bar.location.y = front + 3.0
        for i, o in enumerate(Q): y = front - ln * (i + 0.5) - 0.02 * (i + 1); o.location = (0, y, 0); o.hide_render = y < b.y0
        for o, ph, x, z, y in D: u = seg(k, 0.68, 1.0); q = (u + ph * 0.3); o.hide_render = not 0.0 < u < 0.98; o.location = (x * q * 0.8, ys + y * q * 0.7, max(0.01, 0.15 + z * q - 2.2 * q * q))
        cm(t, ts)
    return up


def shot_roll(p):
    """உருளைகள் வழியே தட்டையாகும் தகடு. p: color, finish, glow"""
    cam = hall("warm" if p.get("glow") else "cool", 35, 1.9); ys = 0.8; c = colr(p.get("color", "silver"))
    m = mat("hotsheet", c, 0.4, emis=3.5, emis_col="#ff5a14", vary=0.5, vscale=3, color2="#401008") if p.get("glow") else finish(p.get("finish", "metal"), p.get("color", "silver"))
    b = Belt(0.95, speed=0.5); W = 0.74; th = lambda y: 0.03 + 0.15 * ease(seg(y, ys - 0.05, ys + 0.35)); Y = np.linspace(-2.5, 8.5, 160); n = len(Y)
    sh = obj("sheet", [(s * W / 2, y, z) for y in Y for s, z in ((-1, 0.004), (1, 0.004), (1, th(y)), (-1, th(y)))], [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(n - 1) for k in range(4)], m); sh.data.set_sharp_from_angle(angle=0.6); RR = []
    for y, z, r in ((ys, 0.03 + 0.27, 0.27), (ys + 0.62, 0.18 + 0.2, 0.2), (ys - 0.62, 0.03 + 0.15, 0.15)):
        e = empty((0, y, z)); cyl(r, 0.92, m=CHROME(), bevel=0.02, n=80, rot=(0, math.pi / 2, 0), parent=e)
        for s in (-1, 1):
            cyl(0.07, 0.3, (s * 0.56, 0, 0), STEEL(), 0.01, 32, (0, math.pi / 2, 0), parent=e); box((0.16, 0.26, 0.9), (s * 0.68, y, z + 0.05), BLUEP(), 0.03)
            for k in range(6): a = TAU * k / 6; cyl(0.016, 0.02, (s * 0.71, 0.05 * math.cos(a), 0.05 * math.sin(a)), DARK(), 0.002, 10, (0, math.pi / 2, 0), parent=e)
        RR.append((e, r))
    box((1.7, 0.3, 0.2), (0, ys, 0.92), YELLOW(), 0.03)
    if p.get("glow"): point((0, ys + 0.9, 0.6), 50, (1, 0.4, 0.1), 0.4)
    st = steam(22, (0, ys - 0.2, 0.1), 0.9, 0.5, 0.1, 0.12); g = box((W, 0.02, 0.002), m=mat("mark", "#ffffff", 0.3, alpha=0.18), bevel=0); hide(g); mk = [dup(g) for _ in range(12)]
    cm = cam_move(cam, ((1.45, -1.9, 1.15), (0, 0.45, 0.2)), ((0.5, -1.45, 0.9), (0, 0.5, 0.15)), (0, ys - 0.3, 0.2))
    def up(t, ts):
        b.update(ts); st(ts)
        for e, r in RR: e.rotation_euler.x = 0.5 * ts / r
        for i, o in enumerate(mk): o.location = (0, -2.4 + (i * 0.27 - 0.5 * ts) % 3.0, 0.0315)
        cm(t, ts)
    return up


def shot_blow(p):
    """உருகிய கட்டி -> அச்சுக்குள் காற்றூதி பாட்டில். p: color, glow, item_out"""
    cam = hall("warm", 34, 1.8); hot = p.get("glow", 1); B = item(p["item_out"]); H = max(v.co.z for v in B.data.vertices); k0 = 1.5; fin = dup(B, (0, 0.4, 0), scale=k0); cyl(0.55, 0.12, (0, 0.4, -0.06), STEEL(), 0.02, 96); cyl(0.4, 0.9, (0, 0.4, -0.55), DARK(), 0.02)
    c = colr(p.get("color", "orange")); m = mat("gob" + c, "#ff7a1e" if hot else c, 0.15, emis=6.0 if hot else 0, emis_col="#ff5a12", trans=0.2, coat=0.5)
    prof = [(0.085, 0), (0.1, 0.012), (0.1, 0.27), (0.085, 0.33), (0.042, 0.39), (0.036, 0.47), (0.036, 0.5)]; Z = np.linspace(0, 1, 30); n = 48
    def shape(e): z = Z * 0.5 * k0; tgt = np.interp(Z * 0.5, [q[1] for q in prof], [q[0] for q in prof]) * k0; g = 0.055 * k0 * np.sqrt(np.clip(1 - (2 * Z - 1) ** 6, 0, 1)); return z, g * (1 - e) + tgt * e
    aa = np.linspace(0, TAU, n, endpoint=False); fc = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(29) for k in range(n)] + [tuple(reversed(range(n)))]
    gob = obj("gob", [(0.1 * math.cos(a), 0.1 * math.sin(a), z) for z in Z for a in aa], fc, m); gob.location = (0, 0.4, 0); M = []
    for s in (-1, 1):
        e = empty((0, 0.4, 0)); box((0.34, 0.62, 0.86), (s * 0.20, 0, 0.43), STEEL(), 0.03, parent=e); box((0.02, 0.36, 0.74), (s * 0.035, 0, 0.42), DARK(), 0.004, parent=e); cyl(0.05, 0.9, (s * 0.8, 0, 0.45), CHROME(), rot=(0, math.pi / 2, 0), parent=e); box((0.3, 0.5, 0.7), (s * 1.45, 0.4, 0.4), YELLOW(), 0.04); M.append((e, s))
    noz = empty((0, 0.4, 0)); lathe([(0.03, 0), (0.05, 0.05), (0.05, 0.4), (0.12, 0.45), (0.12, 0.9)], CHROME(), 40, (0, 0, 0.5 * k0), parent=noz); pl = point((0, 0.0, 0.4), 40 if hot else 0, (1, 0.4, 0.1), 0.15)
    cm = cam_move(cam, ((0.95, -1.75, 0.85), (0, 0.4, 0.42)), ((0.45, -1.3, 0.62), (0, 0.4, 0.38)), (0, 0.3, 0.4)); st = steam(12, (0, 0.2, 0.5), 0.7, 0.2, 0.08, 0.12)
    def up(t, ts):
        op = 1 - ease(seg(t, 0.20, 0.32)) + ease(seg(t, 0.58, 0.72)); infl = ease(seg(t, 0.28, 0.55)); done = t > 0.60
        z, r = shape(infl); hide(gob, done); hide(fin, not done); gob.data.vertices.foreach_set("co", np.stack([np.outer(r, np.cos(aa)), np.outer(r, np.sin(aa)), np.repeat(z[:, None], n, 1)], -1).astype(np.float32).ravel()); gob.data.update()
        for e, s in M: e.location.x = s * 0.62 * op
        noz.location.z = lerp(0.0, 0.8, ease(seg(t, 0.58, 0.7))); pl.data.energy = (40 if hot else 0) * (1 - seg(t, 0.5, 0.62)); fin.rotation_euler.z = ts * 0.5; st(ts); cm(t, ts)
    return up


def shot_assemble(p):
    """ரோபோ கை ஒரு பாகத்தை எடுத்து பொருளில் வைக்குது. p: item_in, item_out, part"""
    cam = hall("cool", 36, 2.0); T = 1.9; gap = 0.85; ys = 0.3; b = Belt(step=(gap, T)); f = Flow(b, item(p["item_in"]), item(p["item_out"]), ys - 0.01, gap, off=ys); O = YELLOW(); base = empty((1.0, 0.75, 0.0)); part = item(p.get("part", {"shape": "disc", "color": "red", "r": 0.05, "h": 0.05})); held = dup(part)
    cyl(0.26, 0.3, (1.0, 0.75, -0.85), DARK(), 0.03); cyl(0.2, 0.8, (1.0, 0.75, -0.4), O, 0.03); sh = empty((0, 0, 0.12), base); sphere(0.17, (0, 0, 0), O, 40, parent=sh); L1, L2 = 0.85, 0.80
    ua = empty((0, 0, 0), sh); box((0.17, 0.19, L1), (0, 0, L1 / 2), O, 0.05, parent=ua); el = empty((0, 0, L1), ua); cyl(0.13, 0.26, m=DARK(), rot=(math.pi / 2, 0, 0), parent=el); fa = empty((0, 0, 0), el); box((0.13, 0.14, L2), (0, 0, L2 / 2), O, 0.04, parent=fa); wr = empty((0, 0, 0)); cyl(0.07, 0.12, (0, 0, 0.16), DARK(), parent=wr); G = [box((0.02, 0.05, 0.14), (s * 0.05, 0, 0.05), CHROME(), 0.004, parent=wr) for s in (-1, 1)]
    hz = max(v.co.z for v in f.I[0][2].data.vertices); box((0.5, 0.5, 0.75), (-1.0, 0.7, -0.4), WHITEP(), 0.03); pk = np.array([-0.72, 0.7, 0.05]); dr = np.array([0, ys, hz]); trays = [dup(part, (-0.95 + 0.14 * (i % 3), 0.55 + 0.14 * (i // 3), -0.02)) for i in range(9)]
    cm = cam_move(cam, ((-0.9, -2.2, 1.15), (0.1, 0.4, 0.38)), ((-0.3, -1.65, 0.9), (0.05, 0.35, 0.28)), (0, ys, 0.2))
    def up(t, ts):
        b.update(ts); k = ts / T - math.floor(ts / T)
        a = ease(seg(k, 0.02, 0.28)) * (1 - ease(seg(k, 0.62, 0.95))); q = pk * (1 - a) + dr * a; lift = 0.38 * math.sin(math.pi * a) + 0.10 * (1 - seg(k, 0.28, 0.36) + seg(k, 0.42, 0.5)) * (a > 0.5); q = q + [0, 0, lift]
        put = k > 0.38; wr.location = q; held.location = q + [0, 0, 0.0]; held.hide_render = put and k < 0.95; go = 0.02 if not put else 0.035
        for s, o in zip((-1, 1), G): o.location.x = s * (0.03 + go)
        w = q + [0, 0, 0.22] - np.array([1.0, 0.75, 0.12]); d = math.hypot(w[0], w[1]); r = min(math.hypot(d, w[2]), L1 + L2 - 0.01); base.rotation_euler.z = math.atan2(w[1], w[0]); A = math.acos((L1 * L1 + r * r - L2 * L2) / (2 * L1 * r)); e0 = math.atan2(w[2], d) + A; ua.rotation_euler.y = math.pi / 2 - e0; fa.rotation_euler.y = math.pi - math.acos((L1 * L1 + L2 * L2 - r * r) / (2 * L1 * L2))
        s = b.s(ts); L = f.n * gap
        for i, x, o1, o2 in f.I:
            y = b.y0 + (ys + i * gap - s - b.y0) % L; dn = y < ys - 0.02 or (abs(y - ys) <= 0.02 and put); o1.hide_render = dn; o2.hide_render = not dn; o1.location = o2.location = (x, y, 0)
        cm(t, ts)
    return up


def shot_inspect(p):
    """சுழல்மேடையில் லேசர் தரப் பரிசோதனை. p: item"""
    cam = hall("cool", 32, 1.6); B = item(p["item"]); k0 = p.get("zoom", 1.9); o = dup(B, (0, 0.4, 0.02), scale=k0); H = max(v.co.z for v in B.data.vertices) * k0; cyl(0.62, 0.06, (0, 0.4, -0.012), WHITEP(), 0.02, 96); lathe([(0.64, -0.03), (0.70, -0.03), (0.70, 0.012), (0.64, 0.012)], glow("ring", "#34e2a0", 7), 96, (0, 0.4, 0)); cyl(0.4, 0.95, (0, 0.4, -0.52), DARK(), 0.02)
    ln = box((1.5, 0.004, 0.006), (0, 0.4, 0), glow("laser", "#22ff7a", 30), 0); lp = point((0, -0.2, 0.2), 5, (0.1, 1, 0.45), 0.02)
    for s in (-1, 1): box((0.12, 0.12, 1.6), (s * 0.95, 0.55, 0.4), STEEL(), 0.02); box((0.2, 0.26, 0.2), (s * 0.86, 0.45, 0.85), DARK(), 0.03); cyl(0.06, 0.1, (s * 0.76, 0.42, 0.80), CHROME(), rot=(0, s * -1.0, 0))
    cm = cam_move(cam, ((0.75, -1.9, 0.95), (0, 0.4, H * 0.5)), ((-0.45, -1.45, 0.62), (0, 0.4, H * 0.45)))
    def up(t, ts):
        o.rotation_euler.z = ts * 0.9; z = (0.5 - 0.5 * math.cos(ts * 1.7)) * (H + 0.05) + 0.03; ln.location.z = z; lp.location.z = z; cm(t, ts)
    return up


def shot_pack(p):
    """அட்டைப் பெட்டிகளில் விழும் பொருள்கள். p: item, per"""
    cam = hall("cool", 35, 2.0); T = 1.9; gap = 1.0; b = Belt(0.85, step=(gap, T)); ys = 0.3; B = item(p["item"]); cb = mat("cardboard", "#b98a56", 0.85, bump=0.12, bscale=60, stretch=(1, 1, 8), vary=0.12); per = int(p.get("per", 4)); co = np.array([v.co for v in B.data.vertices]); d = co.max(0) - co.min(0); nx = max(1, min(3, int(0.6 / (d[0] + 0.03)))); X = []
    rows = max(1, min(3, int(0.66 / (d[1] + 0.02)))); per = nx * rows; lay = max(1, min(3, int(0.3 / (d[2] + 0.005))))
    for i in range(8):
        e = empty()
        for dx, dy, sx, sy in ((0.36, 0, 0.02, 0.76), (-0.36, 0, 0.02, 0.76), (0, 0.37, 0.72, 0.02), (0, -0.37, 0.72, 0.02)): box((sx, sy, 0.36), (dx, dy, 0.18), cb, 0.003, 1, parent=e)
        box((0.72, 0.74, 0.02), (0, 0, 0.01), cb, 0, parent=e)
        for s in (-1, 1): box((0.02, 0.74, 0.22), (s * 0.44, 0, 0.42), cb, 0.002, 1, (0, s * 0.9, 0), parent=e)
        box((0.3, 0.004, 0.16), (0, -0.382, 0.2), finish("plastic", p.get("brand", "red")), 0.002, 1, parent=e); box((0.76, 0.76, 0.012), (0, 0, 0.365), cb, 0.002, 1, parent=e); lid = e.children[-1]; box((0.1, 0.775, 0.014), (0, 0, 0.367), mat("tape", "#d9b98a", 0.25, coat=0.5), 0, parent=e); I = []
        for l in range(lay):
            for r in range(rows):
                for c in range(nx): I.append((dup(B, parent=e), (c - (nx - 1) / 2) * (d[0] + 0.03), (r - (rows - 1) / 2) * (d[1] + 0.02), 0.022 + l * (d[2] + 0.004)))
        X.append((e, I, [lid, e.children[-1 - len(I)]]))
    _gantry(ys, 1.75, 1.7); box((0.7, 0.7, 0.3), (0, ys, 1.45), WHITEP(), 0.04); lathe([(0.3, 0), (0.42, 0.3)], STEEL(), 4, (0, ys, 1.08), (0, 0, math.pi / 4))
    cm = cam_move(cam, ((1.4, -1.95, 1.5), (0, 0.15, 0.32)), ((0.7, -1.55, 1.25), (0, 0.15, 0.25)), (0, ys - 0.3, 0.25))
    def up(t, ts):
        b.update(ts); k = ts / T - math.floor(ts / T); s = b.s(ts); L = 8 * gap
        for i, (e, I, lids) in enumerate(X):
            y = b.y0 + (ys + i * gap - s - b.y0) % L; e.location.y = y; now = abs(y - ys) < 0.02; full = y < ys - 0.02
            for q in lids: q.hide_render = not (y < ys - 0.75)
            for j, (o, x, yy, z) in enumerate(I):
                u = 1.0 if full else (seg(k, 0.05 + 0.42 * j / len(I), 0.05 + 0.42 * j / len(I) + 0.14) if now else 0.0); o.hide_render = u <= 0; o.location = (x, yy, lerp(1.1, z, u * u) + 0.02 * math.sin(math.pi * seg(u, 0.9, 1)))
        cm(t, ts)
    return up


def shot_hero(p):
    """தயாரான பொருள் - ஸ்டுடியோ ஒளியில். p: items[...], bg"""
    bg = rgb(colr(p.get("bg", "#1c5fae"))); world_grad(tuple(x * 0.5 for x in bg), tuple(min(1, x * 1.4 + 0.02) for x in bg), 0.55); fl = mat("cyc", tuple(min(1, x ** (1 / 2.2)) for x in bg), 0.32, coat=0.25)
    Y = [(-3, 0)] + [(1.9 + 1.4 * math.sin(a), 1.4 - 1.4 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 14)] + [(3.3, 7)]; obj("cyc", [(s * 9, y, z) for y, z in Y for s in (-1, 1)], [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(len(Y) - 1)], fl)
    cam = Cam(30, 2.4); area((-2.2, -2.0, 2.8), (0, 0, 0.3), 1.5, 170); area((2.4, -0.8, 1.6), (0, 0, 0.3), 1.0, 70, (1, 0.88, 0.74)); area((0, 2.2, 2.6), (0, 0, 0.35), 1.6, 130, (0.8, 0.9, 1)); its = p["items"][:3]; turn = empty((0, 0, 0)); white = mat("ped", (0.92, 0.92, 0.94), 0.25, coat=0.4)
    cyl(0.60, 0.16, (0, 0, 0.08), white, 0.02, 128); cyl(0.95, 0.07, (0, 0, 0.035), white, 0.015, 128); M = item(its[0]); H = max(v.co.z for v in M.data.vertices); lay = H < 0.14; flat = its[0].get("shape") in ("coin", "biscuit", "sandwich_biscuit", "disc"); k0 = p.get("zoom", 1.35); h0 = dup(M, parent=turn)
    if lay or flat:
        sz = max(np.ptp([v.co.y for v in M.data.vertices]), 0.3); h0.rotation_euler = (math.radians(68), 0, 0); h0.location = (0, 0.05, 0.16 + sz * 0.5 * k0 * math.sin(math.radians(68))); box((0.12, 0.2, 0.12), (0, 0.16, 0.2), white, 0.02, parent=turn)
    else: h0.location = (0, 0, 0.16)
    h0.scale = (k0,) * 3; R = random.Random(6); hide(h0, False)
    for i in range(9):
        a = TAU * i / 9 + 0.2; q = dup(item(its[1 % len(its)]) if i == 0 and len(its) > 1 else (M if len(its) < 2 else _last[0]), (0.80 * math.cos(a), 0.80 * math.sin(a), 0.07), a + R.uniform(-.3, .3), 0.62); _last[0] = _last[0] if i and len(its) > 1 else q; hide(q, False)
    P = [(sphere(0.012 * R.uniform(0.5, 1.2), m=glow("dust", "#fff2cf", 4), n=8), R.uniform(-0.9, 0.9), R.uniform(-0.5, 1.2), R.uniform(0.2, 1.8), R.random() * 6) for _ in range(34)]
    zc = 0.42; cm = cam_move(cam, ((1.0, -3.6, 1.2), (0, 0, zc)), ((-0.35, -2.75, 0.85), (0, 0, zc + 0.02)), (0, -0.05, zc))
    def up(t, ts):
        turn.rotation_euler.z = math.sin(ts * 0.55) * (0.5 if (lay or flat) else 1.2)
        for o, x, y, z, ph in P: o.location = (x + 0.05 * math.sin(ts + ph), y, 0.1 + (z + ts * 0.05) % 1.8)
        cm(t, ts)
    return up


_last = [None]
SHOTS = {k[5:]: v for k, v in globals().items() if k.startswith("shot_")}
