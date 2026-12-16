"""இலவச, இணையம் தேவையில்லாத 'நிழல்-ஆழம்' உள்ள உருவங்கள் (supersampled gradients + outline + shine).
kinds: bus, ghost, doll, teddy, animal (rabbit/cat/dog/wolf/critter), person, eyes, generic"""
import hashlib, math, random
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

SS = 2
S = 640


class _D:
    """logical (640x640) coordinates -> supersampled mask drawing"""
    def __init__(self, d):
        self.d = d

    def _s(self, v):
        return [x * SS for x in v] if isinstance(v, (list, tuple)) and not isinstance(v[0], (list, tuple)) else [(x * SS, y * SS) for x, y in v]

    def ellipse(self, b): self.d.ellipse(self._s(b), fill=255)
    def rect(self, b): self.d.rectangle(self._s(b), fill=255)
    def rrect(self, b, r): self.d.rounded_rectangle(self._s(b), r * SS, fill=255)
    def poly(self, p): self.d.polygon(self._s(p), fill=255)
    def line(self, p, w): self.d.line(self._s(p), fill=255, width=int(w * SS), joint="curve")


def _tint(colimg, mask):
    r, g, b, _ = colimg.split()
    return Image.merge("RGBA", (r, g, b, mask))


def _canvas():
    return Image.new("RGBA", (S * SS, S * SS), (0, 0, 0, 0))


def shape(im, fn, top, bot, outline=(18, 18, 28), ow=3, shine=None, alpha=1.0):
    m = Image.new("L", im.size, 0)
    fn(_D(ImageDraw.Draw(m)))
    bb = m.getbbox()
    if not bb:
        return m
    if outline is not None and ow > 0:
        dil = m.filter(ImageFilter.MaxFilter(int(ow * SS) * 2 + 1))
        ring = ImageChops.subtract(dil, m)
        col = Image.new("RGBA", im.size, tuple(outline) + (255,))
        im.alpha_composite(_tint(col, ring))
    h = max(1, bb[3] - bb[1])
    t = np.clip((np.arange(im.size[1]) - bb[1]) / h, 0, 1)[:, None, None]
    arr = (np.array(top, float) * (1 - t) + np.array(bot, float) * t)
    arr = np.broadcast_to(arr, (im.size[1], im.size[0], 3)).astype(np.uint8)
    ma = (np.array(m, np.float32) * alpha).astype(np.uint8)
    im.alpha_composite(Image.fromarray(np.dstack([arr, ma]), "RGBA"))
    if shine:
        box, a = shine
        e = Image.new("L", im.size, 0)
        ImageDraw.Draw(e).ellipse([v * SS for v in box], fill=int(255 * a))
        e = e.filter(ImageFilter.GaussianBlur(14 * SS * 0.5))
        e = ImageChops.multiply(e, m)
        im.alpha_composite(_tint(Image.new("RGBA", im.size, (255, 255, 255, 255)), e))
    return m


def _finish(im, pad=8):
    out = im.resize((S, S), Image.LANCZOS)
    bb = out.getbbox()
    return out.crop(bb) if bb else out


def _shade(c, f):
    return tuple(int(max(0, min(255, v * f))) for v in c)


