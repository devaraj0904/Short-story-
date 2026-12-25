"""'எப்படி மாறி வந்தது / அடுத்து என்ன?' - காலவரிசை மாதிரிகள் மேடையில்; கூடவே இயற்கை வளர்ச்சிக் காட்சிகள்."""
import math, random
import numpy as np
from .core import *
from .core import _cache, _mats
from .making import finish, colr, cam_move, item
import bpy

W = lambda c="#8a5a2e": mat("wd" + str(c), c, 0.6, bump=0.35, bscale=14, stretch=(1, 10, 10), vary=0.35, vscale=5)
P = lambda c: mat("pt" + str(c), c, 0.22, coat=0.7)
G = lambda: mat("glassd", "#0d1a24", 0.04, coat=0.8)
BLK = lambda: mat("blk", "#141518", 0.45)
SCR = lambda c="#5ac8ff", s=2.2: glow("scr" + c + str(s), c, s)
Y90 = (0, math.pi / 2, 0); X90 = (math.pi / 2, 0, 0)


def wheel(r, w, loc, kind="tyre"):
    x, y, z = loc
    if kind == "wood":
        lathe([(r * 0.9, -w / 2), (r, -w / 2), (r, w / 2), (r * 0.9, w / 2), (r * 0.9, -w / 2)], W(), 48, loc, Y90); lathe([(r * 1.0, -w / 2.2), (r * 1.03, -w / 2.2), (r * 1.03, w / 2.2), (r * 1.0, w / 2.2), (r * 1.0, -w / 2.2)], DARK(), 48, loc, Y90)
        cyl(r * 0.17, w * 2.2, loc, W("#6b4320"), rot=Y90)
        for k in range(12): a = TAU * k / 12; box((w * 0.5, r * 0.07, r * 0.8), (x, y + math.sin(a) * r * 0.5, z + math.cos(a) * r * 0.5), W(), 0.004, 2, (-a, 0, 0))
    elif kind == "wire":
        lathe([(r + 0.02 * math.cos(q), 0.02 * math.sin(q)) for q in np.linspace(0, TAU, 14)], BLK(), 64, loc, Y90); cyl(r * 0.1, w * 1.6, loc, CHROME(), rot=Y90)
        for k in range(24): a = TAU * k / 24; tube([(x + (0.02 if k % 2 else -0.02), y, z), (x, y + math.sin(a) * r, z + math.cos(a) * r)], 0.0025, CHROME(), 6)
    else:
        t = r * 0.34; pr = [(r - t / 2 + t / 2 * np.sign(math.cos(q)) * abs(math.cos(q)) ** .6, w / 2 * np.sign(math.sin(q)) * abs(math.sin(q)) ** .5) for q in np.linspace(0, TAU, 30)]
        lathe(pr, RUBBER(), 64, loc, Y90, sharp=70); cyl(r * 0.68, w * 0.7, loc, DARK(), rot=Y90)
        s = 1 if x > 0 else -1
        for k in range(5 if kind == "tyre" else 10): a = TAU * k / (5 if kind == "tyre" else 10); box((0.02, r * (0.2 if kind == "tyre" else 0.08), r * 0.62), (x + s * w * 0.40, y + math.sin(a) * r * 0.34, z + math.cos(a) * r * 0.34), CHROME(), 0.006, 2, (-a, 0, 0))
        cyl(r * 0.16, w * 0.95, loc, CHROME(), rot=Y90)


def body(sec, m, name="body", n=40, p=3.2):
    """பக்கவாட்டு வெட்டு முகங்களை இணைத்து கார் உடல். sec=[(y, அகலம், அடி z, மேல் z)]"""
    S = np.array(sec, float); yy = np.linspace(S[0, 0], S[-1, 0], 60)
    from scipy.interpolate import PchipInterpolator as PI
    w, b, t = [PI(S[:, 0], S[:, k])(yy) for k in (1, 2, 3)]; V, F = [], []
    for i, y in enumerate(yy):
        for k in range(n):
            a = TAU * k / n; c, s = math.cos(a), math.sin(a); V.append((w[i] / 2 * np.sign(c) * abs(c) ** (2 / p), y, (b[i] + t[i]) / 2 + (t[i] - b[i]) / 2 * np.sign(s) * abs(s) ** (2 / p)))
    for i in range(len(yy) - 1):
        for k in range(n): F.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    F += [tuple(range(n)), tuple(reversed([(len(yy) - 1) * n + k for k in range(n)]))]
    o = obj(name, V, F, m); fix_normals(o); o.data.set_sharp_from_angle(angle=0.9); return o


def lamps(y, z, x, r=0.05, back=False):
    for s in (-1, 1): sphere(r, (s * x, y, z), glow("tail" if back else "headl", "#ff2a1a" if back else "#fff3d0", 3 if back else 7), 24, (1, 0.45, 0.8))


# ---------------------------------------------------------------- வாகனங்கள் (முன்பக்கம் -Y; நீளம் ~1.6)
def m_cart():
    box((0.62, 1.0, 0.05), (0, 0.2, 0.42), W(), 0.01)
    for s in (-1, 1):
        wheel(0.40, 0.06, (s * 0.42, 0.2, 0.40), "wood"); box((0.04, 1.0, 0.05), (s * 0.30, 0.2, 0.68), W(), 0.01); tube([(s * 0.2, 0.6, 0.42), (s * 0.1, -0.5, 0.46), (s * 0.03, -1.0, 0.56)], 0.026, W("#6b4320"))
        for k in range(6): cyl(0.013, 0.26, (s * 0.30, -0.25 + k * 0.18, 0.55), W(), n=12)
    cyl(0.03, 0.9, (0, 0.2, 0.40), W("#6b4320"), rot=Y90); cyl(0.032, 0.95, (0, -1.0, 0.57), W("#6b4320"), rot=Y90)
    st = mat("straw", "#dcb45a", 0.8); R = random.Random(1)
    for _ in range(420): a = R.random() * TAU; r = math.sqrt(R.random()); x, y = 0.27 * r * math.cos(a), 0.2 + 0.46 * r * math.sin(a); tube([(x - .06, y, 0.47 + 0.2 * (1 - r * r)), (x + .06, y + R.uniform(-.1, .1), 0.48 + 0.24 * (1 - r * r) + R.uniform(-.02, .04))], 0.004, st, 5)


def m_motorwagen():
    for s in (-1, 1): wheel(0.36, 0.04, (s * 0.38, 0.3, 0.36), "wire"); tube([(s * 0.26, 0.62, 0.36), (s * 0.24, 0.0, 0.32), (s * 0.05, -0.42, 0.34)], 0.02, P("#1f4a2c"))
    wheel(0.25, 0.035, (0, -0.55, 0.25), "wire"); tube([(0, -0.55, 0.26), (0, -0.52, 0.6), (0, -0.30, 0.86)], 0.017, CHROME()); lathe([(0.09, -0.008), (0.1, 0), (0.09, 0.008)], W("#5a3315"), 32, (0, -0.28, 0.88))
    box((0.58, 0.34, 0.09), (0, 0.18, 0.60), mat("leather", "#5a1f16", 0.45, bump=0.3, bscale=70), 0.035); box((0.58, 0.08, 0.34), (0, 0.36, 0.78), mat("leather", "#5a1f16", 0.45), 0.035, rot=(-0.15, 0, 0)); box((0.5, 0.5, 0.05), (0, 0.0, 0.38), W(), 0.01)
    cyl(0.11, 0.26, (0, 0.55, 0.46), DARK(), rot=Y90); lathe([(0.2, -0.015), (0.23, -0.015), (0.23, 0.015), (0.2, 0.015), (0.2, -0.015)], DARK(), 48, (0, 0.62, 0.42))


