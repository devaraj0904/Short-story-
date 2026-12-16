"""3D காட்சி கட்டுமானம்: மாடல்கள் (பஸ், தெருவிளக்கு, பேய், டெடி...), சூழல்கள், கேமரா, அனிமேஷன் -> render3d.c"""
import ctypes, math, os, random, subprocess
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
_lib = None


def lib():
    global _lib
    if _lib is None:
        so = os.path.join(HERE, "librender3d.so")
        src = os.path.join(HERE, "render3d.c")
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
            cc = os.environ.get("CC", "gcc")
            for flags in (["-fopenmp"], []):
                r = subprocess.run([cc, "-O3", "-march=native", "-ffast-math", *flags, "-shared", "-fPIC", src, "-o", so, "-lm"],
                                   capture_output=True, text=True)
                if r.returncode == 0:
                    break
            else:
                raise RuntimeError("3D எஞ்சினை கம்பைல் செய்ய gcc/clang தேவை: " + r.stderr[-400:])
        _lib = ctypes.CDLL(so)
        f = ctypes.POINTER(ctypes.c_float)
        _lib.render.argtypes = [f, ctypes.c_int, f, ctypes.c_int, f, f, ctypes.c_int, ctypes.c_int, f]
    return _lib


T_ELL, T_BOX, T_CYL, T_CAP, T_RCONE = range(5)


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    cy, sy, cx, sx, cz, sz = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Ry @ Rx @ Rz


class Group:
    """ஒரு actor-ன் உள்ளூர் -> உலக மாற்றம்"""
    def __init__(self, scene, pos=(0, 0, 0), yaw=0.0, scale=1.0, pitch=0.0, roll=0.0):
        self.s, self.pos, self.R, self.k = scene, np.array(pos, float), rot(yaw, pitch, roll), scale

    def prim(self, kind, p, size, color, rl=None, rnd=0.0, spec=0.3, shin=30, refl=0.0, emis=(0, 0, 0), alpha=1.0, wave=0.0, k=0.0, grp=0, mat=0):
        sk = self.k
        wp = self.pos + self.R @ (np.array(p, float) * sk)
        R = self.R @ (rl if rl is not None else np.eye(3))
        size = [x * sk for x in size]
        self.s.add(kind, wp, size, color, R, rnd * sk, spec, shin, refl, emis, alpha, wave * sk, k * sk, grp, mat)

    def light(self, kind, p, d, color, radius, outer=0.8, inner=0.92, shadow=0):
        k = self.k
        wp = self.pos + self.R @ (np.array(p, float) * k)
        wd = self.R @ np.array(d, float)
        self.s.lights.append([kind, *wp, *wd, *color, radius * k, outer, inner, shadow] + [0] * 2)


class Scene:
    def __init__(self):
        self.P, self.lights = [], []

    def add(self, kind, pos, size, color, R, rnd, spec, shin, refl, emis, alpha, wave, k=0.0, grp=0, mat=0):
        a = list(size) + [0, 0, 0]
        if kind == T_ELL: p13 = (size[0], size[1], size[2], 0); bound = max(size)
        elif kind == T_BOX: p13 = (size[0], size[1], size[2], rnd); bound = math.sqrt(sum(x * x for x in size))
        elif kind == T_CYL: p13 = (size[0], size[1], 0, rnd); bound = math.hypot(size[0], size[1])
        elif kind == T_CAP: p13 = (size[0], size[1], 0, 0); bound = size[0] + size[1]
        else: p13 = (size[0], size[1], size[2], 0); bound = size[1] + max(size[0], size[2]) + wave
        f = np.zeros(32, np.float32)
        f[0] = kind; f[1:4] = pos; f[4:13] = R.T.flatten()          # உலகம் -> உள்ளூர்
        f[13:17] = p13; f[17:20] = color; f[20] = spec; f[21] = shin; f[22] = refl; f[23:26] = emis
        f[26] = alpha; f[27] = bound + (0.03 if kind == T_RCONE else 0) + k; f[28] = wave; f[29] = k; f[30] = grp; f[31] = mat
        self.P.append(f)

    def ell(self, g, p, r, color, **kw): g.prim(T_ELL, p, r, color, **kw)


def C(r, g, b): return (r, g, b)


# ====================================================================== மாடல்கள்
def bus(sc, pos, yaw, t, color=(0.8, 0.6, 0.08), lit=True, headlight=1.0, scale=1.0, wobble=0.0):
    g = Group(sc, pos, yaw, scale)
    ph = t * 31.0
    g.pos[1] += math.sin(ph) * 0.012 * wobble
    glass = (0.06, 0.09, 0.12)
    g.prim(T_BOX, (0, 1.15, 0), (1.25, 0.85, 5.2), color, rnd=0.2, spec=0.7, shin=50, refl=0.08)
    g.prim(T_BOX, (0, 2.15, 0), (1.22, 0.7, 5.1), color, rnd=0.22, spec=0.7, shin=50, refl=0.08)
    g.prim(T_BOX, (0, 2.9, 0), (1.18, 0.1, 5.0), tuple(c * 0.75 for c in color), rnd=0.08, spec=0.4)
    for sx in (-1, 1):
        g.prim(T_BOX, (sx * 1.255, 2.22, 0), (0.025, 0.44, 4.5), glass, spec=1.4, shin=120, refl=0.35, alpha=0.45)
        if lit:
            g.prim(T_BOX, (sx * 1.12, 2.22, 0), (0.02, 0.42, 4.45), (0.2, 0.15, 0.08), emis=(0.9, 0.62, 0.25))
            for k, zz in enumerate((-3.3, -2.0, 0.2, 1.4, 3.0)):
                g.prim(T_ELL, (sx * 1.04, 2.1, zz), (0.16, 0.2, 0.15), (0.02, 0.02, 0.02))
                g.prim(T_ELL, (sx * 1.04, 1.8, zz), (0.2, 0.22, 0.12), (0.02, 0.02, 0.02))
        for zz in (-0.9, 1.15, 3.3):   # ஜன்னல் கம்பிகள்
            g.prim(T_BOX, (sx * 1.27, 2.22, zz), (0.03, 0.46, 0.06), color, spec=0.5)
        g.prim(T_BOX, (sx * 1.27, 1.45, 0), (0.02, 0.07, 5.0), (0.85, 0.85, 0.8), spec=0.5)   # பட்டை
        g.prim(T_BOX, (sx * 1.5, 2.2, 4.8), (0.05, 0.22, 0.03), (0.1, 0.1, 0.1), spec=1.0)    # கண்ணாடி
    g.prim(T_BOX, (0, 2.3, 5.22), (1.02, 0.5, 0.03), glass, spec=1.5, shin=140, refl=0.35, alpha=0.55)       # முன் கண்ணாடி
    g.prim(T_BOX, (0, 2.3, 5.05), (0.98, 0.48, 0.02), (0.05, 0.05, 0.06), emis=(0.05, 0.05, 0.04) if lit else (0, 0, 0))
    g.prim(T_BOX, (0, 0.95, 5.23), (0.72, 0.3, 0.03), (0.04, 0.04, 0.05), spec=1.0, shin=80)
    for k in range(4):
        g.prim(T_BOX, (0, 0.78 + k * 0.1, 5.255), (0.68, 0.025, 0.02), (0.5, 0.5, 0.52), spec=1.2, shin=80, refl=0.2)
    g.prim(T_BOX, (0, 0.42, 5.27), (1.3, 0.13, 0.14), (0.7, 0.7, 0.72), rnd=0.06, spec=1.5, shin=100, refl=0.3)   # பம்பர்
    g.prim(T_BOX, (0, 2.98, 5.2), (0.65, 0.14, 0.03), (0.1, 0.07, 0.02), emis=(0.8, 0.46, 0.08))                    # பலகை
    for sx in (-1, 1):
        g.prim(T_ELL, (sx * 0.88, 0.8, 5.22), (0.2, 0.2, 0.09), (0.9, 0.9, 0.85), emis=(3.0 * headlight, 2.7 * headlight, 2.0 * headlight), spec=1.5)
        g.light(1, (sx * 0.88, 0.8, 5.4), (sx * -0.03, -0.07, 1), (2.4 * headlight, 2.2 * headlight, 1.7 * headlight), 7.0, 0.80, 0.94, shadow=1 if sx > 0 else 0)
        g.prim(T_ELL, (sx * 1.2, 0.8, 5.15), (0.07, 0.07, 0.05), (1.0, 0.5, 0.05), emis=(0.8, 0.35, 0.0))
        for zz in (3.4, -3.0):
            for dx in (0, 0):
                g.prim(T_CYL, (sx * 1.17, 0.5, zz), (0.52, 0.17), (0.025, 0.025, 0.03), rl=rot(0, 0, math.pi / 2), rnd=0.05, spec=0.2)
                g.prim(T_CYL, (sx * 1.31, 0.5, zz), (0.28, 0.03), (0.6, 0.6, 0.62), rl=rot(0, 0, math.pi / 2), spec=1.5, shin=80, refl=0.2)
        g.prim(T_BOX, (sx * 1.25, 0.65, 3.4), (0.06, 0.1, 0.62), (0.02, 0.02, 0.02))
    g.prim(T_BOX, (0, 0.18, 0), (1.15, 0.1, 5.0), (0.03, 0.03, 0.03))
    g.prim(T_BOX, (0, 1.9, -5.22), (1.0, 0.45, 0.03), glass, spec=1.2, shin=100, refl=0.3, alpha=0.6)
    for sx in (-1, 1):
        g.prim(T_ELL, (sx * 0.95, 0.8, -5.22), (0.16, 0.12, 0.05), (0.8, 0.05, 0.03), emis=(1.2, 0.05, 0.02))
    return g