# ------------------------------------------------------------------ bus (3/4 முன்-பக்க காட்சி, ஆழம்)
def bus(kid, rnd):
    im = _canvas()
    pals = [((240, 190, 40), (190, 130, 20)), ((220, 60, 55), (150, 30, 30)), ((70, 130, 210), (35, 70, 140))] if kid else \
           [((120, 105, 70), (70, 58, 35)), ((105, 45, 45), (60, 22, 22)), ((60, 80, 100), (28, 40, 55))]
    top, bot = rnd.choice(pals)
    side_t, side_b = _shade(top, 0.62), _shade(bot, 0.6)

    def L(u):  # பக்கப் பகுதியின் மேல்/கீழ் y, x
        return 380 + 220 * u, 150 + 50 * u, 470 - 30 * u
    # சக்கரங்கள் (பின்னால்)
    shape(im, lambda d: d.ellipse([410, 425, 500, 505]), (30, 30, 34), (10, 10, 12), ow=2)
    shape(im, lambda d: d.ellipse([440, 450, 470, 480]), (150, 150, 160), (90, 90, 100), outline=None)
    # பக்கம்
    shape(im, lambda d: d.poly([(380, 150), (600, 200), (600, 440), (380, 470)]), side_t, side_b,
          shine=([420, 160, 580, 260], 0.18))
    for i in range(3):
        a, b = 0.07 + i * 0.31, 0.32 + i * 0.31
        def win(d, a=a, b=b):
            x0, yt0, yb0 = L(a); x1, yt1, yb1 = L(b)
            d.poly([(x0, yt0 + (yb0 - yt0) * 0.13), (x1, yt1 + (yb1 - yt1) * 0.13),
                    (x1, yt1 + (yb1 - yt1) * 0.5), (x0, yt0 + (yb0 - yt0) * 0.5)])
        shape(im, win, (255, 214, 130) if not kid else (170, 215, 245), (220, 150, 60) if not kid else (110, 160, 210), ow=2)
        x, yt, yb = L((a + b) / 2)
        hy = yt + (yb - yt) * 0.33
        if not kid and rnd.random() < 0.9:    # ஜன்னலில் முகமில்லாத உருவம்
            sc = 1 - 0.18 * (a + b) / 2
            shape(im, lambda d: d.ellipse([x - 14 * sc, hy - 14 * sc, x + 14 * sc, hy + 14 * sc]), (12, 10, 12), (8, 6, 8), outline=None)
            shape(im, lambda d: d.rrect([x - 24 * sc, hy + 12 * sc, x + 24 * sc, hy + 50 * sc], 8), (12, 10, 12), (8, 6, 8), outline=None)
    # முன் முகம்
    shape(im, lambda d: d.rrect([60, 120, 380, 470], 34), top, bot, shine=([80, 125, 300, 230], 0.28))
    shape(im, lambda d: d.rrect([48, 104, 392, 140], 14), _shade(top, 0.8), _shade(bot, 0.7))            # கூரை விளிம்பு
    shape(im, lambda d: d.rrect([92, 156, 348, 292], 22), (90, 130, 175), (28, 44, 74), ow=3,
          shine=([100, 160, 230, 240], 0.45))                                                          # கண்ணாடி
    shape(im, lambda d: d.rrect([150, 116, 290, 136], 6), (15, 15, 15), (5, 5, 5), outline=None)       # பலகை
    for k in range(7):
        shape(im, lambda d, k=k: d.rect([160 + k * 18, 122, 170 + k * 18, 130]), (255, 190, 60), (230, 150, 30), outline=None)
    shape(im, lambda d: d.rrect([170, 392, 270, 436], 8), (50, 50, 55), (20, 20, 24), ow=2)
    for k in range(4):
        shape(im, lambda d, k=k: d.rect([176, 398 + k * 10, 264, 402 + k * 10]), (110, 110, 118), (80, 80, 86), outline=None)
    for cx in (112, 328):                                                                               # ஹெட்லைட்
        shape(im, lambda d, cx=cx: d.ellipse([cx - 34, 358, cx + 34, 424]), (255, 255, 235), (255, 226, 140), ow=3,
              shine=([cx - 20, 364, cx + 8, 392], 0.9))
    shape(im, lambda d: d.rrect([40, 442, 400, 482], 16), (170, 170, 178), (95, 95, 105))              # பம்பர்
    shape(im, lambda d: d.ellipse([70, 462, 150, 520]), (36, 36, 40), (8, 8, 10), ow=2)                 # முன் சக்கரம்
    shape(im, lambda d: d.ellipse([346, 462, 396, 515]), (36, 36, 40), (8, 8, 10), ow=2)
    return _finish(im)


