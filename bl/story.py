"""கதைக் காட்சி: இடம் + கதாபாத்திரங்கள் + கேமரா. build(scene3d) -> update(t, ts)"""
import math, random
import numpy as np
from .core import *
from .evolve import sky, field, grass, tree, drops, leaf_mesh, P as PT, W as WD, wheel
from . import chars
import bpy

MOON = (0.55, 0.70, 1.0)


def palm(loc, h=4.2, seed=0):
    R = random.Random(seed); b = R.uniform(-.6, .6); pts = [(loc[0] + b * (u ** 2), loc[1], u * h) for u in np.linspace(0, 1, 26)]; tube(pts, [0.13 * (1 - 0.45 * u) * (1.06 if i % 2 else 0.96) for i, u in enumerate(np.linspace(0, 1, 26))], mat("palmb", "#8a7358", 0.9, bump=0.8, bscale=20), 14)
    m = mat("palml", "#4f9a30", 0.45, sss=0.1, vary=0.3, vscale=2); V, F = [], []
    for i in range(24):
        u = i / 23; x = 1.7 * u; z = 0.45 * math.sin(u * 2.0) - 1.05 * u * u
        for s in (-1, 1): L = 0.42 * math.sin(math.pi * min(1, u * 0.85 + 0.12)); k = len(V); V += [(x, 0, z), (x + 0.05, 0, z), (x + 0.22, s * L, z - 0.20 * L - .08)]; F.append((k, k + 1, k + 2))
    f = obj("frond", V, F, m, smooth=False); hide(f)
    for k in range(15): dup(f, (pts[-1][0], loc[1], h), rot=(R.uniform(-.1, .1), R.uniform(-0.55, 0.35), TAU * k / 15 + R.uniform(-.15, .15)))
    for k in range(6): a = TAU * k / 6; sphere(0.11, (pts[-1][0] + 0.16 * math.cos(a), loc[1] + 0.16 * math.sin(a), h - 0.12), mat("coco", "#6fa03a", 0.45, coat=.2), 20)


def house(x, y, w=3.0, d=2.4, h=1.9, col="#f2e3c4", rot=0.0, lit=False):
    r = empty((x, y, 0)); r.rotation_euler.z = rot; n0 = set(bpy.data.objects); wl = mat("wall" + col, col, 0.85, bump=0.35, bscale=8, vary=0.08, vscale=2); box((w, d, h), (0, 0, h / 2), wl, 0.03); box((w + 0.5, d + 1.0, 0.18), (0, -0.25, 0.09), mat("thinnai", "#a8482c", 0.35, coat=.3), 0.02); box((w + .01, d + .01, 0.35), (0, 0, 0.3), mat("dado", "#b9503a", 0.7), 0.02)
    tl = mat("tile", "#b8512c", 0.75, bump=0.4, bscale=30, vary=0.4, vscale=3); T = lathe([(0.062, -0.15), (0.074, 0.15)], tl, 12); hide(T); H = 1.05; sl = math.atan2(H, d / 2 + 0.75); L = math.hypot(H, d / 2 + 0.75)
    for s in (-1, 1):
        q = box((w + 0.6, L, 0.05), (0, s * (d / 2 + 0.75) / 2, h + H / 2 - 0.22), WD("#5a3318"), 0.01, rot=(s * -sl, 0, 0))
        for i in range(int((w + 0.6) / 0.135)):
            for j in range(int(L / 0.26)): u = (j + 0.5) * 0.26 / L; dup(T, (-w / 2 - 0.23 + i * 0.135, s * (d / 2 + 0.75) * u, h + H - 0.18 - H * u), rot=(math.pi / 2 - s * sl if s > 0 else -(math.pi / 2) + sl, 0, 0), scale=(1, 1, 1))
    box((0.72, 0.06, 1.35), (0, -d / 2 - 0.02, 0.85), WD("#6b3517"), 0.02); box((0.9, 0.05, 1.5), (0, -d / 2, 0.90), WD("#3f2010"), 0.02)
    for s in (-1, 1):
        box((0.6, 0.05, 0.7), (s * w * 0.32, -d / 2, 1.1), glow("win", "#ffb45a", 5) if lit else WD("#2f6a6a"), 0.01); [box((0.03, 0.07, 0.7), (s * w * 0.32 - 0.2 + 0.1 * k, -d / 2 - 0.02, 1.1), WD("#3f2010"), 0) for k in range(5)]; cyl(0.07, h - 0.1, (s * (w / 2 + 0.05), -d / 2 - 0.62, h / 2), WD("#5a3318"), .02)
    for o in [o for o in bpy.data.objects if o not in n0 and o.parent is None and not o.hide_render]: o.parent = r
    return r