def lamp(sc, pos, yaw, on=1.0, scale=1.0, kind_color=(1.0, 0.78, 0.42)):
    g = Group(sc, pos, yaw, scale)
    metal = (0.08, 0.09, 0.1)
    g.prim(T_CYL, (0, 0.18, 0), (0.17, 0.18), metal, rnd=0.03, spec=0.6)
    g.prim(T_CYL, (0, 3.2, 0), (0.07, 3.1), metal, spec=0.6, shin=40)
    g.prim(T_CAP, (0.7, 6.35, 0), (0.05, 0.75), metal, rl=rot(0, 0, math.pi / 2 - 0.12), spec=0.6)
    g.prim(T_BOX, (1.35, 6.3, 0), (0.42, 0.07, 0.19), (0.12, 0.13, 0.14), rnd=0.05, spec=0.8, shin=60)
    g.prim(T_BOX, (1.35, 6.17, 0), (0.36, 0.035, 0.14), (0.9, 0.85, 0.7) if on > 0.05 else (0.22, 0.22, 0.24),
           emis=tuple(c * 2.4 * on for c in kind_color), spec=1.0, alpha=1.0)
    if on > 0.05:
        g.prim(T_ELL, (1.35, 6.1, 0), (0.3, 0.11, 0.18), tuple(c * 0.5 for c in kind_color), emis=tuple(c * 4.5 * on for c in kind_color))
    g.light(1, (1.35, 6.1, 0), (0, -1, 0), tuple(c * 7.0 * on for c in kind_color), 4.5, 0.3, 0.8, shadow=1)
    g.light(0, (1.35, 5.8, 0), (0, 0, 0), tuple(c * 0.8 * on for c in kind_color), 3.0, 0, 0, shadow=0)
    return g


def tree(sc, pos, kind="round", scale=1.0, seed=0, col=(0.05, 0.12, 0.05), dead=False):
    rnd = random.Random(seed)
    g = Group(sc, pos, rnd.random() * 6, scale)
    bark = (0.1, 0.07, 0.05)
    if dead:
        g.prim(T_CAP, (0, 2.0, 0), (0.18, 2.0), bark, spec=0.1)
        for k in range(6):
            ang = k * 1.1 + rnd.random()
            y = 2.2 + k * 0.5
            dx, dz = math.cos(ang) * 0.9, math.sin(ang) * 0.9
            g.prim(T_CAP, (dx * 0.5, y + 0.5, dz * 0.5), (0.06, 0.8), bark, rl=rot(ang, 0, 0.9), spec=0.1)
        return g
    if kind == "pine":
        g.prim(T_CYL, (0, 0.8, 0), (0.18, 0.8), bark)
        for k in range(4):
            g.prim(T_RCONE, (0, 1.3 + k * 1.2, 0), (1.5 - k * 0.3, 1.5, 0.15), col, spec=0.05)
    else:
        g.prim(T_CAP, (0, 1.6, 0), (0.22, 1.6), bark, spec=0.1)
        for dx, dy, dz, r in ((0, 4.2, 0, 1.5), (-1.0, 3.4, 0.3, 1.1), (1.0, 3.5, -0.2, 1.2), (0.2, 5.2, 0.3, 1.0)):
            g.prim(T_ELL, (dx, dy, dz), (r, r * 0.85, r), tuple(c * (0.8 + 0.4 * rnd.random()) for c in col), spec=0.05)
    return g


def house(sc, pos, yaw=0.0, scale=1.0, wall=(0.55, 0.5, 0.42), roof=(0.25, 0.12, 0.08), windows_lit=True, ruined=False):
    g = Group(sc, pos, yaw, scale)
    g.prim(T_BOX, (0, 1.6, 0), (3.2, 1.6, 2.6), wall, spec=0.05)
    for sgn in (-1, 1):
        g.prim(T_BOX, (sgn * 1.7, 3.55, 0), (2.1, 0.12, 3.0), roof, rl=rot(0, 0, sgn * -0.62), spec=0.1)
    g.prim(T_BOX, (0, 2.95, 0), (3.1, 0.35, 2.5), wall, spec=0.05)
    for x in (-1.6, 1.6):
        g.prim(T_BOX, (x, 1.9, -2.62), (0.5, 0.5, 0.05), (0.05, 0.05, 0.06), emis=(1.4, 0.95, 0.4) if windows_lit else (0, 0, 0))
    g.prim(T_BOX, (0, 1.0, -2.62), (0.5, 1.0, 0.06), (0.2, 0.1, 0.05), spec=0.2)
    g.prim(T_BOX, (0.0, 0.08, -3.4), (3.4, 0.08, 1.0), (0.3, 0.3, 0.3))
    return g


def ghost(sc, pos, t, yaw=0.0, scale=1.0, glow=(0.55, 0.75, 1.0), kid=False, alpha=0.62):
    g = Group(sc, pos, yaw, scale)
    g.pos[1] += 0.25 + math.sin(t * 2.2) * 0.12
    g.pos[0] += math.sin(t * 1.3) * 0.12
    body = (0.88, 0.92, 1.0)
    e = tuple(c * 0.55 for c in glow)
    g.prim(T_RCONE, (0, 0.0, 0), (0.62, 1.35, 0.36), body, emis=e, alpha=alpha, wave=0.06, spec=0.3)
    g.prim(T_ELL, (0, 1.62, 0), (0.4, 0.42, 0.38), body, emis=e, alpha=alpha)
    for sx in (-1, 1):
        sw = math.sin(t * 2.0 + sx) * 0.3
        g.prim(T_ELL, (sx * 0.4, 1.2, 0.0), (0.12, 0.12, 0.12), body, emis=e, alpha=alpha)
        limb(g, (sx * 0.4, 1.2, 0.0), 0.32, 0.3, 0.1, 0.085, body, body, a1=0.7 + sw, a2=0.5, roll=sx * 0.9, emis=e, alpha=alpha)
    if kid:
        for sx in (-1, 1):
            g.prim(T_ELL, (sx * 0.15, 1.68, -0.33), (0.07, 0.09, 0.04), (0.02, 0.02, 0.05))
            g.prim(T_ELL, (sx * 0.15, 1.7, -0.36), (0.025, 0.03, 0.02), (1, 1, 1), emis=(1, 1, 1))
            g.prim(T_ELL, (sx * 0.28, 1.55, -0.3), (0.07, 0.04, 0.03), (1.0, 0.5, 0.6), emis=(0.4, 0.15, 0.2))
        g.prim(T_ELL, (0, 1.5, -0.35), (0.07, 0.04, 0.03), (0.2, 0.05, 0.1))
    else:
        for sx in (-1, 1):
            g.prim(T_ELL, (sx * 0.15, 1.68, -0.34), (0.07, 0.12, 0.05), (0.0, 0.0, 0.02))
        g.prim(T_ELL, (0, 1.42, -0.36), (0.075, 0.13, 0.05), (0.0, 0.0, 0.02))
    g.light(0, (0, 1.3, -0.5), (0, 0, 0), tuple(c * 1.1 for c in glow), 2.2, 0, 0, shadow=0)
    return g