# ------------------------------------------------------------------ பேய்
def ghost(kid, rnd):
    im = _canvas()
    wob = rnd.random() * 6

    def body(d):
        d.ellipse([320 - 100, 80, 320 + 100, 280])
        pts = [(320 - 100, 190)]
        for i in range(0, 21):
            x = 320 - 125 + i * 12.5
            pts.append((x, 560 + 26 * math.sin(i * 1.15 + wob) * (1 if i % 2 else 0.6)))
        pts += [(320 + 100, 190)]
        d.poly([(320 - 100, 190), (320 - 128, 560)] + pts[1:-1] + [(320 + 128, 560), (320 + 100, 190)])
        d.ellipse([110, 270, 215, 360]); d.ellipse([425, 270, 530, 360])          # கைகள்
    m = Image.new("L", im.size, 0)
    body(_D(ImageDraw.Draw(m)))
    # ஒளிவட்டம்
    aura = m.filter(ImageFilter.GaussianBlur(26 * SS))
    glow = Image.new("RGBA", im.size, (150, 195, 255, 255) if not kid else (255, 240, 170, 255))
    aura = aura.point(lambda v: int(v * 0.55))
    im.alpha_composite(_tint(glow, aura))
    # உடல் (கீழே மங்கல்)
    h = im.size[1]
    fade = np.clip(1.0 - (np.arange(h) - 80 * SS) / (480 * SS) * 0.62, 0.3, 1)[:, None]
    t = np.clip((np.arange(h) - 80 * SS) / (480 * SS), 0, 1)[:, None, None]
    top, bot = ((250, 252, 255), (160, 180, 225)) if not kid else ((255, 255, 255), (200, 225, 255))
    arr = (np.array(top, float) * (1 - t) + np.array(bot, float) * t)
    arr = np.broadcast_to(arr, (h, im.size[0], 3)).astype(np.uint8)
    ma = (np.array(m, np.float32) * fade * 0.93).astype(np.uint8)
    im.alpha_composite(Image.fromarray(np.dstack([arr, ma]), "RGBA"))
    # முகம்
    def feat(fn, col):
        fm = Image.new("L", im.size, 0)
        fn(_D(ImageDraw.Draw(fm)))
        fm = fm.filter(ImageFilter.GaussianBlur(1.5 * SS))
        im.alpha_composite(_tint(Image.new("RGBA", im.size, col + (255,)), fm))
    if kid:
        feat(lambda d: (d.ellipse([268, 150, 304, 196]), d.ellipse([336, 150, 372, 196])), (25, 25, 45))
        feat(lambda d: (d.ellipse([280, 158, 292, 172]), d.ellipse([348, 158, 360, 172])), (255, 255, 255))
        feat(lambda d: d.ellipse([296, 212, 344, 244]), (60, 30, 50))
        feat(lambda d: (d.ellipse([240, 205, 275, 228]), d.ellipse([365, 205, 400, 228])), (255, 170, 190))
    else:
        feat(lambda d: (d.ellipse([262, 150, 304, 215]), d.ellipse([336, 150, 378, 215])), (8, 8, 18))
        feat(lambda d: d.ellipse([298, 232, 342, 305]), (8, 8, 18))
        feat(lambda d: (d.ellipse([276, 168, 288, 182]), d.ellipse([350, 168, 362, 182])), (190, 230, 255))
    return _finish(im)