def hills(col="#4f8a4a", y=38):
    for k in range(7): sphere(1, (-24 + k * 8, y + 5 * (k % 2), -2), mat("hill%d%s" % (k % 3, col), col if k % 3 else tuple(0.8 * x ** (1 / 2.2) for x in rgb(col)), 1.0, vary=.3, vscale=6), 40, (9 + k % 3 * 2, 6, 4 + 1.3 * ((k * 5) % 3)))


def moonlight(p=1.6, d=(0.45, 0.8, -0.9)): sun(d, p, MOON, 2)


def moon(x=-7, y=60, z=26, r=3.0): sphere(r, (x, y, z), mat("moon", "#fff7de", 0.9, emis=2.4, emis_col="#fff2cc", vary=.15, vscale=.6), 40)


def env_village(night=False):
    if night: world_grad((0.02, 0.035, 0.09), (0.004, 0.008, 0.03), 1.0, stars=True); moon(); moonlight()
    else: sky()
    field(mat("mud", "#c08a56", 0.95, bump=1.4, bscale=7, vary=0.25, vscale=2.5)); house(-3.0, 6.0, 3.0, col="#f2e3c4", rot=0.25, lit=night); house(2.9, 7.4, 2.8, col="#a9d6e6", rot=-0.3, lit=night); palm((-1.0, 9.5), 5.0, 1); palm((4.6, 5.8), 4.6, 2); palm((-5.2, 8.5), 5.4, 3); tree((0.8, 11, 0), 4.5, 4); tree((-6.5, 12, 0), 5, 5); hills()
    grass(1300, lambda R: (lambda x, y: (x, y) if abs(x) > 1.5 + 0.12 * y else None)(R.uniform(-6, 6), R.uniform(-1, 11)), 1.1)
    lathe([(0.55, 0), (0.6, 0.02), (0.6, 0.62), (0.5, 0.62), (0.5, 0.1), (0.0, 0.1)], mat("wellst", "#a59a8a", 0.9, bump=1.2, bscale=6, vary=.3), 48, (2.1, 3.7, 0))
    for k in range(3): lathe([(0.09, 0), (0.17, 0.10), (0.16, 0.22), (0.09, 0.28), (0.12, 0.33)], mat("terra", "#b9562c", 0.75, bump=.3), 40, (-1.9 + .4 * k, 3.9 + .1 * k, 0))
    if night: point((-1.6, 3.6, 1.6), 60, (1, .65, .3), .2)


def env_garden():
    sky(); field(); hills(); [tree((x, y, 0), 3.4 + .4 * (k % 3), k, col=["#3f9a2e", "#58a830", "#2f8a3a"][k % 3]) for k, (x, y) in enumerate([(-3.2, 5), (3.4, 5.6), (-5, 9), (0.6, 11), (5.6, 10), (-1.6, 8.4)])]
    grass(2300, lambda R: (R.uniform(-5, 5), R.uniform(-1.6, 9)), 0.85); R = random.Random(3)
    for k in range(90):
        x, y = R.uniform(-4, 4), R.uniform(0.9, 6); c = R.choice(["#ff5a8a", "#ffd23a", "#ffffff", "#ff7a2a", "#b06bff"]); cyl(0.006, 0.2, (x, y, .1), mat("stem", "#5f9a35", .5), n=6); sphere(0.045, (x, y, .21), mat("fl" + c, c, .6, sss=.2), 12, (1, 1, .5))
    for k in range(12): box((0.08, 0.03, 0.62), (-3.3 + .6 * k, 3.6, .31), WHITEP(), .01)
    box((7, .03, .07), (0, 3.58, .42), WHITEP(), .01)