def doll(sc, pos, yaw=0.0, scale=1.0, t=0.0, tilt=0.0, creepy=True):
    g = Group(sc, pos, yaw, scale)
    dress = (0.4, 0.03, 0.05) if creepy else (0.95, 0.4, 0.6)
    porc = (0.9, 0.86, 0.8)
    hair = (0.02, 0.02, 0.02) if creepy else (0.35, 0.2, 0.08)
    g.prim(T_RCONE, (0, 0.18, 0), (0.28, 0.4, 0.1), dress, spec=0.3)
    g.prim(T_CYL, (0, 0.2, 0), (0.29, 0.03), (0.9, 0.9, 0.9), rnd=0.02)
    hg = Group(sc, g.pos + g.R @ (np.array([0, 0.66, 0]) * scale), 0, scale)
    hg.R = g.R @ rot(0, 0, tilt)
    hg.prim(T_ELL, (0, 0, 0), (0.19, 0.2, 0.18), porc, spec=0.9, shin=60)
    hg.prim(T_ELL, (0, 0.06, 0.03), (0.2, 0.17, 0.18), hair, spec=0.3)
    for sx in (-1, 1):
        hg.prim(T_ELL, (sx * 0.2, -0.02, 0.02), (0.07, 0.07, 0.07), hair)
        hg.prim(T_ELL, (sx * 0.075, 0.0, -0.165), (0.045, 0.06 if creepy else 0.05, 0.03), (0.0, 0.0, 0.0) if creepy else (0.1, 0.1, 0.3), spec=1.5, shin=120)
        hg.prim(T_ELL, (sx * 0.075 + 0.01, 0.02, -0.185), (0.012, 0.014, 0.01), (1, 1, 1), emis=(1.2, 1.2, 1.2))
        hg.prim(T_ELL, (sx * 0.11, -0.065, -0.145), (0.045, 0.028, 0.02), (0.85, 0.35, 0.35))
    hg.prim(T_ELL, (0, -0.09, -0.16), (0.04, 0.012, 0.02), (0.5, 0.05, 0.08))
    for sx in (-1, 1):
        limb(g, (sx * 0.2, 0.52, 0), 0.12, 0.1, 0.035, 0.032, porc, porc, a1=0.3 + math.sin(t * 3) * 0.05, a2=0.4, roll=sx * 0.5)
        limb(g, (sx * 0.09, 0.2, 0), 0.1, 0.08, 0.04, 0.035, porc, (0.9, 0.9, 0.9), a1=0.1, a2=0.0, roll=sx * 0.05)
    return g


def animal(sc, pos, species="rabbit", yaw=0.0, scale=1.0, t=0.0, hop=0.0, col=None, eyes_glow=False):
    g = Group(sc, pos, yaw, scale)
    ph = t * 6.0
    g.pos[1] += abs(math.sin(ph)) * 0.18 * hop
    light = (0.96, 0.96, 0.98)
    if species == "wolf": col = col or (0.32, 0.34, 0.4)
    elif species == "cat": col = col or (0.8, 0.45, 0.15)
    elif species == "dog": col = col or (0.55, 0.36, 0.18)
    else: col = col or (0.92, 0.92, 0.95)
    cream = (0.95, 0.88, 0.8)
    if species == "rabbit":
        g.prim(T_ELL, (0, 0.2, 0), (0.17, 0.18, 0.23), col, spec=0.2)
        g.prim(T_ELL, (0, 0.42, -0.1), (0.13, 0.12, 0.12), col, spec=0.2)
        for sx in (-1, 1):
            g.prim(T_CAP, (sx * 0.055, 0.68, -0.08), (0.035, 0.16), col, rl=rot(0, 0, sx * -0.15))
            g.prim(T_CAP, (sx * 0.055, 0.68, -0.105), (0.018, 0.13), (1.0, 0.65, 0.72), rl=rot(0, 0, sx * -0.15))
            g.prim(T_ELL, (sx * 0.05, 0.45, -0.2), (0.022, 0.03, 0.015), (0.02, 0.02, 0.03), spec=1.2, shin=100)
            g.prim(T_ELL, (sx * 0.08, 0.06, -0.12), (0.05, 0.04, 0.1), col)
        g.prim(T_ELL, (0, 0.2, 0.22), (0.065, 0.065, 0.065), (1, 1, 1))
        g.prim(T_ELL, (0, 0.4, -0.22), (0.02, 0.014, 0.012), (1.0, 0.5, 0.55))
    else:
        s = 1.0 if species != "wolf" else 1.5
        g.prim(T_ELL, (0, 0.28 * s, 0.05), (0.14 * s, 0.15 * s, 0.3 * s), col, spec=0.2)
        g.prim(T_ELL, (0, 0.42 * s, -0.28 * s), (0.11 * s, 0.11 * s, 0.12 * s), col, spec=0.2)
        g.prim(T_ELL, (0, 0.38 * s, -0.4 * s), (0.055 * s, 0.05 * s, 0.07 * s), cream if species != "wolf" else (0.25, 0.27, 0.32))
        g.prim(T_ELL, (0, 0.395 * s, -0.465 * s), (0.02 * s, 0.015 * s, 0.015 * s), (0.02, 0.02, 0.02), spec=1.5, shin=100)
        for sx in (-1, 1):
            tall = 0.12 if species in ("cat", "wolf") else 0.07
            g.prim(T_RCONE, (sx * 0.075 * s, 0.5 * s, -0.27 * s), (0.05 * s, tall * s, 0.005), col, rl=rot(0, 0, sx * -0.2))
            eye = (1.0, 0.8, 0.1) if (species == "wolf" or eyes_glow) else (0.02, 0.02, 0.02)
            g.prim(T_ELL, (sx * 0.055 * s, 0.44 * s, -0.37 * s), (0.02 * s, 0.025 * s, 0.015 * s), eye, spec=1.5, shin=100,
                   emis=(2.0, 1.4, 0.1) if (species == "wolf" or eyes_glow) else (0, 0, 0))
            for zz in (0.25, -0.15):
                g.prim(T_CAP, (sx * 0.08 * s, 0.1 * s, zz * s), (0.035 * s, 0.1 * s), col)
        g.prim(T_CAP, (0, 0.33 * s, 0.38 * s), (0.03 * s, 0.14 * s), col, rl=rot(0, 0.9, 0))
    return g


def eyes_pair(sc, pos, scale=1.0, glow=(2.5, 0.2, 0.1)):
    g = Group(sc, pos, 0, scale)
    for sx in (-1, 1):
        g.prim(T_ELL, (sx * 0.22, 0, 0), (0.08, 0.04, 0.03), (1, 0.2, 0.1), emis=glow)
    g.light(0, (0, 0, -0.3), (0, 0, 0), (0.6, 0.06, 0.03), 1.2, 0, 0, 0)
    return g