# ------------------------------------------------------------------ பொம்மை (டால்)
def doll(kid, rnd):
    im = _canvas()
    dress = ((255, 140, 190), (200, 70, 130)) if kid else ((110, 20, 28), (50, 8, 14))
    skin = ((255, 232, 215), (240, 200, 180)) if kid else ((238, 232, 224), (190, 182, 176))
    shape(im, lambda d: d.poly([(250, 270), (390, 270), (470, 570), (170, 570)]), dress[0], dress[1], shine=([230, 280, 330, 420], 0.18))
    shape(im, lambda d: d.rrect([175, 545, 465, 575], 10), (245, 245, 245), (200, 200, 205), ow=2)    # lace
    shape(im, lambda d: (d.ellipse([170, 300, 245, 345]), d.ellipse([395, 300, 470, 345])), skin[0], skin[1], ow=2)
    shape(im, lambda d: (d.rrect([245, 570, 290, 625], 10), d.rrect([350, 570, 395, 625], 10)), (30, 30, 36), (10, 10, 14), ow=2)
    hair = (70, 40, 20) if kid else (12, 10, 12)
    shape(im, lambda d: (d.ellipse([160, 120, 250, 230]), d.ellipse([390, 120, 480, 230])), hair, _shade(hair, 0.6), ow=2)   # pigtails
    shape(im, lambda d: d.ellipse([205, 55, 435, 285]), skin[0], skin[1], shine=([240, 80, 330, 150], 0.35))
    shape(im, lambda d: d.poly([(205, 150), (320, 70), (435, 150), (400, 110), (320, 60), (240, 110)]), hair, _shade(hair, 0.6), ow=1)
    ex = (270, 370)

    def feat(fn, col, a=255, blur=1.0):
        fm = Image.new("L", im.size, 0)
        fn(_D(ImageDraw.Draw(fm)))
        fm = fm.filter(ImageFilter.GaussianBlur(blur * SS)).point(lambda v: int(v * a / 255))
        im.alpha_composite(_tint(Image.new("RGBA", im.size, col + (255,)), fm))
    if kid:
        for cx in ex:
            feat(lambda d, cx=cx: d.ellipse([cx - 22, 150, cx + 22, 205]), (30, 30, 60))
            feat(lambda d, cx=cx: d.ellipse([cx - 9, 158, cx + 3, 172]), (255, 255, 255))
        feat(lambda d: d.ellipse([290, 215, 350, 245]), (200, 70, 80))
        feat(lambda d: (d.ellipse([228, 200, 262, 224]), d.ellipse([378, 200, 412, 224])), (255, 150, 160), 200, 3)
    else:
        for cx in ex:
            feat(lambda d, cx=cx: d.ellipse([cx - 26, 148, cx + 26, 210]), (6, 4, 8))
            feat(lambda d, cx=cx: d.ellipse([cx - 4, 160, cx + 8, 172]), (230, 230, 240), 200)
        feat(lambda d: d.line([(293, 235), (320, 242), (347, 235)], 5), (90, 15, 20))
        feat(lambda d: (d.ellipse([225, 200, 262, 226]), d.ellipse([378, 200, 415, 226])), (190, 70, 70), 120, 4)
        feat(lambda d: d.line([(350, 70), (338, 120), (355, 160), (340, 205)], 3), (50, 45, 50), 190, 0.6)   # விரிசல்
    return _finish(im)


# ------------------------------------------------------------------ டெடி
def teddy(kid, rnd):
    im = _canvas()
    br = ((176, 120, 70), (120, 74, 38)) if kid else ((120, 85, 55), (62, 40, 24))
    cream = ((245, 220, 180), (215, 180, 135))
    shape(im, lambda d: d.ellipse([190, 300, 450, 600]), br[0], br[1], shine=([220, 320, 330, 430], 0.25))
    shape(im, lambda d: d.ellipse([245, 370, 395, 560]), cream[0], cream[1], ow=2)
    shape(im, lambda d: (d.ellipse([120, 330, 230, 470]), d.ellipse([410, 330, 520, 470])), br[0], br[1])
    shape(im, lambda d: (d.ellipse([190, 520, 310, 625]), d.ellipse([330, 520, 450, 625])), br[0], br[1])
    shape(im, lambda d: (d.ellipse([215, 570, 285, 612]), d.ellipse([355, 570, 425, 612])), cream[0], cream[1], ow=2)
    shape(im, lambda d: (d.ellipse([190, 55, 290, 155]), d.ellipse([350, 55, 450, 155])), br[0], br[1])
    shape(im, lambda d: (d.ellipse([212, 80, 268, 135]), d.ellipse([372, 80, 428, 135])), cream[0], cream[1], ow=2)
    shape(im, lambda d: d.ellipse([200, 90, 440, 330]), br[0], br[1], shine=([230, 100, 330, 180], 0.3))
    shape(im, lambda d: d.ellipse([255, 205, 385, 300]), cream[0], cream[1], ow=2)
    shape(im, lambda d: d.ellipse([295, 215, 345, 245]), (40, 25, 25), (10, 6, 6), outline=None)
    shape(im, lambda d: d.poly([(255, 340), (320, 365), (385, 340), (350, 395), (290, 395)]), (210, 40, 50), (140, 15, 25), ow=2)  # bow tie
    for cx in (275, 365):
        shape(im, lambda d, cx=cx: d.ellipse([cx - 17, 160, cx + 17, 200]), (20, 14, 14), (0, 0, 0), outline=None)
        shape(im, lambda d, cx=cx: d.ellipse([cx - 7, 166, cx + 1, 176]), (255, 255, 255), (255, 255, 255), outline=None)
    if not kid:   # தைத்த பொம்மை: கண்ணில் பொத்தான் + தையல்
        shape(im, lambda d: d.line([(300, 262), (340, 262)], 4), (20, 10, 10), (20, 10, 10), outline=None)
    else:
        shape(im, lambda d: d.line([(300, 255), (320, 270), (340, 255)], 4), (60, 25, 25), (60, 25, 25), outline=None)
    return _finish(im)