def m_oldcar():
    b = P("#101114"); box((0.40, 0.55, 0.30), (0, -0.48, 0.48), b, 0.03); box((0.36, 0.03, 0.30), (0, -0.765, 0.48), mat("brass", "#c99a3a", 0.2, 1), 0.02); box((0.31, 0.012, 0.25), (0, -0.782, 0.48), BLK(), 0.005)
    box((0.60, 0.95, 0.30), (0, 0.28, 0.46), b, 0.04); box((0.62, 0.98, 0.05), (0, 0.28, 1.12), mat("canvas", "#2a2722", 0.8, bump=0.2), 0.02)
    for y in (-0.16, 0.30, 0.74):
        for s in (-1, 1): cyl(0.012, 0.52, (s * 0.28, y, 0.86), CHROME(), n=12)
    box((0.54, 0.012, 0.34), (0, -0.2, 0.82), mat("pane", "#dfeef2", 0.03, trans=0.95), 0)
    for y in (0.08, 0.55): box((0.5, 0.24, 0.10), (0, y, 0.62), mat("leather", "#5a1f16", 0.45), 0.035); box((0.5, 0.06, 0.26), (0, y + 0.14, 0.76), mat("leather", "#5a1f16", 0.45), 0.025)
    for s in (-1, 1):
        for y in (-0.52, 0.55): wheel(0.27, 0.06, (s * 0.38, y, 0.27), "wood"); tube([(s * 0.38, y - 0.36, 0.34), (s * 0.38, y - 0.18, 0.56), (s * 0.38, y + 0.08, 0.60), (s * 0.38, y + 0.36, 0.34)], 0.035, b, 14)
        box((0.12, 0.62, 0.025), (s * 0.38, 0.02, 0.27), b, 0.008); cyl(0.065, 0.08, (s * 0.24, -0.80, 0.56), mat("brass", "#c99a3a", 0.2, 1), rot=X90)
    lamps(-0.845, 0.56, 0.24, 0.05)


def m_sedan(c="#e9e4d4"):
    body([(-0.92, 0.5, 0.26, 0.44), (-0.8, 0.66, 0.2, 0.56), (-0.3, 0.72, 0.18, 0.64), (0.5, 0.72, 0.18, 0.64), (0.85, 0.64, 0.2, 0.56), (0.95, 0.5, 0.26, 0.46)], P(c), p=3)
    body([(-0.36, 0.5, 0.55, 0.6), (-0.12, 0.6, 0.55, 0.92), (0.2, 0.62, 0.55, 0.97), (0.45, 0.6, 0.55, 0.88), (0.66, 0.5, 0.55, 0.6)], G()); body([(-0.13, 0.56, 0.88, 0.93), (0.2, 0.6, 0.9, 0.985), (0.46, 0.56, 0.84, 0.9)], P(c))
    for s in (-1, 1):
        for y in (-0.56, 0.56): wheel(0.2, 0.13, (s * 0.31, y, 0.2)); sphere(0.24, (s * 0.27, y, 0.26), P(c), 32, (0.42, 1.1, 0.9))
        box((0.015, 0.05, 0.62), (s * 0.31, 0.15, 0.76), P(c), 0.004, rot=(0, 0, 0)) if False else None
    cyl(0.03, 0.62, (0, -0.95, 0.30), CHROME(), rot=Y90)
    for k in range(5): box((0.30, 0.02, 0.012), (0, -0.925, 0.36 + k * 0.03), CHROME(), 0.003)
    lamps(-0.90, 0.46, 0.24, 0.055); lamps(0.95, 0.44, 0.22, 0.04, True)


def m_modern(c="#c3121b", ev=False):
    body([(-0.95, 0.5, 0.2, 0.36), (-0.85, 0.70, 0.14, 0.44), (-0.4, 0.78, 0.12, 0.54), (0.3, 0.78, 0.12, 0.60), (0.8, 0.74, 0.14, 0.60), (0.93, 0.6, 0.22, 0.54)], P(c), p=3.4)
    body([(-0.52, 0.52, 0.46, 0.52), (-0.1, 0.66, 0.48, 0.80), (0.25, 0.67, 0.5, 0.85), (0.6, 0.62, 0.5, 0.74), (0.88, 0.5, 0.5, 0.58)], G(), p=2.8)
    for s in (-1, 1):
        for y in (-0.56, 0.56): cyl(0.232, 0.14, (s * 0.32, y, 0.235), BLK(), rot=Y90); wheel(0.21, 0.14, (s * 0.345, y, 0.21), "alloy")
        box((0.17, 0.02, 0.022), (s * 0.23, -0.905, 0.385), glow("led", "#eaf6ff", 12), 0.006, rot=(0, 0, s * 0.32)); box((0.09, 0.06, 0.05), (s * 0.41, -0.24, 0.56), P(c), 0.02)
    box((0.55, 0.02, 0.018), (0, 0.925, 0.50), glow("tail2", "#ff2418", 8), 0.005)
    if not ev: box((0.4, 0.02, 0.09), (0, -0.955, 0.25), BLK(), 0.01)
    else:
        box((0.26, 0.2, 0.95), (0.85, 0.35, 0.475), WHITEP(), 0.05); box((0.16, 0.02, 0.2), (0.85, 0.245, 0.72), glow("chg", "#35e07a", 4), 0.01)
        tube([(0.74, 0.3, 0.5), (0.62, 0.32, 0.16), (0.50, 0.5, 0.2), (0.40, 0.74, 0.44)], 0.018, BLK(), 12)


def m_flying():
    f = empty(); n0 = set(bpy.data.objects)
    body([(-0.8, 0.12, 0.42, 0.5), (-0.5, 0.52, 0.3, 0.64), (0.1, 0.62, 0.26, 0.74), (0.6, 0.4, 0.34, 0.66), (0.9, 0.1, 0.48, 0.58)], P("#eef2f6"), p=2.3); body([(-0.62, 0.3, 0.48, 0.56), (-0.3, 0.5, 0.5, 0.78), (0.1, 0.54, 0.5, 0.86), (0.5, 0.3, 0.52, 0.72)], G(), p=2.2)
    for s in (-1, 1):
        for y in (-0.42, 0.5):
            tube([(s * 0.2, y * 0.8, 0.5), (s * 0.62, y, 0.62)], 0.03, P("#eef2f6")); lathe([(0.24, -0.03), (0.27, -0.03), (0.27, 0.03), (0.24, 0.03), (0.24, -0.03)], P("#2a6df0"), 64, (s * 0.66, y, 0.62)); r = empty((s * 0.66, y, 0.62)); SPIN.append(r)
            for k in range(3): box((0.23, 0.035, 0.006), (0.115 * math.cos(TAU * k / 3), 0.115 * math.sin(TAU * k / 3), 0), DARK(), 0.002, 1, (0.3, 0, TAU * k / 3), parent=r)
            lathe([(0.265, -0.035), (0.272, -0.035), (0.272, -0.03), (0.265, -0.035)], glow("fl", "#4fd2ff", 9), 64, (s * 0.66, y, 0.62))
    lamps(-0.72, 0.47, 0.12, 0.03)


SPIN = []; FLICK = []


def flame(loc, k=1.0):
    o = slathe([(0.001, 0), (0.03, 0.03), (0.036, 0.065), (0.022, 0.12), (0.001, 0.19)], glow("fire", "#ff7a14", 7), 24, loc, K=24); o.scale = (k,) * 3; i = slathe([(0.001, 0.0), (0.02, 0.03), (0.001, 0.10)], glow("fire2", "#ffd070", 25), 16, (loc[0], loc[1] - 0.022 * k, loc[2]), K=20); i.scale = (k,) * 3
    p = point((loc[0], loc[1] - 0.1, loc[2] + 0.12 * k), 22 * k, (1, 0.55, 0.2), 0.05); FLICK.append((o, i, p, k))


def m_torch():
    tube([(0, 0.1, 0), (0.02, 0.05, 0.4), (0, 0, 0.75)], [0.035, 0.04, 0.05], W("#5a3315")); cyl(0.075, 0.16, (0, 0, 0.78), mat("cloth", "#3a2a1a", 0.95, bump=1.0, bscale=30), 0.03); flame((0, 0, 0.84), 2.0)
    for k in range(9): a = TAU * k / 9; s = item(dict(shape="ball", r=0.075, color="grey", finish="stone")); dup(s, (0.24 * math.cos(a), 0.05 + 0.24 * math.sin(a), 0))


def m_oillamp():
    b = mat("brass", "#c99a3a", 0.18, 1); slathe([(0.2, 0), (0.2, 0.02), (0.06, 0.07), (0.035, 0.12), (0.05, 0.2), (0.03, 0.28), (0.045, 0.36), (0.03, 0.44), (0.05, 0.5), (0.17, 0.55), (0.185, 0.6), (0.16, 0.6), (0.03, 0.56), (0.03, 0.66), (0.012, 0.7), (0.03, 0.75), (0.001, 0.84)], b, 64, K=140)
    for k in range(5): a = TAU * k / 5 - math.pi / 2; flame((0.172 * math.cos(a), 0.172 * math.sin(a), 0.60), 0.5)