# ====================================================================== இணைந்த-மூட்டு (rig) மாடல்கள்
def limb(g, joint, L1, L2, r1, r2, col1, col2, a1=0.0, a2=0.0, roll=0.0, roll2=0.0, end=None, **kw):
    """தோள்/இடுப்பு மூட்டிலிருந்து தொங்கும் 2-பகுதி கை/கால். மூட்டுகளில் உருண்டை -> பிரியாது.
    a1: மேல்பகுதி முன்/பின் சுழற்சி, a2: முழங்கை/முழங்கால் வளைவு (முன்னுக்கு +), roll: பக்கவாட்டு. end=(size,color) முனை (கை/பாதம்)"""
    j = np.array(joint, float)
    R1 = rot(0, a1, roll)
    g.prim(T_CAP, tuple(j + R1 @ np.array([0, -L1 / 2, 0])), (r1, max(0.001, L1 / 2 - r1)), col1, rl=R1, **kw)
    el = j + R1 @ np.array([0, -L1, 0])
    R2 = R1 @ rot(0, a2, roll2)
    g.prim(T_CAP, tuple(el + R2 @ np.array([0, -L2 / 2, 0])), (r2, max(0.001, L2 / 2 - r2)), col2, rl=R2, **kw)
    g.prim(T_ELL, tuple(el), (r1 * 1.0, r1 * 1.0, r1 * 1.0), col1 if col1 == col2 else col2, **kw)
    tip = el + R2 @ np.array([0, -L2, 0])
    if end:
        size, col = end
        g.prim(T_ELL, tuple(tip + R2 @ np.array([0, size[1] * 0.3, -size[2] * 0.25])), size, col, rl=R2, **kw)
    return tip, R2


HUMAN = {
    "child": dict(hip=0.52, l1=0.25, l2=0.24, lr=0.052, th=0.40, sw=0.15, hw=0.085, hr=0.17, al1=0.17, al2=0.16, ar=0.042, tr=(0.14, 0.21, 0.1), neck=0.04),
    "adult": dict(hip=0.96, l1=0.46, l2=0.45, lr=0.065, th=0.56, sw=0.22, hw=0.11, hr=0.118, al1=0.29, al2=0.27, ar=0.048, tr=(0.21, 0.3, 0.12), neck=0.07),
}


def arm_pose(pose, sx, ph, t):
    """-> (pitch, roll, elbow, roll2)"""
    breath = math.sin(t * 2.0) * 0.03
    if pose in ("walk", "run"):
        amp = 0.65 if pose == "walk" else 1.0
        return (-sx * math.sin(ph) * amp, sx * 0.1, 0.35 if pose == "walk" else 1.1, 0)
    if pose == "wave" and sx > 0:
        return (0.1, sx * 2.55, 0.15, sx * math.sin(t * 9) * 0.55)
    if pose == "cheer":
        return (0.05 + math.sin(t * 8) * 0.1, sx * 2.7, 0.2, sx * math.sin(t * 10) * 0.2)
    if pose == "scared":
        return (0.9 + math.sin(t * 25) * 0.04, sx * 0.25, 1.9, sx * -0.25)
    if pose == "point" and sx > 0:
        return (1.5, sx * 0.1, 0.0, 0)
    if pose == "sad":
        return (0.05, sx * 0.08, 0.1, 0)
    if pose == "think" and sx > 0:
        return (1.0, sx * 0.1, 2.3, 0)
    return (breath, sx * 0.12, 0.18, 0)


# ====================================================================== யதார்த்த மனித மாடல் v2 (smooth-blend உடல்)
def _frame_y(d):
    d = np.array(d, float); d /= np.linalg.norm(d)
    up = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    x = np.cross(up, d); x /= np.linalg.norm(x); z = np.cross(x, d)
    return np.stack([x, d, z], axis=1)


def taper(g, p0, p1, r0, r1, col, **kw):
    """p0 (ஆரம் r0) -> p1 (ஆரம் r1) வட்டமுனை கூம்பு"""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    g.prim(T_RCONE, tuple(p0), (r0, max(L, 1e-3), r1), col, rl=_frame_y(p1 - p0), **kw)


def limb_t(g, joint, L1, L2, r, c1, c2, a1, a2, roll=0.0, roll2=0.0, grp1=2, grp2=1, mat1=2, mat2=1, k=0.04, spec=0.2):
    """தோள்/இடுப்பு -> முழங்கை -> மணிக்கட்டு. r=(மேல், நடு, கீழ்). இணைந்த tapered பகுதிகள்."""
    j = np.array(joint, float)
    R1 = rot(0, a1, roll)
    el = j + R1 @ np.array([0, -L1, 0])
    taper(g, j, el, r[0], r[1], c1, k=k, grp=grp1, mat=mat1, spec=spec)
    R2 = R1 @ rot(0, a2, roll2)
    wr = el + R2 @ np.array([0, -L2, 0])
    taper(g, el, wr, r[1], r[2], c2, k=k, grp=grp2, mat=mat2, spec=spec)
    return el, wr, R2


def hand_t(g, wr, R2, sx, s, skin, curl=0.35):
    """உள்ளங்கை + 4 விரல் + பெருவிரல் (s = அளவு)"""
    palm_c = wr + R2 @ np.array([0, -0.045 * s, 0])
    g.prim(T_ELL, tuple(palm_c), (0.032 * s, 0.046 * s, 0.016 * s), skin, rl=R2, k=0.012, grp=1, mat=1)
    for i, off in enumerate((-0.024, -0.008, 0.008, 0.024)):
        ln = (0.05 + 0.006 * (1 if i in (1, 2) else 0)) * s
        base = wr + R2 @ np.array([off * s * 1.0 * -sx, -0.085 * s, 0])
        c = curl * (1.0 + 0.1 * i)
        d = R2 @ np.array([-sx * math.sin(c), -math.cos(c), -0.15 * math.sin(c)])
        taper(g, base, base + d * ln, 0.0075 * s, 0.0062 * s, skin, k=0.01, grp=1, mat=1)
    d = R2 @ np.array([-sx * 0.55, -0.7, -0.5 - curl * 0.3])
    b = wr + R2 @ np.array([-sx * 0.026 * s, -0.04 * s, -0.004 * s])
    taper(g, b, b + d * 0.045 * s, 0.0105 * s, 0.0075 * s, skin, k=0.012, grp=1, mat=1)


