"""கதாபாத்திரங்கள்: மென்மையான 3D பொம்மை பாணி (சொந்த வடிவமைப்பு). மனிதர், பேசும் விலங்குகள், பேய், பொம்மை, டெடி.
Z மேல், முகம் -Y. ஒவ்வொரு frame-க்கும் pose() கை கால், கண், வாய் எல்லாத்தையும் நகர்த்தும்."""
import math, random
import numpy as np
from .core import *
from .core import _cache
from .evolve import P as PT
import bpy

SKIN = {"child": "#c98a5e", "girl": "#cf9266", "adult": "#b57647", "woman": "#c4855a", "grandma": "#b98059", "grandpa": "#a96f45"}
FUR = {"rabbit": ("#f3ede4", "#f7b9c0"), "cat": ("#f0a04a", "#fff1de"), "dog": ("#b98550", "#f7ead6"), "wolf": ("#6d7683", "#d9dee4"), "bear": ("#a8683a", "#e9c79a"), "monkey": ("#7a4a2a", "#e8bf94"),
       "elephant": ("#93a4b8", "#c9d3de"), "lion": ("#e9ac4e", "#fbe6bd"), "cow": ("#f6f1ea", "#f3b6a8"), "goat": ("#e8dccb", "#fff6ea"), "crow": ("#25272e", "#3a3d47"), "parrot": ("#3fbf4a", "#c9f07a"), "hen": ("#fff3e2", "#ffe2c0"),
       "fox": ("#e8702a", "#fff1e2"), "mouse": ("#a9aab4", "#f3c3c6"), "squirrel": ("#a8683a", "#f4dcb8"), "tortoise": ("#7fb24a", "#d8e6a0"), "tiger": ("#f08a24", "#fff1de"), "teddy": ("#b0713c", "#ecca9c")}
BIRDS = ("crow", "parrot", "hen")