# ------------------------------------------------------------------ விலங்குகள்
def animal(kid, rnd, prompt):
    p = prompt.lower()
    im = _canvas()
    if any(w in p for w in ("wolf",)):
        col = ((140, 145, 160), (80, 84, 100))
    elif any(w in p for w in ("white", "rabbit", "bunny")) and "brown" not in p:
        col = ((245, 245, 250), (200, 200, 212))
    elif "orange" in p or "fox" in p or "tiger" in p:
        col = ((245, 160, 70), (200, 100, 30))
    elif "grey" in p or "gray" in p:
        col = ((170, 170, 180), (110, 110, 122))
    else:
        col = rnd.choice([((196, 140, 90), (140, 90, 50)), ((245, 245, 250), (200, 200, 212)), ((245, 160, 70), (200, 100, 30))])
    light = ((255, 240, 225), (230, 205, 185))
    inner = (255, 170, 185)
    wolf = "wolf" in p
    kind = ("rabbit" if any(w in p for w in ("rabbit", "bunny", "hare")) else "cat" if any(w in p for w in ("cat", "kitten", "tiger", "lion")) else
            "dog" if any(w in p for w in ("dog", "wolf", "puppy", "fox")) else rnd.choice(["rabbit", "cat", "dog"]))
    if kind == "rabbit":
        shape(im, lambda d: d.ellipse([210, 560, 270, 610]), light[0], light[1])
        shape(im, lambda d: d.ellipse([180, 330, 470, 600]), col[0], col[1], shine=([210, 350, 320, 450], 0.25))
        shape(im, lambda d: d.ellipse([140, 470, 215, 520]), (255, 255, 255), (230, 230, 240))        # வால்
        shape(im, lambda d: (d.ellipse([250, 20, 310, 220]), d.ellipse([345, 20, 405, 220])), col[0], col[1])
        shape(im, lambda d: (d.ellipse([264, 55, 296, 190]), d.ellipse([359, 55, 391, 190])), inner, (230, 120, 140), outline=None)
        shape(im, lambda d: d.ellipse([200, 160, 460, 400]), col[0], col[1], shine=([240, 175, 340, 250], 0.3))
        shape(im, lambda d: d.ellipse([270, 290, 390, 380]), light[0], light[1], ow=2)
    elif kind == "cat":
        shape(im, lambda d: d.line([(430, 520), (520, 460), (545, 380)], 38), col[0], col[1])
        shape(im, lambda d: d.ellipse([190, 360, 450, 610]), col[0], col[1], shine=([210, 380, 310, 470], 0.25))
        shape(im, lambda d: (d.poly([(210, 190), (230, 70), (310, 150)]), d.poly([(430, 190), (410, 70), (330, 150)])), col[0], col[1])
        shape(im, lambda d: (d.poly([(228, 150), (238, 100), (280, 145)]), d.poly([(412, 150), (402, 100), (360, 145)])), inner, (230, 120, 140), outline=None)
        shape(im, lambda d: d.ellipse([195, 140, 445, 390]), col[0], col[1], shine=([235, 160, 335, 240], 0.3))
        shape(im, lambda d: d.ellipse([275, 290, 365, 365]), light[0], light[1], ow=2)
    else:
        if wolf:
            shape(im, lambda d: d.poly([(400, 480), (560, 420), (520, 520)]), col[0], col[1])
        shape(im, lambda d: d.ellipse([170, 360, 460, 610]), col[0], col[1], shine=([200, 380, 310, 470], 0.25))
        shape(im, lambda d: (d.poly([(210, 170), (220, 60), (300, 140)]), d.poly([(430, 170), (420, 60), (340, 140)])) if wolf else
              (d.ellipse([160, 150, 240, 300]), d.ellipse([400, 150, 480, 300])), col[0], _shade(col[1], 0.85))
        shape(im, lambda d: d.ellipse([200, 130, 440, 370]), col[0], col[1], shine=([235, 150, 335, 230], 0.3))
        shape(im, lambda d: d.ellipse([250, 255, 390, 360]), light[0], light[1], ow=2)
    # முகம் (எல்லாவற்றிற்கும்)
    eye_y = 235 if kind == "rabbit" else 225
    for cx in (270, 370):
        shape(im, lambda d, cx=cx: d.ellipse([cx - 20, eye_y - 26, cx + 20, eye_y + 26]), (25, 20, 30), (5, 5, 8), outline=None)
        shape(im, lambda d, cx=cx: d.ellipse([cx - 9, eye_y - 17, cx + 4, eye_y - 4]), (255, 255, 255), (255, 255, 255), outline=None)
        if wolf and not kid:
            shape(im, lambda d, cx=cx: d.ellipse([cx - 20, eye_y - 26, cx + 20, eye_y + 26]), (255, 200, 40), (230, 120, 10), outline=None)
    shape(im, lambda d: d.ellipse([300, 292, 340, 318]), (220, 90, 110), (150, 40, 60), outline=None)
    shape(im, lambda d: d.line([(320, 318), (320, 335)], 4), (70, 30, 40), (70, 30, 40), outline=None)
    if kid:
        shape(im, lambda d: (d.ellipse([225, 275, 262, 300]), d.ellipse([378, 275, 415, 300])), (255, 150, 170), (255, 150, 170), outline=None, alpha=0.6)
    return _finish(im)