def face_t(hg, rx, ry, rz, skin, hair, mood, talk, t, blink, gaze=(0.0, 0.0), female=False, kid=False, eye_col=(0.17, 0.09, 0.04), lip_col=None):
    """தெளிவான முகம்: கண்+இமை+புருவம்+மூக்கு+உதடு+வாய்+காது (எல்லாம் மென்மையா இணைந்தது)"""
    lip_col = lip_col or (0.62, 0.26, 0.26) if not female else (0.72, 0.2, 0.25)
    hg.prim(T_ELL, (0, 0, 0), (rx, ry, rz), skin, k=0.03, grp=1, mat=1, spec=0.25, shin=25)
    hg.prim(T_ELL, (0, -0.42 * ry, -0.22 * rz), (0.8 * rx, 0.5 * ry, 0.78 * rz), skin, k=0.04, grp=1, mat=1)             # தாடை
    hg.prim(T_ELL, (0, -0.74 * ry, -0.66 * rz), (0.3 * rx, 0.14 * ry, 0.3 * rz), skin, k=0.02, grp=1, mat=1)               # நாடி
    for sx in (-1, 1):
        hg.prim(T_ELL, (sx * 0.52 * rx, -0.26 * ry, -0.68 * rz), (0.34 * rx, 0.3 * ry, 0.3 * rz), skin, k=0.025, grp=1, mat=1)  # கன்னம்
        hg.prim(T_ELL, (sx * 1.0 * rx, -0.06 * ry, 0.06 * rz), (0.1 * rx, 0.2 * ry, 0.12 * rz), skin, k=0.03, grp=1, mat=1)    # காது
    # மூக்கு
    hg.prim(T_ELL, (0, 0.0 * ry, -0.98 * rz), (0.06 * rx, 0.2 * ry, 0.09 * rz), skin, k=0.01, grp=1, mat=1)
    hg.prim(T_ELL, (0, -0.16 * ry, -1.12 * rz), (0.11 * rx, 0.085 * ry, 0.12 * rz), skin, k=0.008, grp=1, mat=1)
    for sx in (-1, 1):
        hg.prim(T_ELL, (sx * 0.1 * rx, -0.2 * ry, -1.02 * rz), (0.06 * rx, 0.06 * ry, 0.07 * rz), skin, k=0.006, grp=1, mat=1)
        hg.prim(T_ELL, (sx * 0.045 * rx, -0.245 * ry, -1.12 * rz), (0.02 * rx, 0.014 * ry, 0.02 * rz), (0.12, 0.05, 0.04))
    # கண்கள்
    er = (0.34 if not kid else 0.38) * rx
    eo = {"scared": 1.3, "angry": 0.85, "sad": 0.8, "happy": 0.98, "neutral": 1.0}.get(mood, 1.0) * (0.05 if blink else 1.0)
    for sx in (-1, 1):
        ex, ey, ez = sx * 0.42 * rx, 0.12 * ry, -0.93 * rz
        hg.prim(T_ELL, (ex, ey, ez), (er, er, er * 0.95), (0.96, 0.95, 0.93), spec=0.9, shin=90)
        gx, gy = gaze
        ir = er * 0.58
        hg.prim(T_ELL, (ex + gx * er * 0.25, ey + gy * er * 0.25, ez - er * 0.62), (ir, ir, er * 0.3), eye_col, spec=0.6, shin=60)
        hg.prim(T_ELL, (ex + gx * er * 0.25, ey + gy * er * 0.25, ez - er * 0.86), (ir * 0.5, ir * 0.5, er * 0.15), (0.01, 0.01, 0.012))
        hg.prim(T_ELL, (ex + er * 0.25, ey + er * 0.3, ez - er * 0.97), (er * 0.1,) * 3, (1, 1, 1), emis=(1.4, 1.4, 1.4))
        lower = ey + er * (-1.0 + 1.75 * max(0.0, min(eo, 1.45)))
        hg.prim(T_ELL, (ex, lower + er * 0.42, ez), (er * 1.06, er * 0.46, er * 1.04), skin, k=0.006, grp=1, mat=1)        # மேல் இமை
        hg.prim(T_ELL, (ex, ey - er * 0.98, ez), (er * 1.05, er * 0.3, er * 1.0), skin, k=0.006, grp=1, mat=1)               # கீழ் இமை
        hg.prim(T_ELL, (ex, lower - er * 0.02, ez - er * 1.0), (er * 1.0, er * 0.05, er * 0.2), (0.03, 0.02, 0.02))                  # இமை முடி
        raise_ = {"scared": 1.6, "sad": 0.6, "happy": 0.4, "angry": -0.2}.get(mood, 0.2)
        tilt = {"angry": 0.38, "sad": -0.32, "scared": -0.3}.get(mood, 0.0)
        hg.prim(T_ELL, (ex, ey + er * (1.7 + raise_ * 0.8), ez - er * 0.5), (er * 1.2, er * 0.2, er * 0.3), hair, rl=rot(0, 0, sx * tilt), mat=6, k=0.02, grp=4)
    # வாய்
    op = ((0.5 + 0.5 * math.sin(t * 15)) * 0.55 + 0.1 if talk else 0.0)
    op = max(op, {"scared": 0.55, "angry": 0.05, "sad": 0.0}.get(mood, 0.0))
    sm = {"happy": 0.7, "neutral": 0.1, "scared": -0.15, "angry": -0.45, "sad": -0.65}.get(mood, 0.2)
    my = -0.46 * ry
    mz = -1.0 * rz
    hg.prim(T_ELL, (0, my + 0.045 * ry, mz - 0.03 * rz), (0.17 * rx, 0.022 * ry + 0.003, 0.05 * rz), lip_col, k=0.02, grp=6, mat=1, spec=0.5, shin=40)
    hg.prim(T_ELL, (0, my - 0.06 * ry - op * 0.17 * ry, mz - 0.02 * rz), (0.15 * rx, 0.032 * ry, 0.05 * rz), lip_col, k=0.02, grp=6, mat=1, spec=0.5, shin=40)
    if op > 0.05:
        hg.prim(T_ELL, (0, my - 0.03 * ry - op * 0.07 * ry, mz + 0.0 * rz), (0.15 * rx, 0.015 * ry + op * 0.1 * ry, 0.05 * rz), (0.18, 0.03, 0.04))
        hg.prim(T_ELL, (0, my + 0.0 * ry, mz - 0.01 * rz), (0.12 * rx, 0.022 * ry, 0.03 * rz), (0.95, 0.94, 0.9))
    for sx in (-1, 1):
        hg.prim(T_ELL, (sx * 0.22 * rx * (1 + 0.12 * sm), my + 0.04 * ry * sm - 0.01 * ry, mz + 0.01 * rz), (0.05 * rx, 0.035 * ry, 0.05 * rz), skin, k=0.006, grp=1, mat=1)
        hg.prim(T_ELL, (sx * 0.5 * rx, -0.24 * ry + 0.07 * ry * max(0, sm), -0.72 * rz), (0.3 * rx, 0.2 * ry, 0.26 * rz), (min(1, skin[0] * 1.05), skin[1] * 0.95, skin[2] * 0.95), k=0.04, grp=1, mat=1)


def hair_t(hg, rx, ry, rz, hair, kind="short", kid=False, female=False):
    hg.prim(T_ELL, (0, 0.3 * ry, 0.2 * rz), (1.07 * rx, 0.86 * ry, 0.96 * rz), hair, k=0.03, grp=4, mat=6, spec=0.45, shin=35)
    hg.prim(T_ELL, (0, 0.55 * ry, -0.1 * rz), (0.95 * rx, 0.5 * ry, 0.9 * rz), hair, k=0.03, grp=4, mat=6, spec=0.45, shin=35)
    if kind == "long" or female:
        hg.prim(T_ELL, (0, -0.55 * ry, 0.6 * rz), (0.98 * rx, 1.35 * ry, 0.5 * rz), hair, k=0.03, grp=4, mat=6, spec=0.45, shin=35)
        for sx in (-1, 1):
            hg.prim(T_ELL, (sx * 0.98 * rx, -0.35 * ry, 0.1 * rz), (0.16 * rx, 0.85 * ry, 0.3 * rz), hair, k=0.03, grp=4, mat=6)
    if kid or kind == "fringe":
        hg.prim(T_ELL, (0, 0.52 * ry, -0.76 * rz), (0.82 * rx, 0.2 * ry, 0.22 * rz), hair, k=0.03, grp=4, mat=6, spec=0.45)
    if kind == "bald": pass