def skin(c): return mat("skin" + c, c, 0.48, sss=0.25, sss_r=(1.0, 0.35, 0.18), coat=0.05)
def cloth(c, k=1): return mat("cloth" + c, c, 0.82, sheen=0.4, bump=0.25, bscale=220)
def fur(c): return mat("fur" + c, c, 0.85, sheen=0.7, bump=0.7, bscale=70, vary=0.12, vscale=8)
def shade(c, k):
    c = c.lstrip("#"); return "#" + "".join("%02x" % max(0, min(255, int(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


class Limb:
    """இரண்டு எலும்பு + மென்மையான வளைவு; ஒவ்வொரு frame-ம் vertices மாறும்"""
    K, N = 26, 16

    def __init__(self, parent, L1, L2, r, mats, split=0.4, flare=1.25):
        self.L1, self.L2 = L1, L2; self.R = np.interp(np.linspace(0, 1, self.K), np.linspace(0, 1, len(r)), r); s = int(self.K * split); self.o = []
        for a, b, m, k in ((0, s + 1, mats[0], flare), (max(0, s - 1), self.K, mats[1], 1.0)):
            if b - a < 2: continue
            o = tube([(0, 0, i * 0.01) for i in range(b - a)], 0.01, m, self.N, parent=parent, raw=True); self.o.append((o, a, b, k))
        self.q = np.arange(self.N) * TAU / self.N

    def set(self, A, B, hint):
        A, B, h = [np.array(x, float) for x in (A, B, hint)]; d = B - A; L = np.linalg.norm(d); m = self.L1 + self.L2
        if L > m * 0.998: B = A + d / L * m * 0.998; d = B - A; L = m * 0.998
        u = d / (L + 1e-9); x = (self.L1 ** 2 - self.L2 ** 2 + L * L) / (2 * L + 1e-9); hh = math.sqrt(max(self.L1 ** 2 - x * x, 0)); h = h - u * h.dot(u); h /= np.linalg.norm(h) + 1e-9; E = A + u * x + h * hh
        t = np.linspace(0, 1, self.K)[:, None]; f = self.L1 / m; w = 0.16                          # முட்டியில் வட்டமான வளைவு
        lin = np.where(t < f, A + (E - A) * t / f, E + (B - E) * (t - f) / (1 - f)); P0, P1 = A + (E - A) * (f - w) / f, E + (B - E) * w / (1 - f); s = np.clip((t - f + w) / (2 * w), 0, 1); bz = (1 - s) ** 2 * P0 + 2 * s * (1 - s) * E + s * s * P1; P_ = np.where(abs(t - f) < w, bz, lin)
        T = np.gradient(P_, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; nrm = np.cross(u, h); nrm /= np.linalg.norm(nrm) + 1e-9; b = np.cross(T, nrm); b /= np.linalg.norm(b, axis=1)[:, None] + 1e-9
        ring = nrm[None, None] * np.cos(self.q)[None, :, None] + b[:, None] * np.sin(self.q)[None, :, None]
        for o, a, e, k in self.o:
            r = self.R[a:e] * np.linspace(1, k, e - a) if k != 1 else self.R[a:e]; o.data.vertices.foreach_set("co", (P_[a:e, None] + r[:, None, None] * ring[a:e]).astype(np.float32).ravel()); o.data.update()
        return B, T[-1]


class Char:
    def __init__(self, kind="child", color="#e8452c", species=None, seed=0, mood="happy"):
        self.kind, self.sp = kind, species; R = random.Random(seed); self.ph = R.random() * 6; self.root = empty(); an = bool(species) and kind not in ("doll", "ghost"); self.an = an; bird = species in BIRDS; self.bird = bird
        big = kind in ("adult", "woman", "grandma", "grandpa"); self.fem = kind in ("girl", "woman", "grandma", "doll")
        self.leg, self.tor, self.hr = (0.55, 0.50, 0.205) if big else (0.27, 0.32, 0.235)
        if kind == "grandma" or kind == "grandpa": self.leg = 0.50
        if an: self.leg, self.tor, self.hr = 0.22, 0.34, 0.245
        if species in ("elephant", "bear"): self.tor = 0.40
        self.arm = 0.46 if big else 0.31; self.foot = 0.055; hr = self.hr; self.w = w = (0.17 if big else 0.145) * (1.2 if species in ("elephant", "bear", "teddy", "hen") else 1)
        if an: fc, bc = FUR.get(species, FUR["dog"]); sk = fur(fc); belly = fur(bc); self.skc = fc
        else: self.skc = SKIN.get(kind, "#c98a5e") if kind not in ("doll", "ghost") else ("#f6e6dc" if kind == "doll" else "#dfe6ee"); sk = skin(self.skc); belly = sk
        self.sk = sk; top = cloth(color if kind != "ghost" else "#f1f4f8"); self.body = empty(parent=self.root); H = self.leg + self.foot
        # ---- உடல்
        tz = self.tor; gown = kind in ("ghost",); dress = self.fem and kind != "grandma" and not an
        if an: slathe([(0.0, -0.03), (w * 0.95, 0.03), (w * 1.12, tz * 0.35), (w * 0.8, tz * 0.8), (w * 0.4, tz + 0.02), (0, tz + 0.03)], sk, 48, parent=self.body).scale = (1, 0.86, 1); self._belly(belly, w, tz)
        else: slathe([(0.0, -0.02), (w * 0.88, 0.0), (w * 0.95, tz * 0.25), (w * 0.96, tz * 0.65), (w * 0.62, tz * 0.95), (0.055, tz + 0.03), (0.0, tz + 0.035)], top, 48, parent=self.body).scale = (1, 0.74, 1); cyl(0.05 if not big else 0.055, 0.12, (0, 0, tz + 0.04), sk, parent=self.body)
        lc = None
        if an and species not in ("tortoise",) + BIRDS: v = slathe([(w * 1.0, tz * 0.30), (w * 1.16, tz * 0.36), (w * 0.94, tz * 0.72), (w * 0.62, tz * 0.93), (w * 0.52, tz * 0.95)], top, 48, parent=self.body); v.scale = (1.02, 0.9, 1)      # சட்டை
        if species == "tortoise": sdf_obj(s_ell((0, 0.09, tz * 0.5), (w * 1.35, 0.13, tz * 0.62)), 0.012, mat("shell", "#7a5a2a", 0.4, coat=0.4, kind="voronoi", vary=0.5, vscale=9, bump=0.8, bscale=9), parent=self.body)
        if dress:
            slathe([(w * 0.86, tz * 0.35), (w * 1.0, tz * 0.1), (w * 1.35, -self.leg * 0.35), (w * 1.62, -self.leg * (0.62 if not big else 0.93)), (w * 1.55, -self.leg * (0.62 if not big else 0.93)), (w * 1.2, -self.leg * 0.3)], top if kind != "girl" else cloth(shade(color, 0.72)), 64, parent=self.body).scale = (1, 0.88, 1)
            z = -self.leg * (0.60 if not big else 0.90); lathe([(w * 1.60, z), (w * 1.635, z), (w * 1.60, z + 0.028), (w * 1.565, z + 0.028)], mat("zari", "#e2b13c", 0.35, 0.7), 64, parent=self.body).scale = (1, 0.88, 1)
        if kind in ("woman", "grandma"):                                                      # சேலை
            sc = cloth(color if kind == "woman" else "#e9e2d3"); slathe([(w * 0.92, tz * 0.4), (w * 1.02, 0), (w * 1.16, -self.leg * 0.45), (w * 1.32, -self.leg * 0.95), (w * 1.26, -self.leg * 0.95)], sc, 64, parent=self.body).scale = (1, 0.86, 1)
            pl = [(-w * 0.95, -0.02, tz * 0.10), (-w * 0.5, -w * 0.72, tz * 0.38), (w * 0.15, -w * 0.72, tz * 0.70), (w * 0.62, -w * 0.25, tz * 0.95), (w * 0.62, w * 0.55, tz * 0.8), (w * 0.35, w * 0.95, tz * 0.1), (w * 0.3, w * 1.1, -self.leg * 0.5)]; self._sash(pl, 0.085, sc, mat("zari", "#e2b13c", 0.35, 0.7))
        if kind == "grandpa" or (kind == "adult" and R.random() < 0.35):                         # வேட்டி
            self.veshti = 1; vs = cloth("#f4f1e8"); slathe([(w * 0.9, 0.05), (w * 1.0, -0.03), (w * 1.12, -self.leg * 0.5), (w * 1.18, -self.leg * 0.92), (w * 1.12, -self.leg * 0.92)], vs, 64, parent=self.body).scale = (1, 0.86, 1); z = -self.leg * 0.92; lathe([(w * 1.175, z), (w * 1.2, z), (w * 1.19, z + 0.03), (w * 1.165, z + 0.03)], mat("zari", "#e2b13c", 0.35, 0.7), 64, parent=self.body).scale = (1, 0.86, 1)
        if gown:
            gm = cloth("#f1f4f8"); slathe([(0.05, tz + 0.02), (w * 0.85, tz * 0.85), (w * 0.95, tz * 0.4), (w * 1.2, -self.leg * 0.4), (w * 1.75, -self.leg * 1.1), (w * 1.6, -self.leg * 1.08)], gm, 64, parent=self.body).scale = (1, 0.8, 1)
        # ---- கை கால்
        ar = [0.047, 0.040, 0.034, 0.030] if not big else [0.052, 0.046, 0.038, 0.031]; am = [top, sk] if not an else [top if species not in ("tortoise",) + BIRDS else sk, sk]; self.arms = [Limb(self.root, self.arm / 2, self.arm / 2, ar, am, 0.42 if not an else 0.3) for _ in (0, 1)]
        pant = cloth("#2f4a78" if R.random() < .6 else "#5a4634"); lm = [pant, sk] if not (an or dress or gown) else [sk, sk]; self.legs = [Limb(self.root, self.leg / 2 + 0.01, self.leg / 2 + 0.01, [0.066, 0.056, 0.047, 0.042] if not an else [0.075, 0.066, 0.058, 0.055], lm, 0.55 if not big else 0.92, 1.12) for _ in (0, 1)]
        if bird: 
            for l in self.legs: 
                l.R *= 0.32
        self.hands = [self._hand(s) for s in (-1, 1)]; sh = PT(shade(color, 0.45)) if not an else sk; self.feet = []
        for s in (-1, 1):
            e = empty(parent=self.root); k = 1.15 if big else 1.0
            if bird:
                for a in (-0.5, 0, 0.5): tube([(0, 0, -0.02), (0.07 * math.sin(a), -0.08 * math.cos(a), -0.04)], [0.013, 0.007], PT("#f0a028"), 10, parent=e)
            else: sdf_obj(s_union([s_ell((0, -0.035 * k, -0.018), (0.052 * k, 0.085 * k, 0.042)), s_ell((0, 0.02, 0.005), (0.048 * k, 0.05 * k, 0.05))], 0.03), 0.008, sh, parent=e)
            self.feet.append(e)
        if kind in ("woman", "grandma") or getattr(self, "veshti", 0): [hide(o[0]) for l in self.legs for o in l.o]
        if kind == "ghost": [hide(o[0]) for l in self.legs for o in l.o]; [hide(f) for f in self.feet]
        # ---- தலை
        self.head = empty(parent=self.root); self._head(kind, species, sk, belly, R, color)
        if an: self._tail(species, sk, belly, w)
        self.H = H + tz + 0.05 + hr * 2.05 * (1.35 if species == "rabbit" else 1.0); self.pose(0, "idle", False, mood, 0)

    # ------------------------------------------------------------ பாகங்கள்
    def _belly(self, m, w, tz):
        sdf_obj(s_ell((0, -w * 0.26, tz * 0.33), (w * 0.72, w * 0.78, tz * 0.40)), 0.012, m, parent=self.body)

    def _sash(self, pts, wd, m, z):
        from scipy.interpolate import CubicSpline
        t = np.linspace(0, 1, len(pts)); Q = CubicSpline(t, np.array(pts))(np.linspace(0, 1, 50)); V = []; up = np.array([0.45, 0, 0.9]); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = np.array([q * [1, 1, 0] for q in Q]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; b = np.cross(T, n); b /= np.linalg.norm(b, axis=1)[:, None] + 1e-9
        for i in range(50):
            for k in range(7): u = k / 3 - 1; V.append(Q[i] + b[i] * u * wd + n[i] * (0.012 + 0.006 * math.sin(k * 2.2)))
        F = [(i * 7 + k, i * 7 + k + 1, i * 7 + 8 + k, i * 7 + 7 + k) for i in range(49) for k in range(6)]; o = obj("sash", V, F, m, parent=self.body); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = 0.008
        tube([V[i * 7] for i in range(50)], 0.006, z, 6, parent=self.body)

    def _hand(self, s):
        e = empty(parent=self.root); m = self.sk; k = 0.9 if self.hr > 0.21 else 1.05
        if self.bird:
            for i in range(4): l = sphere(0.05, (0, 0.012 * i, -0.02 - 0.03 * i), m, 20, (0.35, 0.8, 1.5 - 0.15 * i), parent=e)
        elif self.an: sdf_obj(s_union([s_ell((0, 0, -0.03), (0.046, 0.042, 0.048)), s_cap((s * -0.02, -0.02, -0.02), (s * -0.05, -0.035, -0.035), 0.016)], 0.02), 0.007, m, parent=e)
        else: sdf_obj(s_union([s_ell((0, 0, -0.03 * k), (0.030 * k, 0.020 * k, 0.034 * k))] + [(s_cap((x * k, 0, -0.045 * k), (x * 1.25 * k, -0.008, -(0.086 - abs(x) * 0.5) * k), 0.0088 * k), 0.008) for x in (-0.021, -0.007, 0.007, 0.021)] + [(s_cap((-s * 0.018 * k, -0.006, -0.02 * k), (-s * 0.043 * k, -0.02, -0.05 * k), 0.0098 * k), 0.014)], 0.01), 0.0042, m, parent=e)
        return e

    def _tail(self, sp, sk, belly, w):
        self.tail = empty((0, w * 0.75, 0.03), self.body); p = self.tail
        if sp in ("rabbit", "bear", "teddy", "goat"): sphere(0.05, (0, 0.02, 0.0), belly if sp == "rabbit" else sk, 20, parent=p)
        elif sp in ("squirrel", "fox"): sdf_obj(s_union([s_cap((0, 0, 0), (0, 0.16, 0.05), 0.04, 0.07), s_cap((0, 0.16, 0.05), (0, 0.20, 0.26), 0.075, 0.06)] + ([s_cap((0, 0.20, 0.26), (0, 0.26, 0.34), 0.055, 0.02)]), 0.06), 0.012, sk, parent=p)
        elif sp in BIRDS: [sphere(0.06, (x, 0.08, 0.02), sk, 16, (0.5, 1.7, 0.25), parent=p, rot=(0.5, 0, x * 4)) for x in (-0.03, 0, 0.03)]
        elif sp == "tortoise": sphere(0.03, (0, 0.03, -0.02), sk, 16, (0.7, 1.4, 0.7), parent=p)
        else:
            tube([(0, 0, 0), (0, 0.12, -0.03), (0, 0.22, 0.06), (0, 0.24, 0.2)], [0.024, 0.02, 0.019, 0.016], sk, 14, parent=p)
            if sp in ("lion", "cow", "elephant"): sphere(0.035, (0, 0.24, 0.21), mat("tuft", "#6b3a18", 0.9, sheen=0.5), 16, parent=p)

    def _head(self, kind, sp, sk, belly, R, color):
        h = self.hr; an = self.an; hd = self.head; parts = [s_ell((0, 0, h), (h * 0.97, h * 0.95, h))]
        if not an: parts += [(s_ell((sx * h * 0.42, -h * 0.38, h * 0.62), (h * 0.46, h * 0.46, h * 0.42)), 0.09) for sx in (-1, 1)] + [(s_ell((0, -h * 0.45, h * 0.36), (h * 0.4, h * 0.42, h * 0.3)), 0.08)]
        else: parts += [(s_ell((sx * h * 0.42, -h * 0.30, h * 0.66), (h * 0.5, h * 0.5, h * 0.46)), 0.09) for sx in (-1, 1)]
        self.fsdf = s_union(parts, 0.06); sdf_obj(self.fsdf, 0.0095, sk, parent=hd); dark = mat("nose", "#1c1416", 0.18, coat=0.6)
        self.muz = 0.0
        if an:
            if sp in BIRDS:
                bk = PT("#f0a028" if sp != "parrot" else "#e0261a"); L = h * (0.62 if sp != "crow" else 0.75); self.beak = empty((0, -h * 0.86, h * 0.80), hd); sdf_obj(s_ell((0, -L * 0.35, 0.02), (h * 0.24, L * 0.62, h * 0.17)), 0.008, bk, parent=self.beak); self.jaw = empty((0, -h * 0.84, h * 0.72), hd); sdf_obj(s_ell((0, -L * 0.25, -0.01), (h * 0.19, L * 0.45, h * 0.10)), 0.008, PT("#d98a1c" if sp != "parrot" else "#b51c14"), parent=self.jaw)
                if sp == "hen":
                    for k in range(3): sphere(0.045, (0, -h * 0.3 + k * 0.07, h * 2.0 - 0.012 * k * k), PT("#d61c1c"), 20, (0.45, 1, 1.1), parent=hd)
                    sphere(0.035, (0, -h * 0.95, h * 0.45), PT("#d61c1c"), 20, (0.6, 0.6, 1.3), parent=hd)
                elif sp == "crow" or sp == "parrot": [tube([(x, -h * .15, h * 1.93), (x * 1.6, 0.02, h * 2.18)], [0.022, 0.005], sk, 10, parent=hd) for x in (-0.03, 0, 0.03)]
            elif sp == "elephant":
                self.trunk = tube([(0, -h * 0.9 - 0.02 * k, h * 0.85 - 0.02 * k) for k in range(16)], 0.03, sk, 18, parent=hd)
                for s in (-1, 1): e = sdf_obj(s_ell((0, 0, 0), (h * 0.72, 0.026, h * 0.78)), 0.012, sk, parent=hd); e.location = (s * h * 1.38, h * 0.18, h * 1.05); e.rotation_euler = (0, 0, s * 0.35); i = sdf_obj(s_ell((0, 0, 0), (h * 0.5, 0.012, h * 0.56)), 0.012, fur("#e9b3b0"), parent=hd); i.location = (s * h * 1.36, h * 0.18 - 0.02, h * 1.05); i.rotation_euler = (0, 0, s * 0.35)
            else:
                mz = {"wolf": 0.5, "dog": 0.42, "fox": 0.46, "cow": 0.42, "goat": 0.42, "mouse": 0.38}.get(sp, 0.28) * h; mw = {"cow": 0.62, "monkey": 0.62, "bear": 0.46, "teddy": 0.46}.get(sp, 0.42) * h; self.muz = mz
                old = self.fsdf; mzs = s_union([s_ell((0, -h * 0.80 - mz * 0.45, h * 0.58), (mw, mz + h * 0.12, h * 0.31))], 0.03); sdf_obj(mzs, 0.0085, belly if sp != "cow" else fur("#f3b6a8"), parent=hd); self.fsdf = s_union([old, mzs], 0.03)
                if sp not in ("cow", "monkey"): sphere(h * 0.115, (0, -h * 0.88 - mz * 1.32, h * 0.75), dark if sp not in ("rabbit", "mouse", "goat") else PT("#ef8f9b"), 24, (1.25, 0.8, 0.85), parent=hd)
                else: [sphere(h * 0.045, (s * h * 0.15, -h * 0.90 - mz * 1.30, h * 0.70), dark, 14, (1, .5, 1), parent=hd) for s in (-1, 1)]
                self._ears(sp, sk, belly, h)
        else:
            sphere(h * 0.115, (0, -h * 1.02, h * 0.74), sk, 24, (1.05, 0.95, 0.9), parent=hd)
            for s in (-1, 1): sdf_obj(s_ell((s * h * 0.97, 0.01, h * 0.78), (h * 0.09, h * 0.16, h * 0.22)), 0.007, sk, parent=hd)
            self._hair(kind, h, R, color)
        # ---- கண்கள்
        self.eyes, self.lids, self.brow = [], [], []; er = h * (0.255 if not kind in ("adult", "grandpa", "grandma", "woman") else 0.225); ex, ez = h * 0.37, h * 0.98; self.er = er
        if self.bird: ex = h * 0.42; ez = h * 1.1
        gh = kind == "ghost"; ic = {"doll": "#2a7fd0", "ghost": "#9fe8ff"}.get(kind, R.choice(["#5a3216", "#3f2412", "#6b4320"]) if not (sp in ("cat", "wolf", "fox", "tiger")) else "#5fa838")
        for s in (-1, 1):
            y = self.front(s * ex, ez) + er * 0.52; e = empty((s * ex, y, ez), hd); sphere(er, m=mat("eyew", "#fbfbfb", 0.12, coat=1.0, sss=0.05), n=40, parent=e)
            cap = lambda a, k: [(er * k * math.sin(q), -er * k * math.cos(q)) for q in np.linspace(0, a, 10)]
            lathe(cap(0.66, 1.012), mat("iris" + ic, ic, 0.15, coat=1.0, emis=0.6 if gh else 0.05), 40, rot=(-math.pi / 2, 0, 0), parent=e, sharp=180); lathe(cap(0.40, 1.02), mat("pupil", "#050506", 0.06, coat=1.0), 32, rot=(-math.pi / 2, 0, 0), parent=e, sharp=180)
            sphere(er * 0.15, (-er * 0.28, -er * 0.93, er * 0.38), glow("glint", "#ffffff", 3), 14, parent=e); self.eyes.append(e)
            L = []
            for sg in (1, -1):                                                                              # மேல், கீழ் இமை
                l = empty((s * ex, y, ez), hd); q = lathe([(er * 1.07 * math.cos(a), er * 1.07 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 14)], sk, 40, parent=l, sharp=180); q.scale.z = sg
                if sg == 1 and self.fem: tube([(er * 1.09 * math.cos(a), er * 1.09 * math.sin(a), 0) for a in np.linspace(-math.pi * 0.94, -math.pi * 0.06, 20)], er * 0.055, dark, 8, parent=l)
                L.append(l)
            self.lids.append(L); bm = self.hairm if not an else fur(shade(self.skc, 0.55)); b = empty((s * ex, self.front(s * ex, ez + er * 1.55) - 0.006, ez + er * 1.5), hd); tube([(-er * 0.85, er * 0.16, -er * 0.14), (-er * 0.3, 0, er * 0.05), (er * 0.3, 0, er * 0.05), (er * 0.85, er * 0.16, -er * 0.14)], [er * 0.05, er * 0.11, er * 0.11, er * 0.05], bm, 10, parent=b); self.brow.append(b)
        if kind in ("girl", "woman") : sphere(h * 0.035, (0, self.front(0, h * 1.32), h * 1.32), PT("#c4122c"), 16, (1, 0.5, 1), parent=hd)
        if kind == "grandpa": [box((h * 0.11, 0.005, h * 0.02), (x * h * 0.13, self.front(x * h * 0.13, h * (1.36 + z * 0.07)) - 0.003, h * (1.36 + z * 0.07)), mat("vib", "#f2f2ee", 0.9), 0, parent=hd) for x in (-1, 0, 1) for z in (-1, 0, 1)]
        if kind in ("child", "girl", "doll"): 
            for s in (-1, 1): c = sphere(h * 0.15, (s * h * 0.56, self.front(s * h * 0.56, h * 0.62) + 0.008, h * 0.62), mat("blush" + self.skc, "#e88a78", 0.6, sss=0.2, alpha=0.30), 20, (1, 0.12, 0.75), parent=hd); c.rotation_euler.z = s * 0.55
        # ---- வாய்
        if not self.bird:
            n = 17; self.mn = n; F = [(r * n + k, r * n + k + 1, r * n + n + k + 1, r * n + n + k) for r in range(4) for k in range(n - 1)]; z = [(0, 0, 0)] * (n * 5); self.mouth = obj("mouth", z, F, mat("mouthin", "#5a1018", 0.45), parent=hd); self.teeth = obj("teeth", [(0, 0, 0)] * (n * 2), F[:n - 1], mat("teeth", "#fbf8f0", 0.2, coat=0.6), parent=hd); self.tong = obj("tong", [(0, 0, 0)] * (n * 2), F[:n - 1], mat("tongue", "#e06a70", 0.35, coat=0.4), parent=hd); self.lip = tube([(0, 0, i * 0.01) for i in range(2 * n)], 0.004, mat("lip" + self.skc, shade(self.skc, 0.62) if not an else "#3a2420", 0.5), 6, parent=hd); self.mz = h * (0.42 if not an else 0.50); self.mw = h * (0.30 if not an else 0.26)
            if sp == "elephant": self.mz = h * 0.36

    def front(self, x, z):
        """முகத்தின் முன் மேற்பரப்பு y (vectorised)"""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); y = np.full(x.shape, -self.hr * 2.2)
        for _ in range(34): d = self.fsdf(np.stack([x, y, z], -1)); y = np.minimum(y + np.maximum(d, 0) * 0.9, 0.0)
        return y if y.shape else float(y)

    def _ears(self, sp, sk, belly, h):
        hd = self.head; pk = fur("#eaa3a3"); self.ears = []
        for s in (-1, 1):
            e = empty((s * h * 0.60, 0.01, h * 1.75), hd)
            if sp == "rabbit": sdf_obj(s_ell((0, 0, h * 0.62), (h * 0.21, h * 0.12, h * 0.75)), 0.01, sk, parent=e); sdf_obj(s_ell((0, -h * 0.06, h * 0.62), (h * 0.13, h * 0.085, h * 0.58)), 0.009, pk, parent=e); e.location.x = s * h * 0.38; e.rotation_euler.y = s * 0.16
            elif sp in ("bear", "teddy", "monkey", "mouse", "lion", "tiger"):
                k = 1.55 if sp == "mouse" else 1.0; sdf_obj(s_ell((0, 0, 0), (h * 0.30 * k, h * 0.12, h * 0.30 * k)), 0.01, sk, parent=e); sdf_obj(s_ell((0, -h * 0.07, 0), (h * 0.19 * k, h * 0.08, h * 0.19 * k)), 0.009, belly if sp != "mouse" else pk, parent=e)
                if sp == "monkey": e.location = (s * h * 1.02, 0.01, h * 1.0)
            elif sp in ("dog", "cow", "goat"): sdf_obj(s_ell((s * h * 0.12, 0, -h * 0.22), (h * 0.18, h * 0.1, h * 0.42)), 0.01, fur(shade(self.skc, 0.7)), parent=e); e.location.x = s * h * 0.86; e.location.z = h * 1.5; e.rotation_euler.y = s * (-0.35 if sp == "dog" else -1.1)
            elif sp != "tortoise": sdf_obj(s_cap((0, 0, -h * 0.05), (s * h * 0.10, 0, h * 0.46), h * 0.24, h * 0.03), 0.01, sk, parent=e); sdf_obj(s_cap((0, -h * 0.13, 0), (s * h * 0.07, -h * 0.06, h * 0.30), h * 0.13, h * 0.02), 0.009, pk, parent=e)
            self.ears.append((e, e.rotation_euler.y))
            if sp in ("cow", "goat"): tube([(s * h * .35, 0, h * 1.85), (s * h * .55, 0, h * 2.1), (s * h * .5, -.01, h * 2.35)], [0.03, 0.022, 0.006], mat("horn", "#e6d8b8", 0.4), 12, parent=hd)
        if sp == "lion":
            m = fur("#8a4a1a"); [sphere(h * 0.36, (h * 1.0 * math.cos(a), h * 0.25, h * 1.0 + h * 1.02 * math.sin(a)), m, 20, parent=hd) for a in np.linspace(-0.9, math.pi + 0.9, 13)]
        if sp == "tiger":
            for s in (-1, 1):
                for k in range(3): z = h * (0.75 + .25 * k); pts = [(s * h * (0.95 - .1 * j), self.front(s * h * (0.95 - .1 * j) * .97, z) - .001, z + .01 * j) for j in range(4)]; tube(pts, [.012, .012, .008, .002], mat("nose", "#1c1416", .18), 8, parent=hd)

    def _hair(self, kind, h, R, color):
        hd = self.head; c = {"grandma": "#d9d9d6", "grandpa": "#e4e3df", "ghost": "#0b0b0e", "doll": "#e0a63a"}.get(kind, "#17110f"); self.hairm = m = mat("hair" + c, c, 0.42, bump=0.8, bscale=30, stretch=(6, 6, 0.8), coat=0.15, sheen=0.3); cut = lambda zf, yf=-0.55, rz=0.95: s_ell((0, -h * 1.15, h * zf), (h * 0.98, h * 0.98, h * rz))
        cap = s_ell((0, h * 0.10, h * 1.10), (h * 1.09, h * 1.05, h * 1.04))
        if kind in ("child", "adult"):
            tf = [(s_cap((x * h, -h * 0.55, h * 1.95), (x * h * 1.3 + h * 0.18, -h * 0.95, h * (1.62 + 0.1 * abs(x))), h * 0.20, h * 0.05), 0.05) for x in (-0.55, -0.2, 0.15, 0.5)]; f = s_cut(cap, cut(0.62), 0.02); f = s_cut(f, s_ell((0, 0, h * 0.1), (h * 1.5, h * 1.5, h * 0.62)), 0.03); sdf_obj(s_union([f] + tf, 0.05), 0.01, m, parent=hd)
            if kind == "adult": [sdf_obj(s_cap((s * 0.006, -h * 1.03, h * 0.58), (s * h * 0.30, -h * 0.98, h * 0.50), h * 0.06, h * 0.025), 0.006, m, parent=hd) for s in (-1, 1)]
        elif kind == "grandpa":
            f = s_cut(cap, s_ell((0, -h * 0.35, h * 1.45), (h * 1.25, h * 1.15, h * 0.95)), 0.03); f = s_cut(f, s_ell((0, -0.6 * h, h * 0.2), (h * 1.5, h * 1.0, h * 0.7)), 0.03); sdf_obj(f, 0.01, m, parent=hd); [sdf_obj(s_cap((s * 0.004, -h * 1.03, h * 0.58), (s * h * 0.40, -h * 0.93, h * 0.46), h * 0.075, h * 0.02), 0.006, m, parent=hd) for s in (-1, 1)]
            for s in (-1, 1): lathe([(0.055, -0.003), (0.06, 0), (0.055, 0.003), (0.055, -0.003)], mat("specs", "#22242a", 0.3), 36, (s * h * 0.37, -h * 1.14, h * 0.96), X90_, parent=hd)
        else:
            f = s_cut(cap, cut(0.66), 0.02); f = s_cut(f, s_ell((0, -h * 0.35, h * -0.05), (h * 1.4, h * 1.1, h * 0.72)), 0.04)
            f = s_cut(f, s_cap((0, -h * 0.9, h * 2.20), (0, h * 0.3, h * 2.24), h * 0.05), 0.03); P_ = [f]
            if kind in ("girl", "doll"): 
                for s in (-1, 1):
                    for k in range(6): P_.append((s_ell((s * h * (1.10 + 0.05 * k), h * 0.12, h * (0.98 - 0.23 * k)), (h * (0.19 - .012 * k), h * 0.18, h * 0.16)), 0.02))
                    for q in (-1, 1): sphere(h * 0.17, (s * h * 1.12 + q * h * 0.17, h * 0.02, h * 1.12), PT("#ff4d8d" if kind == "girl" else color), 20, (1, 0.45, 0.7), parent=hd, rot=(0, q * 0.4, 0))
            elif kind == "ghost":
                for s in (-1, 1): P_ += [(s_cap((s * h * 0.80, -h * 0.35, h * 1.45), (s * h * 0.78, -h * 0.55, -h * 1.0), h * 0.30, h * 0.16), 0.08)]
                P_ += [(s_cap((0, h * 0.7, h * 1.2), (0, h * 0.75, -h * 1.4), h * 0.75, h * 0.35), 0.1)]
            else:
                P_ += [(s_ell((0, h * 1.12, h * 0.85), (h * 0.46, h * 0.38, h * 0.42)), 0.04)]
                if kind == "woman": [sphere(h * 0.07, (h * 0.5 * math.cos(a), h * 1.12, h * 0.85 + h * 0.5 * math.sin(a)), mat("malli", "#fffdf2", 0.7, sss=.2), 12, parent=hd) for a in np.linspace(0, math.pi, 12)]
            sdf_obj(s_union(P_, 0.05), 0.0105, m, parent=hd)

    # ------------------------------------------------------------ அசைவு
    def _mouth(self, op, sm, wd=1.0):
        if self.bird: self.jaw.rotation_euler.x = 0.55 * op; return
        n = self.mn; u = np.linspace(-1, 1, n); X = u * self.mw * wd; z0 = self.mz + sm * self.hr * 0.15 * u * u - sm * self.hr * 0.05; o = op * self.hr * 0.30 * np.sqrt(np.clip(1 - u * u, 0, 1)); up_, lo = z0 + o * 0.28, z0 - o * 0.95 - 0.0004; off = 0.0035
        G = np.stack([lo + (up_ - lo) * r / 4 for r in range(5)]); Y = self.front(np.broadcast_to(X, G.shape), G) - off; self.mouth.data.vertices.foreach_set("co", np.stack([np.broadcast_to(X, G.shape), Y, G], -1).astype(np.float32).ravel()); self.mouth.data.update()
        t = np.stack([up_ - (up_ - lo) * 0.26, up_]); Y2 = self.front(np.broadcast_to(X * .93, t.shape), t) - off - 0.0016; self.teeth.data.vertices.foreach_set("co", np.stack([np.broadcast_to(X * .93, t.shape), Y2, t], -1).astype(np.float32).ravel()); self.teeth.data.update(); self.teeth.hide_render = op < 0.22
        t = np.stack([lo + 0.001, lo + (up_ - lo) * 0.38 * (1 - (u * 1.25) ** 2).clip(0, 1)]); Y3 = self.front(np.broadcast_to(X * .75, t.shape), t) - off - 0.0012; self.tong.data.vertices.foreach_set("co", np.stack([np.broadcast_to(X * .75, t.shape), Y3, t], -1).astype(np.float32).ravel()); self.tong.data.update(); self.tong.hide_render = op < 0.3
        px, pz = np.r_[X, X[::-1]], np.r_[up_, lo[::-1]]; py = self.front(px, pz) - off - 0.001; C = np.stack([px, py, pz], 1); T = np.roll(C, -1, 0) - np.roll(C, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; a = np.cross(T, [0, 1, 0]); a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9; q = np.arange(6) * TAU / 6; r = self.hr * 0.017
        V = C[:, None] + r * (a[:, None] * np.cos(q)[None, :, None] + np.array([0, 1.0, 0])[None, None] * np.sin(q)[None, :, None]); self.lip.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); self.lip.data.update()

    def pose(self, ts, pose="idle", talk=False, mood="happy", speed=0.0, level=None, look=(0, 0), float_=False):
        """level: அந்த நொடியில் குரலின் அளவு 0..1 (உதட்டசைவுக்கு)"""
        s, p = math.sin, self.ph; T = ts + p; br = 0.006 * s(T * 2.1); leg, tor, w, A = self.leg, self.tor, self.w, self.arm; hip = np.array([0, 0, leg + self.foot + br]); lean = twist = 0.0; hx = hz = hy = 0.0; F = [np.array([x * w * 0.52, 0, self.foot]) for x in (-1, 1)]; toe = [0, 0]
        sho = lambda x: hip + np.array([x * w * 0.86, 0.0, tor * 0.82]); D = [np.array([x * (0.10 + 0.05 * (self.w > .16)), -0.05, -A * 0.93]) for x in (-1, 1)]; hint = [np.array([x * 0.5, 1.0, -0.2]) for x in (-1, 1)]; up = [0, 0]
        if pose in ("walk", "run"):
            f, st, li = (7.6, 0.55, 0.30) if pose == "walk" else (12.5, 0.95, 0.55); c = T * f
            for i, x in enumerate((-1, 1)): q = c + (0 if i else math.pi); F[i] += [0, -leg * st * s(q), leg * li * max(0, math.cos(q))]; toe[i] = 0.5 * st * s(q + 0.6); D[i] = np.array([x * 0.09, leg * 0 + A * (0.45 if pose == "walk" else 0.55) * s(q), -A * (0.85 if pose == "walk" else 0.45)]) + ([0, -A * 0.3, 0] if pose == "run" else 0)
            hip = hip + [0, 0, 0.03 * abs(s(c)) - 0.03 - (0.02 if pose == "run" else 0)]; lean = 0.08 if pose == "walk" else 0.26; hz = 0.05 * s(c)
        elif pose == "wave": D[1] = np.array([0.20 + 0.10 * s(ts * 9), -0.12, A * 0.72]); hint[1] = np.array([1, 0.2, -0.6]); hz = 0.10 * s(ts * 3)
        elif pose == "point": D[1] = np.array([A * 0.62, -A * 0.68, A * 0.12 + 0.02 * s(ts * 4)]); hint[1] = np.array([0.5, 0.5, -1]); hy = -0.35
        elif pose == "scared":
            k = 0.006 * s(ts * 44); hip = hip + [k, 0.03, -0.05]; lean = -0.14
            for i, x in enumerate((-1, 1)): D[i] = np.array([-x * 0.03, -0.17, 0.06 + k]); hint[i] = np.array([x, 0.0, -0.9])
        elif pose == "cheer":
            j = abs(s(ts * 6.5)); hip = hip + [0, 0, 0.11 * j - 0.02]; 
            for i, x in enumerate((-1, 1)): D[i] = np.array([x * (0.16 + .05 * s(ts * 13)), -0.05, A * 0.86]); hint[i] = np.array([x, 0.2, 0]); F[i] += [0, 0, 0.10 * j]
        elif pose == "sad": lean = 0.14; hx = 0.38; D = [np.array([x * 0.07, -0.07, -A * 0.93]) for x in (-1, 1)]
        elif pose == "think": D[1] = np.array([-w * 0.62, -0.20, 0.09]); D[0] = np.array([0.18, -0.15, -A * 0.42]); hint = [np.array([-1, 0.3, -1]), np.array([1, .2, -1])]; hx = -0.10; hz = 0.18; look = (0.45, 0.5)
        elif pose == "sit": hip = hip * [1, 1, 0] + [0, 0, 0.13]; F = [np.array([x * w * 0.75, -leg * 0.85, self.foot]) for x in (-1, 1)]; toe = [-0.6, -0.6]
        elif talk: g = s(T * 3.1), s(T * 2.3 + 1); D[1] = np.array([0.15 + 0.06 * g[1], -0.17, -A * 0.18 + 0.09 * g[0]]); D[0] = np.array([-0.15, -0.13 + 0.03 * g[1], -A * 0.45 + 0.07 * g[1]]); hint = [np.array([-1, .5, -.8]), np.array([1, .5, -.8])]
        elif pose == "laugh": hip = hip + [0, 0, 0.012 * s(ts * 21)]; lean = -0.12 + .05 * s(ts * 3); D = [np.array([-x * 0.05, -0.17, -A * 0.62]) for x in (-1, 1)]; hint = [np.array([x, .4, -.3]) for x in (-1, 1)]
        if self.kind == "ghost" or float_: hip = hip + [0, 0, 0.10 + 0.05 * s(T * 1.6)]; D = [np.array([x * 0.13, -A * 0.75, -0.02 + 0.04 * s(T * 1.6 + x)]) for x in (-1, 1)] if self.kind == "ghost" and mood in ("angry", "neutral") else D
        self.body.location = hip; self.body.rotation_euler = (lean, 0, 0.05 * s(T * 1.1)); c, sn = math.cos(lean), math.sin(lean); rot = lambda v: np.array([v[0], v[1] * c - v[2] * sn, v[1] * sn + v[2] * c]); nk = hip + rot(np.array([0, -0.0, tor + 0.045]))
        for i, x in enumerate((-1, 1)):
            S = hip + rot(np.array([x * w * 0.86, 0, tor * 0.80])); B, t = self.arms[i].set(S, S + D[i], hint[i]); h = self.hands[i]; h.location = B; h.rotation_mode = "QUATERNION"; h.rotation_quaternion = Vector(-t).to_track_quat("Z", "Y")
            if self.kind != "ghost": self.legs[i].set(hip + [x * w * 0.50, 0, 0.0], F[i], (0, -1, 0)); self.feet[i].location = F[i]; self.feet[i].rotation_euler = (toe[i], 0, x * 0.14)
        gx, gz = look; nod = (0.05 * s(T * 5.2) if talk else 0.02 * s(T * 1.3)); self.head.location = nk; self.head.rotation_euler = (lean * 0.3 + hx + nod - gz * 0.12, hz * 0.8 + 0.03 * s(T * 0.9), gx * 0.55 + hy + 0.05 * s(T * 0.7))
        bl = (T * 0.31) % 1; bl = math.sin(math.pi * seg(bl, 0.0, 0.05)); O = {"scared": 1.25, "sad": 0.66, "angry": 0.72, "happy": 0.92, "neutral": 0.85}.get(mood, 0.9)
        if pose == "laugh": O = 0.18
        for i, x in enumerate((-1, 1)):
            self.eyes[i].rotation_euler = (gz * -0.25 + 0.02 * s(T * 1.7), 0, gx * 0.35 + 0.05 * s(T * 0.45)); u, l = self.lids[i]; o = O * (1 - bl); u.rotation_euler = (lerp(0.05, -1.05, min(o, 1.1)), {"angry": x * 0.35, "sad": -x * 0.28}.get(mood, 0) * -1, 0); l.rotation_euler = (lerp(-0.05, 0.95, min(o, 1.05)) - (0.22 if mood == "happy" else 0), 0, 0)
            b = self.brow[i]; b.rotation_euler = (0, {"angry": -0.42, "sad": 0.38, "scared": 0.30}.get(mood, 0.0) * -x * -1, 0); 
            if not hasattr(self, "bz"): self.bz = [q.location.z for q in self.brow]
            b.location.z = self.bz[i] + self.hr * {"angry": -0.13, "scared": 0.12, "happy": 0.03}.get(mood, 0)
        lv = level if level is not None else 0.5 + 0.5 * s(ts * 17) * s(ts * 7.3 + 1); op = (0.12 + 0.88 * lv) if talk else {"scared": 0.42, "happy": 0.0}.get(mood, 0.0); 
        if pose == "cheer" or pose == "laugh": op = max(op, 0.75)
        self._mouth(op, {"happy": 1.0, "sad": -0.9, "angry": -0.6, "scared": -0.35}.get(mood, 0.3), 0.8 if (talk and lv > .6) or mood == "scared" else 1.0)
        if self.an:
            self.tail.rotation_euler.z = 0.45 * s(T * (7 if mood == "happy" else 2)); 
            for e, r0 in getattr(self, "ears", []): e.rotation_euler.y = r0 + 0.05 * s(T * 2.2) 
            if hasattr(self, "trunk"):
                q = np.linspace(0, 1, 16); lift = 0.9 if pose in ("cheer", "wave") else 0.0; a = 0.25 + q * (1.35 - 2.6 * lift) + 0.18 * s(T * 1.8) * q; st = self.hr * 1.5 / 15; y = -self.hr * 0.86 - np.cumsum(np.cos(a)) * st * 0.8; z = self.hr * 0.86 - np.cumsum(np.sin(a)) * st; C = np.stack([0.03 * np.sin(T * 1.3) * q, y, z], 1); T_ = np.gradient(C, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; n1 = np.cross(T_, [1, 0, 0]); n1 /= np.linalg.norm(n1, axis=1)[:, None]; k = np.arange(18) * TAU / 18; r = self.hr * (0.26 - 0.13 * q) * (1 + 0.03 * np.sin(q * 60)); V = C[:, None] + r[:, None, None] * (np.array([1.0, 0, 0])[None, None] * np.cos(k)[None, :, None] + n1[:, None] * np.sin(k)[None, :, None]); self.trunk.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); self.trunk.data.update()


X90_ = (math.pi / 2, 0, 0)


class EyesOnly:
    """இருட்டில் மின்னும் கண்கள்"""
    def __init__(self, color="#ff3a20", **k):
        self.root = empty(); self.H = 1.0; self.w = .2; self.e = []
        for s in (-1, 1): o = sphere(0.045, (s * 0.11, 0, 0.9), glow("ey", "#ffb02a", 9), 24, (1.25, 0.5, 0.8), parent=self.root); p_ = sphere(0.02, (s * 0.11, -0.022, 0.9), mat("pupil", "#050506", 0.06), 16, (0.5, .5, 1.5), parent=self.root); self.e += [o, p_]

    def pose(self, ts, *a, **k):
        b = math.sin(math.pi * seg((ts * 0.4) % 1, 0, 0.06))
        for i, o in enumerate(self.e): o.scale.z = (0.8 if i % 2 == 0 else 1.5) * (1 - b) + 0.02


class Vehicle:
    def __init__(self, color="#d8261c", kind="bus", **k):
        from . import evolve as E
        self.root = empty(); n0 = set(bpy.data.objects); self.w = 1.0
        if kind == "bus":
            c, wh, g = PT(color), WHITEP(), mat("glassd", "#0d1a24", 0.04, coat=0.8); box((1.9, 5.2, 1.0), (0, 0, 0.95), c, 0.12, 5); box((1.86, 5.1, 1.0), (0, 0, 1.85), wh, 0.16, 6); box((1.6, 0.06, 0.78), (0, -2.55, 1.80), g, 0.04); self.H = 2.4
            for s in (-1, 1):
                for k_ in range(6): box((0.05, 0.62, 0.52), (s * 0.925, -1.9 + k_ * 0.76, 1.86), g, 0.04)
                for y in (-1.6, 1.5): E.wheel(0.42, 0.24, (s * 0.82, y, 0.42))
                cyl(0.13, 0.06, (s * 0.68, -2.6, 0.85), glow("headl", "#fff3d0", 14), rot=X90_); spot((s * 0.68, -2.65, 0.85), (s * 0.9, -9, 0.0), 260, (1, 0.92, 0.75), 50, 0.6)
            box((1.3, 0.05, 0.24), (0, -2.58, 1.27), BLK_(), 0.02); box((1.0, 0.04, 0.22), (0, -2.55, 2.24), glow("board", "#ffb02e", 3), 0.02); box((1.9, 0.12, 0.2), (0, -2.62, 0.5), CHROME(), 0.04)
        else:
            {"car": E.m_modern, "oldcar": E.m_sedan, "cart": E.m_cart}.get(kind, E.m_modern)(*([color] if kind != "cart" else [])); self.H = 1.6
        for o in [o for o in bpy.data.objects if o not in n0 and o.parent is None]:
            o.parent = self.root
            if kind != "bus": o.location *= 1.9; o.scale *= 1.9

    def pose(self, ts, *a, **k): pass


def BLK_(): return mat("blk", "#141518", 0.45)


def make(a, seed=0):
    k = a.get("kind", "child"); c = a.get("color") or ["#e8452c", "#2a7fd8", "#f0a21c", "#2fa35a", "#9a4ad0"][seed % 5]; mo = a.get("mood", "happy")
    if k in ("bus", "car", "oldcar", "cart"): return Vehicle(c, k)
    if k == "eyes": return EyesOnly()
    if k == "teddy": return Char("animal", c, "teddy", seed, mo)
    if k == "animal": return Char("animal", c, a.get("species") if a.get("species") in FUR else "dog", seed, mo)
    if k not in SKIN and k not in ("doll", "ghost"): k = "child"
    return Char(k, c, None, seed, mo)