def env_forest(night=False):
    if night: world_grad((0.03, 0.05, 0.10), (0.005, 0.01, 0.03), 1.0, stars=True); moon(5, 60, 30); moonlight(2.0)
    else: sky(warm=False)
    field(mat("fground", "#5f6a34", 0.95, bump=1.7, bscale=6, vary=.45, vscale=2, color2="#5a3f22")); R = random.Random(7)
    for k in range(34):
        x = R.uniform(-8, 8); y = R.uniform(3.2, 18)
        if abs(x) > 1.2 or y > 11: tree((x, y, 0), R.uniform(4, 6.5), k, col=["#2f7a2a", "#3f8f2e", "#256a34"][k % 3])
    grass(1900, lambda R: (R.uniform(-4.5, 4.5), R.uniform(-1.4, 9)), 1.2)
    for k in range(7):
        x, y = R.uniform(-2.2, 2.2), R.uniform(1.2, 3.5); s = R.uniform(.7, 1.4); slathe([(0.03 * s, 0), (0.025 * s, .1 * s), (0.02 * s, .13 * s)], mat("mst", "#f2ead6", .7), 20, (x, y, 0)); slathe([(0.085 * s, .115 * s), (0.08 * s, .15 * s), (0.045 * s, .19 * s), (0.0, .2 * s)], PT("#d8261c"), 28, (x, y, 0))
    [sphere(R.uniform(.12, .35), (R.choice((-1, 1)) * R.uniform(1.1, 3), R.uniform(1, 5), .02), mat("rock", "#8d8f8c", .9, bump=1.2, bscale=6, vary=.3), 28, (1.3, 1, .7)) for _ in range(10)]