def m_bulb():
    slathe([(0.0, 0.92), (0.10, 0.90), (0.175, 0.80), (0.19, 0.68), (0.15, 0.54), (0.085, 0.42), (0.075, 0.36)], mat("bulbg", "#fff4dc", 0.02, trans=1.0, ior=1.12), 64); lathe([(0.0, 0.14), (0.03, 0.15), (0.05, 0.18)] + [(0.078 + 0.006 * (k % 2), 0.19 + k * 0.016) for k in range(12)], mat("brass", "#c99a3a", 0.2, 1), 48); cyl(0.2, 0.1, (0, 0, 0.05), BLK(), 0.02)
    tube([(0.0055 * k + 0.012 * math.sin(k * 1.9), 0.03 * math.cos(k * 0.9), 0.62 + 0.05 * math.cos(math.pi * k / 20)) for k in range(-10, 11)], 0.0035, glow("fil", "#ffb14a", 40), 8); tube([(-0.02, 0, 0.36), (-0.05, 0, 0.62)], 0.004, DARK()); tube([(0.02, 0, 0.36), (0.05, 0, 0.62)], 0.004, DARK()); point((0, 0, 0.66), 26, (1, 0.7, 0.35), 0.06)


def m_led():
    slathe([(0.0, 0.85), (0.12, 0.83), (0.19, 0.74), (0.2, 0.62), (0.15, 0.52)], glow("ledb", "#f4fbff", 5), 64); lathe([(0.15, 0.52), (0.13, 0.42), (0.085, 0.3), (0.08, 0.16), (0.0, 0.12)][::-1], WHITEP(), 64); cyl(0.2, 0.12, (0, 0, 0.06), P("#19a463"), 0.02); point((0, -0.3, 0.7), 20, (0.85, 0.94, 1), 0.2)


def m_solar():
    cyl(0.03, 1.3, (0, 0, 0.65), STEEL()); cyl(0.13, 0.04, (0, 0, 0.02), DARK()); box((0.6, 0.4, 0.025), (0, 0.08, 1.33), mat("cell", "#0a1f5c", 0.12, coat=0.9), 0.006, rot=(0.5, 0, 0))
    for k in range(6): box((0.004, 0.39, 0.027), (-0.25 + k * 0.1, 0.08, 1.331), CHROME(), 0, rot=(0.5, 0, 0))
    tube([(0, 0, 1.15), (0, -0.2, 1.2), (0, -0.42, 1.16)], 0.018, STEEL()); box((0.17, 0.3, 0.035), (0, -0.44, 1.14), WHITEP(), 0.012); box((0.13, 0.25, 0.01), (0, -0.44, 1.118), glow("sl", "#f2f9ff", 14), 0.003); spot((0, -0.44, 1.1), (0, -0.44, 0), 60, (0.9, 0.96, 1), 95)


def m_drum():
    lathe([(0.30, 0), (0.34, 0.04), (0.38, 0.3), (0.34, 0.56), (0.30, 0.6)], W("#7a3d1a"), 64); cyl(0.305, 0.02, (0, 0, 0.605), mat("skin", "#e6d3ac", 0.7, sss=0.2, bump=0.2), 0.008)
    for k in range(20): a = TAU * k / 20; b = a + TAU / 40; tube([(0.315 * math.cos(a), 0.315 * math.sin(a), 0.58), (0.385 * math.cos(b), 0.385 * math.sin(b), 0.3), (0.315 * math.cos(a), 0.315 * math.sin(a), 0.03)], 0.006, mat("rope", "#cdb88a", 0.9), 8)
    for s in (-1, 1): tube([(s * 0.05, -0.05, 0.63), (s * 0.3, -0.35, 0.85)], 0.014, W()); sphere(0.03, (s * 0.05, -0.05, 0.64), W("#6b4320"), 20)


def m_letter():
    pp = mat("env", "#efe6cf", 0.85, bump=0.1); box((0.62, 0.012, 0.40), (0, 0, 0.28), pp, 0.003, rot=(-0.2, 0, 0)); e = empty((0, 0, 0.28)); e.rotation_euler = (-0.2, 0, 0)
    tube([(-0.305, -0.009, 0.195), (0, -0.012, -0.03), (0.305, -0.009, 0.195)], 0.003, mat("envl", "#b9a87f", 0.9), 6, parent=e); cyl(0.045, 0.014, (0, -0.014, -0.03), P("#b3151b"), rot=X90, parent=e); box((0.1, 0.004, 0.12), (0.23, -0.009, 0.11), P("#2a7a4a"), 0.001, 1, parent=e); box((0.5, 0.25, 0.05), (0, 0.05, 0.025), W(), 0.01)


def m_rotary():
    b = P("#141417"); body([(-0.26, 0.42, 0, 0.12), (-0.05, 0.42, 0, 0.26), (0.12, 0.40, 0, 0.36), (0.22, 0.38, 0, 0.36), (0.26, 0.36, 0, 0.3)], b, p=4); e = empty((0, -0.125, 0.225)); e.rotation_euler = (0.62, 0, 0); cyl(0.135, 0.02, (0, 0, 0.012), CHROME(), parent=e); cyl(0.05, 0.03, (0, 0, 0.015), WHITEP(), parent=e)
    for k in range(10): a = 0.6 + TAU * k / 12; cyl(0.02, 0.026, (0.095 * math.cos(a), 0.095 * math.sin(a), 0.0125), BLK(), 0.002, 20, parent=e)
    tube([(-0.30, 0.16, 0.44), (-0.18, 0.16, 0.49), (0.18, 0.16, 0.49), (0.30, 0.16, 0.44)], [0.045, 0.034, 0.034, 0.045], b, 20)
    for s in (-1, 1): cyl(0.068, 0.07, (s * 0.29, 0.16, 0.40), b, 0.02); cyl(0.02, 0.1, (s * 0.13, 0.16, 0.40), b)
    tube([(-0.31 - 0.03 * math.cos(k * 1.0) - 0.0015 * k, 0.1 + 0.03 * math.sin(k * 1.0) - 0.002 * k, 0.36 - 0.0034 * k) for k in range(100)], 0.008, b, 8)