def human(sc, pos, yaw=0.0, scale=1.0, t=0.0, kind="child", pose="idle", talk=False, shirt=(0.8, 0.15, 0.12), pants=(0.12, 0.15, 0.4),
          skin=(0.9, 0.62, 0.45), hair=(0.05, 0.03, 0.02), skirt=False, coat=False, mood="happy", long_hair=False, sleeves="short", old=False, gaze=(0.0, 0.0)):
    ad = kind == "adult"
    D = dict(hip=0.93, l1=0.45, l2=0.43, th=0.52, sw=0.2, hw=0.095, rx=0.078, ry=0.108, rz=0.092, al1=0.3, al2=0.27, ar=0.044, neck=0.07, trz=0.105, tw=0.9, hs=1.0) if ad else \
        dict(hip=0.6, l1=0.29, l2=0.27, th=0.37, sw=0.135, hw=0.07, rx=0.07, ry=0.093, rz=0.082, al1=0.2, al2=0.18, ar=0.032, neck=0.045, trz=0.08, tw=0.85, hs=0.72)
    g = Group(sc, pos, yaw, scale)
    moving = pose in ("walk", "run")
    ph = t * (10.0 if pose == "walk" else 14.0)
    bob = abs(math.sin(ph)) * (0.025 if pose == "walk" else 0.06) if moving else (abs(math.sin(t * 8)) * 0.07 if pose == "cheer" else math.sin(t * 2.0) * 0.004)
    crouch = 0.04 if pose == "scared" else 0.0
    hipy = D["hip"] + bob - crouch
    pc = (0.05, 0.05, 0.07) if coat else pants
    sh_col = (0.04, 0.04, 0.055) if coat else shirt
    shoe = (0.92, 0.92, 0.95) if not ad else (0.05, 0.04, 0.04)
    lr = 0.058 if ad else 0.042
    # கால்கள்
    for sx in (-1, 1):
        if moving:
            s_ = math.sin(ph + (0 if sx < 0 else math.pi)); c_ = math.cos(ph + (0 if sx < 0 else math.pi))
            amp = 0.75 if pose == "walk" else 1.05
            a1, a2 = s_ * amp, -(max(0.0, c_) * (1.0 if pose == "walk" else 1.6))
        elif pose == "scared": a1, a2 = 0.12 * sx * math.sin(t * 22), -0.12
        else: a1, a2 = 0, 0
        j = (sx * D["hw"], hipy, 0)
        R1 = rot(0, a1, sx * 0.03)
        kn = np.array(j) + R1 @ np.array([0, -D["l1"], 0])
        taper(g, j, kn, lr * 1.35, lr * 0.95, pc, k=0.05, grp=3, mat=2, spec=0.12)
        R2 = R1 @ rot(0, a2, 0)
        an = kn + R2 @ np.array([0, -D["l2"], 0])
        taper(g, kn, an, lr * 0.95, lr * 0.68, pc, k=0.05, grp=3, mat=2, spec=0.12)
        fl = 0.2 if ad else 0.15
        taper(g, an + R2 @ np.array([0, -0.0, 0.0]), an + R2 @ np.array([0, -0.035, -fl]), lr * 0.78, lr * 0.62, shoe, spec=0.5, shin=40, k=0.02, grp=5)
    # மேல் உடல்
    lean = {"scared": -0.16, "sad": 0.14, "run": 0.2, "walk": 0.05, "cheer": -0.05}.get(pose, 0.0)
    ug = Group(sc, g.pos + g.R @ (np.array([0, hipy, 0]) * scale), 0, scale)
    ug.R = g.R @ rot(math.sin(ph) * 0.1 if moving else 0.0, -lean, 0.0)
    th, sw, tz = D["th"], D["sw"], D["trz"]
    ug.prim(T_ELL, (0, 0.02, 0), (D["hw"] * 1.7, 0.1 if ad else 0.075, tz * 0.95), pc, k=0.06, grp=3, mat=2)
    ug.prim(T_ELL, (0, th * 0.42, 0), (sw * 0.8, th * 0.3, tz * 0.88), sh_col, k=0.07, grp=2, mat=2, spec=0.12)
    ug.prim(T_ELL, (0, th * 0.76, 0.004), (sw * 0.96, th * 0.27, tz), sh_col, k=0.07, grp=2, mat=2, spec=0.12)
    if skirt or coat:
        hh = (0.52 if coat else 0.4) if ad else 0.26
        taper(ug, (0, 0.03, 0), (0, -hh, 0), D["hw"] * 1.55, D["hw"] * (2.05 if ad else 1.95), sh_col, k=0.04, grp=2, mat=2, spec=0.12)
    taper(ug, (0, th * 0.9, 0), (0, th + D["neck"] + D["ry"] * 0.2, 0.0), D["ar"] * 1.15, D["ar"] * 1.0, skin, k=0.05, grp=1, mat=1)
    # கைகள்
    long_sl = sleeves == "long" or coat
    for sx in (-1, 1):
        p, r, e, r2 = arm_pose(pose, sx, ph, t)
        sh = (sx * sw, th * 0.92, 0)
        ug.prim(T_ELL, sh, (D["ar"] * 1.25,) * 3, sh_col, k=0.05, grp=2, mat=2)
        el, wr, R2 = limb_t(ug, sh, D["al1"], D["al2"], (D["ar"] * 1.3, D["ar"] * 1.0, D["ar"] * 0.78), sh_col, sh_col if long_sl else skin, p, e, roll=r, roll2=r2,
                            grp2=2 if long_sl else 1, mat2=2 if long_sl else 1)
        curl = {"scared": 1.0, "cheer": 0.2, "wave": 0.12, "point": 0.2}.get(pose, 0.35)
        hand_t(ug, wr, R2, sx, D["hs"] * 1.25 / 1.0, skin, curl)
    # தலை
    hy = th + D["neck"] + D["ry"] * 0.82
    tilt = {"sad": 0.3, "scared": -0.1, "think": -0.1}.get(pose, 0.0)
    hg = Group(sc, ug.pos + ug.R @ (np.array([0, hy, 0.01]) * scale), 0, scale)
    hg.R = ug.R @ rot(math.sin(t * 1.3) * 0.12 + (math.sin(t * 7) * 0.08 if talk else 0), tilt + (math.sin(t * 9) * 0.05 if talk else 0), 0)
    blink = (t % 3.4) < 0.11
    face_t(hg, D["rx"], D["ry"], D["rz"], skin, hair, mood, talk, t, blink, gaze, female=long_hair or skirt, kid=not ad)
    hair_t(hg, D["rx"], D["ry"], D["rz"], hair, "long" if long_hair else ("fringe" if not ad else "short"), kid=not ad, female=long_hair)
    return g


def child(sc, pos, yaw=0.0, scale=1.0, t=0.0, walk=0.0, shirt=(0.8, 0.15, 0.12), skin=(0.9, 0.62, 0.45), hair=(0.05, 0.03, 0.02), pose=None, talk=False, **kw):
    return human(sc, pos, yaw, scale, t, "child", pose or ("walk" if walk else "idle"), talk, shirt, (0.12, 0.15, 0.4), skin, hair, **kw)


def person_dark(sc, pos, yaw=0.0, scale=1.0, t=0.0, walk=0.0, pose=None, talk=False, **kw):
    return human(sc, pos, yaw, scale * 0.95, t, "adult", pose or ("walk" if walk else "idle"), talk, (0.1, 0.1, 0.12), (0.05, 0.05, 0.07),
                 (0.6, 0.42, 0.32), (0.02, 0.02, 0.02), coat=True, **kw)