def env_road(sp):
    world_grad((0.03, 0.045, 0.10), (0.004, 0.008, 0.03), 1.0, stars=True); moon(6, 80, 34, 3.4); moonlight(0.9); field(mat("nground", "#3f4a30", .95, bump=1.5, bscale=7, vary=.4), R=70).location.z = -0.07
    box((5.0, 80, 0.06), (0, 34, 0.0), mat("tar", (0.10, 0.105, 0.115), 0.32, bump=.5, bscale=60, rvary=.26, vscale=.7, coat=.25), 0)
    for k in range(20): box((0.12, 1.5, 0.004), (0, -1 + 3.4 * k, .033), mat("wline", "#e9e6da", .6), 0)
    [box((0.1, 80, 0.004), (s * 2.3, 34, .033), mat("wline", "#e9e6da", .6), 0) for s in (-1, 1)]; R = random.Random(5); [tree((R.choice((-1, 1)) * R.uniform(4, 11), 3 + k * 2.0, 0), R.uniform(4, 6.5), k, col="#2c5a34") for k in range(20)]; grass(900, lambda R: (R.choice((-1, 1)) * R.uniform(2.7, 5), R.uniform(-1, 14)), 1.3); L = []
    for k in range(6):
        s = -1 if k % 2 == 0 else 1; y = 2.6 + (k // 2) * 6.5; x = s * 2.75; cyl(.05, 4.2, (x, y, 2.1), DARK()); tube([(x, y, 4.15), (x - s * .4, y, 4.35), (x - s * 1.0, y, 4.3)], .035, DARK()); m = glow("sl%d" % k, "#ffc27a", 14); box((.34, .16, .06), (x - s * 1.05, y, 4.27), m, .02); l = spot((x - s * 1.05, y, 4.22), (x - s * 1.05, y, 0), 420, (1, .72, .42), 105, .7, .12); L.append((m, l))
    M = {int(q.get("slot", 0)): q for q in sp.get("lamps") or [] if str(q.get("slot", 0)).isdigit()}
    def up(t, ts):
        for k, (m, l) in enumerate(L):
            q = M.get(k, {}); md, at = q.get("mode", "on"), float(q.get("at") or .5); fl = 1.0 if math.sin(ts * 23 + k) + math.sin(ts * 37) > -.3 else .15; v = {"on": 1, "off": 0, "flicker": fl, "dies": 1 if t < at - .12 else (fl if t < at else 0), "wakes": 0 if t < at else 1}.get(md, 1); set_glow(m, 14 * v + .02); l.data.energy = 420 * v
    return up


def env_bedroom():
    world_grad((0.02, 0.03, 0.07), (0.01, 0.015, 0.05), 1.0, stars=True); wl = mat("bwall", "#8fb0c9", .85, bump=.1, vary=.05); box((7, 14, .1), (0, -2.1, -.05), mat("bfloor", "#a8703f", .4, bump=.2, bscale=5, stretch=(1, 9, 1), vary=.35, vscale=3, coat=.2), 0)
    box((2.1, .1, 3.2), (-2.45, 3.4, 1.6), wl, 0); box((3.5, .1, 3.2), (1.75, 3.4, 1.6), wl, 0); box((1.4, .1, 1.0), (-.7, 3.4, .5), wl, 0); box((1.4, .1, .75), (-.7, 3.4, 2.83), wl, 0); [box((.1, 7, 3.2), (s * 3.2, 1.4, 1.6), wl, 0) for s in (-1, 1)]; fr = WHITEP()
    [box((.07, .14, 1.5), (-.7 + x, 3.36, 1.72), fr, .01) for x in (-.7, 0, .7)]; [box((1.5, .14, .07), (-.7, 3.36, z), fr, .01) for z in (1.0, 1.72, 2.45)]; [box((.32, .06, 1.75), (-.7 + s * .88, 3.28, 1.7), mat("curt", "#e2574c", .9, sheen=.4, bump=.6, bscale=5, stretch=(6, 1, .2)), .03) for s in (-1, 1)]; moon(-6, 40, 14, 2.0); area((-1.5, 6.5, 3.4), (-.2, .8, .3), 1.5, 260, MOON)
    b = WD("#7a4522"); box((1.5, 2.0, .3), (1.75, 2.1, .25), b, .03); box((1.5, .1, 1.0), (1.75, 3.15, .5), b, .05); box((1.42, 1.9, .22), (1.75, 2.1, .48), cloth_("#f4f1ea"), .08, 5); box((1.5, 1.25, .16), (1.75, 1.75, .58), cloth_("#3f7fd0"), .07, 5); box((.7, .4, .2), (1.75, 2.8, .68), cloth_("#ffffff"), .09, 6)
    box((.5, .5, .55), (.55, 2.95, .275), b, .02); slathe([(.02, .56), (.09, .58), (.05, .66), (.03, .8)], PT("#f0a028"), 30, (.55, 2.95, 0)); lathe([(.19, .78), (.11, 1.05)], mat("shade", "#ffdf9e", .8, emis=3.5, emis_col="#ffb95a"), 40, (.55, 2.95, 0)); point((.55, 2.7, .95), 26, (1, .7, .38), .12)
    box((1.1, .35, 1.5), (-2.4, 3.1, .75), b, .02); C = ["#e8452c", "#2a7fd8", "#f0a21c", "#2fa35a", "#9a4ad0", "#f7e8c8"]; R = random.Random(3)
    for r in range(3):
        box((1.0, .1, .42), (-2.4, 2.94, .3 + .47 * r), WD("#3f2010"), 0)
        for k in range(9): h = R.uniform(.24, .36); box((.075, .22, h), (-2.8 + .095 * k, 2.9, .10 + .47 * r + h / 2), PT(R.choice(C)), .005)
    cyl(1.2, .02, (-.2, 1.2, .01), mat("rug", "#d95a4a", .95, bump=.8, bscale=60, vary=.3, vscale=4), n=96); area((0.6, -3.0, 3.0), (0, 1, .7), 2.0, 55, (1, .86, .7))


def cloth_(c): return chars.cloth(c)


def env_haunted():
    world_grad((0.05, 0.07, 0.13), (0.008, 0.012, 0.035), 1.0, stars=True); moon(-5, 50, 24, 3.6); moonlight(1.8, (0.35, .75, -.8)); field(mat("hground", "#4a4a38", .95, bump=1.7, bscale=6, vary=.4)); wl = mat("hwall", "#7d7a70", .9, bump=1.0, bscale=5, vary=.45, vscale=1.3); rf = mat("hroof", "#3a2f2c", .8, bump=.8, bscale=10); n0 = set(bpy.data.objects); box((5.2, 3, 3.0), (0, 0, 1.5), wl, .03); box((3.6, 2.6, 2.4), (0, 0, 4.2), wl, .03)
    for w, d, z, h in ((5.8, 3.6, 3.0, .9), (4.2, 3.2, 5.4, 1.7)): obj("roof", [(-w / 2, -d / 2, z), (w / 2, -d / 2, z), (w / 2, d / 2, z), (-w / 2, d / 2, z), (-w / 5, 0, z + h), (w / 5, 0, z + h)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)], rf, smooth=False)
    dk = mat("void", "#060608", .5); gw = glow("hwin", "#ffb03a", 3.0); box((1.0, .1, 1.9), (0, -1.5, .95), dk, .02); FL = []
    for x, z, on in ((-1.8, 1.7, 0), (1.8, 1.7, 1), (-1.0, 4.3, 1), (1.0, 4.3, 0), (0, 4.3, 0)):
        y = -1.5 if z < 3 else -1.3; box((.75, .08, 1.15), (x, y, z), gw if on else dk, .01); box((.05, .12, 1.15), (x, y - .02, z), rf, 0); box((.75, .12, .05), (x, y - .02, z), rf, 0); box((.95, .14, .1), (x, y - .02, z - .62), wl, .01)
    [cyl(.12, 2.6, (x, -2.3, 1.3), wl, .02) for x in (-2.2, -.9, .9, 2.2)]; box((5.2, 1.0, .16), (0, -2.0, 2.65), rf, .02); r = empty((0, 9.5, 0))
    for o in [o for o in bpy.data.objects if o not in n0 and o.parent is None and o is not r]: o.parent = r
    bk = mat("deadb", "#2c241f", .95, bump=1, bscale=12); R = random.Random(2)
    def branch(p, d, L, r_, k):
        p, d = np.array(p, float), np.array(d, float); q = p + d * L; m = (p + q) / 2 + np.array([R.gauss(0, .08), R.gauss(0, .08), .02]) * L; tube([p, m, q], [r_, r_ * .8, r_ * .6], bk, 9)
        if k:
            for _ in range(3): n = d + np.array([R.gauss(0, .6), R.gauss(0, .6), R.uniform(-.1, .5)]); branch(q, n / np.linalg.norm(n), L * .7, r_ * .58, k - 1)
    for x, y in ((-3.0, 5.2), (3.2, 6.0), (-5, 9), (5.4, 8.6)): branch((x, y, 0), (0, 0, 1), 1.6, .16, 3)
    for k in range(6): x = R.choice((-1, 1)) * R.uniform(1.4, 3); y = 2.4 + k * .7; box((.4, .1, .6), (x, y, .26), mat("tomb", "#85888a", .9, bump=1, bscale=8, vary=.3), .05, 5, (R.uniform(-.1, .1), R.uniform(-.15, .15), 0))
    grass(1000, lambda R: (lambda x, y: (x, y) if abs(x) > .8 else None)(R.uniform(-5, 5), R.uniform(-1, 8)), 1.2)
    def up(t, ts): set_glow(gw, 3.0 * (.75 + .25 * math.sin(ts * 9) * math.sin(ts * 5.1)))
    return up