# ------------------------------------------------------------------ மனிதர்
def person(kid, rnd):
    im = _canvas()
    if kid:
        shirt = rnd.choice([((235, 80, 80), (170, 40, 40)), ((70, 150, 235), (30, 90, 170)), ((90, 200, 110), (40, 140, 70))])
        skin = ((255, 214, 180), (230, 170, 130))
        shape(im, lambda d: (d.rrect([245, 470, 300, 610], 18), d.rrect([340, 470, 395, 610], 18)), (60, 70, 120), (30, 36, 80))
        shape(im, lambda d: (d.ellipse([228, 585, 312, 628]), d.ellipse([328, 585, 412, 628])), (250, 250, 250), (190, 190, 200), ow=2)
        shape(im, lambda d: (d.ellipse([150, 300, 235, 450]), d.ellipse([405, 300, 490, 450])), skin[0], skin[1], ow=2)
        shape(im, lambda d: d.rrect([220, 290, 420, 500], 40), shirt[0], shirt[1], shine=([240, 300, 320, 380], 0.22))
        shape(im, lambda d: d.ellipse([205, 70, 435, 300]), skin[0], skin[1], shine=([235, 90, 320, 160], 0.3))
        hair = rnd.choice([(30, 22, 18), (70, 40, 20)])
        shape(im, lambda d: d.poly([(205, 175), (225, 85), (320, 50), (415, 85), (435, 175), (390, 120), (320, 105), (250, 120)]), hair, _shade(hair, 0.6), ow=2)
        for cx in (270, 370):
            shape(im, lambda d, cx=cx: d.ellipse([cx - 14, 170, cx + 14, 215]), (20, 14, 16), (0, 0, 0), outline=None)
            shape(im, lambda d, cx=cx: d.ellipse([cx - 6, 176, cx + 2, 186]), (255, 255, 255), (255, 255, 255), outline=None)
        shape(im, lambda d: d.line([(290, 245), (320, 262), (350, 245)], 5), (150, 50, 50), (150, 50, 50), outline=None)
        shape(im, lambda d: (d.ellipse([225, 215, 258, 238]), d.ellipse([382, 215, 415, 238])), (255, 150, 160), (255, 150, 160), outline=None, alpha=0.6)
    else:   # இருட்டில் நிற்கும் உருவம் (பின்புறம், மேலங்கி) + விளிம்பு ஒளி
        rim = (120, 135, 175)
        shape(im, lambda d: (d.rrect([252, 430, 308, 625], 16), d.rrect([332, 430, 388, 625], 16)), (22, 22, 30), (8, 8, 12), outline=rim, ow=2)
        shape(im, lambda d: d.poly([(232, 200), (285, 182), (355, 182), (408, 200), (452, 255), (462, 455), (425, 490),
                                    (215, 490), (178, 455), (188, 255)]), (40, 40, 54), (14, 14, 20), outline=rim, ow=2,
              shine=([250, 200, 330, 300], 0.12))
        shape(im, lambda d: d.ellipse([255, 55, 385, 205]), (30, 30, 40), (12, 12, 18), outline=rim, ow=2)
        shape(im, lambda d: d.line([(320, 210), (320, 480)], 3), (10, 10, 16), (10, 10, 16), outline=None)
    return _finish(im)