def teddy(sc, pos, yaw=0.0, scale=1.0, t=0.0, wave_arm=0.0, col=(0.5, 0.3, 0.14), pose=None, talk=False):
    pose = pose or ("wave" if wave_arm else "idle")
    g = Group(sc, pos, yaw, scale)
    cream = (0.85, 0.7, 0.5)
    ph = t * 9.0
    bob = abs(math.sin(ph)) * 0.04 if pose == "walk" else (abs(math.sin(t * 8)) * 0.08 if pose == "cheer" else 0.0)
    g.pos[1] += bob
    g.prim(T_ELL, (0, 0.3, 0), (0.22, 0.26, 0.19), col, spec=0.15, shin=15)
    g.prim(T_ELL, (0, 0.29, -0.12), (0.15, 0.19, 0.1), cream, spec=0.1)
    hg = Group(sc, g.pos + g.R @ (np.array([0, 0.66, 0]) * scale), 0, scale)
    hg.R = g.R @ rot(math.sin(t * 1.4) * 0.12 + (math.sin(t * 7) * 0.1 if talk else 0), math.sin(t * 7) * 0.05 if talk else 0, 0)
    hg.prim(T_ELL, (0, 0, 0), (0.2, 0.18, 0.18), col, spec=0.15, shin=15)
    hg.prim(T_ELL, (0, -0.04, -0.14), (0.09, 0.07, 0.07), cream)
    hg.prim(T_ELL, (0, -0.01, -0.2), (0.032, 0.024, 0.02), (0.02, 0.01, 0.01), spec=1.2, shin=80)
    for sx in (-1, 1):
        hg.prim(T_ELL, (sx * 0.15, 0.16, 0.0), (0.07, 0.07, 0.04), col)
        hg.prim(T_ELL, (sx * 0.15, 0.16, -0.025), (0.04, 0.04, 0.02), cream)
        hg.prim(T_ELL, (sx * 0.075, 0.04, -0.165), (0.03, 0.036, 0.02), (0.01, 0.01, 0.01), spec=1.5, shin=100)
        hg.prim(T_ELL, (sx * 0.075 + 0.01, 0.055, -0.18), (0.01,) * 3, (1, 1, 1), emis=(1, 1, 1))
    g.prim(T_ELL, (0.045, 0.5, -0.12), (0.045, 0.03, 0.03), (0.75, 0.06, 0.06), spec=0.5)
    g.prim(T_ELL, (-0.045, 0.5, -0.12), (0.045, 0.03, 0.03), (0.75, 0.06, 0.06), spec=0.5)
    for sx in (-1, 1):
        p, r, e, r2 = arm_pose(pose, sx, ph, t)
        limb(g, (sx * 0.18, 0.44, 0), 0.15, 0.13, 0.065, 0.06, col, col, a1=p, a2=e, roll=r + sx * 0.25 if pose in ("idle",) else r, roll2=r2, end=((0.062, 0.062, 0.062), cream))
        s = math.sin(ph + (0 if sx < 0 else math.pi)) if pose == "walk" else 0.0
        limb(g, (sx * 0.11, 0.14, 0), 0.08, 0.06, 0.085, 0.07, col, col, a1=s * 0.7 + (1.3 if pose != "walk" else 0), a2=0, roll=sx * 0.12, end=((0.07, 0.04, 0.09), cream))
    return g


# ====================================================================== சூழல்கள்
def _ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)


ENVS = {
    # name: dict(sky_top, sky_hor, amb_sky, amb_gnd, fog, fog_d, moon_dir, moon_col, moon_size, stars, floor_style, floorA, floorB, refl, expo)
    "road_night": dict(top=(0.004, 0.006, 0.022), hor=(0.03, 0.036, 0.08), amb=(0.022, 0.028, 0.06), gnd=(0.008, 0.008, 0.012), fog=(0.026, 0.032, 0.06),
                       fd=0.013, moon=(-0.22, 0.36, 1.0), moonc=(0.55, 0.65, 0.95), msz=0.9993, stars=1, style=0, fa=(0.05, 0.05, 0.06),
                       fb=(0.015, 0.03, 0.015), refl=0.4, expo=1.0, con=1.45, hills=1.0, hillc=(0.012, 0.016, 0.03)),
    "village_day": dict(top=(0.22, 0.45, 0.9), hor=(0.75, 0.85, 0.95), amb=(0.45, 0.55, 0.7), gnd=(0.2, 0.2, 0.15), fog=(0.7, 0.8, 0.9),
                        fd=0.008, moon=(0.4, 0.75, 0.6), moonc=(1.9, 1.75, 1.45), msz=0.9992, stars=0, style=1, fa=(0.13, 0.4, 0.1),
                        fb=(0.1, 0.3, 0.08), refl=0.0, expo=1.0, clouds=0.55, hills=1.0, hillc=(0.38, 0.5, 0.55)),
    "forest_day": dict(top=(0.25, 0.5, 0.85), hor=(0.65, 0.8, 0.85), amb=(0.4, 0.55, 0.5), gnd=(0.12, 0.2, 0.1), fog=(0.6, 0.75, 0.7),
                       fd=0.016, moon=(0.3, 0.8, 0.5), moonc=(1.7, 1.6, 1.2), msz=0.9994, stars=0, style=1, fa=(0.1, 0.34, 0.08),
                       fb=(0.1, 0.3, 0.08), refl=0.0, expo=1.0, clouds=0.4, hills=0.8, hillc=(0.3, 0.45, 0.42)),
    "bedroom_night": dict(top=(0.02, 0.03, 0.08), hor=(0.04, 0.05, 0.1), amb=(0.1, 0.1, 0.16), gnd=(0.06, 0.04, 0.03), fog=(0.04, 0.04, 0.07),
                          fd=0.004, moon=(0.5, 0.6, 0.6), moonc=(0.2, 0.28, 0.5), msz=0, stars=0, style=2, fa=(0.45, 0.28, 0.14),
                          fb=(0.3, 0.2, 0.1), refl=0.1, expo=1.35),
    "haunted_house": dict(top=(0.015, 0.02, 0.05), hor=(0.08, 0.09, 0.14), amb=(0.04, 0.05, 0.09), gnd=(0.01, 0.01, 0.01), fog=(0.07, 0.08, 0.12),
                          fd=0.03, moon=(0.3, 0.5, 1.0), moonc=(0.5, 0.6, 0.9), msz=0.9992, stars=1, style=1, fa=(0.03, 0.06, 0.03),
                          fb=(0.03, 0.05, 0.03), refl=0.0, expo=1.1, con=1.4),
}
ENV_ALIASES = {"road": "road_night", "highway": "road_night", "night": "road_night", "village": "village_day", "playground": "village_day",
               "school": "village_day", "forest": "forest_day", "bedroom": "bedroom_night", "room": "bedroom_night",
               "house": "haunted_house", "haunted": "haunted_house", "graveyard": "haunted_house"}

LAMP_SLOTS = [(-4.6, 12), (4.6, 20), (-4.6, 30), (4.6, 40), (-4.6, 52), (4.6, 64)]