NIGHT = ("road_night", "bedroom_night", "haunted_house", "village_night", "forest_night")


def build(sp, kids=True, seed=0, dur=7.0, levels=None):
    """levels: [(start, end, actor_index|None, [குரல் அளவு 24fps])] - உதட்டசைவுக்கு"""
    env = sp.get("env", "village_day"); eu = {"road_night": lambda: env_road(sp), "village_day": env_village, "village_night": lambda: env_village(True), "forest_day": env_forest, "forest_night": lambda: env_forest(True), "garden_day": env_garden, "bedroom_night": env_bedroom, "haunted_house": env_haunted}.get(env, env_village)()
    night = env in NIGHT; A = []; f = lambda d, k, df: float(d.get(k) if isinstance(d.get(k), (int, float)) else df); ACT = [a for a in (sp.get("actors") or []) if isinstance(a, dict)][:4]
    room = env == "bedroom_night"; Yd = lambda d: 0.0 + (d * (1.6 if room else 9.0))
    for i, a in enumerate(ACT):
        c = chars.make(a, seed + i); fr, to = a.get("from") or {}, a.get("to") or a.get("from") or {}; veh = isinstance(c, chars.Vehicle); y0, y1 = Yd(min(f(fr, "depth", .1), .9)), Yd(min(f(to, "depth", .1), .9)); sc = [min(max(f(q, "scale", 1.0), .7), 1.35) for q in (fr, to)]
        if a.get("kind") == "animal" and a.get("species") == "elephant": sc = [s * 1.35 for s in sc]
        if veh: y0, y1, sc = max(y0, 4.5) , max(y1, 3.6), [1, 1]
        A.append(dict(c=c, a=a, x=[f(fr, "x", 0), f(to, "x", 0)], y=[y0, y1], s=sc, st=f(a, "start", 0), en=f(a, "end", 1), veh=veh))
    ppl = [q for q in A if not q["veh"]] or A; near = [q for q in ppl if min(q["y"]) < 3.5] or ppl                        # குறுக்கே ஒன்றன் மேல் ஒன்று வராம இடைவெளி
    for e in (0, 1):
        for g in range(3):
            o = sorted(near, key=lambda q: q["x"][e])
            for p_, q in zip(o, o[1:]):
                if abs(p_["y"][e] - q["y"][e]) < 1.0:
                    need = .62 * (p_["s"][e] + q["s"][e]) / 2; d = need - (q["x"][e] - p_["x"][e])
                    if d > 0: p_["x"][e] -= d / 2; q["x"][e] += d / 2
    cx = [np.mean([min(max(q["x"][e], -1.4), 1.4) for q in near]) if near else 0 for e in (0, 1)]; wd = max([max(abs(q["x"][e] - cx[e]) + (.33 * q["s"][e] if not q["veh"] else 1.1) for q in near) for e in (0, 1)] or [.6]); wd = min(wd, 1.05 if not near or not near[0]["veh"] else 1.6); top = max([q["c"].H * max(q["s"]) for q in near] or [1.2]); top = min(top, 2.2); ym = np.mean([q["y"][1] for q in near]) if near else 0
    fov = 34; hv = math.tan(math.radians(fov / 2)); D = max(top / 0.60 / (2 * hv), wd * 1.95 / (2 * hv * 9 / 16)); cs = sp.get("camera") or {}; mv = cs.get("move", "push"); am = min(max(f(cs, "amount", 1), .3), 2.0); sh = min(max(f(cs, "shake", 0), 0), 1); hgt = min(max(f(cs, "height", 1.2), .5), 1.9); cam = Cam(fov, 2.8 if not night else 2.4)
    if room: D = min(D, 4.6)
    span = 2 * hv * D; tz = top / 2 - span * 0.075; yn = min([min(q["y"]) for q in near] or [0]); yn -= 2.6 if near and near[0]["veh"] else 0                              # தலை மேலிருந்து ~10%; கீழே எழுத்துக்கு இடம்
    C = lambda e: (cx[0] * (1 - e) + cx[1] * e)
    if night:
        k = 1.0 if kids else .62; area((-2.2, yn - 2.6, 3.0), (0, yn, .8), 1.4, 120 * k * (1.3 if room else 1), (1, .80, .58)); area((2.4, yn + 1.8, 2.8), (0, yn, .9), 1.2, 170 * k, MOON); area((-2.4, yn + 1.6, 2.4), (0, yn, .9), .9, 70 * k, MOON)
    else: area((-2.6, yn - 3.0, 2.6), (0, yn, .8), 2.2, 85, (1, .95, .88))
    LT = [float(x) for x in sp.get("lightning") or [] if isinstance(x, (int, float))]; bolt = sun((0.3, .8, -.8), 0, (.75, .85, 1), 1) if LT else None; rn = drops(260, ((-2, 2), (yn - 1.5, yn + 5), 4.5), L=.16) if sp.get("rain") else None
    for l in (sp.get("lights") or [])[:3]:
        if isinstance(l, dict): point((f(l, "x", 0) * 1.5, Yd(f(l, "depth", .3)) + .6, min(f(l, "y", 2), 3)), 24 * min(f(l, "intensity", 1), 3), rgb(l.get("color", "#8fb4ff")) if str(l.get("color", "")).startswith("#") and len(str(l["color"])) == 7 else MOON, .2)
    talkers = [i for i, q in enumerate(A) if q["a"].get("talk")]

    def up(t, ts):
        spk, lv = None, 0.0
        if levels:
            for s, e, who, L in levels:
                if s <= ts < e: spk = who; lv = L[min(int((ts - s) * 24), len(L) - 1)] if len(L) else 0
        elif talkers: spk = talkers[0]; lv = None
        for i, q in enumerate(A):
            a, c = q["a"], q["c"]; e = ease(seg(t, q["st"], max(q["en"], q["st"] + .05))); mo = a.get("motion", "none"); x, y, s = [lerp(q[k][0], q[k][1], e) for k in "xys"]; dx, dy = q["x"][1] - q["x"][0], q["y"][1] - q["y"][0]; dist = math.hypot(dx, dy); going = dist > .12 and 0.02 < e < .985; ps = a.get("pose", "idle"); z = 0.0
            if going and ps not in ("run", "scared", "cheer") and not q["veh"]: ps = "run" if dist / max(dur * (q["en"] - q["st"]), .5) > 1.0 else "walk"
            elif not going and ps in ("walk", "run") and dist > .12: ps = "idle"
            face = math.atan2(dx, -dy) if going and dist > .12 else {"left": -.75, "right": .75, "away": math.pi, "toward": 0.0}.get(a.get("facing"), 0.0)
            if abs(face) < 2.0: face = max(-1.05, min(1.05, face))                              # முகம் எப்பவும் தெரியணும்
            if not going and a.get("facing") in (None, "toward", "left", "right") and len(near) > 1 and q in near: ox = np.mean([n["x"][1] for n in near if n is not q]) - x; face = max(-.6, min(.6, ox * .55)) if abs(face) < .8 else face
            if q["veh"]: face = 0.0 if dist < .1 or abs(dy) > abs(dx) else (math.pi / 2 if dx > 0 else -math.pi / 2)
            if mo == "hop": z = .12 * abs(math.sin(ts * 6))
            c.root.location = (x, y, z + (0.01 * math.sin(ts * 30) if q["veh"] and going else 0)); c.root.rotation_euler.z = face; c.root.scale = (s,) * 3; tk = spk == i; mood = a.get("mood", "happy") if a.get("mood") in ("happy", "scared", "angry", "sad", "neutral") else "neutral"; lx = 0
            if len(near) > 1 and q in near: n = near[(near.index(q) + 1) % len(near)]; lx = max(-.7, min(.7, (n["x"][1] - x) * .5))
            c.pose(ts, ps, tk, mood, 0, level=lv, look=(lx, 0), float_=mo == "float")
        if eu: eu(t, ts)
        if rn: rn(ts)
        if bolt: bolt.data.energy = max([18 * max(0, 1 - abs(t - b) * dur / .16) * (.5 + .5 * math.sin(ts * 60)) for b in LT] + [0])
        e = ease(t); k = {"push": lerp(1.14, 1 - .05 * am, e), "pull": lerp(.97, 1.12 + .05 * am, e)}.get(mv, 1.04); d = D * k; an = {"orbit": lerp(-.24, .24, e) * am, "pan_left": .10 * am * (1 - 2 * e), "pan_right": -.10 * am * (1 - 2 * e)}.get(mv, .05 * math.sin(ts * .5)); px = C(e) + (lerp(.14, -.14, e) * am if mv == "pan_left" else lerp(-.14, .14, e) * am if mv == "pan_right" else 0); sk = sh * .012
        cam.at((px + d * math.sin(an), yn - d * math.cos(an), hgt * .75 + top * .28 + sk * math.sin(ts * 19)), (px + sk * math.sin(ts * 23), yn, tz + sk * math.cos(ts * 17)), (px, yn, top * .75))
    return up