def eyes(kid, rnd):
    im = _canvas()
    for cx in (200, 440):
        glow = Image.new("L", im.size, 0)
        ImageDraw.Draw(glow).ellipse([(cx - 70) * SS, 220 * SS, (cx + 70) * SS, 320 * SS], fill=170)
        glow = glow.filter(ImageFilter.GaussianBlur(26 * SS * 0.6))
        im.alpha_composite(_tint(Image.new("RGBA", im.size, (255, 50, 30, 255)), glow))
        shape(im, lambda d, cx=cx: d.ellipse([cx - 46, 240, cx + 46, 300]), (255, 160, 90), (230, 40, 20), outline=None)
        shape(im, lambda d, cx=cx: d.ellipse([cx - 8, 244, cx + 8, 296]), (30, 0, 0), (0, 0, 0), outline=None)
    return _finish(im)


def generic(kid, rnd):
    im = _canvas()
    c = rnd.choice([((255, 150, 90), (220, 80, 40)), ((130, 200, 120), (60, 140, 80)), ((150, 140, 240), (90, 80, 190))])
    shape(im, lambda d: d.ellipse([120, 150, 520, 600]), c[0], c[1], shine=([170, 180, 300, 300], 0.3))
    for cx in (260, 380):
        shape(im, lambda d, cx=cx: d.ellipse([cx - 40, 270, cx + 40, 360]), (255, 255, 255), (230, 230, 240), ow=2)
        shape(im, lambda d, cx=cx: d.ellipse([cx - 14, 296, cx + 14, 340]), (20, 20, 30), (0, 0, 0), outline=None)
    shape(im, lambda d: d.line([(280, 430), (320, 460), (360, 430)], 7), (60, 20, 30), (60, 20, 30), outline=None)
    return _finish(im)


def draw(kind, prompt, kid):
    rnd = random.Random(int(hashlib.md5(prompt.encode()).hexdigest()[:8], 16))
    p = prompt.lower()
    if kind == "generic":      # prompt-ல் இருந்து யூகி
        for k, words in (("ghost", ("ghost", "spirit", "phantom")), ("doll", ("doll",)), ("teddy", ("teddy", "toy bear", "plush")),
                         ("bus", ("bus", "lorry", "truck")), ("animal", ("rabbit", "cat", "dog", "wolf", "fox", "bunny", "puppy", "tiger", "lion", "elephant"))):
            if any(w in p for w in words):
                kind = k
                break
    fn = {"bus": bus, "ghost": ghost, "doll": doll, "teddy": teddy, "person": person, "eyes": eyes}.get(kind)
    if kind == "animal":
        return animal(kid, rnd, prompt)
    return (fn or generic)(kid, rnd)