def build_env(sc, name, seed=0, lamp_on=None):
    """நிலையான பொருட்கள் (மரம், வீடு, விளக்கு). lamp_on: list[float] ஒவ்வொரு விளக்கின் ஒளி அளவு"""
    name = ENV_ALIASES.get(name, name)
    if name not in ENVS: name = "road_night"
    rnd = random.Random(seed + 11)
    if name == "road_night":
        for i, (x, z) in enumerate(LAMP_SLOTS):
            lamp(sc, (x, 0, z), 0.0 if x < 0 else math.pi, on=(lamp_on[i] if lamp_on else 1.0))
        for k in range(14):
            side = -1 if k % 2 else 1
            tree(sc, (side * rnd.uniform(8, 16), 0, 6 + k * 7 + rnd.uniform(-2, 2)), "round", rnd.uniform(1.1, 1.8), k, col=(0.02, 0.06, 0.03), dead=(k % 5 == 0))
        house(sc, (-14, 0, 38), -math.pi / 2, 1.2, windows_lit=True)
        house(sc, (15, 0, 58), math.pi / 2, 1.3, windows_lit=False)
        sc.add(T_ELL, (0, -6, 150), (170, 28, 30), (0.01, 0.015, 0.02), np.eye(3), 0, 0, 1, 0, (0, 0, 0), 1, 0)
    elif name in ("village_day", "forest_day"):
        n = 16 if name == "forest_day" else 9
        for k in range(n):
            side = -1 if k % 2 else 1
            tree(sc, (side * rnd.uniform(4.5, 12), 0, 5 + k * (3 if name == "forest_day" else 5.5) + rnd.uniform(-1.5, 1.5)),
                 "pine" if (name == "forest_day" and k % 3 == 0) else "round", rnd.uniform(0.9, 1.5), k,
                 col=(0.1, 0.36, 0.1) if name == "village_day" else (0.06, 0.28, 0.08))
        if name == "village_day":
            house(sc, (-9, 0, 20), -math.pi / 2, 1.0, windows_lit=False)
            house(sc, (10, 0, 34), math.pi / 2, 1.1, wall=(0.7, 0.45, 0.3), windows_lit=False)
            sc.add(T_ELL, (0, -20, 150), (200, 30, 30), (0.18, 0.4, 0.2), np.eye(3), 0, 0, 1, 0, (0, 0, 0), 1, 0)
    elif name == "bedroom_night":
        wall = (0.32, 0.3, 0.42)
        sc.add(T_BOX, (0, 2, 9), (7, 2.5, 0.1), wall, np.eye(3), 0, 0.05, 20, 0, (0, 0, 0), 1, 0)
        sc.add(T_BOX, (-5.2, 2, 5), (0.1, 2.5, 6), wall, np.eye(3), 0, 0.05, 20, 0, (0, 0, 0), 1, 0)
        sc.add(T_BOX, (5.2, 2, 5), (0.1, 2.5, 6), wall, np.eye(3), 0, 0.05, 20, 0, (0, 0, 0), 1, 0)
        sc.add(T_BOX, (0, 4.6, 5), (7, 0.1, 6), (0.28, 0.27, 0.36), np.eye(3), 0, 0.05, 20, 0, (0, 0, 0), 1, 0)
        sc.add(T_BOX, (-2.6, 2.2, 8.85), (0.9, 1.0, 0.04), (0.05, 0.08, 0.2), np.eye(3), 0, 1.0, 60, 0.2, (0.15, 0.22, 0.55), 1, 0)     # ஜன்னல் நிலவொளி
        sc.add(T_BOX, (3.4, 0.45, 7.2), (1.2, 0.45, 1.6), (0.7, 0.25, 0.25), np.eye(3), 0.1, 0.2, 20, 0, (0, 0, 0), 1, 0)        # படுக்கை
        sc.add(T_BOX, (3.4, 0.95, 6.0), (1.1, 0.2, 0.3), (0.9, 0.9, 0.95), np.eye(3), 0.1, 0.2, 20, 0, (0, 0, 0), 1, 0)
        sc.add(T_BOX, (-3.7, 0.3, 4.5), (0.5, 0.3, 0.5), (0.35, 0.2, 0.1), np.eye(3), 0.05, 0.2, 20, 0, (0, 0, 0), 1, 0)          # மேசை
        sc.add(T_ELL, (-3.7, 0.9, 4.5), (0.14, 0.2, 0.14), (1.0, 0.85, 0.5), np.eye(3), 0, 0.2, 20, 0, (2.2, 1.5, 0.6), 0.9, 0)     # விளக்கு
        sc.lights.append([0, -3.7, 1.1, 4.5, 0, 0, 0, 2.6, 1.9, 0.9, 2.6, 0, 0, 1, 0, 0])
        sc.lights.append([0, -2.6, 2.3, 8.0, 0, 0, 0, 0.3, 0.45, 1.0, 3.5, 0, 0, 0, 0, 0])
    elif name == "haunted_house":
        house(sc, (0, 0, 24), 0, 2.2, wall=(0.18, 0.18, 0.2), roof=(0.06, 0.05, 0.06), windows_lit=True)
        for k in range(12):
            side = -1 if k % 2 else 1
            tree(sc, (side * rnd.uniform(6, 14), 0, 8 + k * 4), "round", rnd.uniform(1.0, 1.6), k, dead=True)
        for k in range(8):
            sc.add(T_BOX, ((-1) ** k * rnd.uniform(3, 9), 0.5, 10 + k * 2.2), (0.35, 0.5, 0.08), (0.15, 0.15, 0.17), rot(rnd.uniform(-0.2, 0.2)), 0.12, 0.1, 10, 0, (0, 0, 0), 1, 0)
    return name


def make_env_array(name, time, extra=None):
    name = ENV_ALIASES.get(name, name)
    e = ENVS.get(name, ENVS["road_night"])
    f = np.zeros(64, np.float32)
    f[0:3], f[3:6], f[6:9], f[9:12], f[12:15] = e["top"], e["hor"], e["amb"], e["gnd"], e["fog"]
    f[15] = e["fd"]
    f[16:19] = e["moon"]; f[19:22] = e["moonc"]; f[22] = e["msz"]; f[23] = e["stars"]; f[24] = e["style"]; f[25] = 3.6
    f[26:29] = e["fa"]; f[29:32] = e["fb"]; f[32] = e["refl"]; f[33] = time; f[34] = e["expo"]; f[35] = e.get("con", 1.0)
    f[36] = e.get("clouds", 0.0); f[37] = e.get("hills", 0.0); f[38:41] = e.get("hillc", (0.2, 0.3, 0.3))
    return f


def fill_light(name):
    """கேமரா பக்க முக ஒளி (முகம் தெளிவா தெரிய) — நிழல் இல்லாத directional"""
    name = ENV_ALIASES.get(name, name)
    col = {"village_day": (0.62, 0.56, 0.48), "forest_day": (0.5, 0.5, 0.42), "road_night": (0.13, 0.16, 0.26), "bedroom_night": (0.32, 0.26, 0.22),
           "haunted_house": (0.1, 0.13, 0.2)}.get(name, (0.3, 0.3, 0.3))
    d = np.array([0.25, -0.35, 1.0]); d /= np.linalg.norm(d)
    return [2, 0, 0, 0, *d, *col, 0, 0, 0, 0, 0, 0]


def moon_light(name, flash=0.0):
    name = ENV_ALIASES.get(name, name)
    e = ENVS.get(name, ENVS["road_night"])
    d = np.array(e["moon"], float); d = d / np.linalg.norm(d)
    col = np.array(e["moonc"], float) * (0.55 if name in ("road_night", "haunted_house") else 0.9) * (1 + flash * 6)
    if name == "bedroom_night": col = col * 0.0
    return [2, 0, 0, 0, *(-d), *col, 0, 0, 0, 1 if name != "bedroom_night" else 0, 0, 0]


def camera_arrays(pos, target, tany, roll=0.0):
    pos, target = np.array(pos, float), np.array(target, float)
    f = target - pos; f /= np.linalg.norm(f)
    r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r)
    u = np.cross(f, r)
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        r, u = r * c + u * s, u * c - r * s
    return np.array([*pos, *r, *u, *f, tany, 0, 0, 0], np.float32)


def call_render(sc, env_arr, cam, W, H):
    P = np.ascontiguousarray(np.array(sc.P, np.float32).reshape(-1, 32))
    L = np.ascontiguousarray(np.array(sc.lights, np.float32).reshape(-1, 16))
    out = np.zeros((H, W, 3), np.float32)
    fp = ctypes.POINTER(ctypes.c_float)
    lib().render(P.ctypes.data_as(fp), len(P), L.ctypes.data_as(fp), len(L), env_arr.ctypes.data_as(fp),
                 cam.ctypes.data_as(fp), W, H, out.ctypes.data_as(fp))
    return out


def tonemap(hdr, expo, bloom=True, con=1.0):
    x = 1.0 - np.exp(-hdr * expo)
    x = np.power(np.power(np.clip(x, 0, 1), 1 / 2.2), con)
    img = (x * 255).astype(np.uint8)
    if bloom:
        small = cv2.resize(hdr * expo, (hdr.shape[1] // 3, hdr.shape[0] // 3), interpolation=cv2.INTER_AREA)
        b = np.clip(small - 1.1, 0, None)
        b = cv2.GaussianBlur(b, (0, 0), 5)
        b = cv2.resize(b, (hdr.shape[1], hdr.shape[0]), interpolation=cv2.INTER_LINEAR)
        img = np.clip(img.astype(np.float32) + np.power(np.clip(b * 0.55, 0, 1), 1 / 2.2) * 255, 0, 255).astype(np.uint8)
    return img