def _phone(w, h, d, c, scr, keys=0, ant=0):
    e = empty((0, 0, h / 2 + 0.05)); e.rotation_euler = (-0.12, 0, 0); box((w, d, h), (0, 0, 0), P(c), min(0.03, d * .45), 5, parent=e); y = -d / 2 - 0.002; sh = h * scr
    box((w * 0.86, 0.006, sh * 0.94), (0, y, h / 2 - sh / 2 - h * 0.02 - (0.08 * h if keys else 0)), SCR("#9fd36a" if keys else "#3aa0ff", 1.3 if keys else 1.6), 0.003, 2, parent=e)
    for k in range(keys): box((w * 0.22, 0.02, h * 0.055), ((k % 3 - 1) * w * 0.27, y, -h * 0.10 - (k // 3) * h * 0.085), mat("key", "#e8e8ea", 0.4), 0.006, 2, parent=e)
    if ant: cyl(0.02, h * 0.4, (w * 0.35, 0, h * 0.68), BLK(), parent=e)
    box((w * 1.6, d * 2.4, 0.05), (0, 0, 0.025), WHITEP(), 0.015); return e


def m_brick(): _phone(0.24, 0.74, 0.16, "#3a3c40", 0.14, 12, 1)
def m_keypad(): _phone(0.26, 0.60, 0.09, "#1f3f8a", 0.32, 12)


def m_smart():
    e = _phone(0.38, 0.80, 0.03, "#15161a", 0.99)
    for i in range(4):
        for j in range(5): box((0.06, 0.006, 0.06), (-0.123 + i * 0.082, -0.022, 0.24 - j * 0.105), glow("ap%d" % ((i * 3 + j * 5) % 6), ["#ff5a5a", "#ffd23a", "#4be07a", "#ffffff", "#c06bff", "#ff9a3a"][(i * 3 + j * 5) % 6], 1.6), 0.016, 3, parent=e)


def m_glasses():
    for s in (-1, 1):
        tube([(s * 0.2 + 0.155 * np.sign(math.cos(a)) * abs(math.cos(a)) ** .7, -0.1, 0.45 + 0.11 * np.sign(math.sin(a)) * abs(math.sin(a)) ** .7) for a in np.linspace(0, TAU, 40)], 0.014, BLK(), 12); box((0.29, 0.008, 0.2), (s * 0.2, -0.1, 0.45), mat("ar", "#7fd8ff", 0.03, trans=0.8, emis=0.35, emis_col="#2ab0ff"), 0.003)
        tube([(s * 0.355, -0.1, 0.5), (s * 0.37, 0.2, 0.5), (s * 0.35, 0.42, 0.42)], 0.014, BLK(), 12)
        for k in range(3): box((0.16 - 0.04 * k, 0.004, 0.018), (s * 0.2, -0.13, 0.49 - k * 0.04), glow("hud", "#7dfcff", 6), 0)
    tube([(-0.05, -0.1, 0.48), (0, -0.115, 0.5), (0.05, -0.1, 0.48)], 0.014, BLK()); lathe([(0.12, 0), (0.12, 0.03), (0.03, 0.05), (0.025, 0.33), (0.0, 0.34)], WHITEP(), 48, (0, 0.1, 0))


def m_sundial():
    s = mat("stone2", "#b7ad9a", 0.85, bump=0.6, bscale=18, vary=0.25); lathe([(0.24, 0), (0.24, 0.05), (0.13, 0.1), (0.11, 0.4), (0.17, 0.46), (0.42, 0.5), (0.42, 0.56), (0.0, 0.56)], s, 64); obj("gn", [(-0.012, -0.2, 0.56), (0.012, -0.2, 0.56), (-0.012, 0.22, 0.56), (0.012, 0.22, 0.56), (-0.012, 0.22, 0.86), (0.012, 0.22, 0.86)], [(0, 1, 5, 4), (0, 4, 2), (1, 3, 5), (2, 4, 5, 3)], mat("brass", "#c99a3a", 0.2, 1), smooth=False)
    for k in range(12): a = TAU * k / 12; box((0.012, 0.07, 0.006), (0.36 * math.sin(a), 0.36 * math.cos(a), 0.562), DARK(), 0, rot=(0, 0, -a))


def m_sandclock():
    g = mat("hg", "#f2fbff", 0.02, trans=1, ior=1.1); slathe([(0.0, 0.06), (0.15, 0.08), (0.17, 0.2), (0.1, 0.34), (0.018, 0.42), (0.1, 0.5), (0.17, 0.64), (0.15, 0.76), (0.0, 0.78)], g, 64); sd = mat("sand", "#e0a94e", 0.9, bump=0.5, bscale=200); lathe([(0.0, 0.075), (0.14, 0.085), (0.155, 0.16), (0.0, 0.29)], sd, 48); lathe([(0.0, 0.425), (0.012, 0.43), (0.085, 0.505), (0.115, 0.56), (0.0, 0.54)], sd, 48); cyl(0.005, 0.2, (0, 0, 0.35), sd)
    for z in (0.03, 0.81): cyl(0.23, 0.05, (0, 0, z), W("#6b3a18"), 0.012)
    for k in range(3): a = TAU * k / 3 + 0.5; cyl(0.016, 0.76, (0.2 * math.cos(a), 0.2 * math.sin(a), 0.42), W("#6b3a18"))


def _dial(x, y, z, r, m, ticks=12, hands=(0.9, 5.2)):
    cyl(r, 0.02, (x, y, z), m, 0.004, 64, X90)
    for k in range(ticks): a = TAU * k / ticks; box((r * 0.05, 0.006, r * 0.16), (x + r * 0.82 * math.sin(a), y - 0.012, z + r * 0.82 * math.cos(a)), BLK(), 0, rot=(0, a, 0))
    for L, a, w in ((0.5, hands[0], 0.07), (0.75, hands[1], 0.045)): box((r * w, 0.006, r * L), (x + r * L / 2 * math.sin(a), y - 0.018, z + r * L / 2 * math.cos(a)), BLK(), 0.001, 1, (0, a, 0))
    cyl(r * 0.05, 0.02, (x, y - 0.02, z), CHROME(), rot=X90)


def m_pendulum():
    w = W("#5a2c12"); box((0.5, 0.24, 1.1), (0, 0.05, 0.6), w, 0.02); box((0.6, 0.3, 0.07), (0, 0.05, 1.18), w, 0.02); box((0.6, 0.3, 0.08), (0, 0.05, 0.04), w, 0.02); box((0.36, 0.02, 0.44), (0, -0.075, 0.38), BLK(), 0.004); _dial(0, -0.08, 0.88, 0.19, mat("ivory", "#f6efdb", 0.5)); lathe([(0.19, -0.01), (0.21, -0.01), (0.21, 0.015), (0.19, 0.015), (0.19, -0.01)], mat("brass", "#c99a3a", 0.2, 1), 64, (0, -0.085, 0.88), X90)
    e = empty((0, -0.10, 0.62)); e["swing"] = 1; SPIN.append(e); cyl(0.006, 0.34, (0, 0, -0.17), mat("brass", "#c99a3a", 0.2, 1), parent=e); cyl(0.06, 0.02, (0, 0, -0.34), mat("brass", "#c99a3a", 0.2, 1), rot=X90, parent=e)


def _watch(sq):
    s = mat("strap", "#1c1d22" if sq else "#6b3517", 0.6, bump=0.3, bscale=80); pts = [(0, 0.17 + 0.2 * -math.cos(a), 0.42 + 0.27 * math.sin(a)) for a in np.linspace(-2.6, 2.6, 40)]; V = []
    for i, (x, y, z) in enumerate(pts):
        for q in (-0.1, 0.1): V += [(q, y, z)]
    o = obj("st", V, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(39)], s); k = o.modifiers.new("s", "SOLIDIFY"); k.thickness = 0.02
    if sq:
        box((0.27, 0.06, 0.32), (0, -0.05, 0.42), P("#1a1b20"), 0.028, 5); box((0.23, 0.01, 0.28), (0, -0.081, 0.42), SCR("#0b1a3a", 1.0), 0.004)
        for r, c, f in ((0.09, "#ff3a5a", .8), (0.066, "#7dff4a", .65), (0.042, "#35c8ff", .9)): tube([(r * math.sin(a), -0.09, 0.42 + r * math.cos(a)) for a in np.linspace(0, TAU * f, 40)], 0.009, glow("rg" + c, c, 3.5), 10)
    else: cyl(0.16, 0.05, (0, -0.045, 0.42), CHROME(), 0.012, 64, X90); _dial(0, -0.075, 0.42, 0.14, mat("ivory", "#f6efdb", 0.5)); cyl(0.018, 0.04, (0.175, -0.045, 0.42), CHROME(), rot=Y90)


def m_watch(): _watch(0)
def m_smartwatch(): _watch(1)


def m_stonetablet():
    s = mat("stone2", "#b7ad9a", 0.85, bump=0.6, bscale=18, vary=0.25); box((0.62, 0.13, 0.85), (0, 0.05, 0.43), s, 0.05, 4, (-0.1, 0, 0)); R = random.Random(4)
    for r in range(6):
        x = -0.22
        while x < 0.22: w = R.uniform(0.02, 0.05); tube([(x, -0.055 + 0.1 * (0.72 - r * 0.1 - 0.42) , 0.72 - r * 0.1), (x + w * .6, -0.055 + 0.1 * (0.72 - r * .1 - .42), 0.72 - r * 0.1 + R.uniform(-.03, .03)), (x + w, -0.055 + 0.1 * (0.72 - r * .1 - .42), 0.70 - r * 0.1)], 0.005, mat("carve", "#5a5145", 0.95), 6); x += w + 0.025


def m_palmleaf():
    pl = mat("olai", "#d6b56a", 0.7, bump=0.4, bscale=40, stretch=(1, 12, 12), vary=0.2)
    for k in range(9): box((0.9, 0.11, 0.008), (R9[k] * 0.02, 0, 0.2 + k * 0.011), pl, 0.002, 1, (0, 0, R9[k] * 0.05))
    for z in (0.185, 0.305): box((0.92, 0.12, 0.018), (0, 0, z), W("#6b3a18"), 0.004)
    tube([(-0.2, -0.07, 0.18), (-0.2, -0.075, 0.32), (-0.2, 0.07, 0.32), (-0.2, 0.07, 0.18), (-0.2, -0.07, 0.18)], 0.007, mat("rope", "#cdb88a", 0.9), 8); box((0.95, 0.13, 0.01), (0, -0.25, 0.09), pl, 0.002, rot=(0.6, 0, 0)); box((1.0, 0.5, 0.05), (0, -0.05, 0.03), W(), 0.01)
    for r in range(3): box((0.78, 0.004, 0.006), (0, -0.262 + 0.025 * r, 0.088 + 0.017 * r), BLK(), 0, rot=(0.6, 0, 0))
    tube([(0.25, -0.3, 0.12), (0.38, -0.42, 0.42)], [0.004, 0.014], DARK()); box((0.6, 0.3, 0.12), (0, 0.02, 0.12), W("#7a4a22"), 0.02)


R9 = [0, 1, -1, 0.5, -0.4, 0.8, -0.9, 0.2, 0]


def m_typewriter():
    b = P("#20443a"); body([(-0.3, 0.62, 0, 0.09), (-0.05, 0.62, 0, 0.18), (0.02, 0.62, 0, 0.3), (0.28, 0.6, 0, 0.32)], b, p=6); cyl(0.05, 0.78, (0, 0.18, 0.36), BLK(), rot=Y90)
    for s in (-1, 1): cyl(0.055, 0.05, (s * 0.41, 0.18, 0.36), CHROME(), rot=Y90)
    box((0.46, 0.006, 0.42), (0, 0.2, 0.56), mat("paper", "#fbfaf3", 0.9), 0, rot=(-0.12, 0, 0))
    for r in range(4):
        for k in range(10): x, y, z = -0.23 + k * 0.05 + r * 0.008, -0.24 + r * 0.055, 0.135 + r * 0.03; cyl(0.019, 0.014, (x, y, z), mat("ivory", "#f6efdb", 0.5), 0.004, 20); lathe([(0.019, 0), (0.0225, 0.004), (0.019, 0.008), (0.019, 0)], CHROME(), 20, (x, y, z))
    for r in range(5): box((0.3 - 0.04 * (r % 2), 0.004, 0.006), (-0.02, 0.185 - 0.006 * r, 0.70 - r * 0.05), BLK(), 0)


def m_laptop():
    al = mat("alu", "#c9ccd2", 0.3, 1.0); box((0.86, 0.58, 0.03), (0, -0.05, 0.03), al, 0.012); e = empty((0, 0.24, 0.045)); e.rotation_euler = (-0.28, 0, 0); box((0.86, 0.02, 0.56), (0, 0, 0.28), al, 0.009, parent=e); box((0.80, 0.006, 0.49), (0, -0.0105, 0.285), SCR("#dfeaff", 1.4), 0, parent=e)
    for r in range(8): box((0.5 - 0.1 * (r * 7 % 4), 0.002, 0.016), (-0.1 - 0.05 * (r * 7 % 4), -0.0145, 0.47 - r * 0.05), mat("txt", "#22345c", 0.6), 0, parent=e)
    for r in range(4):
        for k in range(13): box((0.046, 0.046, 0.012), (-0.336 + k * 0.056, 0.13 - r * 0.056, 0.047), BLK(), 0.004, 1)
    box((0.26, 0.15, 0.003), (0, -0.22, 0.0465), mat("pad", "#b2b5bb", 0.4, 0.8), 0.001)


def m_voiceorb():
    lathe([(0.26, 0), (0.26, 0.05), (0.2, 0.08), (0, 0.08)], P("#eef2f6"), 64); sphere(0.2, (0, 0, 0.45), mat("orb", "#6fd6ff", 0.05, trans=0.6, emis=0.6, emis_col="#2a8cff"), 48)
    for k in range(15): h = 0.05 + 0.26 * abs(math.sin(k * 1.3)) * math.exp(-((k - 7) / 5) ** 2); o = box((0.022, 0.01, h), (-0.42 + k * 0.06, -0.26, 0.45), glow("wv", "#ff7ad9", 5), 0.005); o["wave"] = k; SPIN.append(o)


def m_robot(): m_voiceorb()


MODELS = {k[2:]: v for k, v in globals().items() if k.startswith("m_") and callable(v)}
SIZE = dict(cart=1.05, motorwagen=1.0, oldcar=1.15, sedan=1.05, modern=1.0, flying=1.0, torch=1.2, oillamp=0.95, bulb=0.95, led=0.95, solar=1.45, pendulum=1.25)


def shot_stage(p):
    """ஒரு மாதிரி சுழல் மேடையில். p: model, bg, drive(bool)"""
    SPIN.clear(); FLICK.clear(); dark = p["model"] in ("torch", "oillamp", "bulb", "led", "solar"); bg = rgb(colr(p.get("bg", "#1c5fae"))); q = 0.16 if dark else 1.0
    world_grad(tuple(x * 0.5 * q for x in bg), tuple(min(1, x * 1.4 + 0.02) * q for x in bg), 0.55); fl = mat("cyc", tuple(min(1, x ** (1 / 2.2)) for x in bg), 0.32, coat=0.25)
    Yv = [(-4, 0)] + [(2.6 + 1.6 * math.sin(a), 1.6 - 1.6 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 14)] + [(4.2, 8)]; obj("cyc", [(s * 11, y, z) for y, z in Yv for s in (-1, 1)], [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(len(Yv) - 1)], fl)
    H = SIZE.get(p["model"], 0.9); big = p["model"] in ("cart", "motorwagen", "oldcar", "sedan", "modern", "flying"); before = set(bpy.data.objects); a = {}
    if p["model"] == "modern" and p.get("ev"): m_modern("#1b7fd6", True)
    else: MODELS[p["model"]]()
    new = [o for o in bpy.data.objects if o not in before and o.parent is None]; tn = empty((0, 0, 0.15))
    for o in new: o.parent = tn
    R = 1.08 if big else 0.62; w = mat("ped", (0.92, 0.92, 0.94), 0.25, coat=0.4); cyl(R, 0.15, (0, 0, 0.075), w, 0.02, 128); lathe([(R + 0.012, 0.03), (R + 0.02, 0.03), (R + 0.02, 0.06), (R + 0.012, 0.06)], glow("pedg", p.get("accent", "#ffd36a"), 5), 128)
    k = 0.10 if dark else 1.0; area((-2.4, -2.6, 3.2), (0, 0, 0.5), 1.8, 260 * k, (1, 0.97, 0.92)); area((2.9, -1.2, 1.9), (0, 0, 0.5), 1.2, 110 * k, (1, 0.86, 0.7)); area((0, 2.6, 3.0), (0, 0, 0.5), 2.0, 210 * k, (0.8, 0.9, 1))
    cam = Cam(30, 3.2); d = 7.4 if big else 3.5 * max(1.0, H / 1.0); zc = 0.15 + H * 0.24; a0 = p.get("angle", 0.55); cm = cam_move(cam, ((0.9, -d * 1.08, 1.5 if big else 1.15), (0, 0, zc)), ((-0.4, -d * 0.86, 1.05 if big else 0.8), (0, 0, zc)), (0, -0.3, zc)); base = {o: o.location.z for o in new}
    def up(t, ts):
        tn.rotation_euler.z = (a0 + 0.35 * ts * (0.55 if big else 0)) if big else a0 * math.sin(ts * 0.6)
        if p["model"] == "flying": tn.location.z = 0.15 + 0.22 * ease(seg(t, 0.05, 0.4)) + 0.04 * math.sin(ts * 1.7)
        for o in SPIN:
            if "swing" in o: o.rotation_euler.y = 0.28 * math.sin(ts * 3.3)
            elif "wave" in o: o.scale.z = 0.5 + abs(math.sin(ts * 5 + o["wave"] * 0.8))
            else: o.rotation_euler.z = ts * 31
        for o, i, l, kk in FLICK:
            f = 1 + 0.10 * math.sin(ts * 17) + 0.07 * math.sin(ts * 29 + 1); o.scale = (kk * (2 - f), kk, kk * f); i.scale = (kk, kk, kk * f); l.data.energy = 22 * kk * f
        cm(t, ts)
    return up


# =================================================================== இயற்கை
LEAF = lambda: mat("leaf", "#3f9a2e", 0.45, sss=0.15, vary=0.3, vscale=8, color2="#1f6a1c", coat=0.15)
SOIL = lambda: mat("soil", "#5b3a22", 0.95, bump=1.5, bscale=16, vary=0.45, vscale=7)


def leaf_mesh(L=0.2, wd=0.09, curl=0.25, m=None, n=10):
    V, F = [], []
    for i in range(n + 1):
        u = i / n; w = wd * math.sin(math.pi * u ** 0.75) * (1 - 0.15 * u) + 0.001
        for s in (-1, -0.5, 0, 0.5, 1): V.append((s * w, u * L, L * curl * (0.7 * u - 1.4 * u * u) + abs(s) * w * 0.35))
    for i in range(n):
        for k in range(4): a = i * 5 + k; F.append((a, a + 1, a + 6, a + 5))
    return obj("leaf", V, F, m or LEAF())


def grow_tube(fn, r, m, n=12, K=36):
    """fn(u)->(x,y,z); up(g): g வரை மட்டும் வளர்ந்த குழாய்"""
    U = np.linspace(0, 1, K); o = tube([fn(u) for u in U], 0.01, m, n)
    def up(g):
        g = max(g, 1e-3); P_ = np.array([fn(u * g) for u in U], float); R = np.array([r(u, g) for u in U]); T = np.gradient(P_, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; a = np.cross(T, [0.3, 1, 0.1]); a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9; b = np.cross(T, a); q = np.arange(n) * TAU / n
        o.data.vertices.foreach_set("co", (P_[:, None] + R[:, None, None] * (a[:, None] * np.cos(q)[None, :, None] + b[:, None] * np.sin(q)[None, :, None])).astype(np.float32).ravel()); o.data.update()
    return up


def sky(day=1.0, warm=False):
    if warm: world_grad((0.9, 0.55, 0.28), (0.22, 0.38, 0.72), 0.85, clouds=0.5, cloud_col=(1, 0.82, 0.66)); sun((0.75, 0.55, -0.42), 4.0, (1, 0.72, 0.42), 2)
    else: world_grad((0.36, 0.62, 0.95), (0.03, 0.16, 0.62), 0.9, clouds=0.45); sun((0.5, 0.75, -0.95), 4.2, (1, 0.95, 0.85), 1.5)


def field(m=None, bumps=0.05, R=40):
    n = 70; rr = np.concatenate([[0], np.geomspace(0.15, R, n)]); K = 96; V, F = [], []
    for r in rr:
        for k in range(K): a = TAU * k / K; x, y = r * math.cos(a), r * math.sin(a); V.append((x, y, bumps * math.sin(x * 2.1) * math.cos(y * 1.7) * min(1, r)))
    for i in range(len(rr) - 1):
        for k in range(K): F.append((i * K + k, (i + 1) * K + k, (i + 1) * K + (k + 1) % K, i * K + (k + 1) % K))
    o = obj("field", V, F, m or mat("ground", "#6f9a3a", 0.95, bump=1.5, bscale=9, vary=0.4, vscale=2, color2="#8a6a3a")); return o


_gm = [None]


def grass(n, area_fn, scale=1.0, seed=2, m=None):
    """புல் கொத்துகள். area_fn(R)->(x,y) அல்லது None"""
    R = random.Random(seed); m = m or mat("grass", "#5fae2e", 0.6, sss=0.1, vary=0.45, vscale=2.5, color2="#2f7a1e", coords="Object"); T = []
    for q in range(4):
        V, F = [], []
        for _ in range(34):
            a, r = R.random() * TAU, 0.13 * math.sqrt(R.random()); x, y = r * math.cos(a), r * math.sin(a); h = R.uniform(0.07, 0.19); w = R.uniform(0.004, 0.008); dx, dy = R.gauss(0, 0.05), R.gauss(0, 0.05); b = R.random() * TAU; cx, cy = math.cos(b) * w, math.sin(b) * w; i = len(V)
            V += [(x - cx, y - cy, 0), (x + cx, y + cy, 0), (x - cx * .7 + dx * .35, y - cy * .7 + dy * .35, h * .55), (x + cx * .7 + dx * .35, y + cy * .7 + dy * .35, h * .55), (x + dx, y + dy, h)]; F += [(i, i + 1, i + 3, i + 2), (i + 2, i + 3, i + 4)]
        g = obj("gr", V, F, m); hide(g); T.append(g)
    for _ in range(n):
        p = area_fn(R)
        if p: dup(R.choice(T), (p[0], p[1], 0), R.random() * TAU, scale * R.uniform(0.7, 1.35))


def tree(loc, h=3.0, seed=0, crown=1.0, col="#3f9a2e", parent=None, grown=1.0):
    R = random.Random(seed); root = empty(loc, parent); bark = mat("bark", "#6b4a30", 0.9, bump=1.6, bscale=12, stretch=(3, 3, 0.6), vary=0.4); th = h * 0.5
    tube([(0, 0, -0.05), (0.03 * h, 0, th * 0.4), (-0.01 * h, 0.02 * h, th * 0.8), (0.02 * h, 0, th * 1.35)], [0.075 * h, 0.05 * h, 0.042 * h, 0.02 * h], bark, 16, parent=root); Lm = mat("leafy" + col, col, 0.5, sss=0.12, vary=0.45, vscale=1.4, color2=tuple(0.55 * x ** (1 / 2.2) for x in rgb(col)), coat=0.1); C = _cache.get(("lc", col))
    if C is None:
        V, F = [], []; q = np.random.RandomState(5)
        for _ in range(760):
            d = q.normal(size=3); d /= np.linalg.norm(d); p = d * (0.75 + 0.35 * q.rand()); a = np.cross(d, q.normal(size=3)); a /= np.linalg.norm(a); b = np.cross(d, a) * 0.6 + d * 0.5; s = 0.125 + 0.06 * q.rand(); i = len(V); V += [p - b * s * .9, p + a * s * .4 - b * s * .25, p + a * s * .34 + b * s * .35, p + b * s, p - a * s * .34 + b * s * .35, p - a * s * .4 - b * s * .25]; F.append(tuple(range(i, i + 6)))
        C = obj("lc", V, F, Lm, smooth=False); hide(C); _cache[("lc", col)] = C
        I = sphere(0.82, m=mat("lin" + col, tuple(0.35 * x ** (1 / 2.2) for x in rgb(col)), 0.9), n=16); hide(I); _cache[("li", col)] = I
    I = _cache[("li", col)]; cz = h * 0.74
    for k in range(11):
        a = TAU * k / 8; r = (0.24 if k < 8 else 0.09) * h * crown; z = cz + (R.uniform(-.05, .07) if k < 8 else 0.16 + 0.03 * (k - 8)) * h; s = h * crown * R.uniform(0.15, 0.2); p = (r * math.cos(a), r * math.sin(a), z)
        dup(C, p, rot=(R.random() * 6, R.random() * 6, R.random() * 6), scale=s, parent=root); dup(I, p, scale=s, parent=root)
        if k < 8 and k % 2 == 0: tube([(0.01 * h, 0, th * 0.85), (p[0] * .6, p[1] * .6, th * 1.15), (p[0], p[1], z)], [0.026 * h, 0.018 * h, 0.008 * h], bark, 10, parent=root)
    return root


def drops(n, box_, m=None, L=0.10):
    m = m or mat("water", "#d8f2ff", 0.03, trans=0.9, ior=1.33, emis=0.25); g = sphere(0.006, m=m, n=8, scale=(1, 1, L / 0.012)); hide(g); R = random.Random(3); D = [(dup(g, scale=(1, 1, L / 0.012)), R.uniform(*box_[0]), R.uniform(*box_[1]), R.random()) for _ in range(n)]
    def up(ts, on=1.0, z0=0.0):
        for i, (o, x, y, ph) in enumerate(D): u = (ts * 1.5 + ph) % 1; o.hide_render = i > on * n; o.location = (x, y, z0 + box_[2] * (1 - u))
    return up


def _rootsys(seed=1, top=0.0):
    R = random.Random(seed); m = mat("root", "#e8d9b4", 0.6, sss=0.2); U = []
    U.append((grow_tube(lambda u: (0.03 * math.sin(u * 5), -0.02, top - 0.55 * u), lambda u, g: 0.017 * (1 - u) * min(1, g * 3) + 0.002, m), 0.0, 0.7))
    for k in range(12):
        z = 0.06 + 0.036 * k; s = 1 if k % 2 else -1; L = R.uniform(0.16, 0.36) * (1 - k / 22); w = R.uniform(-.04, .04); st = 0.15 + k * 0.045
        U.append((grow_tube(lambda u, z=z, s=s, L=L, w=w: (0.03 * math.sin(z / .55 * 5) + s * L * u, -0.02 + w * u * .3, top - z - 0.18 * u ** 1.6 - 0.015 * math.sin(u * 9)), lambda u, g: 0.008 * (1 - u) * min(1, g * 3) + 0.0015, m, 8, 22), st, st + 0.35))
    return lambda g: [f(ease(seg(g, a, b))) for f, a, b in U]


def shot_seed(p):
    """மண்ணுக்குள்ள விதை முளைப்பது (வெட்டு முகம்). p: seedcol, rain(bool), worm(bool)"""
    sky(); s = SOIL(); n = 60; V, F = [], []                                              # வெட்டிய மண் கட்டி
    box((3.2, 1.6, 1.5), (0, 0.80, -0.75), s, 0.02); R = random.Random(2); st = mat("pebble", "#a99a86", 0.8, bump=0.5, vary=0.3)
    for _ in range(70): x, z = R.uniform(-1.2, 1.2), -R.uniform(0.05, 1.3); sphere(R.uniform(0.012, 0.045), (x, 0.0, z), st if R.random() < .5 else s, 14, (1, 0.6, R.uniform(.6, 1)))
    grass(420, lambda R: (R.uniform(-1.5, 1.5), R.uniform(0.02, 1.55)), 0.8); field().location.z = -1.45
    for k in range(5): tree((-3 + k * 1.6, 5 + (k % 2) * 2, -0.3), 2.6 + 0.3 * k, k)
    sd = empty((0, -0.03, -0.30)); a = sdf_obj(s_ell((0, 0, 0), (0.05, 0.04, 0.062)), 0.004, mat("seed", p.get("seedcol", "#c98f4e"), 0.45, coat=0.3, vary=0.3, vscale=30, bump=0.2), parent=sd); rt = _rootsys(top=-0.33)
    stem = grow_tube(lambda u: (0.03 * math.sin(u * 3), -0.03 + 0.05 * u, -0.28 + 0.62 * u), lambda u, g: 0.014 * (1 - 0.45 * u) * min(1, g * 4), mat("stem", "#8ccf4a", 0.45, sss=0.2)); lf = [leaf_mesh(0.17, 0.055, 0.35) for _ in range(4)]; rn = drops(140, ((-1.3, 1.3), (-0.05, 0.9), 1.5)); w = None
    if p.get("worm", True): w = tube([(0, 0, 0)] * 2 if False else [(k * .02, 0, 0) for k in range(16)], 0.018, mat("worm", "#d98a86", 0.35, sss=0.3, coat=0.4), 12)
    cam = Cam(34, 4); cm = cam_move(cam, ((0.35, -2.3, 0.05), (0, 0, -0.22)), ((-0.2, -2.0, 0.22), (0, 0, -0.04)), (0, 0, -0.2)); g0, g1 = p.get("g0", 0.0), p.get("g1", 1.0)
    def up(t, ts):
        g = lerp(g0, g1, t); rt(seg(g, 0.12, 0.95)); k = ease(seg(g, 0.30, 0.95)); stem(k); tip = np.array((0.03 * math.sin(k * 3), -0.03 + 0.05 * k, -0.28 + 0.62 * k)); a.scale = (1 + 0.15 * seg(g, 0, .2),) * 3
        for i, o in enumerate(lf): q = ease(seg(g, 0.62 + 0.12 * (i // 2), 0.98)); o.hide_render = q < 0.02; o.scale = (max(q, .01),) * 3; o.location = tip - [0, 0, 0.09 * (i // 2)]; o.rotation_euler = (lerp(1.4, 0.25, q) + 0.04 * math.sin(ts * 2 + i), 0, (0.5 if i % 2 else 0.5 + math.pi) + (i // 2) * 1.2 + math.pi / 2)
        rn(ts, 1.0 if p.get("rain") else 0.0)
        if w:
            u = np.linspace(0, 1, 16); P_ = np.stack([-0.75 + 0.5 * u + 0.12 * t, 0 * u - 0.012, -0.62 + 0.03 * np.sin(u * 9 - ts * 3)], 1); q = np.arange(12) * TAU / 12; Rr = 0.018 * (1 - np.abs(2 * u - 1) ** 6 * 0.8) * (1 + 0.12 * np.sin(u * 60 - ts * 5)); co = P_[:, None] + Rr[:, None, None] * np.stack([0 * q, np.cos(q), np.sin(q)], 1)[None]; w.data.vertices.foreach_set("co", co.astype(np.float32).ravel()); w.data.update()
        cm(t, ts)
    return up


FR = {"tomato": ("#e0261a", 0.055), "brinjal": ("#4a1a5c", 0.06), "lemon": ("#f4d21f", 0.045), "chili": ("#d0191c", 0.03), "guava": ("#a9c93f", 0.055)}


def shot_plant(p):
    """தொட்டி / நிலத்தில் செடி வளர்ந்து காய்ப்பது. p: fruit, g0,g1, pot(bool), flower(bool), water(bool)"""
    sky(warm=p.get("warm", False)); field(); grass(1500, lambda R: (lambda r, a: (r * math.cos(a), r * math.sin(a) + 1.2) if r > 0.6 else None)(6 * math.sqrt(R.random()), R.random() * TAU), 0.9)
    for k in range(7): tree((-5 + k * 1.7, 6 + (k % 3) * 1.6, 0), 3 + 0.4 * (k % 3), k)
    for k in range(9): box((0.09, 0.03, 0.8), (-2.6 + k * 0.65, 3.0, 0.4), WHITEP(), 0.01); 
    box((6, 0.03, 0.07), (0, 2.98, 0.55), WHITEP(), 0.01); lathe([(0.19, 0), (0.2, 0.02), (0.27, 0.34), (0.30, 0.34), (0.30, 0.41), (0.265, 0.41), (0.25, 0.35), (0, 0.35)], mat("terra", "#b9562c", 0.75, bump=0.35, bscale=30, vary=0.2), 72); cyl(0.255, 0.04, (0, 0, 0.36), SOIL(), 0.008)
    stem = grow_tube(lambda u: (0.035 * math.sin(u * 5), 0.02 * math.cos(u * 4), 0.36 + 0.85 * u), lambda u, g: 0.017 * (1 - 0.6 * u) * min(1, g * 3), mat("stem", "#5f9a35", 0.5, sss=0.15)); R = random.Random(3); Lf = []; B = leaf_mesh(0.24, 0.085, 0.3); hide(B); fc, fr = FR.get(p.get("fruit", "tomato"), FR["tomato"]); FRU = []; fm = mat("fru" + fc, fc, 0.18, sss=0.15, coat=0.7); un = mat("fru0", "#8fbf4a", 0.25, sss=0.15, coat=0.5)
    for i in range(26): u = 0.12 + 0.86 * i / 25; Lf.append((dup(B), u, i * 2.4 + R.uniform(-.3, .3), R.uniform(0.75, 1.15) * (1.1 - 0.5 * u), R.uniform(0.1, 0.7)))
    for i in range(7):
        u = 0.35 + 0.08 * i; a = i * 2.1 - 1.9; pr = (1, 1, 0.9) if p.get("fruit") != "chili" else (0.45, 0.45, 1.8); o1, o2 = sphere(fr, m=un, n=28, scale=pr), sphere(fr, m=fm, n=28, scale=pr); pet = empty(); 
        for k in range(5): q = leaf_mesh(0.05, 0.02, 0.1, mat("petal", "#ffe14a", 0.5, sss=0.2), 5); q.parent = pet; q.rotation_euler = (0.3, 0, TAU * k / 5)
        FRU.append((o1, o2, pet, u, a, pr))
    can = None
    if p.get("water"):
        can = empty((0.62, -0.1, 1.12)); c = P("#1a8fd0"); cyl(0.13, 0.24, (0, 0, 0), c, 0.02, parent=can); tube([(-0.1, 0, -0.05), (-0.28, 0, 0.10)], [0.03, 0.022], c, parent=can); lathe([(0.02, 0), (0.055, 0.05), (0.0, 0.055)], c, 32, (-0.28, 0, 0.10), (0, -0.95, 0), parent=can); tube([(0.1, 0, 0.1), (0.24, 0, 0.12), (0.24, 0, -0.06), (0.12, 0, -0.09)], 0.015, c, parent=can)
        wd = sphere(0.0045, m=mat("water", "#d8f2ff", 0.03, trans=0.9, ior=1.33, emis=0.3), n=8); hide(wd); WD = [(dup(wd, scale=(1, 1, 2.5)), R.random(), R.gauss(0, .05), R.gauss(0, .05)) for _ in range(160)]
    cam = Cam(33, 2.8); cm = cam_move(cam, ((0.9, -2.9, 1.05), (0, 0, 0.62)), ((-0.5, -2.35, 1.15), (0, 0, 0.72)), (0, -0.05, 0.7)); g0, g1 = p.get("g0", 0.1), p.get("g1", 1.0)
    def up(t, ts):
        g = lerp(g0, g1, ease(t)); k = ease(seg(g, 0, 0.7)); stem(k)
        pos = lambda u: np.array((0.035 * math.sin(u * k * 5), 0.02 * math.cos(u * k * 4), 0.36 + 0.85 * u * k))
        for o, u, a, s, tl in Lf: q = ease(seg(k, u * 0.75, u * 0.75 + 0.3)); o.hide_render = q < .03; o.scale = (max(q * s, .01),) * 3; o.location = pos(u); o.rotation_euler = (0.55 - tl + 0.05 * math.sin(ts * 1.8 + a), 0.05 * math.sin(ts * 1.3 + a), a)
        for o1, o2, pet, u, a, pr in FRU:
            v = pos(u) + np.array([math.cos(a), math.sin(a), -0.1]) * 0.13 * min(1, k * 1.2); fl = seg(g, 0.55 + 0.1 * u, 0.68 + 0.1 * u); gr = ease(seg(g, 0.72, 0.9)); ripe = g > 0.86 + 0.02 * math.sin(a * 5)
            hide(pet, fl < 0.05 or gr > 0.25); pet.location = v; pet.scale = (max(fl, .01),) * 3; pet.rotation_euler = (0.9, 0, a + math.pi / 2)
            for o, on in ((o1, not ripe), (o2, ripe)): o.hide_render = not on or gr < 0.05; o.location = v - [0, 0, 0.03]; o.scale = tuple(max(gr, .01) * x for x in pr)
        if can:
            can.rotation_euler.y = -0.55 * ease(seg(t, 0.05, 0.25)); on = t > 0.22
            for o, ph, a, b in WD: u = (ts * 1.7 + ph) % 1; o.hide_render = not on; o.location = (0.30 - 0.28 * u + a * (0.4 + u), -0.1 + 0.1 * u + b * (0.4 + u), 1.02 - 0.62 * u ** 1.6)
        cm(t, ts)
    return up


def shot_treegrow(p):
    """கன்று -> பெரிய மரம் -> தோப்பு. p: g0,g1, dry(bool: வறண்ட நிலம் பசுமையா மாறும்)"""
    sky(warm=p.get("warm", False)); field(mat("dryg", "#a9834f", 0.95, bump=1.6, bscale=6, vary=0.35, vscale=3) if p.get("dry") else None); T = []; R = random.Random(5)
    for k in range(13): x = 0 if k == 0 else R.choice((-1, 1)) * R.uniform(1.3, 5.5); y = 0 if k == 0 else R.uniform(1.0, 9); T.append((tree((x, y, 0), 2.6 if k == 0 else R.uniform(2.4, 3.6), k, col=["#3f9a2e", "#5aa62c", "#2f8a3a"][k % 3]), 0 if k == 0 else 0.25 + 0.05 * k))
    n0 = set(bpy.data.objects); grass(1900, lambda R: (lambda r, a: (r * math.cos(a), r * math.sin(a) + 1.5))(7 * math.sqrt(R.random()), R.random() * TAU), 1.0); Gs = [(o, math.hypot(o.location.x, o.location.y) / 8, o.scale.x) for o in bpy.data.objects if o not in n0 and not o.hide_render]; B = []; bm = P("#24262c")
    for k in range(5):
        e = empty(); sphere(0.028, m=bm, n=16, scale=(0.8, 2.6, 0.8), parent=e); w = []
        for s in (-1, 1): q = obj("wing", [(0, -.05, 0), (0, .05, 0), (s * .24, .06, .03), (s * .13, -.05, .03)], [(0, 1, 2, 3)], bm, parent=e); w.append((q, s))
        B.append((e, w, k))
    cam = Cam(38); cm = cam_move(cam, ((0.8, -4.2, 0.8), (0, 0, 0.75)), ((-0.9, -6.4, 1.9), (0, 0, 1.15)))
    g0, g1 = p.get("g0", 0.05), p.get("g1", 1.0)
    def up(t, ts):
        g = lerp(g0, g1, t)
        for i, (o, d) in enumerate(T): q = ease(seg(g, d, min(1, d + 0.55))); hide(o, q < 0.03); o.scale = (max(q, .02),) * 3; o.rotation_euler = (0.008 * math.sin(ts * 1.4 + i), 0.012 * math.sin(ts * 1.1 + i), 0)
        for o, d, s in Gs: q = ease(seg(g, 0.1 + 0.6 * d, 0.35 + 0.65 * d)) if p.get("dry") else 1; o.scale = (max(s * q, 1e-3),) * 3
        for e, w, k in B:
            e.location = (-3 + 6 * ((t + k * 0.13) % 1), 2.0 + k * .3, 2.3 + 0.2 * k + .1 * math.sin(ts * 2 + k)); e.rotation_euler.z = -math.pi / 2; hide(e, g < 0.6)
            for q, s in w: q.rotation_euler.y = s * 0.6 * math.sin(ts * 14 + k)
        cm(t, ts)
    return up


def shot_bee(p):
    """பூவும் தேனீயும் (மகரந்தச் சேர்க்கை)"""
    sky(); field(); grass(900, lambda R: (R.uniform(-3, 3), R.uniform(0.6, 6)), 1.3); R = random.Random(4); pc = p.get("color", "#ffa200"); pm = mat("pet" + pc, pc, 0.5, sss=0.25, vary=0.2, vscale=10)
    for k in range(6): tree((-5 + k * 2, 7 + k % 2, 0), 3.2, k)
    def flower(x, y, h, s):
        tube([(x, y + .05, 0), (x + .02, y + .02, h * .5), (x, y, h)], 0.018 * s, mat("stem", "#5f9a35", 0.5, sss=0.15)); e = empty((x, y, h)); e.rotation_euler = (0.95, 0, R.uniform(-.2, .2)); L = leaf_mesh(0.2, 0.05, 0.15, pm); hide(L)
        for r, n in ((0, 16), (1, 16)):
            for k in range(n): dup(L, (0.095 * math.cos(TAU * (k + r * .5) / n + math.pi / 2), 0.095 * math.sin(TAU * (k + r * .5) / n + math.pi / 2), 0.008 * r), rot=(0.12 + 0.18 * r, 0, TAU * (k + r * .5) / n), parent=e)
        g = sphere(0.0085, m=mat("disk", "#4a2a12", 0.8, vary=0.4), n=8); hide(g); cyl(0.11, 0.03, (0, 0, 0), mat("disk0", "#5a3416", 0.9), parent=e)
        for k in range(260): a = k * 2.39996; q = 0.0068 * math.sqrt(k); dup(g, (q * math.cos(a), q * math.sin(a), 0.02 + 0.01 * (1 - k / 260)), parent=e)
        e.scale = (s,) * 3; return e
    fl = [flower(0, 0, 0.8, 1.35), flower(-0.75, 0.7, 0.62, 1.0), flower(0.72, 0.9, 0.95, 1.1), flower(0.35, 1.9, 0.7, 1.0)]
    b = empty(); by = mat("bee", "#f5b01c", 0.6, sheen=0.6, bump=0.5, bscale=90); bk = mat("beeb", "#1a1410", 0.6, sheen=0.5)
    for k in range(5): sphere(0.05 - 0.004 * abs(k - 1.5) ** 1.5, (0, 0.028 * k, -0.006 * k), by if k % 2 == 0 else bk, 24, (0.9, 0.5, 0.88), parent=b)
    sphere(0.034, (0, -0.055, 0.004), bk, 24, parent=b); [sphere(0.014, (s * .021, -0.075, 0.012), mat("eyeb", "#0a0a0c", 0.05, coat=1), 16, parent=b) for s in (-1, 1)]; [tube([(s * .01, -.08, .03), (s * .025, -.105, .055)], 0.003, bk, 6, parent=b) for s in (-1, 1)]
    wg = [(leaf_mesh(0.12, 0.035, 0.0, mat("wing", "#eef6ff", 0.1, alpha=0.35)), s, q) for s in (-1, 1) for q in (0, 1)]
    for o, s, q in wg: o.parent = b; o.location = (s * .02, 0.01 + .02 * q, 0.04)
    pg = sphere(0.0028, m=glow("pol", "#ffd23a", 1.5), n=8); hide(pg); PG = [(dup(pg), R.random(), R.gauss(0, .05), R.gauss(0, .05)) for _ in range(40)]
    cam = Cam(32, 2.0); cm = cam_move(cam, ((0.55, -1.9, 1.15), (0, 0, 0.8)), ((-0.15, -1.45, 1.0), (0.02, 0, 0.84)), (0, -0.06, 0.82))
    def up(t, ts):
        e = ease(seg(t, 0.05, 0.4)); f = ease(seg(t, 0.8, 1.0)); p0, p1, p2 = np.array([0.6, -0.5, 1.35]), np.array([0.0, -0.13, 0.90]), np.array([0.62, 0.55, 1.15]); x = p0 * (1 - e) + p1 * e; x = x * (1 - f) + p2 * f; mv = 1 - e * (1 - f) * .85; x = x + np.array([.05 * math.sin(ts * 5), 0, .04 * math.sin(ts * 7)]) * mv; b.location = x; b.rotation_euler = (0.25, 0.1 * math.sin(ts * 5), (1.9 if e < .98 else 2.7) + .15 * math.sin(ts * 2) + (1.6 * f))
        for o, s, q in wg: o.rotation_euler = (0.2, s * (0.4 + 0.7 * math.sin(ts * 70 + q)), s * -(1.0 + .5 * q))
        for o, ph, a, c in PG: u = (ts * .6 + ph) % 1; o.hide_render = not (e > .9); o.location = (x[0] + a * (1 + u), x[1] - .02 + c, x[2] - .04 - .2 * u)
        for i, q in enumerate(fl): q.rotation_euler.y = .05 * math.sin(ts * 1.4 + i)
        cm(t, ts)
    return up


SHOTS = {k[5:]: v for k, v in globals().items() if k.startswith("shot_")}
